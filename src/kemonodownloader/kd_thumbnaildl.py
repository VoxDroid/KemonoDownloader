from __future__ import annotations

import concurrent.futures
import hashlib
import os
import re
import threading
import time
import urllib.parse
from typing import Dict, List, Optional, Tuple

import qtawesome as qta
import requests
from bs4 import BeautifulSoup
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QComboBox,
    QFileDialog,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from kemonodownloader.domain_config import get_domain_config
from kemonodownloader.download_policy import (
    RequestCancelled,
    backoff_pause,
    is_rate_limited,
    is_transient_status,
    polite_get,
)
from kemonodownloader.download_utils import (
    DOWNLOAD_CHUNK_SIZE,
    ProgressTracker,
    format_publish_date,
    rate_limit_gave_up,
    rate_limit_reporter,
    response_content_length,
)
from kemonodownloader.history_store import (
    KIND_THUMBNAIL,
    QUEUE_ADDED,
    QUEUE_BUSY,
    QUEUE_DUPLICATE,
    QUEUE_INVALID,
    QUEUE_MODE_MISMATCH,
    HistoryEntry,
    HistoryStore,
    download_status,
    link_kind,
    normalize_link,
)
from kemonodownloader.kd_language import translate
from kemonodownloader.kd_logs import log_level_shown, message_level
from kemonodownloader.kd_motion import SmoothProgressBar
from kemonodownloader.kd_network import get_session
from kemonodownloader.kd_notes import add_note, retranslate_notes, section_note, tip
from kemonodownloader.kd_theme import set_role
from kemonodownloader.post_downloader import MediaPreviewModal

SUPPORTED_THUMBNAIL_EXTS = (".jpg", ".jpeg", ".png", ".gif", ".webp")


# Attempts at one page of a creator's post list after server errors or dropped
# connections (rate limits are waited out separately and don't count).
LISTING_RETRIES = 3


def _thread_get(thread, session, url: str, **kwargs):
    """GET for a thumbnail thread: waits out rate limits, stops on cancel."""

    def log(message: str, level: str = "INFO") -> None:
        thread.log_message.emit(message)

    return polite_get(
        session,
        url,
        is_running=lambda: not thread.is_cancelled,
        on_rate_limited=rate_limit_reporter(log),
        **kwargs,
    )


def _sanitize(name: str, max_length: int = 100) -> str:
    """Sanitize a string for use as a folder/filename component."""
    if not name:
        return "unnamed"
    s = re.sub(r'[<>:"/\\|?*]', "_", str(name))
    s = s.replace(" ", "_")
    s = re.sub(r"_+", "_", s)
    s = s.strip("_. ")
    return s[:max_length] or "unnamed"


def make_thumbnail_url(raw_path_or_url: str, domain: str) -> str:
    """Convert a post file path, attachment path, or raw URL to a thumbnail URL for the given domain."""
    if not raw_path_or_url:
        return ""

    raw = str(raw_path_or_url).strip()
    if raw.startswith("http://") or raw.startswith("https://"):
        parsed = urllib.parse.urlparse(raw)
        path = parsed.path
        if (
            "img." in parsed.netloc or parsed.netloc.startswith("img.")
        ) and "/thumbnail/" in path:
            return raw
    else:
        path = raw

    if not path.startswith("/"):
        path = "/" + path

    if path.startswith("/data/"):
        thumb_path = "/thumbnail" + path
    elif path.startswith("/thumbnail/"):
        thumb_path = path
    else:
        thumb_path = "/thumbnail/data/" + path.lstrip("/")

    clean_domain = domain.replace("https://", "").replace("http://", "").split("/")[0]
    return f"https://img.{clean_domain}{thumb_path}"


def classify_url(url: str) -> str:
    """Classify URL as 'post', 'creator', 'thumbnail', or 'invalid'."""
    url = url.strip()
    if not url:
        return "invalid"

    if "/thumbnail/data/" in url or "img." in url:
        return "thumbnail"

    post_match = re.search(
        r"https?://(?:www\.)?[^/]+/([^/]+)/user/([^/]+)/post/([^/\?\#]+)", url
    )
    if post_match:
        return "post"

    creator_match = re.search(r"https?://(?:www\.)?[^/]+/([^/]+)/user/([^/\?\#]+)", url)
    if creator_match:
        return "creator"

    return "invalid"


def parse_post_url(url: str) -> Optional[Tuple[str, str, str, str]]:
    """Parse post URL into (domain, service, user_id, post_id)."""
    domain_cfg = get_domain_config(url)
    domain = domain_cfg.get("domain", "kemono.cr")
    m = re.search(
        r"https?://(?:www\.)?[^/]+/([^/]+)/user/([^/]+)/post/([^/\?\#]+)", url
    )
    if m:
        return domain, m.group(1), m.group(2), m.group(3)
    return None


def parse_creator_url(url: str) -> Optional[Tuple[str, str, str]]:
    """Parse creator URL into (domain, service, user_id)."""
    domain_cfg = get_domain_config(url)
    domain = domain_cfg.get("domain", "kemono.cr")
    m = re.search(r"https?://(?:www\.)?[^/]+/([^/]+)/user/([^/\?\#]+)", url)
    if m:
        return domain, m.group(1), m.group(2)
    return None


class ThumbnailDetectionThread(QThread):
    batch_received = pyqtSignal(list)
    detection_finished = pyqtSignal(list)
    log_message = pyqtSignal(str)
    error_occurred = pyqtSignal(str)

    def __init__(self, urls: List[str], mode: str, settings_tab=None):
        super().__init__()
        self.urls = urls
        self.mode = mode  # "post" or "creator"
        self.settings_tab = settings_tab
        self.is_cancelled = False
        self.post_dates: dict = {}

    def cancel(self):
        self.is_cancelled = True

    def run(self):
        all_detected: List[Tuple[str, str, List[str]]] = (
            []
        )  # (title, post_id, thumb_urls)
        session = get_session(self.settings_tab)
        from kemonodownloader.post_downloader import get_headers

        for url in self.urls:
            if self.is_cancelled:
                break

            url_type = classify_url(url)
            domain_cfg = get_domain_config(url)
            req_headers = get_headers().copy()
            req_headers["Referer"] = domain_cfg.get("referer", "https://kemono.cr/")

            self.log_message.emit(f"{translate('detecting_thumbnails')} ({url})")

            if url_type == "thumbnail":
                filename = os.path.basename(urllib.parse.urlparse(url).path)
                title = f"Thumbnail ({filename})"
                item = (title, "direct", [url])
                all_detected.append(item)
                self.batch_received.emit([item])
                continue

            if url_type == "post" or (url_type != "creator" and self.mode == "post"):
                parsed = parse_post_url(url)
                if not parsed:
                    self.log_message.emit(f"Invalid post URL: {url}")
                    continue
                domain, service, user_id, post_id = parsed
                api_url = (
                    f"https://{domain}/api/v1/{service}/user/{user_id}/post/{post_id}"
                )
                creator_name = self._fetch_creator_name(
                    session, domain, service, user_id, req_headers
                )

                try:
                    res = _thread_get(
                        self, session, api_url, headers=req_headers, timeout=15
                    )
                    if res.status_code == 200:
                        post_data = res.json()
                        if isinstance(post_data, list) and post_data:
                            post_data = post_data[0]
                        if isinstance(post_data, dict):
                            target_post = post_data.get("post", post_data)
                            if (
                                isinstance(target_post, dict)
                                and "attachments" not in target_post
                                and "attachments" in post_data
                            ):
                                target_post["attachments"] = post_data["attachments"]
                            items = self._extract_thumbnails_from_post(
                                target_post,
                                domain,
                                service,
                                user_id,
                                creator_name,
                                mode="post",
                            )
                            all_detected.extend(items)
                            self.batch_received.emit(items)
                    elif is_rate_limited(res):
                        self.log_message.emit(
                            rate_limit_gave_up(
                                api_url, translate("rate_limit_post", post_id)
                            )
                        )
                    else:
                        self.log_message.emit(
                            f"API HTTP {res.status_code} for {api_url}"
                        )
                except RequestCancelled:
                    break
                except Exception as e:
                    self.log_message.emit(f"Error fetching post {post_id}: {str(e)}")

            elif url_type == "creator" or (
                url_type != "post" and self.mode == "creator"
            ):
                parsed = parse_creator_url(url)
                if not parsed:
                    self.log_message.emit(f"Invalid creator URL: {url}")
                    continue
                domain, service, user_id = parsed
                creator_name = self._fetch_creator_name(
                    session, domain, service, user_id, req_headers
                )
                offset = 0

                endpoints = [
                    f"https://{domain}/api/v1/{service}/user/{user_id}/posts",
                    f"https://{domain}/api/v1/{service}/user/{user_id}",
                ]

                working_endpoint = endpoints[0]
                for ep in endpoints:
                    try:
                        test_res = _thread_get(
                            self, session, f"{ep}?o=0", headers=req_headers, timeout=10
                        )
                        if test_res.status_code == 200:
                            test_json = test_res.json()
                            if isinstance(test_json, list):
                                working_endpoint = ep
                                break
                        if is_rate_limited(test_res):
                            # A 429 says nothing about the URL format; trying
                            # the other one would just be one more request.
                            break
                    except Exception:
                        pass

                loaded = 0
                while not self.is_cancelled:
                    api_url = f"{working_endpoint}?o={offset}"
                    res, problem = self._fetch_listing_page(
                        session, api_url, req_headers
                    )
                    if self.is_cancelled:
                        break
                    if res is None or res.status_code != 200:
                        self._report_listing_stop(res, problem, loaded, api_url, url)
                        break
                    try:
                        posts = res.json()
                        if not isinstance(posts, list) or not posts:
                            break
                        loaded += len(posts)

                        batch_items = []
                        for post in posts:
                            if isinstance(post, dict):
                                items = self._extract_thumbnails_from_post(
                                    post,
                                    domain,
                                    service,
                                    user_id,
                                    creator_name,
                                    mode="creator",
                                )
                                batch_items.extend(items)

                        if batch_items:
                            all_detected.extend(batch_items)
                            self.batch_received.emit(batch_items)

                        if len(posts) < 50:
                            break
                        offset += 50
                    except Exception as e:
                        self.log_message.emit(
                            f"Error fetching creator posts (offset {offset}): {str(e)}"
                        )
                        break

        self.detection_finished.emit(all_detected)

    def _fetch_listing_page(self, session, api_url: str, req_headers: dict):
        """Fetch one page of a creator's posts: ``(response or None, problem)``.

        Rate limits are waited out by polite_get. Server errors and network
        failures are retried a few times with backoff, since stopping there
        would silently cut the creator's list short.
        """
        res = None
        problem = ""
        for round_index in range(LISTING_RETRIES):
            try:
                res = _thread_get(
                    self, session, api_url, headers=req_headers, timeout=15
                )
            except RequestCancelled:
                return None, ""
            except Exception as e:
                res, problem = None, str(e)
            else:
                status = res.status_code
                if (
                    status == 200
                    or is_rate_limited(res)
                    or not is_transient_status(status)
                ):
                    return res, ""
                problem = f"HTTP {status}"
            if round_index + 1 < LISTING_RETRIES and not backoff_pause(
                round_index, lambda: not self.is_cancelled
            ):
                return None, ""
        return res, problem

    def _report_listing_stop(
        self, res, problem: str, loaded: int, api_url: str, creator_url: str
    ):
        """Explain why reading a creator's posts stopped at a failed page."""
        if res is not None and is_rate_limited(res):
            if loaded:
                message = translate("post_list_incomplete_rate_limited", loaded)
            else:
                message = rate_limit_gave_up(api_url, creator_url)
        elif problem:
            if loaded:
                message = translate("post_list_incomplete_error", loaded, problem)
            else:
                message = f"Error fetching creator posts ({api_url}): {problem}"
        elif res is not None and not loaded:
            message = f"API HTTP {res.status_code} for {api_url}"
        else:
            return  # a definite "no" past the first page: the list ended
        self.log_message.emit(message)

    def _fetch_creator_name(
        self, session, domain: str, service: str, user_id: str, req_headers: dict
    ) -> str:
        """Fetch the creator name from the profile endpoint. Returns 'Unknown_Creator' on failure."""
        profile_url = f"https://{domain}/api/v1/{service}/user/{user_id}/profile"
        try:
            res = _thread_get(
                self, session, profile_url, headers=req_headers, timeout=10
            )
            if res.status_code == 200:
                data = res.json()
                name = data.get("name", "") if isinstance(data, dict) else ""
                return _sanitize(name) or "Unknown_Creator"
        except Exception:
            pass
        return "Unknown_Creator"

    def _extract_thumbnails_from_post(
        self,
        post: dict,
        domain: str,
        service: str,
        user_id: str,
        creator_name: str,
        mode: str = "post",
    ) -> List[Tuple]:
        """Extract thumbnail URLs from a post dict.
        Returns list of (title, post_id, thumb_urls, service, user_id, creator_name, domain).
        """
        post_id = str(post.get("id", "unknown"))
        post_title = post.get("title") or f"Post {post_id}"
        if post_id != "unknown":
            published = format_publish_date(
                post.get("published") or post.get("added") or post.get("edited")
            )
            if published:
                self.post_dates[post_id] = published
        thumb_urls: List[str] = []

        file_info = post.get("file")
        if isinstance(file_info, dict) and file_info.get("path"):
            p = file_info["path"]
            if p.lower().endswith(SUPPORTED_THUMBNAIL_EXTS):
                t_url = make_thumbnail_url(p, domain)
                if t_url and t_url not in thumb_urls:
                    thumb_urls.append(t_url)

        attachments = post.get("attachments")
        if isinstance(attachments, list):
            for att in attachments:
                if isinstance(att, dict) and att.get("path"):
                    p = att["path"]
                    if p.lower().endswith(SUPPORTED_THUMBNAIL_EXTS):
                        t_url = make_thumbnail_url(p, domain)
                        if t_url and t_url not in thumb_urls:
                            thumb_urls.append(t_url)

        if not thumb_urls:
            return []

        display_title = f"[{service.capitalize()}] {post_title} (ID: {post_id}) [{len(thumb_urls)} Thumbnails]"
        return [
            (display_title, post_id, thumb_urls, service, user_id, creator_name, domain)
        ]


class ThumbnailDownloadThread(QThread):
    file_progress_updated = pyqtSignal(int, int)  # file bytes current, total
    overall_progress_updated = pyqtSignal(int, int)  # files current, total
    log_message = pyqtSignal(str)
    file_completed = pyqtSignal(str, str)  # title, filepath
    download_finished = pyqtSignal(int, int)  # success_count, total_count

    def __init__(
        self,
        download_items: List[
            Tuple[str, str, List[str]]
        ],  # (title, post_id, thumb_urls)
        save_dir: str,
        simultaneous_downloads: int = 3,
        skip_existing: bool = True,
        settings_tab=None,
        folder_strategy: str = "single_folder",  # single_folder|per_post|by_file_type
        auto_rename: bool = True,
        download_text: bool = True,
        post_dates_map=None,
    ):
        super().__init__()
        self.download_items = download_items
        self.save_dir = save_dir
        self.simultaneous_downloads = max(1, simultaneous_downloads)
        self.skip_existing = skip_existing
        self.settings_tab = settings_tab
        self.folder_strategy = folder_strategy
        self.auto_rename = auto_rename
        self.download_text = download_text
        self.post_dates_map = post_dates_map or {}
        self.is_cancelled = False
        # Per-post file counters for auto-rename (shared across threads, protected by lock)
        self._post_file_counters: dict = {}
        self._post_file_counters_lock = threading.Lock()
        # Track which post text files we've already saved
        self._saved_texts: set = set()
        self._saved_texts_lock = threading.Lock()
        os.makedirs(self.save_dir, exist_ok=True)

    def cancel(self):
        self.is_cancelled = True

    def _get_save_path(
        self,
        title: str,
        post_id: str,
        thumb_url: str,
        service: str = "",
        user_id: str = "",
        creator_name: str = "Unknown_Creator",
        post_title: str = "",
        override_filename: Optional[str] = None,
    ) -> str:
        """Compute the full save filepath, mirroring the creator downloader folder layout.

        Layout:
          save_dir/
            {user_id}_{creator_name}/          <- creator root (skipped for 'direct' URLs)
              [per_post]  {post_id}_{post_title}/filename
              [by_file_type]  {ext}/filename
              [single_folder]  filename
        """
        parsed_url = urllib.parse.urlparse(thumb_url)
        filename = override_filename or os.path.basename(parsed_url.path)
        if not filename or not any(
            filename.lower().endswith(e) for e in SUPPORTED_THUMBNAIL_EXTS
        ):
            # Check if override_filename was given but lacks a valid extension
            base = override_filename or ""
            fallback = f"{hashlib.md5(thumb_url.encode()).hexdigest()[:12]}.jpg"
            if base:
                ext_part = os.path.splitext(base)[1]
                filename = base if ext_part else f"{base}.jpg"
            else:
                filename = fallback

        ext = (os.path.splitext(filename)[1].lstrip(".") or "other").lower()

        # Direct thumbnail URLs (not from a post) go flat into save_dir
        if post_id == "direct":
            return os.path.join(self.save_dir, filename)

        # Build the creator root folder: save_dir/{user_id}_{creator_name}/
        safe_creator_name = _sanitize(creator_name or "Unknown_Creator")
        safe_user_id = _sanitize(user_id or "unknown")
        creator_folder_name = f"{safe_user_id}_{safe_creator_name}"
        creator_folder = os.path.join(self.save_dir, creator_folder_name)

        # Extract clean post title from the display title string
        # Display title format: "[Service] Post Title (ID: post_id) [N Thumbnails]"
        clean_post_title = post_title
        if not clean_post_title:
            m = re.match(r"\[[^\]]+\]\s*(.*?)\s*\(ID:", title)
            clean_post_title = m.group(1).strip() if m else f"Post_{post_id}"
        safe_post_title = _sanitize(clean_post_title)[:80]

        if self.folder_strategy == "per_post":
            post_folder_name = f"{post_id}_{safe_post_title}"
            target_folder = os.path.join(creator_folder, post_folder_name)
        elif self.folder_strategy == "by_file_type":
            target_folder = os.path.join(creator_folder, ext)
        else:  # single_folder
            target_folder = creator_folder

        os.makedirs(target_folder, exist_ok=True)
        return os.path.join(target_folder, filename)

    def _save_post_text(
        self, post_id: str, service: str, user_id: str, domain: str, dest_folder: str
    ) -> None:
        """Fetch post content from the API and save it as desc_{post_id}.txt beside the thumbnails."""
        try:
            # For by_file_type strategy the desc goes into the creator root, not the ext subfolder
            if self.folder_strategy == "by_file_type":
                # Walk up one level from the ext folder to the creator root
                dest_folder = os.path.dirname(dest_folder)

            os.makedirs(dest_folder, exist_ok=True)
            desc_path = os.path.join(dest_folder, f"desc_{post_id}.txt")
            if os.path.exists(desc_path):
                return

            # Use the actual domain the post came from (kemono.cr, coomer.st, etc.)
            if not domain:
                domain_cfg = get_domain_config(
                    f"https://kemono.cr/{service}/user/{user_id}/post/{post_id}"
                )
            else:
                from .domain_config import _build_config

                domain_cfg = _build_config(domain)

            api_url = f"https://{domain_cfg['domain']}/api/v1/{service}/user/{user_id}/post/{post_id}"
            req_headers = {
                "User-Agent": (
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/131.0.0.0 Safari/537.36"
                ),
                "Referer": domain_cfg.get(
                    "referer", f"https://{domain_cfg['domain']}/"
                ),
            }
            session = get_session(self.settings_tab)
            res = None
            for attempt in range(3):
                try:
                    res = _thread_get(
                        self, session, api_url, headers=req_headers, timeout=10
                    )
                    if res.status_code == 403:
                        alt_headers = req_headers.copy()
                        alt_headers["Accept"] = "text/css"
                        res = _thread_get(
                            self, session, api_url, headers=alt_headers, timeout=10
                        )
                    if res.status_code == 200 or is_rate_limited(res):
                        # A rate limit was already waited out and retried.
                        break
                except RequestCancelled:
                    return
                except Exception:
                    pass
                if self.is_cancelled:
                    return
                time.sleep(1)

            if res is None or res.status_code != 200:
                code = res.status_code if res is not None else "Timeout"
                self.log_message.emit(
                    f"[PostText] API returned {code} for post {post_id} — skipping description."
                )
                return

            post_data = res.json()
            if isinstance(post_data, list) and post_data:
                post_data = post_data[0]
            post = (
                post_data
                if isinstance(post_data, dict) and "post" not in post_data
                else post_data.get("post", {})
            )
            if not isinstance(post, dict):
                return

            title_str = post.get("title", "").strip()
            content = post.get("content", "").strip()
            text_parts = []
            if title_str:
                text_parts.append(title_str)
            if content:
                soup = BeautifulSoup(content, "html.parser")
                clean_content = soup.get_text(separator="\n\n").strip()
                if clean_content:
                    text_parts.append(clean_content)

            full_text = "\n\n".join(text_parts).strip()
            if full_text:
                with open(desc_path, "w", encoding="utf-8") as f:
                    f.write(full_text)
                self.log_message.emit(translate("saved_post_description", post_id))
        except Exception as e:
            self.log_message.emit(
                translate("failed_save_post_description", post_id, str(e))
            )

    def run(self):
        # Flatten items — each entry is (title, post_id, thumb_urls, service, user_id, creator_name, domain)
        # flattened = (title, post_id, thumb_url, service, user_id, creator_name, domain, post_title)
        flattened_items = []
        for item in self.download_items:
            title = item[0]
            post_id = item[1]
            thumb_urls = item[2]
            service = item[3] if len(item) > 3 else ""
            user_id = item[4] if len(item) > 4 else ""
            creator_name = item[5] if len(item) > 5 else "Unknown_Creator"
            domain = item[6] if len(item) > 6 else ""

            # Extract clean post title from display title
            m = re.match(r"\[[^\]]+\]\s*(.*?)\s*\(ID:", title)
            post_title = m.group(1).strip() if m else ""

            if isinstance(thumb_urls, str):
                flattened_items.append(
                    (
                        title,
                        post_id,
                        thumb_urls,
                        service,
                        user_id,
                        creator_name,
                        domain,
                        post_title,
                    )
                )
            elif isinstance(thumb_urls, (list, tuple)):
                for u in thumb_urls:
                    flattened_items.append(
                        (
                            title,
                            post_id,
                            u,
                            service,
                            user_id,
                            creator_name,
                            domain,
                            post_title,
                        )
                    )

        total = len(flattened_items)
        completed = 0
        success_count = 0

        self.log_message.emit(f"Starting download of {total} thumbnail(s)...")

        hash_db = None
        if self.settings_tab and hasattr(self.settings_tab, "hash_db"):
            hash_db = self.settings_tab.hash_db

        def download_single(sub_item) -> bool:
            if self.is_cancelled:
                return False

            (
                title,
                post_id,
                thumb_url,
                service,
                user_id,
                creator_name,
                domain,
                post_title,
            ) = sub_item

            # --- Auto rename: prefix filename with sequential order number per post ---
            parsed_url = urllib.parse.urlparse(thumb_url)
            orig_filename = os.path.basename(parsed_url.path)

            if self.auto_rename and post_id != "direct":
                with self._post_file_counters_lock:
                    if post_id not in self._post_file_counters:
                        self._post_file_counters[post_id] = 0
                    self._post_file_counters[post_id] += 1
                    order = self._post_file_counters[post_id]
                # Prepend order index to filename (e.g. "1_filename.jpg")
                orig_filename = (
                    f"{order}_{orig_filename}" if orig_filename else f"{order}.jpg"
                )

            # Optionally prefix the post publish date (shared setting).
            use_publish_date = False
            try:
                st = getattr(self, "settings_tab", None)
                use_publish_date = getattr(
                    st, "get_use_publish_date_in_filename", lambda: False
                )()
            except Exception:
                use_publish_date = False
            publish_date = self.post_dates_map.get(post_id, "")
            if use_publish_date and publish_date:
                orig_filename = f"{publish_date}_{orig_filename}"

            filepath = self._get_save_path(
                title,
                post_id,
                thumb_url,
                service,
                user_id,
                creator_name,
                post_title,
                override_filename=orig_filename
                if (self.auto_rename or (use_publish_date and publish_date))
                else None,
            )
            out_filename = os.path.basename(filepath)

            if (
                self.skip_existing
                and os.path.exists(filepath)
                and os.path.getsize(filepath) > 0
            ):
                self.log_message.emit(f"Skipping existing: {out_filename}")
                self.file_completed.emit(title, filepath)
                return True

            os.makedirs(os.path.dirname(filepath), exist_ok=True)

            # --- Download post text (desc file) once per post ---
            if self.download_text and post_id != "direct":
                with self._saved_texts_lock:
                    already_saved = post_id in self._saved_texts
                    if not already_saved:
                        self._saved_texts.add(post_id)
                if not already_saved:
                    self._save_post_text(
                        post_id, service, user_id, domain, os.path.dirname(filepath)
                    )

            session = get_session(self.settings_tab)
            headers = {
                "User-Agent": (
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/131.0.0.0 Safari/537.36"
                ),
                "Referer": get_domain_config(thumb_url)["referer"],
            }

            temp_path = filepath + ".tmp"
            res = None
            try:
                res = _thread_get(
                    self, session, thumb_url, headers=headers, timeout=20, stream=True
                )
                if is_rate_limited(res):
                    raise requests.HTTPError(
                        rate_limit_gave_up(thumb_url, out_filename), response=res
                    )
                res.raise_for_status()

                total_bytes = response_content_length(res)
                tracker = ProgressTracker(total_bytes)

                hasher = hashlib.md5()
                with open(temp_path, "wb") as f:
                    for chunk in res.iter_content(chunk_size=DOWNLOAD_CHUNK_SIZE):
                        if self.is_cancelled:
                            f.close()
                            if os.path.exists(temp_path):
                                os.remove(temp_path)
                            return False
                        if chunk:
                            f.write(chunk)
                            hasher.update(chunk)
                            if tracker.advance(len(chunk)) is not None and (
                                total_bytes > 0
                            ):
                                self.file_progress_updated.emit(
                                    tracker.downloaded, total_bytes
                                )

                if os.path.exists(filepath):
                    os.remove(filepath)
                os.rename(temp_path, filepath)

                if hash_db:
                    try:
                        hash_db.add_hash(hasher.hexdigest(), filepath)
                    except Exception:
                        pass

                self.log_message.emit(f"Downloaded: {out_filename}")
                self.file_completed.emit(title, filepath)
                return True

            except Exception as e:
                if not isinstance(e, RequestCancelled):
                    self.log_message.emit(f"Failed download ({thumb_url}): {str(e)}")
                try:
                    if os.path.exists(temp_path):
                        os.remove(temp_path)
                except OSError:
                    pass
                return False
            finally:
                if res is not None:
                    res.close()

        with concurrent.futures.ThreadPoolExecutor(
            max_workers=self.simultaneous_downloads
        ) as executor:
            futures = [
                executor.submit(download_single, item) for item in flattened_items
            ]
            for future in concurrent.futures.as_completed(futures):
                if self.is_cancelled:
                    break
                try:
                    res = future.result()
                    if res:
                        success_count += 1
                except Exception as e:
                    self.log_message.emit(f"Thread error: {str(e)}")

                completed += 1
                self.overall_progress_updated.emit(completed, total)

        self.download_finished.emit(success_count, total)


class ThumbnailDownloaderTab(QWidget):
    def __init__(self, parent):
        super().__init__()
        self.parent = parent
        self.main_window = parent

        if hasattr(parent, "cache_folder") and isinstance(parent.cache_folder, str):
            self.cache_dir = parent.cache_folder
        else:
            base = getattr(parent, "base_folder", None)
            base_str = (
                base
                if isinstance(base, str) and base
                else os.path.join(os.path.expanduser("~"), ".cache")
            )
            self.cache_dir = os.path.join(base_str, "Cache")

        if hasattr(parent, "other_files_folder") and isinstance(
            parent.other_files_folder, str
        ):
            self.other_files_dir = parent.other_files_folder
        else:
            base = getattr(parent, "base_folder", None)
            base_str = (
                base
                if isinstance(base, str) and base
                else os.path.join(os.path.expanduser("~"), "Other Files")
            )
            self.other_files_dir = os.path.join(base_str, "Other Files")

        os.makedirs(self.cache_dir, exist_ok=True)
        os.makedirs(self.other_files_dir, exist_ok=True)

        self.detection_thread: Optional[ThumbnailDetectionThread] = None
        self.download_thread: Optional[ThumbnailDownloadThread] = None
        self.detected_items: List[Tuple[str, str, str]] = (
            []
        )  # (title, post_id, thumb_url)
        self.post_url_map: Dict[str, Tuple[str, str]] = (
            {}
        )  # title -> (post_id, thumb_url)

        self.setup_ui()
        self.refresh_ui()

        if (
            hasattr(self.parent, "settings_tab")
            and self.parent.settings_tab is not None
        ):
            try:
                self.parent.settings_tab.settings_applied.connect(self.refresh_ui)
                self.parent.settings_tab.language_changed.connect(self.update_ui_text)
            except Exception:
                pass

    def setup_ui(self):
        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(10, 10, 10, 10)
        main_layout.setSpacing(15)

        # ==========================================
        # LEFT PANEL: Inputs, Queue, Options & Actions
        # ==========================================
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(10)

        # Mode Selection Group
        self.mode_group = QGroupBox(translate("download_mode"))
        mode_column = QVBoxLayout(self.mode_group)
        mode_column.addWidget(section_note("note_thumb_mode"))
        mode_layout = QHBoxLayout()
        mode_column.addLayout(mode_layout)
        self.mode_label = QLabel(translate("download_mode"))
        self.mode_combo = QComboBox()
        self.mode_combo.addItems([translate("post_mode"), translate("creator_mode")])
        self.mode_combo.currentIndexChanged.connect(self.on_mode_changed)
        mode_layout.addWidget(self.mode_label)
        mode_layout.addWidget(self.mode_combo)
        left_layout.addWidget(self.mode_group)

        # URL Input & Queue controls
        self.queue_group = QGroupBox(translate("thumbnail_downloader_tab"))
        queue_layout = QVBoxLayout(self.queue_group)
        add_note(queue_layout, "note_thumb_queue")
        queue_layout.setSpacing(8)

        input_row = QHBoxLayout()
        self.url_input = QLineEdit()
        self.url_input.setPlaceholderText(translate("thumbnail_queue_placeholder"))
        self.url_input.returnPressed.connect(self.add_url_to_queue)

        self.add_url_button = QPushButton(qta.icon("fa5s.plus", color="white"), "")
        self.add_url_button.clicked.connect(self.add_url_to_queue)

        self.import_file_button = QPushButton(
            qta.icon("fa5s.file-import", color="white"), ""
        )
        self.import_file_button.setToolTip(translate("add_links_from_file_title"))
        self.import_file_button.clicked.connect(self.import_urls_from_file)

        input_row.addWidget(self.url_input)
        input_row.addWidget(self.add_url_button)
        input_row.addWidget(self.import_file_button)
        queue_layout.addLayout(input_row)

        # Multi-line URL area
        self.multi_url_input = QTextEdit()
        self.multi_url_input.setPlaceholderText(translate("multi_url_placeholder"))
        self.multi_url_input.setFixedHeight(70)
        self.multi_url_input.setVisible(False)
        queue_layout.addWidget(self.multi_url_input)

        # Queue List
        self.queue_list = QListWidget()
        self.queue_list.setFixedHeight(110)
        self.queue_list.setSelectionMode(
            QAbstractItemView.SelectionMode.ExtendedSelection
        )
        set_role(self.queue_list, "roomy")
        queue_layout.addWidget(self.queue_list)

        queue_btn_row = QHBoxLayout()
        self.remove_queue_btn = QPushButton(
            qta.icon("fa5s.trash-alt", color="white"), translate("remove")
        )
        self.remove_queue_btn.clicked.connect(self.remove_selected_from_queue)

        self.clear_queue_btn = QPushButton(
            qta.icon("fa5s.eraser", color="white"), translate("clear")
        )
        self.clear_queue_btn.clicked.connect(self.clear_queue)

        queue_btn_row.addWidget(self.remove_queue_btn)
        queue_btn_row.addWidget(self.clear_queue_btn)
        queue_layout.addLayout(queue_btn_row)

        self.detect_button = QPushButton(
            qta.icon("fa5s.search", color="white"), translate("detect_thumbnails")
        )
        set_role(self.detect_button, "primary")
        self.detect_button.clicked.connect(self.start_detection)
        queue_layout.addWidget(self.detect_button)

        left_layout.addWidget(self.queue_group)

        # Settings Options Group
        self.options_group = QGroupBox(translate("download_options"))
        options_layout = QVBoxLayout(self.options_group)
        add_note(options_layout, "note_thumb_options")

        sim_row = QHBoxLayout()
        sim_label = QLabel(translate("simultaneous_downloads"))
        self.threads_spin = QSpinBox()
        self.threads_spin.setRange(1, 10)
        default_threads = 3
        if hasattr(self.parent, "settings_tab") and hasattr(
            self.parent.settings_tab, "settings"
        ):
            default_threads = self.parent.settings_tab.settings.get(
                "simultaneous_downloads", 3
            )
        self.threads_spin.setValue(default_threads)
        sim_row.addWidget(sim_label)
        sim_row.addWidget(self.threads_spin)
        options_layout.addLayout(sim_row)

        self.skip_existing_check = QCheckBox(translate("skip_existing_files"))
        self.skip_existing_check.setChecked(True)
        options_layout.addWidget(self.skip_existing_check)

        self.auto_rename_check = QCheckBox(translate("auto_rename"))
        self.auto_rename_check.setChecked(True)
        options_layout.addWidget(self.auto_rename_check)

        self.download_text_check = QCheckBox(translate("download_text"))
        self.download_text_check.setChecked(True)
        options_layout.addWidget(self.download_text_check)

        left_layout.addWidget(self.options_group)

        # Progress Section
        progress_layout = QVBoxLayout()
        self.file_progress_label = QLabel(translate("file_progress", 0))
        progress_layout.addWidget(self.file_progress_label)

        self.file_progress_bar = SmoothProgressBar()
        self.file_progress_bar.setRange(0, 100)
        progress_layout.addWidget(self.file_progress_bar)

        self.overall_progress_label = QLabel(
            translate("thumbnail_overall_progress", 0, 0)
        )
        progress_layout.addWidget(self.overall_progress_label)

        self.overall_progress_bar = SmoothProgressBar()
        self.overall_progress_bar.setRange(0, 100)
        progress_layout.addWidget(self.overall_progress_bar)
        left_layout.addLayout(progress_layout)

        # Action Buttons Row
        action_btn_layout = QHBoxLayout()
        self.download_button = QPushButton(
            qta.icon("fa5s.download", color="white"), translate("start_download")
        )
        set_role(self.download_button, "primary")
        self.download_button.clicked.connect(self.start_download)

        self.cancel_button = QPushButton(
            qta.icon("fa5s.times", color="white"), translate("cancel")
        )
        set_role(self.cancel_button, "danger")
        self.cancel_button.setEnabled(False)
        self.cancel_button.clicked.connect(self.cancel_operation)

        action_btn_layout.addWidget(self.download_button)
        action_btn_layout.addWidget(self.cancel_button)
        left_layout.addLayout(action_btn_layout)

        self.status_label = QLabel(translate("idle"))
        left_layout.addWidget(self.status_label)
        # Spare height goes below the controls, not between them.
        left_layout.addStretch()

        # ==========================================
        # RIGHT PANEL: Detected Thumbnails & Log Output
        # ==========================================
        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(10)

        # Group Box for Thumbnails List
        self.thumbnails_group = QGroupBox(translate("thumbnails_to_download"))
        thumbnails_group_layout = QVBoxLayout(self.thumbnails_group)
        add_note(thumbnails_group_layout, "note_thumb_list")
        thumbnails_group_layout.setSpacing(8)

        # Filter & Selection Header
        filter_row = QHBoxLayout()
        self.filter_input = QLineEdit()
        self.filter_input.setPlaceholderText(translate("filter_placeholder"))
        self.filter_input.textChanged.connect(self.filter_detected_items)
        filter_row.addWidget(self.filter_input)
        thumbnails_group_layout.addLayout(filter_row)

        selection_row = QHBoxLayout()
        self.check_all_cb = QCheckBox(translate("check_all"))
        self.check_all_cb.setChecked(True)
        self.check_all_cb.stateChanged.connect(self.toggle_check_all)

        self.selected_count_label = QLabel(translate("selected_count", 0, 0))
        set_role(self.selected_count_label, "muted")

        selection_row.addWidget(self.check_all_cb)
        selection_row.addStretch()
        selection_row.addWidget(self.selected_count_label)
        thumbnails_group_layout.addLayout(selection_row)

        # Detected Items List
        self.detected_list = QListWidget()
        self.detected_list.itemChanged.connect(self.update_selected_count)
        set_role(self.detected_list, "roomy")
        thumbnails_group_layout.addWidget(self.detected_list, stretch=2)

        # Item actions (Preview button)
        item_action_row = QHBoxLayout()
        self.preview_button = QPushButton(qta.icon("fa5s.eye", color="white"), "")
        self.preview_button.setToolTip(translate("media_preview"))
        self.preview_button.clicked.connect(self.preview_selected_thumbnail)
        item_action_row.addWidget(self.preview_button)
        item_action_row.addStretch()
        thumbnails_group_layout.addLayout(item_action_row)

        right_layout.addWidget(self.thumbnails_group, stretch=2)

        # Log Output Console
        log_header = QHBoxLayout()
        log_label = QLabel(translate("log_console"))
        set_role(log_label, "heading")
        self.toggle_logs_btn = QPushButton(
            qta.icon("fa5s.chevron-down", color="white"), ""
        )
        self.toggle_logs_btn.setFixedSize(24, 24)
        set_role(self.toggle_logs_btn, "icon")
        self.toggle_logs_btn.setToolTip(translate("expand_logs"))
        self.toggle_logs_btn.clicked.connect(self.toggle_log_console)
        log_header.addWidget(log_label)
        log_header.addStretch()
        log_header.addWidget(self.toggle_logs_btn)
        right_layout.addLayout(log_header)

        self.log_console = QTextEdit()
        self.log_console.setReadOnly(True)
        set_role(self.log_console, "console")
        right_layout.addWidget(self.log_console, stretch=1)

        # Scrollable, like the Post and Creator tabs, so the window fits
        # smaller screens instead of growing to this panel's full height.
        left_scroll = QScrollArea()
        left_scroll.setWidget(left_panel)
        left_scroll.setWidgetResizable(True)
        left_scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        left_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        main_layout.addWidget(left_scroll, stretch=2)
        main_layout.addWidget(right_panel, stretch=3)
        # Tooltips, for when a section's note isn't enough.
        tip(self.mode_combo, "tip_thumb_mode")
        tip(self.url_input, "tip_thumb_url")
        tip(self.add_url_button, "tip_add_to_queue")
        tip(self.remove_queue_btn, "tip_remove_selected")
        tip(self.clear_queue_btn, "tip_clear_queue")
        tip(self.detect_button, "tip_detect_thumbnails")
        tip(self.threads_spin, "tip_thumb_threads")
        tip(self.skip_existing_check, "tip_skip_existing")
        tip(self.auto_rename_check, "tip_auto_rename")
        tip(self.download_text_check, "tip_download_text")
        tip(self.download_button, "tip_download_start")
        tip(self.cancel_button, "tip_cancel")
        tip(self.filter_input, "tip_filter_thumbnails")
        tip(self.check_all_cb, "tip_check_all_page")

    def refresh_ui(self):
        """Update translation texts across controls."""
        self.update_ui_text()

    def update_ui_text(self):
        retranslate_notes(self)
        self.mode_group.setTitle(translate("download_mode"))
        self.mode_label.setText(translate("download_mode"))

        curr_mode_idx = self.mode_combo.currentIndex()
        self.mode_combo.blockSignals(True)
        self.mode_combo.clear()
        self.mode_combo.addItems([translate("post_mode"), translate("creator_mode")])
        self.mode_combo.setCurrentIndex(curr_mode_idx if curr_mode_idx in (0, 1) else 0)
        self.mode_combo.blockSignals(False)

        self.queue_group.setTitle(translate("thumbnail_downloader_tab"))
        self.options_group.setTitle(translate("download_options"))
        self.thumbnails_group.setTitle(translate("thumbnails_to_download"))

        self.detect_button.setText(translate("detect_thumbnails"))
        self.download_button.setText(translate("start_download"))
        self.cancel_button.setText(translate("cancel"))
        self.remove_queue_btn.setText(translate("remove"))
        self.clear_queue_btn.setText(translate("clear"))
        self.check_all_cb.setText(translate("check_all"))
        self.url_input.setPlaceholderText(translate("thumbnail_queue_placeholder"))
        self.filter_input.setPlaceholderText(translate("filter_placeholder"))
        self.skip_existing_check.setText(translate("skip_existing_files"))
        self.auto_rename_check.setText(translate("auto_rename"))
        self.download_text_check.setText(translate("download_text"))
        self.file_progress_label.setText(translate("file_progress", 0))
        self.overall_progress_label.setText(
            translate("thumbnail_overall_progress", 0, 0)
        )

        self.update_selected_count()

    def get_current_mode(self) -> str:
        idx = self.mode_combo.currentIndex()
        return "post" if idx == 0 else "creator"

    def on_mode_changed(self, index: int):
        if self.queue_list.count() > 0:
            msg = QMessageBox(self)
            msg.setWindowTitle(translate("mode_switch_warning_title"))
            msg.setText(translate("mode_switch_warning_msg"))
            msg.setStandardButtons(
                QMessageBox.StandardButton.Ok | QMessageBox.StandardButton.Cancel
            )
            reply = msg.exec()
            if reply == QMessageBox.StandardButton.Ok:
                self.queue_list.clear()
            else:
                self.mode_combo.blockSignals(True)
                self.mode_combo.setCurrentIndex(0 if index == 1 else 1)
                self.mode_combo.blockSignals(False)

    def add_url_to_queue(self):
        url = self.url_input.text().strip()
        if not url:
            return

        current_mode = self.get_current_mode()
        url_type = classify_url(url)

        if current_mode == "post" and url_type == "creator":
            QMessageBox.warning(
                self, translate("error"), translate("mixed_links_error")
            )
            return
        elif current_mode == "creator" and url_type == "post":
            QMessageBox.warning(
                self, translate("error"), translate("mixed_links_error")
            )
            return
        elif url_type == "invalid":
            QMessageBox.warning(
                self, translate("error"), translate("invalid_url_format_from_txt")
            )
            return

        for i in range(self.queue_list.count()):
            if self.queue_list.item(i).text() == url:
                QMessageBox.information(
                    self, translate("warning"), translate("url_already_in_queue")
                )
                return

        self.queue_list.addItem(url)
        self.url_input.clear()
        self.append_log(f"{translate('added_to_queue')}: {url}")

    def import_urls_from_file(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            translate("select_links_file"),
            "",
            "Text Files (*.txt);;All Files (*)",
        )
        if not file_path:
            return

        try:
            with open(file_path, "r", encoding="utf-8") as f:
                lines = f.readlines()
            added = 0
            skipped = 0
            current_mode = self.get_current_mode()

            for line in lines:
                url = line.strip()
                if not url:
                    continue
                url_type = classify_url(url)
                if (
                    (current_mode == "post" and url_type == "creator")
                    or (current_mode == "creator" and url_type == "post")
                    or url_type == "invalid"
                ):
                    skipped += 1
                    continue

                dup = False
                for i in range(self.queue_list.count()):
                    if self.queue_list.item(i).text() == url:
                        dup = True
                        break
                if not dup:
                    self.queue_list.addItem(url)
                    added += 1
                else:
                    skipped += 1

            QMessageBox.information(
                self,
                translate("bulk_add_complete"),
                translate("bulk_add_summary", added, skipped),
            )
        except Exception as e:
            QMessageBox.critical(
                self,
                translate("file_read_error_title"),
                translate("file_read_error", str(e)),
            )

    def remove_selected_from_queue(self):
        for item in self.queue_list.selectedItems():
            self.queue_list.takeItem(self.queue_list.row(item))

    def clear_queue(self):
        self.queue_list.clear()

    def start_detection(self):
        urls = [self.queue_list.item(i).text() for i in range(self.queue_list.count())]
        current_input = self.url_input.text().strip()
        if current_input and current_input not in urls:
            urls.append(current_input)

        if not urls:
            QMessageBox.warning(
                self, translate("warning"), translate("thumbnail_queue_placeholder")
            )
            return

        self.detected_list.clear()
        self.detected_items.clear()
        self.post_url_map.clear()

        self.set_working_ui_state(True)
        self.status_label.setText(translate("detecting_thumbnails"))

        self.detection_thread = ThumbnailDetectionThread(
            urls=urls,
            mode=self.get_current_mode(),
            settings_tab=getattr(self.parent, "settings_tab", None),
        )
        self.detection_thread.batch_received.connect(self.on_detection_batch)
        self.detection_thread.detection_finished.connect(self.on_detection_finished)
        self.detection_thread.log_message.connect(self.append_log)
        self.detection_thread.start()

    def on_detection_batch(self, items):
        for item in items:
            # item is (title, post_id, thumb_urls, service, user_id, creator_name, domain)
            title = item[0]
            post_id = item[1]
            thumb_urls = item[2]
            service = item[3] if len(item) > 3 else ""
            user_id = item[4] if len(item) > 4 else ""
            creator_name = item[5] if len(item) > 5 else "Unknown_Creator"
            domain = item[6] if len(item) > 6 else ""

            unique_title = title
            counter = 1
            while unique_title in self.post_url_map:
                counter += 1
                unique_title = f"{title} ({counter})"

            self.detected_items.append(
                (
                    unique_title,
                    post_id,
                    thumb_urls,
                    service,
                    user_id,
                    creator_name,
                    domain,
                )
            )
            self.post_url_map[unique_title] = (
                post_id,
                thumb_urls,
                service,
                user_id,
                creator_name,
                domain,
            )

            list_item = QListWidgetItem(unique_title)
            list_item.setFlags(list_item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            list_item.setCheckState(Qt.CheckState.Checked)
            self.detected_list.addItem(list_item)

        self.update_selected_count()

    def on_detection_finished(self, all_items: List[Tuple[str, str, List[str]]]):
        self.set_working_ui_state(False)
        count = len(self.detected_items)
        self.status_label.setText(translate("thumbnails_detected", count))
        self.append_log(translate("thumbnails_detected", count))
        if count == 0:
            QMessageBox.information(
                self, translate("information"), translate("no_thumbnails_found")
            )

    def start_download(self):
        checked_items = []
        for i in range(self.detected_list.count()):
            item = self.detected_list.item(i)
            if item.checkState() == Qt.CheckState.Checked and not item.isHidden():
                title = item.text()
                if title in self.post_url_map:
                    entry = self.post_url_map[title]
                    post_id = entry[0]
                    thumb_urls = entry[1]
                    service = entry[2] if len(entry) > 2 else ""
                    user_id = entry[3] if len(entry) > 3 else ""
                    creator_name = entry[4] if len(entry) > 4 else "Unknown_Creator"
                    domain = entry[5] if len(entry) > 5 else ""
                    checked_items.append(
                        (
                            title,
                            post_id,
                            thumb_urls,
                            service,
                            user_id,
                            creator_name,
                            domain,
                        )
                    )

        if not checked_items:
            QMessageBox.warning(
                self, translate("warning"), translate("no_items_selected_download")
            )
            return

        download_folder = getattr(
            self.parent,
            "download_folder",
            os.path.join(os.path.expanduser("~"), "Downloads"),
        )
        save_dir = os.path.join(download_folder, "Thumbnails")
        sim_downloads = self.threads_spin.value()
        skip_exist = self.skip_existing_check.isChecked()

        # Resolve folder strategy from settings
        folder_strategy = "single_folder"
        if hasattr(self.parent, "settings_tab") and hasattr(
            self.parent.settings_tab, "get_creator_folder_strategy"
        ):
            folder_strategy = self.parent.settings_tab.get_creator_folder_strategy()

        self.set_working_ui_state(True)
        self.file_progress_bar.setValue(0)
        self.file_progress_label.setText(translate("file_progress", 0))
        self.overall_progress_bar.setValue(0)
        self.overall_progress_label.setText(
            translate("thumbnail_overall_progress", 0, 0)
        )
        self.status_label.setText(translate("downloading_thumbnails"))

        if hasattr(self.parent, "settings_tab") and hasattr(
            self.parent.settings_tab, "download_started"
        ):
            self.parent.settings_tab.download_started.emit()

        self.download_thread = ThumbnailDownloadThread(
            download_items=checked_items,
            save_dir=save_dir,
            simultaneous_downloads=sim_downloads,
            skip_existing=skip_exist,
            settings_tab=getattr(self.parent, "settings_tab", None),
            folder_strategy=folder_strategy,
            auto_rename=self.auto_rename_check.isChecked(),
            download_text=self.download_text_check.isChecked(),
            post_dates_map=getattr(self.detection_thread, "post_dates", {})
            if getattr(self, "detection_thread", None)
            else {},
        )
        self.download_thread.file_progress_updated.connect(self.on_file_progress)
        self.download_thread.overall_progress_updated.connect(self.on_overall_progress)
        self.download_thread.log_message.connect(self.append_log)
        self.download_thread.download_finished.connect(self.on_download_finished)
        self._history_sources = [
            self.queue_list.item(i).text() for i in range(self.queue_list.count())
        ]
        self._history_started = time.time()
        self.download_thread.start()

    def on_file_progress(self, current: int, total: int):
        pct = int((current / total) * 100) if total > 0 else 0
        pct = min(pct, 100)
        self.file_progress_bar.setValue(pct)
        self.file_progress_label.setText(translate("file_progress", pct))

    def on_overall_progress(self, completed: int, total: int):
        pct = int((completed / total) * 100) if total > 0 else 0
        self.overall_progress_bar.setValue(min(pct, 100))
        self.overall_progress_label.setText(
            translate("thumbnail_overall_progress", completed, total)
        )
        self.status_label.setText(
            f"{translate('downloading_thumbnails')} ({completed}/{total})"
        )

    def on_download_finished(self, success_count: int, total_count: int):
        self._record_download(success_count, total_count)
        self.set_working_ui_state(False)
        self.status_label.setText(translate("thumbnails_downloaded", success_count))
        self.append_log(translate("thumbnails_downloaded", success_count))

        if hasattr(self.parent, "settings_tab") and hasattr(
            self.parent.settings_tab, "download_finished"
        ):
            self.parent.settings_tab.download_finished.emit()

        QMessageBox.information(
            self,
            translate("completed"),
            translate("thumbnails_downloaded", success_count),
        )

    def _record_download(self, success_count: int, total_count: int) -> None:
        """Add a finished thumbnail batch to the History tab."""
        store = getattr(self.parent, "history_store", None)
        thread = self.download_thread
        if not isinstance(store, HistoryStore) or thread is None:
            return
        items = list(getattr(thread, "download_items", []))
        posts = {(it[3] if len(it) > 3 else "", it[1]) for it in items}
        creators = {
            (it[4] if len(it) > 4 else "", it[5] if len(it) > 5 else "Unknown_Creator")
            for it in items
            if it[1] != "direct"
        }
        sources = list(getattr(self, "_history_sources", []))
        names = sorted({name for _, name in creators})
        folder = thread.save_dir
        has_direct = any(it[1] == "direct" for it in items)
        if len(creators) == 1 and not has_direct:
            # One creator: the thread saved into that creator's own folder.
            user_id, name = next(iter(creators))
            folder = os.path.join(
                thread.save_dir,
                f"{_sanitize(user_id or 'unknown')}_{_sanitize(name or 'Unknown_Creator')}",
            )
        store.record(
            HistoryEntry(
                kind=KIND_THUMBNAIL,
                url=sources[0] if sources else "",
                title=", ".join(names)[:120] or f"{len(posts)} posts",
                service=", ".join(sorted({svc for svc, _ in posts if svc})),
                creator=", ".join(names)[:120],
                folder=folder,
                files_total=total_count,
                files_done=success_count,
                files_failed=max(0, total_count - success_count),
                posts_total=len(posts),
                posts_done=len(posts) if success_count >= total_count else 0,
                status=download_status(
                    total_count,
                    success_count,
                    bool(getattr(thread, "is_cancelled", False)),
                ),
                started_at=getattr(self, "_history_started", None),
                extra_urls=sources[1:],
            )
        )

    def _is_busy(self) -> bool:
        return any(
            thread is not None and thread.isRunning()
            for thread in (self.detection_thread, self.download_thread)
        )

    def enqueue_from_library(self, url: str) -> str:
        """Queue a link chosen in the History tab; returns a QUEUE_* code."""
        if self._is_busy():
            return QUEUE_BUSY
        url = normalize_link(url)
        kind = link_kind(url)
        if kind is None:
            return QUEUE_INVALID
        if kind != self.get_current_mode():
            if self.queue_list.count():
                return QUEUE_MODE_MISMATCH
            # Empty queue: nothing to lose by switching mode for this link.
            self.mode_combo.blockSignals(True)
            self.mode_combo.setCurrentIndex(0 if kind == "post" else 1)
            self.mode_combo.blockSignals(False)
        for i in range(self.queue_list.count()):
            if normalize_link(self.queue_list.item(i).text()) == url:
                return QUEUE_DUPLICATE
        self.queue_list.addItem(url)
        self.append_log(f"{translate('added_to_queue')}: {url}")
        return QUEUE_ADDED

    def cancel_operation(self):
        if self.detection_thread and self.detection_thread.isRunning():
            self.detection_thread.cancel()
            self.append_log("Cancelling detection...")
        if self.download_thread and self.download_thread.isRunning():
            self.download_thread.cancel()
            self.append_log("Cancelling download...")

        self.cancel_button.setEnabled(False)

    def set_working_ui_state(self, working: bool):
        self.detect_button.setEnabled(not working)
        self.download_button.setEnabled(not working)
        self.mode_combo.setEnabled(not working)
        self.url_input.setEnabled(not working)
        self.add_url_button.setEnabled(not working)
        self.import_file_button.setEnabled(not working)
        self.remove_queue_btn.setEnabled(not working)
        self.clear_queue_btn.setEnabled(not working)
        self.skip_existing_check.setEnabled(not working)
        self.auto_rename_check.setEnabled(not working)
        self.download_text_check.setEnabled(not working)
        self.cancel_button.setEnabled(working)

    def toggle_check_all(self, state: int):
        check_state = (
            Qt.CheckState.Checked
            if state == 2 or state == Qt.CheckState.Checked.value
            else Qt.CheckState.Unchecked
        )
        for i in range(self.detected_list.count()):
            item = self.detected_list.item(i)
            if not item.isHidden():
                item.setCheckState(check_state)
        self.update_selected_count()

    def filter_detected_items(self, query: str):
        query = query.lower().strip()
        for i in range(self.detected_list.count()):
            item = self.detected_list.item(i)
            item.setHidden(query not in item.text().lower())
        self.update_selected_count()

    def update_selected_count(self):
        total = self.detected_list.count()
        selected = 0
        for i in range(total):
            item = self.detected_list.item(i)
            if item.checkState() == Qt.CheckState.Checked and not item.isHidden():
                selected += 1
        self.selected_count_label.setText(translate("selected_count", selected, total))

    def preview_selected_thumbnail(self):
        selected = self.detected_list.selectedItems()
        if not selected:
            QMessageBox.information(
                self,
                translate("information"),
                translate("select_item_to_preview"),
            )
            return

        title = selected[0].text()
        if title in self.post_url_map:
            entry = self.post_url_map[title]
            thumb_urls = entry[
                1
            ]  # (post_id, thumb_urls, service, user_id, creator_name)
            target_url = (
                thumb_urls[0] if isinstance(thumb_urls, (list, tuple)) else thumb_urls
            )
            modal = MediaPreviewModal(target_url, self.cache_dir, tab_parent=self)
            modal.exec()

    def toggle_log_console(self):
        is_visible = self.log_console.isVisible()
        self.log_console.setVisible(not is_visible)
        icon_name = "fa5s.chevron-up" if not is_visible else "fa5s.chevron-down"
        self.toggle_logs_btn.setIcon(qta.icon(icon_name, color="white"))

    def append_log(self, text: str):
        # Messages here carry their level only as a tag ("[WARNING] ...").
        settings_tab = getattr(self.parent, "settings_tab", None)
        if not log_level_shown(settings_tab, message_level(text)):
            return  # hidden in Settings › Log Settings
        self.log_console.append(text)
