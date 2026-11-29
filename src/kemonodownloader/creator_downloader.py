import asyncio
import concurrent.futures
import gzip
import hashlib
import json
import os
import threading
import time
from urllib.parse import parse_qs, urlparse

import qtawesome as qta
import requests
from bs4 import BeautifulSoup
from PyQt6.QtCore import QDate, QByteArray, Qt, QThread, pyqtSignal
from PyQt6.QtGui import QPixmap
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QDateEdit,
    QDialog,
    QFileDialog,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from kemonodownloader.domain_config import (
    clean_file_url,
    get_domain_config,
    get_domains,
)
from kemonodownloader.download_policy import (
    PREVIEW_MAX_RATE_LIMIT_WAIT,
    RequestCancelled,
    acquire_pawchive_download,
    backoff_pause,
    get_request_headers,
    is_rate_limit_error,
    is_rate_limited,
    is_transient_status,
    polite_get,
    release_pawchive_download,
)
from kemonodownloader.download_utils import (
    DOWNLOAD_CHUNK_SIZE,
    IncompleteDownloadError,
    PreviewOnlyFile,
    ProgressTracker,
    ThreadSettings,
    abbreviate,
    checked_extensions,
    create_connection_guard,
    direct_download_url,
    direct_url_for,
    extension_allowed,
    filename_from_url,
    format_publish_date,
    forget_direct_url,
    is_missing_file_error,
    iter_post_file_entries,
    md5_file,
    post_in_date_range,
    preview_image_url,
    rate_limit_gave_up,
    rate_limit_reporter,
    remember_direct_url,
    response_content_length,
    sanitize_filename,
    save_preview_images_enabled,
    wait_for_workers,
)
from kemonodownloader.hash_db import HashDB
from kemonodownloader.history_store import (
    KIND_CREATOR,
    QUEUE_ADDED,
    QUEUE_BUSY,
    QUEUE_DUPLICATE,
    QUEUE_INVALID,
    HistoryEntry,
    HistoryStore,
    download_status,
    link_kind,
    normalize_link,
)
from kemonodownloader.kd_language import translate
from kemonodownloader.kd_logs import (
    LogsWindowBase,
    format_log_line,
    log_level_shown,
    message_level,
)
from kemonodownloader.kd_motion import SmoothProgressBar
from kemonodownloader.kd_network import (  # noqa: F401  (re-exported)
    _thread_local,
    accept_language,
    get_headers,
    get_session,
    get_user_agent,
)
from kemonodownloader.kd_notes import retranslate_notes, tip, tips, with_note
from kemonodownloader.kd_preview_notice import MissingFilesNotice, PreviewOnlyNotice
from kemonodownloader.kd_theme import set_progress_state, set_role, style_row

# get_domain_config is imported from domain_config; re-exported for
# any callers that import it directly from this module.
__all__ = ["get_domain_config", "get_domains"]


# API_BASE kept for backwards compatibility; resolves to first domain's api_base
API_BASE = get_domain_config("")["api_base"]


def _thread_log(thread):
    """A ``(message, level)`` logger for a download thread's workers."""
    return lambda message, level="INFO": thread._safe_emit(thread.log, message, level)


def _give_up_file(thread, file_url, file_index, full_path, reason):
    """Count *file_url* as failed, with no partial file left behind."""
    with thread.failed_files_lock:
        thread.failed_files[file_url] = reason
    try:
        if os.path.exists(full_path):
            os.remove(full_path)
    except OSError:
        pass
    thread._safe_emit(thread.file_progress, file_index, 0)
    thread._safe_emit(thread.file_completed, file_index, file_url, False)
    thread.check_post_completion(file_url)


# Why a page of a creator's post list couldn't be read (_fetch_posts_page).
PAGE_CANCELLED = "cancelled"
PAGE_RATE_LIMITED = "rate_limited"
PAGE_FAILED = "failed"
PAGE_UNSUPPORTED = "unsupported"


def _wait_for_thread_exit(thread, timeout_ms=5000):
    """Block until ``thread`` has returned from run().

    Several worker threads declare their own ``finished`` signal, which hides
    QThread.finished and is emitted from inside run(), so the thread is still
    running when cleanup slots connected to it fire. Destroying a running
    QThread (deleteLater, or dropping the last reference) aborts the process.
    """
    if not isinstance(thread, QThread):
        return
    try:
        if thread.isRunning():
            thread.wait(timeout_ms)
    except RuntimeError:
        pass  # C++ object already deleted


class PreviewThread(QThread):
    preview_ready = pyqtSignal(str, object)
    progress = pyqtSignal(int)
    error = pyqtSignal(str)

    def __init__(self, url, cache_dir, settings_tab=None):
        super().__init__()
        self.url = url
        self.cache_dir = cache_dir
        self.settings_tab = settings_tab
        self.total_size = 0
        self.downloaded_size = 0
        os.makedirs(self.cache_dir, exist_ok=True)

    def run(self):
        if self.url.lower().endswith((".jpg", ".jpeg", ".png", ".gif", ".webp")):
            cache_key = (
                hashlib.md5(self.url.encode()).hexdigest()
                + os.path.splitext(self.url)[1]
            )
            cache_path = os.path.join(self.cache_dir, cache_key)
            if os.path.exists(cache_path):
                pixmap = QPixmap()
                if pixmap.load(cache_path):
                    self.preview_ready.emit(self.url, pixmap)
                    return

            try:
                # Pawchive's file server rejects browser user agents (HTTP
                # 403), so previews need the same identifiable agent as
                # downloads. A preview is waiting on screen: give up on a
                # long rate limit at once instead of leaving it spinning.
                response = polite_get(
                    get_session(self.settings_tab),
                    self.url,
                    max_wait=PREVIEW_MAX_RATE_LIMIT_WAIT,
                    max_rate_limit_retries=1,
                    headers=get_request_headers(get_headers(), self.url),
                    stream=True,
                    timeout=(30, 30),
                )
                response.raise_for_status()
                self.total_size = response_content_length(response)
                tracker = ProgressTracker(self.total_size)
                downloaded_data = bytearray()
                for chunk in response.iter_content(chunk_size=DOWNLOAD_CHUNK_SIZE):
                    if chunk:
                        downloaded_data.extend(chunk)
                        self.downloaded_size += len(chunk)
                        progress = tracker.advance(len(chunk))
                        if progress is not None:
                            self.progress.emit(progress)
                pixmap = QPixmap()
                if not pixmap.loadFromData(QByteArray(bytes(downloaded_data))):
                    self.error.emit(
                        translate(
                            "failed_to_download",
                            f"{self.url}: {translate('invalid_image_data')}",
                        )
                    )
                    return
                scaled_pixmap = pixmap.scaled(
                    800,
                    800,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
                scaled_pixmap.save(cache_path)
                self.preview_ready.emit(self.url, scaled_pixmap)
            except requests.RequestException as e:
                self.error.emit(
                    translate("failed_to_download", f"{self.url}: {str(e)}")
                )
            except Exception as e:
                self.error.emit(translate("unexpected_error", f"{self.url}: {str(e)}"))


class ImageModal(QDialog):
    def __init__(self, url, cache_dir, parent=None):
        super().__init__(parent)
        self._parent = parent
        self.setWindowTitle(translate("media_preview"))
        self.setModal(True)
        self.resize(800, 800)
        self._layout = QVBoxLayout()
        self._label = QLabel(translate("loading_image_simple"))
        self._label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._layout.addWidget(self._label)
        self._progress_bar = QProgressBar()
        self._layout.addWidget(self._progress_bar)
        self.setLayout(self._layout)

        settings_tab = getattr(
            getattr(self._parent, "parent", None), "settings_tab", None
        )
        self.preview_thread = PreviewThread(url, cache_dir, settings_tab)
        self.preview_thread.preview_ready.connect(self.display_image)
        self.preview_thread.progress.connect(self.update_progress)
        self.preview_thread.error.connect(self.display_error)
        self.preview_thread.finished.connect(self.preview_thread.deleteLater)
        self.preview_thread.start()

    def update_progress(self, value):
        self._progress_bar.setValue(value)
        self._label.setText(translate("loading_image", value))

    def display_image(self, url, pixmap):
        self._label.setText("")
        self._progress_bar.hide()
        self._label.setPixmap(pixmap)

    def display_error(self, error_message):
        self._label.setText(translate("error_loading_image"))
        self._progress_bar.hide()
        QMessageBox.critical(self, translate("image_load_error"), error_message)


class PostDetectionThread(QThread):
    finished = pyqtSignal(list)
    posts_batch = pyqtSignal(list)
    log = pyqtSignal(str, str)
    error = pyqtSignal(str)

    def __init__(self, url, post_titles_map, settings, date_range=None, post_dates_map=None):
        super().__init__()
        self.url = url
        self.post_titles_map = post_titles_map  # Shared dictionary to store post titles
        self.post_dates_map = post_dates_map if post_dates_map is not None else {}
        self.settings = settings
        self.is_running = True
        self.domain_config = get_domain_config(url)
        # Optional (start_date, end_date) tuple. Posts outside this inclusive
        # publish-date range are dropped before they reach the UI.
        self.date_range = date_range
        self._date_filter_skipped = 0
        self._date_filter_total = 0

    def stop(self):
        self.is_running = False

    def _fetch_posts_page(self, urls, have_posts):
        """Fetch one page of the post list, trying each URL format in *urls*.

        Returns ``(response, None, "")`` on success, else ``(None, outcome,
        detail)`` with outcome one of:

        * ``PAGE_CANCELLED``: the user cancelled.
        * ``PAGE_RATE_LIMITED``: the site kept answering 429 after the
          shared cooldowns. A 429 says nothing about the URL format, so the
          other formats are not tried: they would only be more requests
          during the cooldown.
        * ``PAGE_FAILED``: server errors or network failures that persisted
          through every retry round; *detail* names the last one.
        * ``PAGE_UNSUPPORTED``: every format gave a definite "no" (e.g. 400
          or 404). Past the first page that is how the list ends.
        """
        session = get_session(self.settings.settings_tab)
        report = rate_limit_reporter(self.log.emit)
        rounds = max(1, int(getattr(self.settings, "api_request_max_retries", 3) or 1))
        detail = ""
        for round_index in range(rounds):
            transient = False
            for url in urls:
                if not self.is_running:
                    return None, PAGE_CANCELLED, ""
                self.log.emit(
                    translate("log_debug", translate("trying_endpoint", url)), "DEBUG"
                )
                headers = {
                    "User-Agent": get_user_agent(),
                    "Accept": "text/css",
                    "Accept-Language": accept_language,
                    "Connection": "keep-alive",
                    "Cache-Control": "max-age=0",
                    "Referer": self.domain_config["referer"],
                }
                try:
                    response = polite_get(
                        session,
                        url,
                        is_running=lambda: self.is_running,
                        on_rate_limited=report,
                        headers=headers,
                        timeout=15,
                    )
                except RequestCancelled:
                    return None, PAGE_CANCELLED, ""
                except requests.RequestException as error:
                    transient = True
                    detail = str(error)
                    self.log.emit(
                        translate(
                            "log_debug",
                            translate(
                                (
                                    "endpoint_unavailable_likely_end"
                                    if have_posts
                                    else "endpoint_error_with_exception"
                                ),
                                url,
                                str(error),
                            ),
                        ),
                        "DEBUG",
                    )
                    continue
                status = response.status_code
                if status == 200:
                    self.log.emit(
                        translate("log_info", translate("endpoint_successful", url)),
                        "INFO",
                    )
                    return response, None, ""
                if is_rate_limited(response):
                    return None, PAGE_RATE_LIMITED, f"HTTP {status}"
                if is_transient_status(status):
                    transient = True
                    detail = f"HTTP {status}"
                if have_posts:
                    message = translate(
                        "endpoint_returned_status_likely_end", status, url
                    )
                else:
                    message = translate("endpoint_failed_with_status", url, status)
                self.log.emit(translate("log_debug", message), "DEBUG")
            if not transient:
                return None, PAGE_UNSUPPORTED, ""
            if round_index + 1 < rounds and not backoff_pause(
                round_index, lambda: self.is_running
            ):
                return None, PAGE_CANCELLED, ""
        return None, PAGE_FAILED, detail

    def _report_unfinished_list(self, outcome, detail, creator_id, url, post_count):
        """Log why loading stopped before a page could be read."""
        if outcome == PAGE_UNSUPPORTED and post_count:
            # Past the first page a definite "no" from every format is how
            # the list ends.
            message = translate("reached_last_page", creator_id, post_count)
            self.log.emit(translate("log_info", message), "INFO")
            return
        if outcome == PAGE_RATE_LIMITED:
            if post_count:
                message = translate("post_list_incomplete_rate_limited", post_count)
                self.log.emit(translate("log_warning", message), "WARNING")
            else:
                message = rate_limit_gave_up(url, self.url)
                self.log.emit(translate("log_error", message), "ERROR")
            return
        if outcome == PAGE_FAILED and post_count:
            message = translate("post_list_incomplete_error", post_count, detail)
            self.log.emit(translate("log_warning", message), "WARNING")
            return
        message = translate("all_api_endpoints_failed", creator_id)
        if detail:
            message = f"{message} ({detail})"
        self.log.emit(translate("log_error", message), "ERROR")

    def run(self):
        try:
            if not self.is_running:
                return

            # Parse URL to handle query parameters correctly and extract clean ID and service
            parsed_url = urlparse(self.url)
            path = parsed_url.path.strip("/")
            path_parts = path.split("/")
        except Exception as e:  # Top-level protection to at least log Python exceptions
            try:
                self.log.emit(translate("log_error", str(e)), "ERROR")
                self.error.emit(str(e))
            except Exception:
                pass
            return
        # Check validity.
        # path_parts should end with user/{id}
        # Example: fanbox/user/12345 -> parts: ['fanbox', 'user', '12345']
        if (
            len(path_parts) < 3
            or (
                self.domain_config["domain"] not in self.url
                and "coomer" not in self.url
            )
            or path_parts[-2] != "user"
        ):
            # Fallback to original split if basic check fails, though likely invalid
            parts = self.url.split("/")
            if (
                len(parts) < 5
                or (self.domain_config["domain"] not in self.url)
                or parts[-2] != "user"
            ):
                self.error.emit(translate("invalid_url_format"))
                return
            else:
                # If fallback worked (e.g. some weird URL structure I didn't anticipate)
                service, creator_id = parts[-3], parts[-1]
                # Clean creator_id from potential query params if using split
                if "?" in creator_id:
                    creator_id = creator_id.split("?")[0]
        else:
            service = path_parts[-3]
            creator_id = path_parts[-1]

        self.log.emit(
            translate("log_info", translate("checking_creator_with_url", self.url)),
            "INFO",
        )
        self.log.emit(
            translate(
                "log_debug",
                translate("parsed_url_service_creator", service, creator_id),
            ),
            "DEBUG",
        )

        base_api_url = f"{self.domain_config['api_base']}/{service}/user/{creator_id}"
        self.log.emit(
            translate("log_debug", translate("base_api_url", base_api_url)), "DEBUG"
        )

        # Parse query parameters
        query_params = parse_qs(parsed_url.query)
        search_query = query_params.get("q", [None])[0]
        offset_param = query_params.get("o", [None])[0]

        start_offset = 0
        single_page_target = False

        if offset_param:
            try:
                start_offset = int(offset_param)
                single_page_target = True
                self.log.emit(
                    translate(
                        "log_info",
                        f"Validation started with specific offset: {start_offset}",
                    ),
                    "INFO",
                )
            except ValueError:
                self.log.emit(
                    translate(
                        "log_warning", f"Invalid offset parameter: {offset_param}"
                    ),
                    "WARNING",
                )

        if search_query:
            self.log.emit(
                translate("log_info", f"Search query detected: {search_query}"), "INFO"
            )

        all_posts = []
        offset = start_offset
        page_size = 50
        max_attempts = self.settings.creator_posts_max_attempts

        attempt = 1
        while attempt <= max_attempts and self.is_running:
            # Construct query string suffix
            query_suffix = f"?o={offset}"
            if search_query:
                query_suffix += f"&q={search_query}"

            alternative_urls = [
                f"{self.domain_config['api_base']}/{service}/user/{creator_id}/posts{query_suffix}",  # Try with /posts suffix
                f"{base_api_url}{query_suffix}",  # Original format as fallback
                f"{self.domain_config['base_url']}/api/{service}/user/{creator_id}{query_suffix}",  # Try without v1
            ]

            # Add variant with explicit offset/limit/q if needed, though usually standard params work
            # For 4th option in original code:
            alt_suffix_4 = f"?offset={offset}&limit={page_size}"
            if search_query:
                alt_suffix_4 += f"&q={search_query}"
            alternative_urls.append(f"{base_api_url}{alt_suffix_4}")

            response, failure, detail = self._fetch_posts_page(
                alternative_urls, have_posts=len(all_posts) > 0
            )
            if failure == PAGE_CANCELLED:
                return
            if response is None:
                self._report_unfinished_list(
                    failure, detail, creator_id, alternative_urls[0], len(all_posts)
                )
                break

            if not self.is_running:
                return

            response_text = ""
            try:
                is_gzipped = response.content[:2] == b"\x1f\x8b"

                if is_gzipped:
                    try:
                        decompressed = gzip.decompress(response.content)
                        response_text = decompressed.decode("utf-8")
                        self.log.emit(
                            translate(
                                "log_debug",
                                translate("successfully_decompressed_gzipped_response"),
                            ),
                            "DEBUG",
                        )
                    except (gzip.BadGzipFile, UnicodeDecodeError, EOFError) as e:
                        self.log.emit(
                            translate(
                                "log_warning",
                                translate("gzip_decompression_failed", str(e)),
                            ),
                            "WARNING",
                        )
                        response_text = getattr(response, "text", "")
                else:
                    # Content is not gzipped, use as plain text
                    response_text = getattr(response, "text", "")

                # Check if response is empty or just whitespace
                if not response_text.strip():
                    self.log.emit(
                        translate(
                            "log_info", translate("empty_response_at_offset", offset)
                        ),
                        "INFO",
                    )
                    break

                if not self.is_running:
                    return

                posts_data = json.loads(response_text or "")

            except (json.JSONDecodeError, UnicodeDecodeError) as e:
                self.log.emit(
                    translate(
                        "log_error", translate("failed_to_parse_response", str(e))
                    ),
                    "ERROR",
                )
                self.log.emit(
                    translate(
                        "log_debug",
                        translate(
                            "response_content_first_500_chars",
                            (response_text or "")[:500],
                        ),
                    ),
                    "DEBUG",
                )
                break

            if not isinstance(posts_data, list):
                # Sometimes the API returns an object with a posts array
                if isinstance(posts_data, dict):
                    if "posts" in posts_data:
                        posts_data = posts_data["posts"]
                    elif "data" in posts_data:
                        posts_data = posts_data["data"]
                    else:
                        self.log.emit(
                            translate(
                                "log_error",
                                translate(
                                    "unexpected_response_structure",
                                    (
                                        list(posts_data.keys())
                                        if posts_data
                                        else "empty dict"
                                    ),
                                ),
                            ),
                            "ERROR",
                        )
                        break
                else:
                    self.log.emit(
                        translate(
                            "log_error",
                            translate("invalid_posts_data_type", type(posts_data)),
                        ),
                        "ERROR",
                    )
                    break

            self.log.emit(
                translate(
                    "log_debug",
                    translate("fetched_posts_at_offset", len(posts_data), offset),
                ),
                "DEBUG",
            )

            raw_post_count = len(posts_data)
            if raw_post_count < page_size and raw_post_count > 0:
                self.log.emit(
                    translate(
                        "log_info",
                        translate(
                            "received_less_than_page_size", raw_post_count, page_size
                        ),
                    ),
                    "INFO",
                )

            if self.date_range:
                start_date, end_date = self.date_range
                filtered_posts_data = [
                    post
                    for post in posts_data
                    if post_in_date_range(post, start_date, end_date)
                ]
                self._date_filter_total += raw_post_count
                self._date_filter_skipped += raw_post_count - len(filtered_posts_data)
                posts_data = filtered_posts_data
                self.log.emit(
                    translate(
                        "log_debug",
                        translate(
                            "date_range_page_filtered",
                            len(posts_data),
                            raw_post_count,
                            offset,
                        ),
                    ),
                    "DEBUG",
                )

            for post in posts_data:
                if not isinstance(post, dict):
                    continue
                post_id = post.get("id")
                if not post_id:
                    continue
                title = post.get("title", f"Post {post_id}")
                self.log.emit(
                    translate(
                        "log_debug", translate("post_id_and_title", post_id, title)
                    ),
                    "DEBUG",
                )
                # Store title in shared post_titles_map
                self.post_titles_map[(service, creator_id, post_id)] = (
                    sanitize_filename(title)
                )
                # Keep the publish date alongside the title. The post dict is
                # available here, so no extra API request is needed later when
                # generating filenames.
                for date_key in ("published", "added", "edited"):
                    if post.get(date_key):
                        self.post_dates_map[(service, creator_id, post_id)] = post[
                            date_key
                        ]
                        break

            if not raw_post_count:
                self.log.emit(
                    translate("log_info", translate("no_more_posts_at_offset", offset)),
                    "INFO",
                )
                break

            # Process posts for this batch
            batch_posts = []
            for post in posts_data:
                if not isinstance(post, dict):
                    continue
                post_id = post.get("id")
                if not post_id:
                    continue
                title = post.get("title", f"Post {post_id}")
                thumbnail_url = None
                if "file" in post and post["file"] and "path" in post["file"]:
                    if (
                        post["file"]["path"]
                        .lower()
                        .endswith((".jpg", ".jpeg", ".png", ".gif", ".webp"))
                    ):
                        thumbnail_url = clean_file_url(
                            post["file"]["path"], self.domain_config
                        )
                if not thumbnail_url and "attachments" in post:
                    for attachment in post["attachments"]:
                        if (
                            isinstance(attachment, dict)
                            and "path" in attachment
                            and attachment["path"]
                            .lower()
                            .endswith((".jpg", ".jpeg", ".png", ".gif", ".webp"))
                        ):
                            thumbnail_url = clean_file_url(
                                attachment["path"], self.domain_config
                            )
                            break
                if (
                    not thumbnail_url
                    and "file" in post
                    and post["file"]
                    and "path" in post["file"]
                ):
                    thumbnail_url = clean_file_url(
                        post["file"]["path"], self.domain_config
                    )
                batch_posts.append((title, (post_id, thumbnail_url)))

            all_posts.extend(posts_data)

            # Emit batch of processed posts
            if batch_posts:
                self.posts_batch.emit(batch_posts)

            # If user requested a single page (via offset parameter), stop after the first successful batch
            if single_page_target:
                self.log.emit(
                    translate("log_info", "Single page request satisfied, stopping."),
                    "INFO",
                )
                break

            if raw_post_count < page_size:
                self.log.emit(
                    translate(
                        "log_info",
                        translate(
                            "last_page_reached_with_counts",
                            raw_post_count,
                            page_size,
                            len(all_posts),
                        ),
                    ),
                    "INFO",
                )
                break

            offset += page_size
            attempt += 1
            time.sleep(0.5)
        else:
            # The loop ran out of pages without reaching the end of the list
            # (no break): the creator may have more posts than the limit.
            if self.is_running and attempt > max_attempts:
                self.log.emit(
                    translate(
                        "log_warning",
                        translate(
                            "post_list_page_limit",
                            max_attempts,
                            len(all_posts),
                            translate("creator_posts_max_attempts").rstrip(":："),
                        ),
                    ),
                    "WARNING",
                )

        if self.is_running:
            detected_posts = []
            for post in all_posts:
                post_id = post.get("id")
                title = post.get("title", f"Post {post_id}")
                thumbnail_url = None
                if "file" in post and post["file"] and "path" in post["file"]:
                    if (
                        post["file"]["path"]
                        .lower()
                        .endswith((".jpg", ".jpeg", ".png", ".gif", ".webp"))
                    ):
                        thumbnail_url = clean_file_url(
                            post["file"]["path"], self.domain_config
                        )
                if not thumbnail_url and "attachments" in post:
                    for attachment in post["attachments"]:
                        if (
                            isinstance(attachment, dict)
                            and "path" in attachment
                            and attachment["path"]
                            .lower()
                            .endswith((".jpg", ".jpeg", ".png", ".gif", ".webp"))
                        ):
                            thumbnail_url = clean_file_url(
                                attachment["path"], self.domain_config
                            )
                            break
                if (
                    not thumbnail_url
                    and "file" in post
                    and post["file"]
                    and "path" in post["file"]
                ):
                    thumbnail_url = clean_file_url(
                        post["file"]["path"], self.domain_config
                    )
                detected_posts.append((title, (post_id, thumbnail_url)))

            self.log.emit(
                translate(
                    "log_info",
                    translate(
                        "total_posts_fetched_for_creator", self.url, len(detected_posts)
                    ),
                ),
                "INFO",
            )
            if self.date_range:
                self.log.emit(
                    translate(
                        "log_info",
                        translate(
                            "date_range_summary",
                            len(detected_posts),
                            self._date_filter_skipped,
                        ),
                    ),
                    "INFO",
                )
                if not detected_posts:
                    self.log.emit(
                        translate("log_warning", translate("date_range_no_posts")),
                        "WARNING",
                    )
            self.finished.emit(detected_posts)


class PostPopulationThread(QThread):
    finished = pyqtSignal(dict, list)
    log = pyqtSignal(str, str)

    def __init__(self, detected_posts):
        super().__init__()
        self.detected_posts = detected_posts
        self.is_running = True

    def stop(self):
        self.is_running = False

    def run(self):
        if not self.is_running:
            return
        post_url_map = {}
        for post_title, (post_id, thumbnail_url) in self.detected_posts:
            unique_title = f"{post_title} (ID: {post_id})"
            post_url_map[unique_title] = (post_id, thumbnail_url)
        self.log.emit(
            translate(
                "log_debug",
                translate(
                    "prepared_posts_for_population",
                    len(self.detected_posts),
                    len(post_url_map),
                ),
            ),
            "DEBUG",
        )
        self.finished.emit(post_url_map, self.detected_posts)


class FilterThread(QThread):
    finished = pyqtSignal(list)
    log = pyqtSignal(str, str)

    def __init__(self, all_detected_posts, checked_urls, search_text):
        super().__init__()
        self.all_detected_posts = all_detected_posts
        self.checked_urls = checked_urls.copy()
        self.search_text = search_text.lower()
        self.is_running = True

    def stop(self):
        self.is_running = False

    def run(self):
        if not self.is_running:
            return
        filtered_items = []
        for post_title, (post_id, thumbnail_url) in self.all_detected_posts:
            if not self.search_text or self.search_text in post_title.lower():
                is_checked = self.checked_urls.get(post_id, False)
                filtered_items.append((post_title, post_id, thumbnail_url, is_checked))
        self.finished.emit(filtered_items)


class FilePreparationThread(QThread):
    progress = pyqtSignal(int)
    finished = pyqtSignal(list, dict)
    log = pyqtSignal(str, str)
    error = pyqtSignal(str)

    def __init__(
        self,
        post_ids,
        all_files_map,
        creator_ext_checks,
        creator_main_check,
        creator_attachments_check,
        creator_content_check,
        settings,
        max_concurrent=20,
    ):
        super().__init__()
        self.post_ids = post_ids
        self.all_files_map = all_files_map
        self.creator_ext_checks = creator_ext_checks
        self.creator_main_check = creator_main_check
        self.creator_attachments_check = creator_attachments_check
        self.creator_content_check = creator_content_check
        self.settings = settings
        self.max_concurrent = max_concurrent
        self.is_running = True
        # Read the type filters here, on the GUI thread, not from the workers.
        self.allowed_extensions = checked_extensions(creator_ext_checks)
        self._save_previews = getattr(settings, "save_preview_images", False) is True
        # Files the site only has previews of; left out of the download and
        # shown to the user when this thread finishes.
        self.preview_only_files = []
        self._preview_only_lock = threading.Lock()

    def stop(self):
        self.is_running = False

    def _skip_preview_only(self, post, entry, preview_saved=False):
        record = PreviewOnlyFile(
            str(post.get("id", "")),
            post.get("title") or "",
            entry.name,
            entry.url,
            preview_saved,
        )
        with self._preview_only_lock:
            if all(r.url != entry.url for r in self.preview_only_files):
                self.preview_only_files.append(record)
        self.log.emit(
            translate("log_debug", translate("preview_only_file_skipped", entry.name)),
            "DEBUG",
        )

    def detect_files(self, post, allowed_extensions, domain_config):
        files_to_download = []
        self.log.emit(
            translate(
                "log_debug", translate("detecting_files_for_post", allowed_extensions)
            ),
            "DEBUG",
        )

        labels = {
            "main": ("checking_main_file", "added_main_file"),
            "attachment": ("checking_attachment", "added_attachment"),
            "content": ("checking_content_image", "added_content_image"),
        }
        for entry in iter_post_file_entries(
            post,
            domain_config,
            main=self.creator_main_check,
            attachments=self.creator_attachments_check,
            content=self.creator_content_check,
        ):
            kind, name, url, ext = entry[:4]
            checking_key, added_key = labels[kind]
            self.log.emit(
                translate("log_debug", translate(checking_key, name, ext)), "DEBUG"
            )
            if extension_allowed(ext, allowed_extensions):
                if entry.preview_only:
                    preview_url = (
                        preview_image_url(entry, domain_config)
                        if self._save_previews
                        else None
                    )
                    self._skip_preview_only(post, entry, preview_url is not None)
                    if preview_url:
                        files_to_download.append(
                            (filename_from_url(preview_url), preview_url)
                        )
                    continue
                direct_url = direct_download_url(entry, domain_config)
                if direct_url:
                    remember_direct_url(url, direct_url)
                self.log.emit(
                    translate("log_debug", translate(added_key, name)), "DEBUG"
                )
                files_to_download.append((name, url))

        self.log.emit(
            translate(
                "log_debug", translate("total_files_detected", len(files_to_download))
            ),
            "DEBUG",
        )
        return list(dict.fromkeys(files_to_download))

    def fetch_and_detect_files(self, post_id, creator_url):
        creator_url = creator_url.rstrip("/")
        parts = creator_url.split("/")
        if len(parts) >= 3:
            service = parts[-3]
            creator_id = parts[-1]
            # Clean service and creator_id from potential query params
            if "?" in service:
                service = service.split("?")[0]
            if "?" in creator_id:
                creator_id = creator_id.split("?")[0]
        else:
            service = "unknown_service"
            creator_id = "unknown_creator"
        domain_config = get_domain_config(creator_url)
        api_url = (
            f"{domain_config['api_base']}/{service}/user/{creator_id}/post/{post_id}"
        )
        max_retries = self.settings.post_data_max_retries
        retry_delay_seconds = 5
        for attempt in range(1, max_retries + 1):
            try:
                headers = get_headers().copy()
                headers["Referer"] = domain_config["referer"]
                # Waits out the site's rate limit, shared with every other
                # worker, instead of each worker retrying on its own timer.
                response = polite_get(
                    get_session(self.settings.settings_tab),
                    api_url,
                    is_running=lambda: self.is_running,
                    on_rate_limited=rate_limit_reporter(self.log.emit),
                    headers=headers,
                    timeout=30,
                )
                if response.status_code != 200:
                    if is_rate_limited(response):
                        # Still limited after polite_get's own retries.
                        self.log.emit(
                            translate(
                                "log_error",
                                rate_limit_gave_up(
                                    api_url, translate("rate_limit_post", post_id)
                                ),
                            ),
                            "ERROR",
                        )
                        return None
                    self.log.emit(
                        translate(
                            "log_error",
                            translate(
                                "failed_to_fetch_api", api_url, response.status_code
                            ),
                        ),
                        "ERROR",
                    )
                    return None
                post_data = response.json()
                post = (
                    post_data
                    if isinstance(post_data, dict) and "post" not in post_data
                    else post_data.get("post", {})
                )
                detected_files = self.detect_files(
                    post, self.allowed_extensions, domain_config
                )
                files_to_download = [
                    (file_name, file_url) for file_name, file_url in detected_files
                ]
                return (post_id, files_to_download)
            except Exception as e:
                if isinstance(e, RequestCancelled) or not self.is_running:
                    return None  # cancelled: stop retrying
                if attempt == max_retries:
                    self.log.emit(
                        translate(
                            "log_error",
                            translate(
                                "error_fetching_post_max_attempts",
                                post_id,
                                max_retries,
                                str(e),
                            ),
                        ),
                        "ERROR",
                    )
                    return None
                self.log.emit(
                    translate(
                        "log_warning",
                        translate(
                            "error_fetching_post", post_id, attempt, max_retries, str(e)
                        ),
                    ),
                    "WARNING",
                )
                for i in range(retry_delay_seconds, 0, -1):
                    if not self.is_running:
                        return None
                    self.log.emit(
                        translate("log_info", translate("trying_again_in", i)), "INFO"
                    )
                    time.sleep(1)

    def run(self):
        if not self.is_running:
            return
        files_to_download = []
        files_to_posts_map = {}
        allowed_extensions = self.allowed_extensions
        self.log.emit(
            translate(
                "log_debug",
                translate("allowed_extensions_for_download", allowed_extensions),
            ),
            "DEBUG",
        )

        total_posts = len(self.post_ids)
        completed_posts = 0

        # Find the creator URL(s) associated with these post_ids
        wanted_post_ids = set(self.post_ids)
        creator_urls = set()
        for creator_url, posts in self.all_files_map.items():
            for _, (post_id, _) in posts:
                if post_id in wanted_post_ids:
                    creator_urls.add(creator_url)
                    break

        if not creator_urls:
            self.log.emit(
                translate("log_error", translate("no_matching_creator_urls")), "ERROR"
            )
            self.finished.emit([], {})
            return

        # Build work list: (post_id, creator_url) pairs
        work_items = []
        for creator_url in creator_urls:
            creator_post_ids = {
                p[1][0] for p in self.all_files_map.get(creator_url, [])
            }
            for post_id in self.post_ids:
                if post_id in creator_post_ids:
                    work_items.append((post_id, creator_url))

        # Use pure Lock + polling instead of Semaphore/Event to avoid
        # Condition.notify() access violations on Python 3.14 + Windows.
        slot_lock = threading.Lock()
        active_slots = [0]
        results_lock = threading.Lock()
        workers = []

        def _worker(pid, curl):
            """Fetch & detect files in a daemon thread."""
            try:
                if not self.is_running:
                    return
                result = self.fetch_and_detect_files(pid, curl)
                if result and self.is_running:
                    pid_result, detected_files = result
                    with results_lock:
                        for file_name, file_url in detected_files:
                            try:
                                self.log.emit(
                                    translate(
                                        "log_debug",
                                        translate("detected_file", file_name, file_url),
                                    ),
                                    "DEBUG",
                                )
                            except RuntimeError:
                                pass
                            files_to_download.append(file_url)
                            files_to_posts_map[file_url] = pid_result
            except Exception:
                pass  # fetch_and_detect_files handles its own logging
            finally:
                with slot_lock:
                    active_slots[0] -= 1
                    nonlocal completed_posts
                    completed_posts += 1
                progress = min(int((completed_posts / total_posts) * 100), 100)
                try:
                    self.progress.emit(progress)
                except RuntimeError:
                    pass

        for idx, (pid, curl) in enumerate(work_items):
            if not self.is_running:
                break
            # Wait for a concurrency slot using pure Lock polling
            while True:
                with slot_lock:
                    if active_slots[0] < self.max_concurrent:
                        active_slots[0] += 1
                        break
                if not self.is_running:
                    break
                time.sleep(0.05)
            if not self.is_running:
                break
            t = threading.Thread(target=_worker, args=(pid, curl), daemon=True)
            t.start()
            workers.append(t)

        wait_for_workers(workers, lambda: self.is_running)

        if self.is_running:
            files_to_download = list(dict.fromkeys(files_to_download))
            self.log.emit(
                translate(
                    "log_debug",
                    translate("total_files_to_download", len(files_to_download)),
                ),
                "DEBUG",
            )
            self.finished.emit(files_to_download, files_to_posts_map)


class CreatorDownloadThread(QThread):
    file_progress = pyqtSignal(int, int)
    file_completed = pyqtSignal(int, str, bool)  # Added success flag
    post_completed = pyqtSignal(str)
    log = pyqtSignal(str, str)
    finished = pyqtSignal()

    def __init__(
        self,
        service,
        creator_id,
        download_folder,
        selected_posts,
        files_to_download,
        files_to_posts_map,
        console,
        other_files_dir,
        post_titles_map,
        auto_rename_enabled,
        settings,
        max_concurrent=20,
        download_text=False,
        post_dates_map=None,
    ):
        super().__init__()
        self.service = service
        self.creator_id = creator_id
        self.download_folder = download_folder
        self.selected_posts = selected_posts
        self.files_to_download = files_to_download
        self.files_to_posts_map = files_to_posts_map
        self.console = console
        self.settings = settings
        self.is_running = True
        self.download_text = download_text
        self.other_files_dir = other_files_dir
        self.hash_db = HashDB(self.other_files_dir)
        self.max_concurrent = max_concurrent
        self.post_files_map = self.build_post_files_map()
        self.completed_files = set()
        self.failed_files = {}  # Map file_url to error message
        # Failed files the media server doesn't have (HTTP 404/410).
        self.unavailable_files = set()
        self.post_titles_map = post_titles_map
        self.post_dates_map = post_dates_map or {}
        self.creator_name = None
        self.auto_rename_enabled = auto_rename_enabled
        self.post_file_counters = {}  # Track file counter per post for auto-rename
        self.domain_config = self._get_domain_config_from_files()
        # Locks for thread-safe access to shared dictionaries
        self.failed_files_lock = threading.Lock()
        self.post_file_counters_lock = threading.Lock()

        self.completed_files_lock = threading.Lock()
        self.fetched_texts_lock = threading.Lock()
        self.fetched_texts = set()
        self._ssl_lock = create_connection_guard()
        # Defence flag: set in stop() *before* any cleanup.  Workers
        # check this before emitting signals so they never touch the
        # C++ object after it has been scheduled for deletion.
        self._destroyed = False

    def _get_domain_config_from_files(self):
        """Determine domain configuration from the files to download"""
        if self.files_to_download:
            first_url = self.files_to_download[0]
            return get_domain_config(first_url)
        # Default fallback
        return get_domain_config("https://kemono.cr/")

    def build_post_files_map(self):
        post_files_map = {post_id: [] for post_id in self.selected_posts}
        for file_url in self.files_to_download:
            post_id = self.files_to_posts_map.get(file_url)
            if post_id in post_files_map:
                post_files_map[post_id].append(file_url)
        return post_files_map

    def fetch_creator_and_post_info(self):
        """Fetch creator name and retrieve post titles from post_titles_map."""
        profile_url = f"{self.domain_config['api_base']}/{self.service}/user/{self.creator_id}/profile"
        try:
            headers = get_headers().copy()
            headers["Referer"] = self.domain_config["referer"]
            profile_response = polite_get(
                get_session(self.settings.settings_tab),
                profile_url,
                is_running=lambda: self.is_running,
                on_rate_limited=rate_limit_reporter(_thread_log(self)),
                headers=headers,
                timeout=10,
            )
            if profile_response.status_code == 200:
                profile_data = profile_response.json()
                self.creator_name = sanitize_filename(
                    profile_data.get("name", "Unknown_Creator")
                )
            else:
                self.creator_name = "Unknown_Creator"
                self._safe_emit(
                    self.log,
                    translate(
                        "log_warning",
                        translate("failed_to_fetch_creator_name", self.creator_name),
                    ),
                    "WARNING",
                )
        except requests.RequestException as e:
            self.creator_name = "Unknown_Creator"
            if isinstance(e, RequestCancelled):
                return  # cancelled while waiting out a rate limit
            self._safe_emit(
                self.log,
                translate(
                    "log_error", translate("error_fetching_creator_name", str(e))
                ),
                "ERROR",
            )

        for post_id in self.selected_posts:
            if not self.is_running:
                return
            key = (self.service, self.creator_id, post_id)
            if key not in self.post_titles_map:
                post_url = f"{self.domain_config['api_base']}/{self.service}/user/{self.creator_id}/post/{post_id}"
                try:
                    headers = get_headers().copy()
                    headers["Referer"] = self.domain_config["referer"]
                    response = polite_get(
                        get_session(self.settings.settings_tab),
                        post_url,
                        is_running=lambda: self.is_running,
                        on_rate_limited=rate_limit_reporter(_thread_log(self)),
                        headers=headers,
                        timeout=10,
                    )
                    if response.status_code == 200:
                        post_data = response.json()
                        title = post_data.get("title", f"Post_{post_id}")
                        self.post_titles_map[key] = sanitize_filename(title)
                        self._safe_emit(
                            self.log,
                            translate(
                                "log_info",
                                translate("fetched_title_for_post", post_id, title),
                            ),
                            "INFO",
                        )
                    else:
                        self.post_titles_map[key] = sanitize_filename(f"Post_{post_id}")
                        self._safe_emit(
                            self.log,
                            translate(
                                "log_warning",
                                translate("failed_to_fetch_title_for_post", post_id),
                            ),
                            "WARNING",
                        )
                except requests.RequestException as e:
                    self.post_titles_map[key] = sanitize_filename(f"Post_{post_id}")
                    self._safe_emit(
                        self.log,
                        translate(
                            "log_error",
                            translate("error_fetching_title_for_post", post_id, str(e)),
                        ),
                        "ERROR",
                    )

    def stop(self):
        self.is_running = False
        self._destroyed = True

    def _safe_emit(self, signal, *args):
        """Emit *signal* only when the C++ object is still alive."""
        if self._destroyed:
            return
        try:
            signal.emit(*args)
        except RuntimeError:
            pass

    def generate_filename_and_folder(
        self, file_url, folder, file_index, total_files, post_id, post_title
    ):
        """Generate the target folder path and filename for a given file according to
        the creator downloader settings (filename template, folder strategy) and
        current auto-rename state.

        Returns (target_folder, filename)
        """
        # Determine raw filename from URL
        raw_filename = filename_from_url(file_url)
        file_ext = os.path.splitext(raw_filename)[1]
        original_name = os.path.splitext(raw_filename)[0]

        # Prepare context for template formatting
        key = (self.service, self.creator_id, post_id)
        post_title_safe = sanitize_filename(
            self.post_titles_map.get(key, f"Post_{post_id}")
        )
        published = format_publish_date(getattr(self, "post_dates_map", {}).get(key))
        context = {
            "post_id": post_id,
            "post_title": post_title_safe,
            "orig_name": sanitize_filename(original_name),
            "ext": file_ext.lstrip("."),
            "creator_name": sanitize_filename(self.creator_name or "Unknown_Creator"),
            "creator_id": self.creator_id,
            "file_index": file_index + 1,
            "total_files": total_files,
            "published": published,
        }

        # Get settings
        template = None
        strategy = "per_post"
        use_publish_date = False
        try:
            if self.settings and getattr(self.settings, "settings_tab", None):
                st = self.settings.settings_tab
                template = st.get_creator_filename_template()
                strategy = st.get_creator_folder_strategy()
                # getattr keeps older settings test doubles working.
                use_publish_date = getattr(
                    st, "get_use_publish_date_in_filename", lambda: False
                )()
        except Exception:
            # Fallback to defaults
            template = None
            strategy = "per_post"
            use_publish_date = False

        if not template:
            template = "{post_id}_{orig_name}"

        # Attempt to format template with context, safely
        try:
            formatted = template.format(**context)
        except Exception:
            # Log a warning and fallback to a safe default template
            try:
                self._safe_emit(
                    self.log,
                    translate(
                        "log_warning", translate("filename_template_error", template)
                    ),
                    "WARNING",
                )
            except Exception:
                pass
            formatted = f"{context['post_id']}_{context['orig_name']}"

        # Optionally prefix the publish date. If the chosen template already
        # contains {published}, do not add it a second time.
        if use_publish_date and published and "{published}" not in template:
            formatted = f"{published}_{formatted}"

        # Apply auto-rename prefix if enabled (per-post counter)
        prefix = ""
        if self.auto_rename_enabled:
            with self.post_file_counters_lock:
                if post_id not in self.post_file_counters:
                    self.post_file_counters[post_id] = 0
                self.post_file_counters[post_id] += 1
                file_counter = self.post_file_counters[post_id]
            prefix = f"{file_counter}_"

        # Build final filename and sanitize
        filename_no_ext = sanitize_filename(prefix + formatted)
        final_filename = f"{filename_no_ext}{file_ext}"

        # Determine target folder
        # Creator folder name
        creator_folder_name = (
            f"{self.creator_id}_{self.creator_name or self.creator_id}"
        )
        # Determine creator_folder: if `folder` already ends with the creator folder
        # (e.g., passed as the creator_folder in the thread), don't append it again.
        norm_folder = os.path.normpath(folder)
        if os.path.basename(norm_folder) == creator_folder_name:
            creator_folder = norm_folder
        else:
            creator_folder = os.path.join(folder, creator_folder_name)

        if strategy == "single_folder":
            target_folder = creator_folder
        elif strategy == "by_file_type":
            ext_folder = (file_ext.lstrip(".") or "other").lower()
            target_folder = os.path.join(creator_folder, ext_folder)
        else:  # per_post (default)
            post_folder_name = f"{post_id}_{post_title_safe}"
            target_folder = os.path.join(creator_folder, post_folder_name)

        return target_folder, final_filename

    def get_desc_folder_for_post(self, creator_folder, post_id, post_title):
        """Return the folder where description files should be saved based on folder strategy."""
        strategy = "per_post"
        try:
            if self.settings and getattr(self.settings, "settings_tab", None):
                strategy = self.settings.settings_tab.get_creator_folder_strategy()
        except Exception:
            strategy = "per_post"

        # Normalize creator_folder path
        creator_folder = os.path.normpath(creator_folder)

        if strategy == "by_file_type":
            return os.path.join(creator_folder, "txt")
        elif strategy == "single_folder":
            return creator_folder
        else:  # per_post
            safe_title = sanitize_filename(post_title)
            return os.path.join(creator_folder, f"{post_id}_{safe_title}")

    async def download_post_text_if_needed(self, post_id, post_folder):
        should_download = False
        with self.fetched_texts_lock:
            if post_id not in self.fetched_texts:
                self.fetched_texts.add(post_id)
                should_download = True

        if should_download:
            await asyncio.to_thread(self._download_text_sync, post_id, post_folder)

    def _download_text_sync(self, post_id, post_folder):
        try:
            # Always write a per-post description file to avoid collisions when using
            # shared folders (like single_creator or file-type subfolders).
            desc_filename = f"desc_{post_id}.txt"
            desc_path = os.path.join(post_folder, desc_filename)
            if os.path.exists(desc_path):
                return

            api_url = f"{self.domain_config['api_base']}/{self.service}/user/{self.creator_id}/post/{post_id}"
            headers = get_headers().copy()
            headers["Referer"] = self.domain_config["referer"]
            response = polite_get(
                get_session(self.settings.settings_tab),
                api_url,
                is_running=lambda: self.is_running,
                on_rate_limited=rate_limit_reporter(_thread_log(self)),
                headers=headers,
                timeout=10,
            )
            if response.status_code == 200:
                post_data = response.json()
                post = (
                    post_data
                    if isinstance(post_data, dict) and "post" not in post_data
                    else post_data.get("post", {})
                )
                content = post.get("content", "")
                if content:
                    soup = BeautifulSoup(content, "html.parser")
                    text = soup.get_text(separator="\n\n")
                    with open(desc_path, "w", encoding="utf-8") as f:
                        f.write(text)
                    self._safe_emit(
                        self.log,
                        translate(
                            "log_info", translate("saved_post_description", post_id)
                        ),
                        "INFO",
                    )
            elif is_rate_limited(response):
                self._safe_emit(
                    self.log,
                    translate(
                        "log_warning",
                        rate_limit_gave_up(
                            api_url, translate("rate_limit_post", post_id)
                        ),
                    ),
                    "WARNING",
                )
        except RequestCancelled:
            return  # cancelled while waiting out a rate limit
        except Exception as e:
            self._safe_emit(
                self.log,
                translate(
                    "log_warning",
                    translate("failed_save_post_description", post_id, str(e)),
                ),
                "WARNING",
            )

    async def download_file(self, file_url, folder, file_index, total_files):
        if not self.is_running or file_url not in self.files_to_download:
            self._safe_emit(
                self.log, translate("log_info", f"Skipping {file_url}"), "INFO"
            )
            return

        post_id = self.files_to_posts_map.get(file_url, self.creator_id)
        key = (self.service, self.creator_id, post_id)
        post_title = self.post_titles_map.get(key, f"Post_{post_id}")

        # Generate final target folder and filename using settings and auto-rename
        target_folder, filename = self.generate_filename_and_folder(
            file_url, folder, file_index, total_files, post_id, post_title
        )

        try:
            os.makedirs(target_folder, exist_ok=True)
        except OSError as e:
            error_msg = translate("failed_to_create_post_folder", target_folder, str(e))
            self._safe_emit(self.log, translate("log_error", error_msg), "ERROR")
            with self.failed_files_lock:
                self.failed_files[file_url] = error_msg
            self._safe_emit(self.file_completed, file_index, file_url, False)
            self.check_post_completion(file_url)
            return

        # Download text if enabled (only once per post)
        if self.download_text:
            # Determine destination for description files depending on folder strategy
            # (e.g., 'txt' subfolder when using file-type subfolders)
            desc_folder = self.get_desc_folder_for_post(folder, post_id, post_title)
            try:
                os.makedirs(desc_folder, exist_ok=True)
            except Exception:
                pass
            await self.download_post_text_if_needed(post_id, desc_folder)

        full_path = os.path.join(target_folder, filename.replace("/", "_"))
        url_hash = hashlib.md5(file_url.encode()).hexdigest()

        entry = self.hash_db.lookup(url_hash)
        if entry:
            existing_path = entry["file_path"]
            if os.path.exists(existing_path):
                # Check file size first for fast corruption detection
                actual_size = os.path.getsize(existing_path)
                expected_size = entry.get("file_size", 0)
                if expected_size > 0 and actual_size != expected_size:
                    self._safe_emit(
                        self.log,
                        translate(
                            "log_warning",
                            translate(
                                "size_mismatch_error",
                                actual_size,
                                expected_size,
                                file_url,
                            ),
                        ),
                        "WARNING",
                    )
                    self._safe_emit(
                        self.log,
                        translate(
                            "log_info",
                            f"File size mismatch for {existing_path}, re-downloading",
                        ),
                        "INFO",
                    )
                else:
                    # Off the event loop: it schedules every other download.
                    file_hash = await asyncio.to_thread(md5_file, existing_path)
                    if file_hash == entry["file_hash"]:
                        self._safe_emit(
                            self.log,
                            translate(
                                "log_info",
                                translate(
                                    "file_already_downloaded",
                                    filename,
                                    existing_path,
                                ),
                            ),
                            "INFO",
                        )
                        self._safe_emit(self.file_progress, file_index, 100)
                        self._safe_emit(self.file_completed, file_index, file_url, True)
                        with self.completed_files_lock:
                            self.completed_files.add(file_url)
                        self.check_post_completion(file_url)
                        return

        self._safe_emit(
            self.log,
            translate(
                "log_info",
                translate(
                    "starting_download",
                    file_index + 1,
                    total_files,
                    file_url,
                    target_folder,
                ),
            ),
            "INFO",
        )

        max_retries = int(self.settings.file_download_max_retries)
        attempt = 0
        while attempt < max_retries:
            attempt += 1
            # The media server the API named, when known (saves a redirect);
            # file_url stays the file's identity everywhere else.
            request_url = direct_url_for(file_url) or file_url
            try:
                headers = get_headers().copy()
                headers["Referer"] = self.domain_config["referer"]
                headers = get_request_headers(headers, request_url)

                # Use requests instead of aiohttp for better proxy support
                def download_with_requests():
                    session = get_session(self.settings.settings_tab)
                    if not acquire_pawchive_download(file_url, lambda: self.is_running):
                        raise Exception("Download cancelled before rate-limit slot")
                    try:
                        # Waits out the site's rate limit first, without
                        # holding the lock. The lock serializes only opening
                        # the connection, to prevent concurrent SSL access
                        # violations on Windows.
                        response = polite_get(
                            session,
                            request_url,
                            is_running=lambda: self.is_running,
                            on_rate_limited=rate_limit_reporter(_thread_log(self)),
                            guard=self._ssl_lock,
                            headers=headers,
                            stream=True,
                            timeout=(30, 30),
                        )
                        # After headers are received each thread has its own
                        # SSL connection and can stream data concurrently.
                        try:
                            response.raise_for_status()
                            file_size = response_content_length(response)
                            tracker = ProgressTracker(file_size)
                            hasher = hashlib.md5()
                            downloaded_size = 0

                            file_handle = open(full_path, "wb")
                            try:
                                for chunk in response.iter_content(
                                    chunk_size=DOWNLOAD_CHUNK_SIZE
                                ):
                                    if not self.is_running:
                                        raise Exception("Download interrupted by user")
                                    if chunk:
                                        file_handle.write(chunk)
                                        hasher.update(chunk)
                                        downloaded_size += len(chunk)
                                        progress = tracker.advance(len(chunk))
                                        if progress is not None:
                                            self._safe_emit(
                                                self.file_progress,
                                                file_index,
                                                progress,
                                            )
                            finally:
                                file_handle.close()

                            return file_size, downloaded_size, hasher.hexdigest()
                        finally:
                            response.close()
                    finally:
                        release_pawchive_download(file_url)

                # Run the download in a thread to avoid blocking
                file_size, downloaded_size, file_hash = await asyncio.to_thread(
                    download_with_requests
                )

                # Validate downloaded size matches content-length
                if file_size > 0 and downloaded_size != file_size:
                    error_msg = translate(
                        "size_mismatch_error", downloaded_size, file_size, file_url
                    )
                    self._safe_emit(
                        self.log, translate("log_warning", error_msg), "WARNING"
                    )
                    # Delete incomplete file
                    if os.path.exists(full_path):
                        try:
                            os.remove(full_path)
                            self._safe_emit(
                                self.log,
                                translate(
                                    "log_info",
                                    translate("deleted_incomplete_file", full_path),
                                ),
                                "INFO",
                            )
                        except OSError as e:
                            self._safe_emit(
                                self.log,
                                translate(
                                    "log_error",
                                    translate(
                                        "failed_to_delete_incomplete_file",
                                        full_path,
                                        str(e),
                                    ),
                                ),
                                "ERROR",
                            )
                    # Raise a network error so the download is retried.
                    raise IncompleteDownloadError(
                        f"Size mismatch: downloaded {downloaded_size} bytes, expected {file_size} bytes"
                    )

                actual_file_size = os.path.getsize(full_path)
                self.hash_db.store(
                    url_hash, full_path, file_hash, file_url, actual_file_size
                )
                self._safe_emit(
                    self.log,
                    translate(
                        "log_info", translate("successfully_downloaded", full_path)
                    ),
                    "INFO",
                )
                with self.completed_files_lock:
                    self.completed_files.add(file_url)
                self._safe_emit(self.file_completed, file_index, file_url, True)
                self.check_post_completion(file_url)
                return

            except requests.RequestException as e:
                if isinstance(e, RequestCancelled) or not self.is_running:
                    # Cancelled while waiting out a rate limit: nothing was
                    # written, and retrying would only repeat the cancel.
                    _give_up_file(self, file_url, file_index, full_path, str(e))
                    return
                if is_rate_limit_error(e):
                    # polite_get already waited and retried; the site still
                    # refuses. More attempts would only prolong the limit.
                    self._safe_emit(
                        self.log,
                        translate(
                            "log_error",
                            rate_limit_gave_up(
                                request_url, filename_from_url(file_url)
                            ),
                        ),
                        "ERROR",
                    )
                    _give_up_file(self, file_url, file_index, full_path, str(e))
                    return
                if request_url != file_url:
                    # The direct server failed: use the usual URL from now on.
                    # Not counted as an attempt, and not a reason to give up.
                    forget_direct_url(file_url)
                    self._safe_emit(
                        self.log,
                        translate(
                            "log_debug",
                            f"Direct server failed for {file_url} ({e}); "
                            "using the main file server",
                        ),
                        "INFO",
                    )
                    attempt -= 1
                    continue
                if is_missing_file_error(e):
                    # The media server doesn't have this file; retrying can't
                    # help, and every retry is another request to the site.
                    self._safe_emit(
                        self.log,
                        translate(
                            "log_warning",
                            translate(
                                "file_not_on_server",
                                getattr(
                                    getattr(e, "response", None), "status_code", ""
                                ),
                                filename_from_url(file_url),
                                file_url,
                            ),
                        ),
                        "WARNING",
                    )
                    with self.failed_files_lock:
                        # Still a failure, so completion counting is unchanged.
                        self.failed_files[file_url] = str(e)
                        self.unavailable_files.add(file_url)
                    self._safe_emit(self.file_progress, file_index, 0)
                    self._safe_emit(self.file_completed, file_index, file_url, False)
                    self.check_post_completion(file_url)
                    return
                if attempt == max_retries:
                    error_msg = translate(
                        "error_downloading_after_retries", file_url, max_retries, str(e)
                    )
                    self._safe_emit(
                        self.log, translate("log_error", error_msg), "ERROR"
                    )
                    with self.failed_files_lock:
                        self.failed_files[file_url] = str(e)
                    # A partial file looks like a finished one in the folder.
                    try:
                        if os.path.exists(full_path):
                            os.remove(full_path)
                    except OSError:
                        pass
                    self._safe_emit(self.file_progress, file_index, 0)
                    self._safe_emit(self.file_completed, file_index, file_url, False)
                    self.check_post_completion(file_url)
                    return
                else:
                    self._safe_emit(
                        self.log,
                        translate(
                            "log_warning",
                            translate(
                                "download_failed_retrying",
                                file_url,
                                attempt,
                                max_retries,
                                str(e),
                            ),
                        ),
                        "WARNING",
                    )
                    await asyncio.sleep(1)
            except Exception as e:
                self._safe_emit(
                    self.log,
                    translate(
                        "log_error",
                        translate("unexpected_error_downloading", file_url, str(e)),
                    ),
                    "ERROR",
                )
                # Attempt to remove any incomplete file left on disk
                try:
                    if os.path.exists(full_path):
                        try:
                            os.remove(full_path)
                            self._safe_emit(
                                self.log,
                                translate(
                                    "log_info",
                                    translate("deleted_incomplete_file", full_path),
                                ),
                                "INFO",
                            )
                        except OSError as e_remove:
                            self._safe_emit(
                                self.log,
                                translate(
                                    "log_error",
                                    translate(
                                        "failed_to_delete_incomplete_file",
                                        full_path,
                                        str(e_remove),
                                    ),
                                ),
                                "ERROR",
                            )
                except Exception:
                    # Best-effort deletion; ignore errors here to avoid masking original exception
                    pass

                with self.failed_files_lock:
                    self.failed_files[file_url] = str(e)
                self._safe_emit(self.file_progress, file_index, 0)
                self._safe_emit(self.file_completed, file_index, file_url, False)
                self.check_post_completion(file_url)
                return

    def check_post_completion(self, file_url):
        post_id = self.files_to_posts_map.get(file_url)
        if post_id in self.post_files_map:
            post_files = self.post_files_map[post_id]
            if all(f in self.completed_files for f in post_files):
                self._safe_emit(self.post_completed, post_id)

    async def download_worker(self, queue, folder, total_files):
        while self.is_running:
            try:
                file_index, file_url = await asyncio.wait_for(queue.get(), timeout=1.0)
            except asyncio.TimeoutError:
                # Re-check self.is_running on next iteration
                continue
            except asyncio.CancelledError:
                return
            try:
                await self.download_file(file_url, folder, file_index, total_files)
            except asyncio.CancelledError:
                return  # finally still runs → task_done()
            except Exception as e:
                self._safe_emit(
                    self.log,
                    translate(
                        "log_error", translate("error_in_download_worker", str(e))
                    ),
                    "ERROR",
                )
            finally:
                queue.task_done()

    def run(self):
        try:
            if not self.is_running:
                return
            self._safe_emit(
                self.log,
                translate(
                    "log_info",
                    translate(
                        "creator_download_thread_started", self.service, self.creator_id
                    ),
                ),
                "INFO",
            )
            self.fetch_creator_and_post_info()
        except Exception as e:
            try:
                self._safe_emit(self.log, translate("log_error", str(e)), "ERROR")
            except Exception:
                pass
            # Ensure we exit cleanly
            self.is_running = False
            return
        total_posts = len(self.selected_posts)
        self._safe_emit(
            self.log,
            translate("log_info", translate("total_posts", total_posts)),
            "INFO",
        )

        creator_folder_name = f"{self.creator_id}_{self.creator_name}"
        creator_folder = os.path.join(self.download_folder, creator_folder_name)
        try:
            os.makedirs(creator_folder, exist_ok=True)
        except OSError as e:
            self._safe_emit(
                self.log,
                translate(
                    "log_error",
                    translate(
                        "failed_to_create_creator_folder", creator_folder, str(e)
                    ),
                ),
                "ERROR",
            )
        self._safe_emit(
            self.log,
            translate("log_info", translate("created_directory", creator_folder)),
            "INFO",
        )

        total_files = len(self.files_to_download)
        self._safe_emit(
            self.log,
            translate(
                "log_info", translate("total_selected_files_to_download", total_files)
            ),
            "INFO",
        )

        if total_files > 0:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            # The default executor is capped by CPU count, which would silently
            # lower the "simultaneous downloads" setting. Downloads block on the
            # network, not the CPU, and text fetches and hash checks share the
            # pool with them.
            loop.set_default_executor(
                concurrent.futures.ThreadPoolExecutor(
                    max_workers=self.max_concurrent * 2
                )
            )
            try:
                queue = asyncio.Queue()
                for i, file_url in enumerate(self.files_to_download):
                    queue.put_nowait((i, file_url))

                async def main():
                    tasks = [
                        loop.create_task(
                            self.download_worker(queue, creator_folder, total_files)
                        )
                        for _ in range(self.max_concurrent)
                    ]
                    # Wait for all queued items to be processed, but
                    # periodically check for cancellation so we don't
                    # block forever when workers stop consuming.
                    while self.is_running:
                        try:
                            await asyncio.wait_for(queue.join(), timeout=0.5)
                            break  # All items processed
                        except asyncio.TimeoutError:
                            continue
                    # Cancel idle workers still waiting on queue.get()
                    for t in tasks:
                        t.cancel()
                    await asyncio.gather(*tasks, return_exceptions=True)

                loop.run_until_complete(main())
            except Exception as e:
                self._safe_emit(
                    self.log,
                    translate(
                        "log_error", translate("error_in_async_download_loop", str(e))
                    ),
                    "ERROR",
                )
            finally:
                if not loop.is_closed():
                    loop.run_until_complete(loop.shutdown_asyncgens())
                    # Wait for asyncio.to_thread() executor threads to finish
                    # so no thread outlives the QThread C++ object.
                    loop.run_until_complete(loop.shutdown_default_executor())
                    loop.close()
        else:
            self._safe_emit(
                self.log,
                translate("log_warning", translate("no_files_selected_for_download")),
                "WARNING",
            )

        # Log summary of failed files (files missing on the server were
        # already reported as such)
        real_failures = {
            url: error
            for url, error in self.failed_files.items()
            if url not in self.unavailable_files
        }
        if self.unavailable_files:
            self._safe_emit(
                self.log,
                translate(
                    "log_warning",
                    translate("files_not_on_server_count", len(self.unavailable_files)),
                ),
                "WARNING",
            )
        if real_failures:
            self._safe_emit(
                self.log,
                translate(
                    "log_warning",
                    translate(
                        "download_completed_with_failed_files", len(real_failures)
                    ),
                ),
                "WARNING",
            )
            for file_url, error in real_failures.items():
                self._safe_emit(
                    self.log,
                    translate(
                        "log_error",
                        translate("failed_to_download_file", file_url, error),
                    ),
                    "ERROR",
                )

        if self.is_running:
            self._safe_emit(self.finished)


class ValidationThread(QThread):
    result = pyqtSignal(bool)
    log = pyqtSignal(str, str)

    def __init__(self, url, settings):
        super().__init__()
        self.url = url
        self.settings = settings
        self.is_running = True
        self.domain_config = get_domain_config(url)

    def stop(self):
        self.is_running = False

    def run(self):
        if not self.is_running:
            return

        self.url = self.url.rstrip("/")
        parts = self.url.split("/")
        if (
            len(parts) < 5
            or (self.domain_config["domain"] not in self.url)
            or parts[-2] != "user"
        ):
            self.log.emit(
                translate("log_error", translate("invalid_url_format_link", self.url)),
                "ERROR",
            )
            self.result.emit(False)
            return

        max_retries = self.settings.api_request_max_retries
        retry_delay = 2

        for attempt in range(1, max_retries + 1):
            if not self.is_running:
                return  # cancelled: no verdict to report
            try:
                # Use fallback validation with robust headers
                fallback_headers = {
                    "User-Agent": get_user_agent(),
                    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
                    "Accept-Language": accept_language,
                    "Connection": "keep-alive",
                    "Upgrade-Insecure-Requests": "1",
                    "Cache-Control": "max-age=0",
                    "Referer": self.domain_config["referer"],
                }

                direct_response = polite_get(
                    get_session(self.settings.settings_tab),
                    self.url,
                    is_running=lambda: self.is_running,
                    on_rate_limited=rate_limit_reporter(self.log.emit),
                    headers=fallback_headers,
                    timeout=10,
                )
                domain_check = self.domain_config["domain"].split(".")[
                    0
                ]  # 'kemono' or 'coomer'
                if (
                    direct_response.status_code == 200
                    and domain_check in direct_response.text.lower()
                ):
                    self.log.emit(
                        translate(
                            "log_info",
                            translate("successfully_validated_url", self.url),
                        ),
                        "INFO",
                    )
                    self.result.emit(True)
                    return

                if is_rate_limited(direct_response):
                    # polite_get already waited and retried; more attempts
                    # would only prolong the limit.
                    self.log.emit(
                        translate("log_error", rate_limit_gave_up(self.url, self.url)),
                        "ERROR",
                    )
                    break

                if attempt < max_retries:
                    self.log.emit(
                        translate(
                            "log_warning",
                            translate(
                                "validation_attempt_failed", attempt, retry_delay
                            ),
                        ),
                        "WARNING",
                    )
                    time.sleep(retry_delay)
                    retry_delay *= 2  # Exponential backoff

            except requests.RequestException as e:
                if isinstance(e, RequestCancelled):
                    return  # cancelled: no verdict to report
                if attempt < max_retries:

                    self.log.emit(
                        translate(
                            "log_warning",
                            translate("network_error_attempt", attempt, str(e)),
                        ),
                        "WARNING",
                    )
                    time.sleep(retry_delay)
                    retry_delay *= 2
                else:
                    self.log.emit(
                        translate(
                            "log_error",
                            translate(
                                "failed_to_validate", self.url, max_retries, str(e)
                            ),
                        ),
                        "ERROR",
                    )

        self.result.emit(False)


class CheckboxToggleThread(QThread):
    finished = pyqtSignal(dict, list)
    log = pyqtSignal(str, str)

    def __init__(self, visible_posts, checked_urls, check_all_state):
        super().__init__()
        self.visible_posts = (
            visible_posts  # Use visible posts instead of all_detected_posts
        )
        self.checked_urls = checked_urls.copy()
        self.check_all_state = check_all_state
        self.is_running = True

    def stop(self):
        self.is_running = False

    def run(self):
        if not self.is_running:
            return
        is_checked = self.check_all_state == 2  # Qt.CheckState.Checked
        new_state = Qt.CheckState.Checked if is_checked else Qt.CheckState.Unchecked

        # Only update checked_urls for posts that are currently visible
        affected_post_ids = set()
        for post_title, (post_id, _) in self.visible_posts:
            self.checked_urls[post_id] = new_state == Qt.CheckState.Checked
            affected_post_ids.add(post_id)

        # Update posts_to_download based on all checked posts, not just visible ones
        posts_to_download = [
            post_id for post_id, checked in self.checked_urls.items() if checked
        ]
        self.log.emit(
            translate(
                "log_debug",
                translate(
                    "checkbox_toggle_completed",
                    is_checked,
                    len(affected_post_ids),
                    len(posts_to_download),
                ),
            ),
            "DEBUG",
        )
        self.finished.emit(self.checked_urls, posts_to_download)


class LogsWindow(LogsWindowBase):
    """Full logs window for the Creator tab; mirrors ``creator_console``."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._parent = parent
        self.refresh_now()

    def _console(self):
        return getattr(self._parent, "creator_console", None)

    # The Creator tab's name for update_logs.
    def update_logs_content(self):
        """Schedule a batched update instead of updating immediately"""
        self.update_logs()

    def download_logs(self):
        """Download logs as a txt file"""
        from datetime import datetime

        from PyQt6.QtWidgets import QFileDialog

        # Get plain text content (without HTML formatting)
        logs_content = self.logs_display.toPlainText()

        if not logs_content.strip():
            return

        # Default filename with timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        default_filename = f"kemono_logs_{timestamp}.txt"

        # Open file dialog
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            self.windowTitle(),
            default_filename,
            "Text Files (*.txt);;All Files (*)",
        )

        if file_path:
            try:
                with open(file_path, "w", encoding="utf-8") as f:
                    f.write(logs_content)
                if self._parent and hasattr(self._parent, "append_log_to_console"):
                    self._parent.append_log_to_console(
                        translate("logs_saved_to", file_path), "INFO"
                    )
            except Exception as e:
                if self._parent and hasattr(self._parent, "append_log_to_console"):
                    self._parent.append_log_to_console(
                        translate("failed_to_save_logs", str(e)), "ERROR"
                    )


class CreatorDownloaderTab(QWidget):
    def __init__(self, parent):
        super().__init__()
        self._parent = parent
        self.posts_to_download = []
        self.post_url_map = {}
        self.all_detected_posts = []
        self.creator_queue = []
        self.downloading = False
        self.current_preview_url = None
        self.previous_selected_widget = None
        self.cache_dir = self._parent.cache_folder if self._parent else ""
        self.other_files_dir = self._parent.other_files_folder if self._parent else ""
        self.current_creator_url = None
        self.all_files_map = {}
        self.checked_urls = {}
        self.current_file_index = -1
        self.active_threads = []
        self.completed_posts = set()
        self.total_posts_to_download = 0
        self.total_files_to_download = 0
        self.completed_files = set()
        self.completed_file_paths = set()
        self.failed_files = {}  # Map file_url to error message
        # Failed files the media server doesn't have, across the run.
        self.unavailable_files = set()
        # Files downloaded across the run (completed_files is per creator).
        self._run_downloaded = 0
        self.preview_only_notice = PreviewOnlyNotice(self)
        self.missing_files_notice = MissingFilesNotice(self)
        # Locks for thread-safe access to shared data structures
        self.completed_files_lock = threading.Lock()
        self.failed_files_lock = threading.Lock()
        self.validation_thread = None
        self.post_detection_thread = None
        self.post_population_thread = None
        self.filter_thread = None
        self.file_preparation_thread = None
        self.checkbox_toggle_thread = None
        self._cancellation_thread = None
        self.post_titles_map = {}
        self.post_dates_map = {}
        self.post_widget_cache = (
            {}
        )  # Maps post_title -> (item, widget) for O(1) lookups
        # Pagination variables
        self.posts_per_page = 200  # Number of posts to show per page
        self.current_page = 1
        self.total_pages = 1
        self.filtered_posts = []  # Cache of filtered posts for pagination
        self.fast_mode = False
        self._fast_mode_downloading = False
        self._fast_mode_pending_urls: list[str] = []
        os.makedirs(self.cache_dir, exist_ok=True)
        os.makedirs(self.other_files_dir, exist_ok=True)
        self.setup_ui()
        if self._parent and hasattr(self._parent, "settings_tab"):
            self._parent.settings_tab.settings_applied.connect(self.refresh_ui)
            self._parent.settings_tab.language_changed.connect(self.update_ui_text)

    def _create_thread_settings(self):
        """Create a ThreadSettings object with current settings values"""
        if not (self._parent and hasattr(self._parent, "settings_tab")):
            # Return defaults when parent settings are not available
            return ThreadSettings(1, 1, 1, 1, 1, settings_tab=None)

        return ThreadSettings(
            creator_posts_max_attempts=self._parent.settings_tab.get_creator_posts_max_attempts(),
            post_data_max_retries=self._parent.settings_tab.get_post_data_max_retries(),
            file_download_max_retries=self._parent.settings_tab.get_file_download_max_retries(),
            api_request_max_retries=self._parent.settings_tab.get_api_request_max_retries(),
            simultaneous_downloads=self._parent.settings_tab.get_simultaneous_downloads(),
            settings_tab=self._parent.settings_tab,
            save_preview_images=save_preview_images_enabled(self._parent.settings_tab),
        )

    def setup_ui(self):
        layout = QHBoxLayout(self)

        # Left widget
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)

        # Creator URL input layout
        creator_url_layout = QHBoxLayout()
        self.creator_url_input = QLineEdit()
        creator_url_layout.addWidget(self.creator_url_input)

        self.creator_add_to_queue_btn = QPushButton(
            qta.icon("fa5s.plus", color="white"), ""
        )
        self.creator_add_to_queue_btn.clicked.connect(self.add_creator_to_queue)
        creator_url_layout.addWidget(self.creator_add_to_queue_btn)

        self.creator_add_from_file_btn = QPushButton(
            qta.icon("fa5s.file-import", color="white"), ""
        )
        self.creator_add_from_file_btn.clicked.connect(self.add_creators_from_file)
        self.creator_bookmark_btn = QPushButton(
            qta.icon("fa5s.star", color="white"), ""
        )
        self.creator_bookmark_btn.clicked.connect(self.bookmark_current_link)
        self.creator_bookmark_btn.setToolTip(translate("bookmark_button_tooltip"))
        self.creator_add_from_file_btn.setToolTip(translate("add_links_from_file"))
        creator_url_layout.addWidget(self.creator_add_from_file_btn)
        creator_url_layout.addWidget(self.creator_bookmark_btn)
        left_layout.addLayout(creator_url_layout)

        # Multi-URL input area
        self.creator_multi_url_input = QTextEdit()
        self.creator_multi_url_input.setPlaceholderText(
            translate("multi_url_placeholder_creator")
        )
        self.creator_multi_url_input.setFixedHeight(80)
        self.creator_multi_url_input.setVisible(False)
        left_layout.addWidget(self.creator_multi_url_input)

        self.creator_multi_url_add_btn = QPushButton(
            qta.icon("fa5s.layer-group", color="white"), ""
        )
        self.creator_multi_url_add_btn.clicked.connect(
            self.add_multiple_creators_to_queue
        )
        self.creator_multi_url_add_btn.setVisible(False)
        left_layout.addWidget(self.creator_multi_url_add_btn)

        # Creator Queue Group
        self.creator_queue_group = QGroupBox()
        creator_queue_layout = QVBoxLayout()
        self.creator_queue_list = QListWidget()
        self.creator_queue_list.setFixedHeight(100)
        creator_queue_layout.addWidget(self.creator_queue_list)
        self.creator_queue_group.setLayout(
            with_note(creator_queue_layout, "note_creator_queue")
        )
        left_layout.addWidget(self.creator_queue_group)

        # Download Options Group
        self.creator_options_group = QGroupBox()
        creator_options_layout = QVBoxLayout()

        creator_categories_layout = QHBoxLayout()
        self.creator_main_check = QCheckBox()
        self.creator_main_check.setChecked(True)
        creator_categories_layout.addWidget(self.creator_main_check)
        self.creator_attachments_check = QCheckBox()
        self.creator_attachments_check.setChecked(True)
        creator_categories_layout.addWidget(self.creator_attachments_check)
        self.creator_content_check = QCheckBox()
        self.creator_content_check.setChecked(True)
        creator_categories_layout.addWidget(self.creator_content_check)
        creator_categories_layout.addStretch()
        creator_options_layout.addLayout(creator_categories_layout)

        # Fast Mode row: icon checkbox + info button
        creator_fast_mode_layout = QHBoxLayout()
        creator_fast_mode_layout.setContentsMargins(0, 0, 0, 0)
        self.creator_fast_mode_check = QCheckBox()
        self.creator_fast_mode_check.setChecked(False)
        self.creator_fast_mode_check.setIcon(qta.icon("fa5s.bolt", color="#FFD700"))
        set_role(self.creator_fast_mode_check, "heading")
        self.creator_fast_mode_check.stateChanged.connect(self.toggle_fast_mode)
        creator_fast_mode_layout.addWidget(self.creator_fast_mode_check)

        self.creator_fast_mode_info_btn = QPushButton(
            qta.icon("fa5s.info-circle", color="#A0C0FF"), ""
        )
        self.creator_fast_mode_info_btn.setFixedSize(26, 26)
        set_role(self.creator_fast_mode_info_btn, "icon")
        self.creator_fast_mode_info_btn.setToolTip(translate("fast_mode_info_title"))
        self.creator_fast_mode_info_btn.clicked.connect(self.show_fast_mode_info)
        creator_fast_mode_layout.addWidget(self.creator_fast_mode_info_btn)
        creator_fast_mode_layout.addStretch()
        creator_options_layout.addLayout(creator_fast_mode_layout)

        # Auto rename checkbox
        self.creator_auto_rename_check = QCheckBox()
        self.creator_auto_rename_check.setChecked(True)  # Default to enabled
        creator_options_layout.addWidget(self.creator_auto_rename_check)

        # Download text checkbox
        self.creator_download_text_check = QCheckBox(translate("download_text"))
        self.creator_download_text_check.setChecked(True)
        creator_options_layout.addWidget(self.creator_download_text_check)

        self.creator_ext_group = QGroupBox()
        creator_ext_layout = QGridLayout()
        creator_ext_layout.setHorizontalSpacing(20)
        creator_ext_layout.setVerticalSpacing(10)
        self.creator_ext_checks = {
            ".jpg": QCheckBox("JPG/JPEG"),
            ".png": QCheckBox("PNG"),
            ".zip": QCheckBox("ZIP"),
            ".mp4": QCheckBox("MP4"),
            ".gif": QCheckBox("GIF"),
            ".pdf": QCheckBox("PDF"),
            ".7z": QCheckBox("7Z"),
            ".mp3": QCheckBox("MP3"),
            ".wav": QCheckBox("WAV"),
            ".flac": QCheckBox("FLAC"),
            ".var": QCheckBox("VAR"),
            ".rar": QCheckBox("RAR"),
            ".mov": QCheckBox("MOV"),
            ".docx": QCheckBox("DOCX"),
            ".psd": QCheckBox("PSD"),
            ".clip": QCheckBox("CLIP"),
            ".jpe": QCheckBox("JPE"),
            ".webp": QCheckBox("WEBP"),
        }
        for i, (ext, check) in enumerate(self.creator_ext_checks.items()):
            check.setChecked(True)
            check.stateChanged.connect(self.filter_items)
            creator_ext_layout.addWidget(check, i // 5, i % 5)
        self.creator_ext_group.setLayout(creator_ext_layout)
        creator_options_layout.addWidget(self.creator_ext_group)
        self.creator_options_group.setLayout(
            with_note(creator_options_layout, "note_creator_options")
        )
        left_layout.addWidget(self.creator_options_group)

        # Progress layout
        creator_progress_layout = QVBoxLayout()
        self.creator_file_progress_label = QLabel()
        creator_progress_layout.addWidget(self.creator_file_progress_label)
        self.creator_file_progress = SmoothProgressBar()
        self.creator_file_progress.setRange(0, 100)
        creator_progress_layout.addWidget(self.creator_file_progress)
        self.creator_overall_progress_label = QLabel()
        creator_progress_layout.addWidget(self.creator_overall_progress_label)
        self.creator_overall_progress = SmoothProgressBar()
        self.creator_overall_progress.setRange(0, 100)
        creator_progress_layout.addWidget(self.creator_overall_progress)
        left_layout.addLayout(creator_progress_layout)

        # Console
        self.creator_console = QTextEdit()
        self.creator_console.setReadOnly(True)
        set_role(self.creator_console, "console")
        left_layout.addWidget(self.creator_console)

        # Buttons layout
        creator_btn_layout = QHBoxLayout()
        self.creator_download_btn = QPushButton(
            qta.icon("fa5s.download", color="white"), ""
        )
        self.creator_download_btn.clicked.connect(self.start_creator_download)
        set_role(self.creator_download_btn, "primary")
        creator_btn_layout.addWidget(self.creator_download_btn)
        self.creator_cancel_btn = QPushButton(qta.icon("fa5s.times", color="white"), "")
        self.creator_cancel_btn.clicked.connect(self.cancel_creator_download)
        set_role(self.creator_cancel_btn, "danger")
        self.creator_cancel_btn.setEnabled(False)
        creator_btn_layout.addWidget(self.creator_cancel_btn)

        self.creator_expand_logs_btn = QPushButton(
            qta.icon("fa5s.expand", color="white"), ""
        )
        self.creator_expand_logs_btn.clicked.connect(self.expand_logs)
        self.creator_expand_logs_btn.setToolTip(translate("expand_logs"))
        creator_btn_layout.addWidget(self.creator_expand_logs_btn)

        left_layout.addLayout(creator_btn_layout)

        left_layout.addStretch()

        # Wrap the left panel in a scroll area so it remains usable
        # on lower screen resolutions without overlapping.
        left_scroll = QScrollArea()
        left_scroll.setWidget(left_widget)
        left_scroll.setWidgetResizable(True)
        left_scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        left_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        layout.addWidget(left_scroll, stretch=2)

        # Right widget
        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)

        # Posts to Download Group
        self.post_list_group = QGroupBox()
        post_list_layout = QVBoxLayout()

        self.creator_search_input = QLineEdit()
        self.creator_search_input.textChanged.connect(self.filter_items)
        post_list_layout.addWidget(self.creator_search_input)

        # Publish-date range filter. Posts outside the inclusive range are
        # dropped while the creator's post list is detected, so every download
        # path (normal selection, check-all and fast mode) honours it.
        date_range_layout = QHBoxLayout()
        date_range_layout.setContentsMargins(0, 0, 0, 0)
        self.creator_date_filter_check = QCheckBox()
        self.creator_date_filter_check.setChecked(False)
        date_range_layout.addWidget(self.creator_date_filter_check)

        self.creator_date_start = QDateEdit()
        self.creator_date_start.setCalendarPopup(True)
        self.creator_date_start.setDisplayFormat("yyyy-MM-dd")
        self.creator_date_start.setDate(QDate.currentDate().addMonths(-1))
        date_range_layout.addWidget(self.creator_date_start)

        self.creator_date_separator = QLabel("→")
        date_range_layout.addWidget(self.creator_date_separator)

        self.creator_date_end = QDateEdit()
        self.creator_date_end.setCalendarPopup(True)
        self.creator_date_end.setDisplayFormat("yyyy-MM-dd")
        self.creator_date_end.setDate(QDate.currentDate())
        date_range_layout.addWidget(self.creator_date_end)

        self.creator_date_apply_btn = QPushButton(
            qta.icon("fa5s.filter", color="white"), ""
        )
        self.creator_date_apply_btn.clicked.connect(self.apply_date_filter)
        set_role(self.creator_date_apply_btn, "icon")
        self.creator_date_apply_btn.setFixedSize(30, 30)
        date_range_layout.addWidget(self.creator_date_apply_btn)
        date_range_layout.addStretch()
        post_list_layout.addLayout(date_range_layout)

        checkbox_layout = QHBoxLayout()
        self.creator_check_all = QCheckBox()
        self.creator_check_all.setChecked(False)
        self.creator_check_all.stateChanged.connect(self.toggle_check_all)
        checkbox_layout.addWidget(self.creator_check_all)

        self.creator_check_all_all = QCheckBox()
        self.creator_check_all_all.setChecked(False)
        self.creator_check_all_all.stateChanged.connect(self.toggle_check_all_all)
        checkbox_layout.addWidget(self.creator_check_all_all)

        post_list_layout.addLayout(checkbox_layout)

        self.creator_post_list = QListWidget()
        self.creator_post_list.setSelectionMode(
            QAbstractItemView.SelectionMode.ExtendedSelection
        )
        self.creator_post_list.itemSelectionChanged.connect(self.on_selection_changed)
        self.creator_post_list.currentItemChanged.connect(
            self.update_current_preview_url
        )
        post_list_layout.addWidget(self.creator_post_list)

        bottom_layout = QHBoxLayout()
        self.creator_post_count_label = QLabel()
        bottom_layout.addWidget(self.creator_post_count_label)

        # Pagination controls
        self.page_label = QLabel()
        bottom_layout.addStretch()
        bottom_layout.addWidget(self.page_label)

        self.prev_page_btn = QPushButton(
            qta.icon("fa5s.chevron-left", color="white"), ""
        )
        set_role(self.prev_page_btn, "icon")
        self.prev_page_btn.setFixedSize(30, 30)
        self.prev_page_btn.clicked.connect(self.prev_page)
        self.prev_page_btn.setEnabled(False)
        bottom_layout.addWidget(self.prev_page_btn)

        self.next_page_btn = QPushButton(
            qta.icon("fa5s.chevron-right", color="white"), ""
        )
        set_role(self.next_page_btn, "icon")
        self.next_page_btn.setFixedSize(30, 30)
        self.next_page_btn.clicked.connect(self.next_page)
        self.next_page_btn.setEnabled(False)
        bottom_layout.addWidget(self.next_page_btn)

        bottom_layout.addStretch()
        self.creator_view_button = QPushButton(qta.icon("fa5s.eye", color="white"), "")
        set_role(self.creator_view_button, "icon")
        self.creator_view_button.setFixedSize(30, 30)
        self.creator_view_button.clicked.connect(self.view_current_item)
        self.creator_view_button.setEnabled(False)
        bottom_layout.addWidget(self.creator_view_button)

        post_list_layout.addLayout(bottom_layout)
        self.post_list_group.setLayout(
            with_note(post_list_layout, "note_creator_posts")
        )
        right_layout.addWidget(self.post_list_group)

        # Background task indicators
        self.background_task_label = QLabel()
        right_layout.addWidget(self.background_task_label)

        self.background_task_progress = QProgressBar()
        self.background_task_progress.setRange(0, 100)
        self.background_task_progress.setValue(0)
        right_layout.addWidget(self.background_task_progress)

        right_layout.addStretch()
        layout.addWidget(right_widget, stretch=1)

        # Initial text update
        # Tooltips, for when a section's note isn't enough.
        tip(self.creator_url_input, "tip_creator_url")
        tip(self.creator_add_to_queue_btn, "tip_add_to_queue")
        tip(self.creator_multi_url_input, "tip_multi_url")
        tip(self.creator_multi_url_add_btn, "tip_add_all_to_queue")
        tip(self.creator_main_check, "tip_main_file")
        tip(self.creator_attachments_check, "tip_attachments")
        tip(self.creator_content_check, "tip_content_images")
        tip(self.creator_fast_mode_check, "tip_fast_mode")
        tip(self.creator_auto_rename_check, "tip_auto_rename")
        tip(self.creator_download_text_check, "tip_download_text")
        tips(self.creator_ext_checks.values(), "tip_file_extension")
        tip(self.creator_search_input, "tip_search_posts")
        tip(self.creator_date_filter_check, "tip_date_range_filter")
        tip(self.creator_date_start, "tip_date_range_start")
        tip(self.creator_date_end, "tip_date_range_end")
        tip(self.creator_date_apply_btn, "tip_date_range_apply")
        tip(self.creator_check_all, "tip_check_all_page")
        tip(self.creator_check_all_all, "tip_check_all_all")
        tip(self.prev_page_btn, "tip_prev_page")
        tip(self.next_page_btn, "tip_next_page")
        tip(self.creator_view_button, "tip_preview_post")
        tip(self.creator_download_btn, "tip_download_start")
        tip(self.creator_cancel_btn, "tip_cancel")
        self.update_ui_text()

    def update_ui_text(self):
        retranslate_notes(self)
        self.creator_url_input.setPlaceholderText(translate("enter_creator_url"))
        self.creator_add_to_queue_btn.setText(translate("add_to_queue"))
        self.creator_add_from_file_btn.setToolTip(translate("add_links_from_file"))
        self.creator_add_from_file_btn.setText(translate("add_links_from_file_title"))
        self.creator_bookmark_btn.setToolTip(translate("bookmark_button_tooltip"))

        self.creator_queue_group.setTitle(translate("creator_queue"))
        self.creator_options_group.setTitle(translate("download_options"))
        self.creator_ext_group.setTitle(translate("file_extensions"))
        self.post_list_group.setTitle(translate("posts_to_download"))

        self.creator_main_check.setText(translate("main_file"))
        self.creator_attachments_check.setText(translate("attachments"))
        self.creator_content_check.setText(translate("content_images"))
        self.creator_check_all.setText(translate("check_all"))
        self.creator_check_all_all.setText(translate("check_all_all"))
        self.creator_auto_rename_check.setText(translate("auto_rename"))
        self.creator_fast_mode_check.setText(translate("fast_mode"))
        self.creator_fast_mode_info_btn.setToolTip(translate("fast_mode_info_title"))
        self.creator_multi_url_input.setPlaceholderText(
            translate("multi_url_placeholder_creator")
        )
        self.creator_multi_url_add_btn.setText(translate("add_all_to_queue"))

        self.creator_file_progress_label.setText(translate("file_progress", 0))
        self.creator_overall_progress_label.setText(
            translate("overall_progress", 0, 0, 0, 0)
        )
        self.creator_post_count_label.setText(translate("posts_count", 0))
        self.background_task_label.setText(translate("idle"))

        self.creator_download_btn.setText(translate("download"))
        self.creator_cancel_btn.setText(translate("cancel"))
        self.creator_expand_logs_btn.setText(translate("expand_logs"))
        self.creator_expand_logs_btn.setToolTip(translate("expand_logs"))

        self.creator_search_input.setPlaceholderText(translate("search_posts"))
        self.creator_date_filter_check.setText(translate("date_range_filter"))
        self.creator_date_apply_btn.setToolTip(translate("tip_date_range_apply"))

        self.update_creator_queue_list()

    def update_progress_bar_style(self):
        set_progress_state(self.creator_file_progress, None)
        set_progress_state(self.creator_overall_progress, None)
        set_progress_state(self.background_task_progress, None)

    def refresh_ui(self):
        self.update_progress_bar_style()
        if not self.downloading:
            self.creator_file_progress.setValue(0)
            self.creator_file_progress_label.setText(translate("file_progress", 0))
            self.creator_overall_progress.setValue(0)
            self.creator_overall_progress_label.setText(
                translate("overall_progress", 0, 0, 0, 0)
            )
            self.current_file_index = -1
            self.completed_posts.clear()
            self.completed_files.clear()
            self.total_files_to_download = 0
            self.background_task_progress.setRange(0, 100)
            self.background_task_progress.setValue(0)
            self.background_task_label.setText(translate("idle"))

    def show_fast_mode_info(self):
        """Show a dialog explaining what Fast Mode does."""
        QMessageBox.information(
            self,
            translate("fast_mode_info_title"),
            translate("fast_mode_info_text"),
        )

    def toggle_fast_mode(self, state):
        """Toggle fast mode on/off. When on, disables manual options and enables auto-queue processing."""
        self.fast_mode = state == 2  # Qt.CheckState.Checked
        # Disable manual option controls when fast mode is on
        self.creator_main_check.setEnabled(not self.fast_mode)
        self.creator_attachments_check.setEnabled(not self.fast_mode)
        self.creator_content_check.setEnabled(not self.fast_mode)
        self.creator_auto_rename_check.setEnabled(not self.fast_mode)
        self.creator_download_text_check.setEnabled(not self.fast_mode)
        self.creator_check_all.setEnabled(not self.fast_mode)
        self.creator_check_all_all.setEnabled(not self.fast_mode)

        # Show/hide multi-URL batch input
        self.creator_multi_url_input.setVisible(self.fast_mode)
        self.creator_multi_url_add_btn.setVisible(self.fast_mode)

        if self.fast_mode:
            # Force check-all on
            self.creator_check_all.setChecked(True)
            self.creator_check_all_all.setChecked(True)
            self.append_log_to_console(
                translate("log_info", translate("fast_mode_enabled")), "INFO"
            )
        else:
            self.append_log_to_console(
                translate("log_info", translate("fast_mode_disabled")), "INFO"
            )

    def add_multiple_creators_to_queue(self):
        """Add multiple creator URLs from the multi-URL text area to the queue at once."""
        text = self.creator_multi_url_input.toPlainText().strip()
        if not text:
            self.append_log_to_console(
                translate("log_error", translate("no_url_entered")), "ERROR"
            )
            return

        lines = text.split("\n")
        added_count = 0
        skipped_count = 0
        invalid_count = 0

        for line in lines:
            url = line.strip()
            if not url:
                continue
            normalized_url = url.rstrip("/")

            # Validate URL format (same rules as ValidationThread)
            parts = normalized_url.split("/")
            domain_config = get_domain_config(normalized_url)
            if (
                len(parts) < 5
                or domain_config["domain"] not in normalized_url
                or parts[-2] != "user"
            ):
                invalid_count += 1
                self.append_log_to_console(
                    translate(
                        "log_warning",
                        translate("invalid_creator_url", url),
                    ),
                    "WARNING",
                )
                continue

            if any(
                item[0].rstrip("/") == normalized_url for item in self.creator_queue
            ):
                skipped_count += 1
                continue
            self.creator_queue.append((url, False))
            added_count += 1

        if added_count > 0:
            self.update_creator_queue_list()
            self.creator_multi_url_input.clear()

        summary = translate("bulk_add_summary", added_count, skipped_count)
        if invalid_count:
            summary += f" ({invalid_count} invalid)"
        self.append_log_to_console(translate("log_info", summary), "INFO")

    def _record_download(self, thread, cancelled=False):
        """Add a finished or cancelled creator download to the History tab."""
        store = getattr(self._parent, "history_store", None)
        if not isinstance(store, HistoryStore) or getattr(
            thread, "_history_recorded", False
        ):
            return
        thread._history_recorded = True
        total = len(thread.files_to_download)
        done = sum(
            1 for url in thread.files_to_download if url in thread.completed_files
        )
        posts_done = sum(
            1
            for files in thread.post_files_map.values()
            if files and all(url in thread.completed_files for url in files)
        )
        url = getattr(thread, "source_url", "") or (
            f"{thread.domain_config['base_url']}/{thread.service}"
            f"/user/{thread.creator_id}"
        )
        name = thread.creator_name
        store.record(
            HistoryEntry(
                kind=KIND_CREATOR,
                url=url,
                title=name or thread.creator_id,
                service=thread.service,
                creator=name or thread.creator_id,
                # Same folder name CreatorDownloadThread.run creates; unknown
                # when the run was cancelled before the profile was fetched.
                folder=(
                    os.path.join(thread.download_folder, f"{thread.creator_id}_{name}")
                    if name
                    else ""
                ),
                files_total=total,
                files_done=done,
                files_failed=len(thread.failed_files),
                files_preview_only=len(
                    getattr(thread, "preview_only_files", None) or ()
                ),
                files_missing=len(getattr(thread, "unavailable_files", None) or ()),
                posts_total=len(thread.selected_posts),
                posts_done=posts_done,
                status=download_status(total, done, cancelled or not thread.is_running),
                started_at=getattr(thread, "started_at", None),
            )
        )

    def _is_fetching(self):
        thread = getattr(self, "post_detection_thread", None)
        return thread is not None and thread.isRunning()

    def enqueue_from_library(self, url):
        """Queue a creator link chosen in the History tab; returns a QUEUE_* code.

        History and favorites links are already known to be well-formed, so
        they skip the validation request the input box makes.
        """
        if self.downloading or self._is_fetching():
            return QUEUE_BUSY
        url = normalize_link(url)
        if link_kind(url) != KIND_CREATOR:
            return QUEUE_INVALID
        if any(queued.rstrip("/") == url for queued, _ in self.creator_queue):
            return QUEUE_DUPLICATE
        self.creator_queue.append((url, False))
        self.update_creator_queue_list()
        self.append_log_to_console(
            translate("log_info", translate("added_creator_url", url)), "INFO"
        )
        return QUEUE_ADDED

    def bookmark_current_link(self):
        """Save the link in the box, or the creator being viewed, to Favorites."""
        url = self.creator_url_input.text().strip() or (self.current_creator_url or "")
        store = getattr(self._parent, "history_store", None)
        if not url:
            self.append_log_to_console(
                translate("log_warning", translate("bookmark_no_link")), "WARNING"
            )
            return
        if not isinstance(store, HistoryStore):
            return
        if store.add_favorite(url):
            self.append_log_to_console(
                translate("log_info", translate("favorites_added", url)), "INFO"
            )
        elif store.is_favorite(url):
            self.append_log_to_console(
                translate("log_warning", translate("favorites_already", url)),
                "WARNING",
            )
        else:
            self.append_log_to_console(
                translate("log_error", translate("library_invalid_link", url)), "ERROR"
            )

    def add_creator_to_queue(self):
        url = self.creator_url_input.text().strip()
        if not url:
            self.append_log_to_console(
                translate("log_error", translate("no_url_entered")), "ERROR"
            )
            return
        normalized_url = url.rstrip("/")
        if any(item[0].rstrip("/") == normalized_url for item in self.creator_queue):
            self.append_log_to_console(
                translate("log_warning", translate("url_already_in_queue")), "WARNING"
            )
            return
        if (
            hasattr(self, "validation_thread")
            and self.validation_thread is not None
            and self.validation_thread.isRunning()
        ):
            self.append_log_to_console(
                translate("log_warning", translate("validation_in_progress")), "WARNING"
            )
            return
        self.background_task_label.setText(translate("validating_url"))
        self.background_task_progress.setRange(0, 0)
        self.validation_thread = ValidationThread(url, self._create_thread_settings())
        self.validation_thread.result.connect(
            lambda valid: self.on_validation_finished(url, valid)
        )
        self.validation_thread.log.connect(self.append_log_to_console)
        self.validation_thread.finished.connect(self.cleanup_validation_thread)
        self.active_threads.append(self.validation_thread)
        self.validation_thread.start()

    def cleanup_validation_thread(self):
        """Clean up the validation thread after it finishes."""
        if self.validation_thread in self.active_threads:
            self.active_threads.remove(self.validation_thread)
        if self.validation_thread:
            _wait_for_thread_exit(self.validation_thread)
            self.validation_thread.deleteLater()
            self.validation_thread = None

    def on_validation_finished(self, url, valid):
        self.background_task_progress.setRange(0, 100)
        self.background_task_progress.setValue(0)
        self.background_task_label.setText(translate("idle"))
        if valid:
            self.creator_queue.append((url, False))
            self.update_creator_queue_list()
            self.creator_url_input.clear()
            self.append_log_to_console(
                translate("log_info", translate("added_creator_url", url)), "INFO"
            )
        else:
            self.append_log_to_console(
                translate("log_error", translate("invalid_creator_url", url)), "ERROR"
            )

    def create_view_handler(self, url, checked):
        def handler():
            self.check_creator_from_queue(url)

        return handler

    def create_remove_handler(self, url):
        def handler():
            reply = QMessageBox.question(
                self,
                translate("confirm_removal"),
                translate("confirm_removal_message", url),
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            )
            if reply == QMessageBox.StandardButton.Yes:
                found = False
                for i, (queue_url, _) in enumerate(self.creator_queue):
                    if queue_url == url:
                        del self.creator_queue[i]
                        found = True
                        break
                if found:
                    self.update_creator_queue_list()
                    self.append_log_to_console(
                        translate("log_info", translate("link_removed", url)), "INFO"
                    )
                    if not any(c for _, c in self.creator_queue):
                        self.creator_post_list.clear()
                        self.post_widget_cache.clear()
                        self.all_detected_posts = []
                        self.posts_to_download = []
                        self.post_url_map = {}
                        self.checked_urls = {}
                        self.all_files_map = {}
                        self.current_creator_url = None
                        self.previous_selected_widget = None
                        self.update_checked_posts()
                        self.filter_items()
                else:
                    self.append_log_to_console(
                        translate("log_warning", translate("url_not_found", url)),
                        "WARNING",
                    )

        return handler

    def update_creator_queue_list(self):
        self.creator_queue_list.clear()
        for url, checked in self.creator_queue:
            item = QListWidgetItem()
            widget = QWidget()
            layout = QHBoxLayout()
            layout.setContentsMargins(0, 0, 0, 0)
            layout.setSpacing(5)

            view_button = QPushButton(qta.icon("fa5s.eye", color="white"), "")
            set_role(view_button, "icon")
            view_button.setFixedSize(30, 30)
            view_button.clicked.connect(self.create_view_handler(url, checked))
            tip(view_button, "tip_queue_view")
            layout.addWidget(view_button)

            label = QLabel(url)
            label.setAlignment(
                Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
            )
            layout.addWidget(label, stretch=1)

            remove_button = QPushButton(qta.icon("fa5s.times", color="white"), "")
            set_role(remove_button, "icon")
            remove_button.setFixedSize(30, 30)
            remove_button.clicked.connect(self.create_remove_handler(url))
            tip(remove_button, "tip_queue_remove")
            layout.addWidget(remove_button)

            widget.setLayout(layout)
            item.setSizeHint(widget.sizeHint())
            self.creator_queue_list.addItem(item)
            self.creator_queue_list.setItemWidget(item, widget)
            setattr(widget, "view_button", view_button)
            setattr(widget, "label", label)
            setattr(widget, "remove_button", remove_button)

    def get_date_range(self):
        """Return the active inclusive publish-date range, or None."""
        if not getattr(self, "creator_date_filter_check", None):
            return None
        if not self.creator_date_filter_check.isChecked():
            return None
        start = self.creator_date_start.date().toPyDate()
        end = self.creator_date_end.date().toPyDate()
        if start > end:
            return None
        return start, end

    def apply_date_filter(self):
        """Re-fetch the current creator with the chosen date range."""
        if not getattr(self, "creator_date_filter_check", None):
            return
        if self.creator_date_filter_check.isChecked():
            start = self.creator_date_start.date().toPyDate()
            end = self.creator_date_end.date().toPyDate()
            if start > end:
                self.append_log_to_console(
                    translate("log_error", translate("date_range_invalid")), "ERROR"
                )
                return
            self.append_log_to_console(
                translate(
                    "log_info",
                    translate(
                        "date_range_applied", start.isoformat(), end.isoformat()
                    ),
                ),
                "INFO",
            )
        else:
            self.append_log_to_console(
                translate("log_info", translate("date_range_disabled")), "INFO"
            )

        if self.current_creator_url:
            self.check_creator_from_queue(self.current_creator_url)
        else:
            self.append_log_to_console(
                translate("log_info", translate("date_range_ready")), "INFO"
            )

    def check_creator_from_queue(self, url):
        if not isinstance(url, str):
            self.append_log_to_console(
                translate("log_error", translate("invalid_url_type", type(url))),
                "ERROR",
            )
            return
        self.append_log_to_console(
            translate("log_info", translate("viewing_creator", url)), "INFO"
        )

        self.current_creator_url = url
        self.checked_urls.clear()
        self.posts_to_download = []
        self.filtered_posts = []  # Clear filtered posts cache
        self.all_detected_posts = []  # Clear previous creator's posts
        self.post_url_map = {}  # Clear previous creator's post URL mapping
        self.current_page = 1  # Reset pagination
        self.total_pages = 1

        self.creator_post_list.clear()
        self.post_widget_cache.clear()
        self.previous_selected_widget = None
        self.update_pagination_controls()  # Reset pagination UI

        # Reset queue status to allow refetching
        for i, (queue_url, _) in enumerate(self.creator_queue):
            if queue_url == url:
                self.creator_queue[i] = (url, False)  # Mark as not processed
                self.update_creator_queue_list()
                break

        # Always attempt to fetch/refetch posts when viewing a creator
        # This allows users to refresh the post list even if already cached
        if (
            hasattr(self, "post_detection_thread")
            and self.post_detection_thread is not None
            and self.post_detection_thread.isRunning()
        ):
            self.append_log_to_console(
                translate("log_warning", translate("post_detection_in_progress")),
                "WARNING",
            )
            return
        self.background_task_label.setText(translate("detecting_posts"))
        self.background_task_progress.setRange(0, 0)

        # Disable UI elements during fetching
        self.set_fetching_ui_state(True)

        self.post_detection_thread = PostDetectionThread(
            url, self.post_titles_map, self._create_thread_settings()
        )
        # Set after construction so test doubles that only implement the
        # original three-argument constructor keep working.
        self.post_detection_thread.date_range = self.get_date_range()
        self.post_detection_thread.post_dates_map = self.post_dates_map
        self.post_detection_thread.finished.connect(self.on_post_detection_finished)
        self.post_detection_thread.posts_batch.connect(self.on_posts_batch_received)
        self.post_detection_thread.log.connect(self.append_log_to_console)
        self.post_detection_thread.error.connect(self.on_post_detection_error)
        self.post_detection_thread.finished.connect(self.cleanup_post_detection_thread)
        self.active_threads.append(self.post_detection_thread)
        self.post_detection_thread.start()

    def cleanup_post_detection_thread(self):
        """Clean up the post detection thread after it finishes."""
        if self.post_detection_thread in self.active_threads:
            self.active_threads.remove(self.post_detection_thread)
        _wait_for_thread_exit(self.post_detection_thread)
        self.post_detection_thread = None

    def on_post_detection_finished(self, detected_posts):
        # Only update if we haven't been receiving incremental batches
        if self.current_creator_url not in self.all_files_map:
            self.all_files_map[self.current_creator_url] = detected_posts
        # Ensure all_detected_posts is set (should already be set from batches)
        if not self.all_detected_posts:
            self.all_detected_posts = detected_posts
        self.start_population_thread(self.all_detected_posts)

    def on_posts_batch_received(self, batch_posts):
        """Handle incremental batch of posts received during detection"""
        # Append new posts to the existing list
        self.all_detected_posts.extend(batch_posts)

        # Update all_files_map incrementally
        if self.current_creator_url not in self.all_files_map:
            self.all_files_map[self.current_creator_url] = []
        self.all_files_map[self.current_creator_url].extend(batch_posts)

        # Update checked_urls for new posts
        for post_title, (post_id, thumbnail_url) in batch_posts:
            self.checked_urls[post_id] = False

        # Trigger incremental filtering to add new posts to UI
        self.filter_items_incremental(batch_posts)

    def filter_items_incremental(self, batch_posts):
        """Filter and add a batch of posts to the filtered cache incrementally"""
        search_text = self.creator_search_input.text().lower()
        filtered_batch = []

        for post_title, (post_id, thumbnail_url) in batch_posts:
            if not search_text or search_text in post_title.lower():
                is_checked = self.checked_urls.get(post_id, False)
                filtered_batch.append((post_title, post_id, thumbnail_url, is_checked))

        # Add to filtered posts cache
        self.filtered_posts.extend(filtered_batch)

        # Update pagination info
        self.total_pages = max(
            1,
            (len(self.filtered_posts) + self.posts_per_page - 1) // self.posts_per_page,
        )

        # If we're on the last page and there are more posts to show, add them to current page
        current_page_start = (self.current_page - 1) * self.posts_per_page
        current_page_end = min(
            current_page_start + self.posts_per_page, len(self.filtered_posts)
        )

        if (
            self.current_page == self.total_pages
            or len(self.filtered_posts) <= self.posts_per_page
        ):
            # Add new items to current page display
            start_idx = len(self.filtered_posts) - len(filtered_batch)
            for i in range(
                max(start_idx, current_page_start),
                min(len(self.filtered_posts), current_page_end),
            ):
                post_title, post_id, thumbnail_url, is_checked = self.filtered_posts[i]
                unique_title = f"{post_title} (ID: {post_id})"
                self.post_url_map[unique_title] = (post_id, thumbnail_url)
                self.add_list_item(unique_title, thumbnail_url, is_checked)

        self.update_pagination_controls()
        self.update_check_all_state()
        self.update_checked_posts()
        self.append_log_to_console(
            translate(
                "log_debug",
                translate("incremental_filtering_added_posts", len(filtered_batch)),
            ),
            "DEBUG",
        )

    def set_fetching_ui_state(self, is_fetching):
        """Enable/disable UI elements during fetching.

        When *disabling* (is_fetching=False) while a fast-mode batch
        download is in progress, the call is skipped so that the
        download-lock established by ``set_downloading_ui_state(True)``
        stays in effect.
        """
        if not is_fetching and self._fast_mode_downloading:
            # Keep everything locked — the download-state lock takes
            # precedence over the fetching-state unlock.
            return

        # Main action buttons
        self.creator_download_btn.setEnabled(not is_fetching)
        self.creator_cancel_btn.setEnabled(is_fetching)

        # Creator queue operations
        self.creator_url_input.setEnabled(not is_fetching)
        self.creator_add_to_queue_btn.setEnabled(not is_fetching)
        self.creator_add_from_file_btn.setEnabled(not is_fetching)
        self.creator_queue_list.setEnabled(not is_fetching)

        # Post operations
        self.creator_search_input.setEnabled(not is_fetching)
        self.creator_date_filter_check.setEnabled(not is_fetching)
        self.creator_date_start.setEnabled(not is_fetching)
        self.creator_date_end.setEnabled(not is_fetching)
        self.creator_date_apply_btn.setEnabled(not is_fetching)
        self.creator_check_all.setEnabled(not is_fetching)
        self.creator_check_all_all.setEnabled(not is_fetching)
        self.creator_post_list.setEnabled(not is_fetching)

        # Pagination controls
        self.prev_page_btn.setEnabled(not is_fetching and self.current_page > 1)
        self.next_page_btn.setEnabled(
            not is_fetching and self.current_page < self.total_pages
        )

        # View button
        self.creator_view_button.setEnabled(not is_fetching)

        # Tab switching (disable other tabs during fetching)
        if self._parent and hasattr(self._parent, "tabs"):
            for i in range(self._parent.tabs.count()):
                if i != self._parent.tabs.currentIndex():  # Keep current tab enabled
                    self._parent.tabs.setTabEnabled(i, not is_fetching)

    def set_downloading_ui_state(self, is_downloading):
        """Lock/unlock ALL UI controls during an active download.

        Only the Cancel button and Expand Logs remain enabled while
        downloading.  When *unlocking* (is_downloading=False) and fast
        mode is still active, controls that fast-mode locks (category
        checkboxes, auto-rename, download-text, check-all) stay
        disabled, and the multi-URL input stays read-only-visible.
        """
        enabled = not is_downloading

        # Action buttons
        self.creator_download_btn.setEnabled(enabled)
        self.creator_cancel_btn.setEnabled(is_downloading)

        # Queue input area
        self.creator_url_input.setEnabled(enabled)
        self.creator_add_to_queue_btn.setEnabled(enabled)
        self.creator_add_from_file_btn.setEnabled(enabled)
        self.creator_queue_list.setEnabled(enabled)

        # Multi-URL fast mode inputs
        self.creator_multi_url_input.setEnabled(enabled)
        self.creator_multi_url_add_btn.setEnabled(enabled)

        # Category checkboxes
        self.creator_main_check.setEnabled(enabled)
        self.creator_attachments_check.setEnabled(enabled)
        self.creator_content_check.setEnabled(enabled)

        # Options
        self.creator_fast_mode_check.setEnabled(enabled)
        self.creator_auto_rename_check.setEnabled(enabled)
        self.creator_download_text_check.setEnabled(enabled)

        # Post selection
        self.creator_search_input.setEnabled(enabled)
        self.creator_date_filter_check.setEnabled(enabled)
        self.creator_date_start.setEnabled(enabled)
        self.creator_date_end.setEnabled(enabled)
        self.creator_date_apply_btn.setEnabled(enabled)
        self.creator_check_all.setEnabled(enabled)
        self.creator_check_all_all.setEnabled(enabled)
        self.creator_post_list.setEnabled(enabled)
        self.creator_view_button.setEnabled(enabled)

        # Pagination
        self.prev_page_btn.setEnabled(enabled and self.current_page > 1)
        self.next_page_btn.setEnabled(enabled and self.current_page < self.total_pages)

        # Tabs: disable all other tabs (keep current) + settings tab
        if self._parent and hasattr(self._parent, "tabs"):
            for i in range(self._parent.tabs.count()):
                if i != self._parent.tabs.currentIndex():
                    self._parent.tabs.setTabEnabled(i, enabled)
        if self._parent and hasattr(self._parent, "status_label"):
            self._parent.status_label.setText(
                translate("preparing_files") if is_downloading else translate("idle")
            )

        # When re-enabling after download, respect fast-mode locks so
        # that controls toggled off by fast mode stay disabled.
        if enabled and self.fast_mode:
            self.creator_main_check.setEnabled(False)
            self.creator_attachments_check.setEnabled(False)
            self.creator_content_check.setEnabled(False)
            self.creator_auto_rename_check.setEnabled(False)
            self.creator_download_text_check.setEnabled(False)
            self.creator_check_all.setEnabled(False)
            self.creator_check_all_all.setEnabled(False)

    def prev_page(self):
        """Go to previous page"""
        if self.current_page > 1:
            self.current_page -= 1
            self.display_current_page()

    def next_page(self):
        """Go to next page"""
        if self.current_page < self.total_pages:
            self.current_page += 1
            self.display_current_page()

    def display_current_page(self):
        """Display the current page of posts"""
        self.creator_post_list.clear()
        self.post_widget_cache.clear()
        self.previous_selected_widget = None

        start_idx = (self.current_page - 1) * self.posts_per_page
        end_idx = min(start_idx + self.posts_per_page, len(self.filtered_posts))

        for i in range(start_idx, end_idx):
            post_title, post_id, thumbnail_url, is_checked = self.filtered_posts[i]
            unique_title = f"{post_title} (ID: {post_id})"
            self.post_url_map[unique_title] = (post_id, thumbnail_url)
            self.add_list_item(unique_title, thumbnail_url, is_checked)

        self.update_pagination_controls()
        self.update_check_all_state()
        self.append_log_to_console(
            translate(
                "log_debug",
                translate(
                    "displayed_page_posts",
                    self.current_page,
                    len(self.filtered_posts[start_idx:end_idx]),
                ),
            ),
            "DEBUG",
        )

    def update_pagination_controls(self):
        """Update pagination UI controls.

        Pagination buttons stay disabled while a download is active so
        that the user cannot navigate away from the current page.
        """
        if self.downloading or self.total_pages <= 1:
            self.page_label.setText(
                ""
                if self.total_pages <= 1
                else translate("page_info", self.current_page, self.total_pages)
            )
            self.prev_page_btn.setEnabled(False)
            self.next_page_btn.setEnabled(False)
        else:
            self.page_label.setText(
                translate("page_info", self.current_page, self.total_pages)
            )
            self.prev_page_btn.setEnabled(self.current_page > 1)
            self.next_page_btn.setEnabled(self.current_page < self.total_pages)

    def start_population_thread(self, detected_posts):
        self.background_task_label.setText(translate("populating_posts"))
        self.background_task_progress.setRange(0, 0)
        self.post_population_thread = PostPopulationThread(detected_posts)
        self.post_population_thread.finished.connect(self.on_post_population_finished)
        self.post_population_thread.log.connect(self.append_log_to_console)
        self.active_threads.append(self.post_population_thread)
        self.post_population_thread.start()

    def on_post_population_finished(self, post_url_map, all_detected_posts):
        self.post_url_map = post_url_map
        self.all_detected_posts = all_detected_posts
        for post_title, (post_id, thumbnail_url) in self.all_detected_posts:
            self.checked_urls[post_id] = False
        for i, (queue_url, _) in enumerate(self.creator_queue):
            if queue_url == self.current_creator_url:
                self.creator_queue[i] = (
                    self.current_creator_url,
                    True,
                )  # Mark as processed
                self.update_creator_queue_list()
                break
        self.filter_items()
        self.set_fetching_ui_state(False)  # Re-enable UI when fetching is complete
        self.append_log_to_console(
            translate(
                "log_debug",
                translate(
                    "populated_posts_for_creator",
                    len(self.all_detected_posts),
                    self.current_creator_url,
                ),
            ),
            "DEBUG",
        )
        self.background_task_progress.setRange(0, 100)
        self.background_task_progress.setValue(0)
        self.background_task_label.setText(translate("idle"))

        # Fast mode auto-download: select all posts and start download
        if self._fast_mode_downloading:
            self._fast_mode_auto_download()

    def on_post_detection_error(self, error_message):
        self.append_log_to_console(translate("log_error", error_message), "ERROR")

        # If fetching failed, try to use cached posts as fallback
        if self.current_creator_url in self.all_files_map:
            self.append_log_to_console(
                translate(
                    "log_info",
                    translate("using_cached_posts_fallback", self.current_creator_url),
                ),
                "INFO",
            )
            self.all_detected_posts = self.all_files_map.get(
                self.current_creator_url, []
            )
            self.start_population_thread(self.all_detected_posts)
        else:
            self.set_fetching_ui_state(False)  # Re-enable UI on error
            self.background_task_progress.setRange(0, 100)
            self.background_task_progress.setValue(0)
            self.background_task_label.setText(translate("idle"))

        if (
            hasattr(self, "post_detection_thread")
            and self.post_detection_thread is not None
        ):
            self.cleanup_post_detection_thread()

    def start_creator_download(self):
        if not self.creator_queue:
            self.append_log_to_console(
                translate("log_warning", translate("no_creators_queue")), "WARNING"
            )
            return

        # Fast mode: auto-detect and download all creators in queue
        if self.fast_mode:
            self._fast_mode_pending_urls = [url for url, _ in self.creator_queue]
            self._fast_mode_downloading = True
            self.downloading = True
            self.set_downloading_ui_state(True)
            self.append_log_to_console(
                translate(
                    "log_info",
                    translate(
                        "fast_mode_batch_start",
                        len(self._fast_mode_pending_urls),
                    ),
                ),
                "INFO",
            )
            self._fast_mode_process_next()
            return

        if not self.posts_to_download:
            self.append_log_to_console(
                translate("log_warning", translate("no_posts_selected")), "WARNING"
            )
            return

        self.downloading = True
        self.set_downloading_ui_state(True)
        if self._parent and hasattr(self._parent, "status_label"):
            self._parent.status_label.setText(translate("preparing_files"))
        self.creator_download_btn.setEnabled(False)
        self.creator_cancel_btn.setEnabled(True)
        self.creator_overall_progress.setValue(0)
        self.total_posts_to_download = len(self.posts_to_download)
        self.completed_posts.clear()
        self.completed_files.clear()
        self.total_files_to_download = 0
        self.creator_overall_progress_label.setText(
            translate("overall_progress", 0, 0, 0, self.total_posts_to_download)
        )
        self.current_file_index = -1
        self.creator_file_progress.setValue(0)
        self.creator_file_progress_label.setText(translate("file_progress", 0))
        self.update_progress_bar_style()

        self.background_task_label.setText(translate("preparing_files"))
        self.background_task_progress.setRange(0, 100)
        self.background_task_progress.setValue(0)

        if not self.current_creator_url:
            self.append_log_to_console(
                translate("log_warning", translate("no_creator_viewed")), "WARNING"
            )
            self.creator_download_finished()
            return
        urls = [self.current_creator_url]
        self.append_log_to_console(
            translate(
                "log_info",
                translate("preparing_files_creator", self.current_creator_url),
            ),
            "INFO",
        )

        self.append_log_to_console(
            translate(
                "log_info", translate("posts_to_download_num", self.posts_to_download)
            ),
            "INFO",
        )
        self.prepare_files_for_download(urls)

    def _fast_mode_process_next(self):
        """Process the next creator URL in the fast mode queue."""
        if not self._fast_mode_pending_urls:
            self._fast_mode_downloading = False
            self.append_log_to_console(
                translate("log_info", translate("fast_mode_batch_complete")),
                "INFO",
            )
            self.downloading = False
            self.set_downloading_ui_state(False)
            return

        url = self._fast_mode_pending_urls.pop(0)
        remaining = len(self._fast_mode_pending_urls)
        self.append_log_to_console(
            translate(
                "log_info",
                translate("fast_mode_processing_creator", url, remaining),
            ),
            "INFO",
        )
        # This triggers post detection → on_post_population_finished
        # which will call _fast_mode_auto_download when _fast_mode_downloading is True
        self.check_creator_from_queue(url)

    def _fast_mode_auto_download(self):
        """Called after post population in fast-mode to auto-select all and download."""
        if not self.current_creator_url:
            self.append_log_to_console(
                translate("log_warning", translate("no_creator_viewed")), "WARNING"
            )
            self._fast_mode_process_next()
            return

        if not self.all_detected_posts:
            self.append_log_to_console(
                translate(
                    "log_warning",
                    translate("fast_mode_no_posts_found", self.current_creator_url),
                ),
                "WARNING",
            )
            self._fast_mode_remove_creator_url(self.current_creator_url)
            self._fast_mode_process_next()
            return

        # Auto-select ALL posts
        for post_title, (post_id, thumbnail_url) in self.all_detected_posts:
            self.checked_urls[post_id] = True
        self.posts_to_download = [
            post_id for _, (post_id, _) in self.all_detected_posts
        ]
        self.append_log_to_console(
            translate(
                "log_info",
                translate(
                    "fast_mode_auto_selected",
                    len(self.posts_to_download),
                    self.current_creator_url,
                ),
            ),
            "INFO",
        )

        # Set up download state
        if self._parent and hasattr(self._parent, "status_label"):
            self._parent.status_label.setText(translate("preparing_files"))
        self.creator_download_btn.setEnabled(False)
        self.creator_cancel_btn.setEnabled(True)
        self.creator_overall_progress.setValue(0)
        self.total_posts_to_download = len(self.posts_to_download)
        self.completed_posts.clear()
        self.completed_files.clear()
        self.failed_files.clear()
        self.unavailable_files.clear()
        self._run_downloaded = 0
        self.preview_only_notice.reset()
        self.missing_files_notice.close()
        self.total_files_to_download = 0
        self.creator_overall_progress_label.setText(
            translate("overall_progress", 0, 0, 0, self.total_posts_to_download)
        )
        self.current_file_index = -1
        self.creator_file_progress.setValue(0)
        self.creator_file_progress_label.setText(translate("file_progress", 0))
        self.update_progress_bar_style()
        self.background_task_label.setText(translate("preparing_files"))
        self.background_task_progress.setRange(0, 100)
        self.background_task_progress.setValue(0)

        urls = [self.current_creator_url]
        self.append_log_to_console(
            translate(
                "log_info",
                translate("preparing_files_creator", self.current_creator_url),
            ),
            "INFO",
        )
        self.prepare_files_for_download(urls)

    def prepare_files_for_download(self, urls):
        if (
            hasattr(self, "file_preparation_thread")
            and self.file_preparation_thread is not None
            and self.file_preparation_thread.isRunning()
        ):
            self.append_log_to_console(
                translate("log_warning", translate("file_preparation_in_progress")),
                "WARNING",
            )
            return

        if not self.current_creator_url:
            self.append_log_to_console(
                translate("log_warning", translate("no_creator_viewed")), "WARNING"
            )
            self.creator_download_finished()
            return
        current_creator_posts = {
            post_id
            for _, (post_id, _) in self.all_files_map.get(self.current_creator_url, [])
        }
        post_ids = [
            post_id
            for post_id in self.posts_to_download
            if post_id in current_creator_posts
        ]
        if set(post_ids) != set(self.posts_to_download):
            self.append_log_to_console(
                translate(
                    "log_error",
                    translate("post_id_mismatch", self.posts_to_download, post_ids),
                ),
                "ERROR",
            )

        if not post_ids:
            self.append_log_to_console(
                translate("log_warning", translate("no_posts_available")), "WARNING"
            )
            self.background_task_progress.setRange(0, 100)
            self.background_task_progress.setValue(0)
            self.background_task_label.setText(translate("idle"))
            self.creator_download_finished()
            return

        self.file_preparation_thread = FilePreparationThread(
            post_ids,
            self.all_files_map,
            self.creator_ext_checks,
            self.creator_main_check.isChecked(),
            self.creator_attachments_check.isChecked(),
            self.creator_content_check.isChecked(),
            self._create_thread_settings(),
            max_concurrent=5,
        )
        self.file_preparation_thread.progress.connect(self.update_background_progress)
        self.file_preparation_thread.finished.connect(
            lambda files, files_map: self.on_file_preparation_finished(
                urls, files, files_map
            )
        )
        self.file_preparation_thread.log.connect(self.append_log_to_console)
        self.file_preparation_thread.error.connect(self.on_file_preparation_error)
        self.active_threads.append(self.file_preparation_thread)
        self.file_preparation_thread.start()

    def cleanup_file_preparation_thread(self):
        """Clean up the file preparation thread after it finishes."""
        if (
            self.file_preparation_thread is not None
            and self.file_preparation_thread in self.active_threads
        ):
            self.active_threads.remove(self.file_preparation_thread)
            _wait_for_thread_exit(self.file_preparation_thread)
            self.file_preparation_thread.deleteLater()
        self.file_preparation_thread = None

    def update_background_progress(self, value):
        self.background_task_progress.setValue(value)

    def _report_preview_only(self, skipped):
        """Tell the user about files that were skipped as preview-only."""
        skipped = [f for f in skipped if isinstance(f, PreviewOnlyFile)]
        if not skipped:
            return
        self.append_log_to_console(
            translate(
                "log_warning", translate("preview_only_skipped_log", len(skipped))
            ),
            "WARNING",
        )
        self.preview_only_notice.add(skipped)

    def on_file_preparation_finished(self, urls, files_to_download, files_to_posts_map):
        # Preview-only files were already left out of files_to_download.
        skipped = list(
            getattr(
                getattr(self, "file_preparation_thread", None),
                "preview_only_files",
                None,
            )
            or []
        )
        self._report_preview_only(skipped)
        self.total_files_to_download = len(files_to_download)
        self.append_log_to_console(
            translate(
                "log_debug",
                translate("prepared_files_for_download", self.total_files_to_download),
            ),
            "DEBUG",
        )
        self.background_task_progress.setRange(0, 100)
        self.background_task_progress.setValue(0)
        self.background_task_label.setText(translate("idle"))

        if not files_to_download:
            self.append_log_to_console(
                translate("log_warning", translate("no_files_detected")), "WARNING"
            )
            self.process_next_creator(urls[1:] if len(urls) > 1 else [])
            return

        url = urls[0]
        url = url.rstrip("/")
        remaining_urls = urls[1:]
        parts = url.split("/")
        if len(parts) >= 3:
            service = parts[-3]
            creator_id = parts[-1]
            # Clean service and creator_id from potential query params
            if "?" in service:
                service = service.split("?")[0]
            if "?" in creator_id:
                creator_id = creator_id.split("?")[0]
        else:
            # Fallback if URL structure is unexpected
            service = "unknown_service"
            creator_id = "unknown_creator"

        self.creator_overall_progress_label.setText(
            translate(
                "overall_progress",
                0,
                self.total_files_to_download,
                0,
                self.total_posts_to_download,
            )
        )
        settings = self._create_thread_settings()
        thread = CreatorDownloadThread(
            service,
            creator_id,
            (
                self._parent.download_folder
                if self._parent and hasattr(self._parent, "download_folder")
                else ""
            ),
            self.posts_to_download,
            files_to_download,
            files_to_posts_map,
            self.creator_console,
            self.other_files_dir,
            self.post_titles_map,
            self.creator_auto_rename_check.isChecked(),
            settings,
            settings.simultaneous_downloads,
            download_text=self.creator_download_text_check.isChecked(),
        )
        # Set after construction so lightweight test doubles keep working.
        thread.post_dates_map = getattr(self, "post_dates_map", {})
        thread.source_url = url
        thread.started_at = time.time()
        # For History: files of this creator the site only had previews of.
        thread.preview_only_files = [
            f for f in skipped if isinstance(f, PreviewOnlyFile)
        ]
        thread.file_progress.connect(self.update_creator_file_progress)
        thread.file_completed.connect(self.update_file_completion)
        thread.post_completed.connect(self.update_post_completion)
        thread.log.connect(self.append_log_to_console)
        thread.finished.connect(lambda: self.cleanup_thread(thread, remaining_urls))
        self.active_threads.append(thread)
        thread.start()

    def on_file_preparation_error(self, error_message):
        self.append_log_to_console(translate("log_error", error_message), "ERROR")
        self.background_task_progress.setRange(0, 100)
        self.background_task_progress.setValue(0)
        self.background_task_label.setText(translate("idle"))
        self.cleanup_file_preparation_thread()
        self.creator_download_finished()

    def process_next_creator(self, remaining_urls):
        """Process the next creator or finish if no more remain."""
        if not remaining_urls:
            self.creator_download_finished()
            return
        url = remaining_urls[0]
        new_remaining_urls = remaining_urls[1:]
        self.append_log_to_console(
            translate("log_info", translate("moving_to_next_creator", url)), "INFO"
        )
        self.completed_files.clear()
        self.completed_posts.clear()
        self.prepare_files_for_download([url] + new_remaining_urls)

    def cleanup_thread(self, thread, remaining_urls):
        """Clean up a download thread and proceed to the next creator or finish."""
        if isinstance(thread, CreatorDownloadThread):
            self._record_download(thread)
            self._run_downloaded += len(getattr(thread, "completed_files", None) or ())
            self.unavailable_files.update(
                getattr(thread, "unavailable_files", None) or ()
            )
        # Transfer failed files from thread to tab if present (handle threads
        # that weren't tracked in active_threads as well)
        try:
            thread_failed = getattr(thread, "failed_files", None)
            if thread_failed:
                try:
                    with self.failed_files_lock:
                        if isinstance(thread_failed, dict):
                            self.failed_files.update(thread_failed)
                        else:
                            for k, v in dict(thread_failed).items():
                                self.failed_files[k] = v
                    self.append_log_to_console(
                        translate(
                            "log_debug",
                            translate(
                                "transferred_from",
                                len(thread_failed),
                                thread.__class__.__name__,
                            ),
                        ),
                        "DEBUG",
                    )
                except Exception:
                    pass
        except Exception:
            pass
        if thread in self.active_threads:
            self.active_threads.remove(thread)
            self.append_log_to_console(
                translate(
                    "log_debug", translate("remove_thread", thread.__class__.__name__)
                ),
                "DEBUG",
            )
            # Transfer failed files from thread to tab if present
            try:
                thread_failed = getattr(thread, "failed_files", None)
                if thread_failed:
                    try:
                        with self.failed_files_lock:
                            # Prefer dict-like update but handle other mappings gracefully
                            if isinstance(thread_failed, dict):
                                self.failed_files.update(thread_failed)
                            else:
                                for k, v in dict(thread_failed).items():
                                    self.failed_files[k] = v
                        self.append_log_to_console(
                            translate(
                                "log_debug",
                                translate(
                                    "transferred_from",
                                    len(thread_failed),
                                    thread.__class__.__name__,
                                ),
                            ),
                            "DEBUG",
                        )
                    except Exception:
                        # Ignore failures during transfer to avoid breaking cleanup
                        pass
            except Exception:
                pass

        # Ensure the native thread has fully exited before we let the object
        # be garbage-collected — otherwise Qt prints
        # "QThread: Destroyed while thread is still running" and crashes.
        try:
            if thread.isRunning():
                thread.wait(5000)
            thread.deleteLater()
        except RuntimeError:
            pass  # C++ object already deleted

        # Check if all files for the current creator have been attempted
        if (
            self.total_files_to_download > 0
            and len(self.completed_files) + len(self.failed_files)
            >= self.total_files_to_download
        ):
            self.append_log_to_console(
                translate("log_debug", translate("all_files_attempted_for_creator")),
                "DEBUG",
            )
            # Clear any remaining active threads
            for t in self.active_threads[:]:
                try:
                    if t.isRunning():
                        t.terminate()
                        t.wait()
                        self.append_log_to_console(
                            translate(
                                "log_info",
                                translate(
                                    "terminated_lingering_thread", t.__class__.__name__
                                ),
                            ),
                            "INFO",
                        )
                    self.active_threads.remove(t)
                    t.deleteLater()
                except RuntimeError:
                    self.append_log_to_console(
                        translate(
                            "log_warning",
                            translate("thread_already_deleted", t.__class__.__name__),
                        ),
                        "WARNING",
                    )
            self.active_threads.clear()
            # If there are remaining URLs, process the next creator; otherwise, finish
            if remaining_urls:
                self.process_next_creator(remaining_urls)
            else:
                self.creator_download_finished()
        elif not self.active_threads and not remaining_urls:
            self.append_log_to_console(
                translate("log_debug", translate("no_more_active_threads")), "DEBUG"
            )
            self.creator_download_finished()
        else:
            self.append_log_to_console(
                translate(
                    "log_debug",
                    translate(
                        "waiting_for_remaining_files",
                        len(self.completed_files),
                        self.total_files_to_download,
                        len(self.failed_files),
                        len(self.active_threads),
                    ),
                ),
                "DEBUG",
            )

        # Ensure failed files from the thread are preserved in the tab
        try:
            thread_failed = getattr(thread, "failed_files", None)
            if thread_failed:
                try:
                    with self.failed_files_lock:
                        if isinstance(thread_failed, dict):
                            for k, v in thread_failed.items():
                                # Preserve any failures not already recorded
                                if k not in self.failed_files:
                                    self.failed_files[k] = v
                        else:
                            for k, v in dict(thread_failed).items():
                                if k not in self.failed_files:
                                    self.failed_files[k] = v
                except Exception:
                    pass
        except Exception:
            pass

    def cancel_creator_download(self):
        # Stop fast-mode processing loop
        self._fast_mode_downloading = False
        self._fast_mode_pending_urls.clear()

        if not self.active_threads:
            self.append_log_to_console(
                translate("log_warning", translate("no_active_downloads_to_cancel")),
                "WARNING",
            )
            return

        # Check if we're cancelling fetching or downloading
        is_fetching = (
            hasattr(self, "post_detection_thread")
            and self.post_detection_thread is not None
            and self.post_detection_thread.isRunning()
        )

        if is_fetching:
            # Cancelling fetching - stop the detection thread and keep selected posts
            self.append_log_to_console(
                translate("log_warning", translate("cancelling_post_detection")),
                "WARNING",
            )
            if self.post_detection_thread and hasattr(
                self.post_detection_thread, "stop"
            ):
                self.post_detection_thread.stop()
            self.cleanup_post_detection_thread()  # Clean up the thread
            self.set_fetching_ui_state(False)  # Re-enable UI immediately
            self.background_task_progress.setRange(0, 100)
            self.background_task_progress.setValue(0)
            self.background_task_label.setText(translate("idle"))
            # Keep only posts that are already selected for download
            selected_post_ids = set(self.posts_to_download)
            self.all_detected_posts = [
                post
                for post in self.all_detected_posts
                if post[1][0] in selected_post_ids
            ]
            self.filtered_posts = [
                post for post in self.filtered_posts if post[1] in selected_post_ids
            ]
            self.all_files_map[self.current_creator_url] = self.all_detected_posts
            # Refresh the display
            self.display_current_page()
            self.update_pagination_controls()
            self.append_log_to_console(
                translate(
                    "log_info",
                    f"Kept {len(self.all_detected_posts)} selected posts after cancelling detection",
                ),
                "INFO",
            )
        else:
            # Cancelling downloading
            self.append_log_to_console(
                translate("log_warning", translate("all_downloads_cancelled")),
                "WARNING",
            )
            self.background_task_label.setText(translate("cancelling_downloads"))
            self.background_task_progress.setRange(0, 0)

            # Start cancellation thread to handle cleanup.
            # Store separately — do NOT add to active_threads because
            # on_cancellation_finished deletes everything in that list
            # and deleting the CancellationThread while its system thread
            # is still tearing down causes "Destroyed while running".
            self._cancellation_thread = CancellationThread(self.active_threads[:])
            self._cancellation_thread.finished.connect(self.on_cancellation_finished)
            self._cancellation_thread.log.connect(self.append_log_to_console)
            self._cancellation_thread.start()

    def on_cancellation_finished(self):
        threads_to_delete = self.active_threads[:]
        self.active_threads = []
        for thread in threads_to_delete:
            if isinstance(thread, CreatorDownloadThread):
                self._record_download(thread, cancelled=True)
            try:
                # Ensure the thread has fully exited before scheduling deletion.
                # Without this, deleteLater can destroy the QThread while the
                # underlying system thread is still tearing down.
                if thread.isRunning():
                    thread.wait(5000)
                self.append_log_to_console(
                    translate(
                        "log_debug",
                        translate("deleting_thread", thread.__class__.__name__),
                    ),
                    "DEBUG",
                )
                thread.deleteLater()
            except RuntimeError:
                self.append_log_to_console(
                    translate(
                        "log_warning",
                        translate("thread_already_deleted", thread.__class__.__name__),
                    ),
                    "WARNING",
                )

        # Clean up the cancellation thread itself (stored separately)
        if self._cancellation_thread is not None:
            self._cancellation_thread.wait(2000)
            self._cancellation_thread.deleteLater()
            self._cancellation_thread = None

        set_progress_state(self.creator_file_progress, "paused")
        set_progress_state(self.creator_overall_progress, "paused")
        self.creator_file_progress_label.setText(translate("downloads_terminated"))
        self.creator_overall_progress_label.setText(translate("downloads_terminated"))
        self.downloading = False
        self._fast_mode_downloading = False
        self._fast_mode_pending_urls.clear()
        self.set_downloading_ui_state(False)
        self.total_files_to_download = 0
        self.completed_files.clear()
        self.failed_files.clear()
        self.unavailable_files.clear()
        self.completed_posts.clear()
        self.current_file_index = -1
        self.background_task_progress.setRange(0, 100)
        self.background_task_progress.setValue(0)
        self.background_task_label.setText(translate("idle"))
        self.file_preparation_thread = None
        self.post_detection_thread = None
        self.post_population_thread = None
        self.filter_thread = None
        self.checkbox_toggle_thread = None
        self.validation_thread = None

    def update_creator_file_progress(self, file_index, progress):
        if self.current_file_index == file_index or self.current_file_index == -1:
            self.current_file_index = file_index
            self.creator_file_progress.setValue(progress)
            self.creator_file_progress_label.setText(
                translate("file_progress", progress)
            )

    def update_file_completion(self, file_index, file_url, success, file_path=""):
        """Update file completion status and check overall progress."""
        with self.completed_files_lock, self.failed_files_lock:
            if success:
                if file_url not in self.completed_files:
                    self.completed_files.add(file_url)
                    if file_path:
                        self.completed_file_paths.add(file_path)
                    self.append_log_to_console(
                        translate(
                            "log_debug",
                            translate(
                                "file_completed",
                                file_url,
                                len(self.completed_files),
                                self.total_files_to_download,
                            ),
                        ),
                        "DEBUG",
                    )
            else:
                if file_url not in self.failed_files:
                    # Find the CreatorDownloadThread to get the error message
                    error_message = "Unknown error"
                    for thread in self.active_threads:
                        if isinstance(thread, CreatorDownloadThread):
                            error_message = thread.failed_files.get(
                                file_url, "Unknown error"
                            )
                            break
                    self.failed_files[file_url] = error_message
                    self.append_log_to_console(
                        translate(
                            "log_debug",
                            translate("file_failed", file_url, len(self.failed_files)),
                        ),
                        "DEBUG",
                    )
            self.update_overall_progress()
            if (
                self.total_files_to_download > 0
                and len(self.completed_files) + len(self.failed_files)
                >= self.total_files_to_download
            ):
                self.append_log_to_console(
                    translate("log_debug", translate("all_files_attempted")), "DEBUG"
                )
                self.creator_download_finished()
        if self.current_file_index == file_index:
            self.current_file_index = -1
            self.creator_file_progress.setValue(0)
            self.creator_file_progress_label.setText(translate("file_progress", 0))

    def update_overall_progress(self):
        """Update the overall progress bar and label."""
        if self.total_files_to_download > 0:
            completed_count = len(self.completed_files)
            attempted_count = completed_count + len(self.failed_files)
            percentage = int((attempted_count / self.total_files_to_download) * 100)
            self.creator_overall_progress.setValue(percentage)
            self.append_log_to_console(
                translate(
                    "log_debug",
                    translate(
                        "overall_progress_updated",
                        completed_count,
                        self.total_files_to_download,
                        percentage,
                    ),
                ),
                "DEBUG",
            )

            self.creator_overall_progress_label.setText(
                translate(
                    "overall_progress",
                    completed_count,
                    self.total_files_to_download,
                    len(self.completed_posts),
                    self.total_posts_to_download,
                )
            )
        else:
            self.creator_overall_progress.setValue(0)
            self.creator_overall_progress_label.setText(
                translate(
                    "overall_progress",
                    0,
                    0,
                    len(self.completed_posts),
                    self.total_posts_to_download,
                )
            )

    def _fast_mode_remove_creator_url(self, url: str) -> None:
        """In fast mode, remove a single completed creator URL from the queue."""
        normalized = url.rstrip("/")
        before_len = len(self.creator_queue)
        self.creator_queue = [
            (u, c) for u, c in self.creator_queue if u.rstrip("/") != normalized
        ]
        if len(self.creator_queue) < before_len:
            self.update_creator_queue_list()
            self.append_log_to_console(
                translate(
                    "log_info",
                    translate("fast_mode_removed_creator", url),
                ),
                "INFO",
            )

    def update_post_completion(self, post_id):
        """Update post completion status and check overall progress."""
        self.completed_posts.add(post_id)
        self.append_log_to_console(
            translate("log_info", translate("post_fully_downloaded", post_id)), "INFO"
        )
        self.update_overall_progress()

        # Fast mode: remove creator from queue once all its posts complete
        if self.fast_mode and self.current_creator_url:
            if (
                len(self.completed_posts) >= self.total_posts_to_download
                and self.total_posts_to_download > 0
            ):
                self._fast_mode_remove_creator_url(self.current_creator_url)

        if len(
            self.completed_posts
        ) == self.total_posts_to_download and self.total_files_to_download == len(
            self.completed_files
        ):
            self.append_log_to_console(
                translate("log_debug", translate("all_posts_and_files_completed")),
                "DEBUG",
            )
            # self.creator_download_finished()

    def _log_download_summary(self):
        """One line saying what happened to every file of the run."""
        unavailable = self.unavailable_files & set(self.failed_files)
        counts = (
            self._run_downloaded,
            self.preview_only_notice.count,
            len(unavailable),
            len(set(self.failed_files) - unavailable),
        )
        if any(counts):
            self.append_log_to_console(
                translate("log_info", translate("download_summary", *counts)), "INFO"
            )

    def creator_download_finished(self):
        """Reset UI state after download completes or is cancelled."""
        self.downloading = False

        # Log summary of failed files; files missing on the server were
        # already reported as such.
        real_failures = {
            url: error
            for url, error in self.failed_files.items()
            if url not in self.unavailable_files
        }
        if real_failures:
            self.append_log_to_console(
                translate(
                    "log_warning",
                    translate(
                        "download_completed_with_failed_files", len(real_failures)
                    ),
                ),
                "WARNING",
            )
            for file_url, error in real_failures.items():
                self.append_log_to_console(
                    translate(
                        "log_error",
                        translate("download_file_failed_with_error", file_url, error),
                    ),
                    "ERROR",
                )

        self.append_log_to_console(
            translate("log_info", translate("download_process_completed")), "INFO"
        )
        self._log_download_summary()
        self.missing_files_notice.show(self.unavailable_files & set(self.failed_files))

        # Always show Downloads Complete, even if some files failed
        set_progress_state(self.creator_file_progress, "done")
        set_progress_state(self.creator_overall_progress, "done")
        self.creator_file_progress_label.setText(translate("downloads_complete"))
        self.creator_overall_progress_label.setText(translate("downloads_complete"))

        # Fast mode: safety-net removal (item should already be gone)
        if self.fast_mode and self.current_creator_url:
            self._fast_mode_remove_creator_url(self.current_creator_url)

        self.total_files_to_download = 0
        self.completed_files.clear()
        self.failed_files.clear()
        self.unavailable_files.clear()
        self.completed_posts.clear()
        self.current_file_index = -1
        self.background_task_progress.setRange(0, 100)
        self.background_task_progress.setValue(0)
        self.background_task_label.setText(translate("idle"))
        self.file_preparation_thread = None
        self.post_detection_thread = None
        self.post_population_thread = None
        self.filter_thread = None
        self.checkbox_toggle_thread = None
        self.validation_thread = None

        # Fast mode: advance to the next creator in the queue
        if self._fast_mode_downloading:
            self._fast_mode_process_next()
            return

        # Normal mode: fully restore UI
        self.set_downloading_ui_state(False)

    def expand_logs(self):
        """Open the full logs window"""
        if not hasattr(self, "logs_window") or not self.logs_window.isVisible():
            if hasattr(self, "logs_window"):
                self.logs_window.deleteLater()
            self.logs_window = LogsWindow(self)
            self.logs_window.show()
        else:
            self.logs_window.raise_()
            self.logs_window.activateWindow()
            self.logs_window.update_logs_content()

    def toggle_check_all(self, state):
        if (
            hasattr(self, "checkbox_toggle_thread")
            and self.checkbox_toggle_thread is not None
            and self.checkbox_toggle_thread.isRunning()
        ):
            self.append_log_to_console(
                translate(
                    "log_warning", translate("checkbox_toggle_already_in_progress")
                ),
                "WARNING",
            )
            return

        # Get the currently visible posts from cache
        visible_posts = []
        for post_title, (item, widget) in self.post_widget_cache.items():
            if not item.isHidden():  # Only include visible items
                post_id, thumbnail_url = self.post_url_map.get(post_title, (None, None))
                if post_id:
                    visible_posts.append((post_title, (post_id, thumbnail_url)))

        if not visible_posts:
            self.append_log_to_console(
                translate("log_warning", translate("no_visible_posts_to_toggle")),
                "WARNING",
            )
            return

        self.background_task_label.setText(translate("updating_checkboxes"))
        self.background_task_progress.setRange(0, 0)
        self.checkbox_toggle_thread = CheckboxToggleThread(
            visible_posts, self.checked_urls, state
        )
        self.checkbox_toggle_thread.finished.connect(self.on_toggle_check_all_finished)
        self.checkbox_toggle_thread.log.connect(self.append_log_to_console)
        self.checkbox_toggle_thread.finished.connect(
            self.cleanup_checkbox_toggle_thread
        )
        self.active_threads.append(self.checkbox_toggle_thread)
        self.checkbox_toggle_thread.start()

    def cleanup_checkbox_toggle_thread(self):
        """Clean up the checkbox toggle thread after it finishes."""
        if self.checkbox_toggle_thread in self.active_threads:
            self.active_threads.remove(self.checkbox_toggle_thread)
        if self.checkbox_toggle_thread:
            _wait_for_thread_exit(self.checkbox_toggle_thread)
            self.checkbox_toggle_thread.deleteLater()
            self.checkbox_toggle_thread = None

    def toggle_check_all_all(self, state):
        if (
            hasattr(self, "checkbox_toggle_thread")
            and self.checkbox_toggle_thread is not None
            and self.checkbox_toggle_thread.isRunning()
        ):
            self.append_log_to_console(
                translate(
                    "log_warning", translate("checkbox_toggle_already_in_progress")
                ),
                "WARNING",
            )
            return

        # Use all detected posts instead of just visible ones
        if not self.all_detected_posts:
            self.append_log_to_console(
                translate("log_warning", translate("no_posts_to_toggle")), "WARNING"
            )
            return

        self.background_task_label.setText(translate("updating_checkboxes"))
        self.background_task_progress.setRange(0, 0)
        self.checkbox_toggle_thread = CheckboxToggleThread(
            self.all_detected_posts, self.checked_urls, state
        )
        self.checkbox_toggle_thread.finished.connect(self.on_toggle_check_all_finished)
        self.checkbox_toggle_thread.log.connect(self.append_log_to_console)
        self.checkbox_toggle_thread.finished.connect(
            self.cleanup_checkbox_toggle_thread
        )
        self.active_threads.append(self.checkbox_toggle_thread)
        self.checkbox_toggle_thread.start()

    def on_toggle_check_all_finished(self, checked_urls, posts_to_download):
        self.checked_urls = checked_urls
        self.posts_to_download = posts_to_download
        self.filter_items()
        self.background_task_progress.setRange(0, 100)
        self.background_task_progress.setValue(0)
        self.background_task_label.setText(translate("idle"))
        visible_count = sum(
            1
            for i in range(self.creator_post_list.count())
            if (item := self.creator_post_list.item(i)) and not item.isHidden()
        )
        self.append_log_to_console(
            translate(
                "log_debug",
                translate(
                    "checkbox_toggle_finished",
                    len(self.posts_to_download),
                    visible_count,
                ),
            ),
            "DEBUG",
        )

    def update_checked_posts(self):
        self.posts_to_download = []
        seen_ids = set()
        if not self.current_creator_url:
            self.append_log_to_console(
                translate("log_warning", translate("no_current_creator_url_set")),
                "WARNING",
            )
            return
        current_creator_posts = {
            post_id
            for _, (post_id, _) in self.all_files_map.get(self.current_creator_url, [])
        }
        for post_id, is_checked in self.checked_urls.items():
            if (
                is_checked
                and post_id in current_creator_posts
                and post_id not in seen_ids
            ):
                self.posts_to_download.append(post_id)
                seen_ids.add(post_id)
        if not self.posts_to_download and current_creator_posts:
            self.append_log_to_console(
                translate(
                    "log_warning",
                    translate(
                        "no_posts_selected_for_creator",
                        self.current_creator_url,
                        abbreviate(self.checked_urls),
                    ),
                ),
                "WARNING",
            )
        self.creator_post_count_label.setText(
            translate("posts_count", len(self.posts_to_download))
        )
        self.append_log_to_console(
            translate(
                "log_debug",
                translate(
                    "updated_checked_posts_count",
                    len(self.posts_to_download),
                    len(self.checked_urls),
                    len(self.all_detected_posts),
                    abbreviate(self.posts_to_download),
                ),
            ),
            "DEBUG",
        )

    def filter_items(self):
        if (
            hasattr(self, "filter_thread")
            and self.filter_thread is not None
            and self.filter_thread.isRunning()
        ):
            self.append_log_to_console(
                translate("log_warning", translate("filtering_already_in_progress")),
                "WARNING",
            )
            # Run again afterwards, or the list would not match the text typed
            # while this pass was in flight.
            self._filter_rerun_requested = True
            return
        self.background_task_label.setText(translate("filtering_posts"))
        self.background_task_progress.setRange(0, 0)
        self.filter_thread = FilterThread(
            self.all_detected_posts, self.checked_urls, self.creator_search_input.text()
        )
        self.filter_thread.finished.connect(self.on_filter_finished)
        self.filter_thread.log.connect(self.append_log_to_console)
        self.filter_thread.finished.connect(self.cleanup_filter_thread)
        self.active_threads.append(self.filter_thread)
        self.filter_thread.start()

    def on_filter_finished(self, filtered_items):
        # Store filtered posts for pagination
        self.filtered_posts = filtered_items
        self.total_pages = max(
            1,
            (len(self.filtered_posts) + self.posts_per_page - 1) // self.posts_per_page,
        )

        # Only reset to page 1 if we have more than one page, otherwise keep current page
        if self.current_page > self.total_pages:
            self.current_page = 1

        # Display current page
        self.display_current_page()

        self.update_check_all_state()
        self.update_checked_posts()
        self.background_task_progress.setRange(0, 100)
        self.background_task_progress.setValue(0)
        self.background_task_label.setText(translate("idle"))
        self.append_log_to_console(
            translate(
                "log_debug",
                translate("filtering_completed_displayed_posts", len(filtered_items)),
            ),
            "DEBUG",
        )

    def cleanup_filter_thread(self):
        """Clean up the filter thread after it finishes."""
        if self.filter_thread is not None:
            if self.filter_thread in self.active_threads:
                self.active_threads.remove(self.filter_thread)
            _wait_for_thread_exit(self.filter_thread)
            self.filter_thread.deleteLater()
            self.filter_thread = None
        if getattr(self, "_filter_rerun_requested", False):
            self._filter_rerun_requested = False
            self.filter_items()

    def add_list_item(self, text, url, is_checked):
        item = QListWidgetItem()
        item.setData(Qt.UserRole, url)
        post_id = self.post_url_map[text][0]
        item.setData(Qt.UserRole + 1, post_id)
        widget = QWidget()
        layout = QHBoxLayout()
        layout.setContentsMargins(6, 3, 6, 3)
        layout.setSpacing(5)

        check_box = QCheckBox()
        check_box.setChecked(is_checked)
        check_box.clicked.connect(lambda: self.toggle_checkbox_state(text))
        layout.addWidget(check_box)

        label = QLabel(text)
        label.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        layout.addWidget(label, stretch=1)

        widget.setLayout(layout)
        item.setSizeHint(widget.sizeHint())
        self.creator_post_list.addItem(item)
        self.creator_post_list.setItemWidget(item, widget)
        widget.check_box = check_box
        widget.label = label
        style_row(widget)

        # Cache the widget for O(1) lookups
        self.post_widget_cache[text] = (item, widget)

    def toggle_checkbox_state(self, post_title):
        self.background_task_label.setText(translate("toggling_checkbox"))
        self.background_task_progress.setRange(0, 0)

        base_post_id, _ = self.post_url_map.get(post_title, (None, None))
        if not base_post_id:
            self.append_log_to_console(
                translate(
                    "log_error", translate("no_post_id_found_for_title", post_title)
                ),
                "ERROR",
            )
            self.background_task_progress.setRange(0, 100)
            self.background_task_progress.setValue(0)
            self.background_task_label.setText(translate("idle"))
            return

        # Determine new state based on the clicked item
        current_state = self.checked_urls.get(base_post_id, False)
        new_state = not current_state

        # Check if the clicked item is part of the selection
        base_item, _ = self.post_widget_cache.get(post_title, (None, None))
        selected_items = self.creator_post_list.selectedItems()

        widgets_to_update = []
        if base_item and base_item in selected_items:
            # Apply to all selected items
            for item in selected_items:
                w = self.creator_post_list.itemWidget(item)
                if w:
                    widgets_to_update.append(w)
        else:
            # Apply only to single item
            w = self.get_widget_for_post_title(post_title)
            if w:
                widgets_to_update.append(w)

        count = 0
        for widget in widgets_to_update:
            if hasattr(widget, "label"):
                title = widget.label.text()
                post_id, _ = self.post_url_map.get(title, (None, None))
                if post_id:
                    self.checked_urls[post_id] = new_state
                    widget.check_box.blockSignals(True)
                    widget.check_box.setChecked(new_state)
                    widget.check_box.blockSignals(False)
                    count += 1

        self.update_checked_posts()
        self.update_check_all_state()
        self.append_log_to_console(
            translate(
                "log_debug",
                translate(
                    "checkbox_toggled_for_post", post_title, base_post_id, new_state
                )
                + f" (Applied to {count} items)",
            ),
            "DEBUG",
        )
        self.background_task_progress.setRange(0, 100)
        self.background_task_progress.setValue(0)
        self.background_task_label.setText(translate("idle"))

    def get_widget_for_post_title(self, post_title):
        # O(1) lookup instead of O(n) iteration
        cached = self.post_widget_cache.get(post_title)
        if cached:
            return cached[1]  # Return widget
        return None

    def update_check_all_state(self):
        # Update page checkbox - only iterate visible items from cache
        visible_checked = []
        for post_title, (item, widget) in self.post_widget_cache.items():
            if not item.isHidden():
                visible_checked.append(widget.check_box.isChecked())

        all_visible_checked = all(visible_checked) and len(visible_checked) > 0
        self.creator_check_all.blockSignals(True)
        self.creator_check_all.setChecked(all_visible_checked)
        self.creator_check_all.blockSignals(False)

        # Update all checkbox - check all detected posts
        all_posts_checked = (
            all(
                self.checked_urls.get(post_id, False)
                for post_title, (post_id, thumbnail_url) in self.all_detected_posts
            )
            and len(self.all_detected_posts) > 0
        )
        self.creator_check_all_all.blockSignals(True)
        self.creator_check_all_all.setChecked(all_posts_checked)
        self.creator_check_all_all.blockSignals(False)

        self.append_log_to_console(
            translate(
                "log_debug", translate("check_all_state_updated", all_visible_checked)
            ),
            "DEBUG",
        )

    def update_current_preview_url(self, current, previous):
        if current:
            widget = self.creator_post_list.itemWidget(current)
            if widget:
                self.current_preview_url = current.data(Qt.UserRole)
                self.creator_view_button.setEnabled(True)
            else:
                self.current_preview_url = None
                self.creator_view_button.setEnabled(False)
        else:
            self.current_preview_url = None
            self.creator_view_button.setEnabled(False)

    def view_current_item(self):
        if self.current_preview_url:
            if self.current_preview_url.lower().endswith(
                (".jpg", ".jpeg", ".png", ".gif", ".webp")
            ):
                modal = ImageModal(self.current_preview_url, self.cache_dir, self)
                modal.exec()
            else:
                self.append_log_to_console(
                    translate(
                        "log_warning",
                        translate(
                            "viewing_not_supported_for_url", self.current_preview_url
                        ),
                    ),
                    "WARNING",
                )

    def on_selection_changed(self):
        # Reset previous styles
        if hasattr(self, "previous_selected_widgets"):
            for w in self.previous_selected_widgets:
                try:
                    style_row(w)
                except RuntimeError:
                    pass

        self.previous_selected_widgets = []
        selected_items = self.creator_post_list.selectedItems()
        for item in selected_items:
            widget = self.creator_post_list.itemWidget(item)
            if widget:
                style_row(widget, selected=True)
                self.previous_selected_widgets.append(widget)

    def append_log_to_console(self, message, level="INFO"):
        level = message_level(message, level)
        settings_tab = getattr(self._parent, "settings_tab", None)
        if not log_level_shown(settings_tab, level):
            return  # hidden in Settings › Log Settings
        self.creator_console.append(format_log_line(message, level))

        if hasattr(self, "logs_window") and self.logs_window.isVisible():
            self.logs_window.update_logs_content()

    def add_creators_from_file(self):
        """Open a text file and add all links line by line to the queue"""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            translate("select_links_file"),
            "",
            "Text Files (*.txt);;All Files (*)",
        )

        if not file_path:
            return

        try:
            with open(file_path, "r", encoding="utf-8") as file:
                lines = file.readlines()

            added_count = 0
            skipped_count = 0

            for line in lines:
                original_url = line.strip()

                # Skip empty lines
                if not original_url:
                    continue

                # Skip if already in queue
                normalized_url = original_url.rstrip("/")
                if any(
                    item[0].rstrip("/") == normalized_url for item in self.creator_queue
                ):
                    self.append_log_to_console(
                        translate(
                            "log_warning",
                            translate("url_already_in_queue") + f": {original_url}",
                        ),
                        "WARNING",
                    )
                    skipped_count += 1
                    continue

                # Validate and add to queue
                try:
                    # Basic URL validation
                    url = normalized_url
                    domain_config = get_domain_config(url)
                    parts = url.split("/")

                    if (
                        len(parts) >= 5
                        and (domain_config["domain"] in url)
                        and parts[-2] == "user"
                    ):
                        self.creator_queue.append((original_url, False))
                        added_count += 1
                        self.append_log_to_console(
                            translate(
                                "log_info",
                                translate("added_to_queue") + f": {original_url}",
                            ),
                            "INFO",
                        )
                    else:
                        self.append_log_to_console(
                            translate(
                                "log_error",
                                translate("invalid_url_format_from_txt")
                                + f": {original_url}",
                            ),
                            "ERROR",
                        )
                        skipped_count += 1

                except Exception as e:
                    self.append_log_to_console(
                        translate(
                            "log_error",
                            translate("error_processing_url")
                            + f" {normalized_url}: {str(e)}",
                        ),
                        "ERROR",
                    )
                    skipped_count += 1

            self.update_creator_queue_list()

            # Show summary message
            summary = translate("bulk_add_summary", added_count, skipped_count)
            self.append_log_to_console(translate("log_info", summary), "INFO")
            QMessageBox.information(self, translate("bulk_add_complete"), summary)

        except Exception as e:
            error_msg = translate("file_read_error", str(e))
            self.append_log_to_console(translate("log_error", error_msg), "ERROR")
            QMessageBox.critical(self, translate("file_read_error_title"), error_msg)


class CancellationThread(QThread):
    finished = pyqtSignal()
    log = pyqtSignal(str, str)

    def __init__(self, threads):
        super().__init__()
        self.threads = threads
        self.is_running = True

    def stop(self):
        self.is_running = False

    def run(self):
        if not self.is_running:
            return
        self.log.emit(
            translate("log_info", translate("starting_cancellation_of_active_threads")),
            "INFO",
        )
        # Signal all threads to stop
        for thread in self.threads:
            if hasattr(thread, "stop"):
                try:
                    thread.stop()
                    self.log.emit(
                        translate(
                            "log_debug",
                            translate(
                                "signaled_stop_for_thread", thread.__class__.__name__
                            ),
                        ),
                        "DEBUG",
                    )
                except RuntimeError:
                    self.log.emit(
                        translate(
                            "log_warning",
                            translate(
                                "thread_already_deleted", thread.__class__.__name__
                            ),
                        ),
                        "WARNING",
                    )

        # Wait for threads to exit gracefully
        timeout = 5.0  # Maximum wait time in seconds
        start_time = time.time()
        while (
            any(
                thread.isRunning()
                for thread in self.threads
                if hasattr(thread, "isRunning")
            )
            and time.time() - start_time < timeout
        ):
            try:
                time.sleep(0.1)  # Short sleep to avoid freezing
            except RuntimeError:
                self.log.emit(
                    translate(
                        "log_warning",
                        translate("thread_deleted_during_cancellation_wait"),
                    ),
                    "WARNING",
                )

        # Log any threads that are still running
        for thread in self.threads:
            try:
                if hasattr(thread, "isRunning") and thread.isRunning():
                    self.log.emit(
                        translate(
                            "log_warning",
                            translate(
                                "thread_not_exited_gracefully",
                                thread.__class__.__name__,
                            ),
                        ),
                        "WARNING",
                    )
                    try:
                        thread.terminate()
                        thread.wait()
                        self.log.emit(
                            translate(
                                "log_info",
                                translate(
                                    "terminated_thread", thread.__class__.__name__
                                ),
                            ),
                            "INFO",
                        )
                    except RuntimeError:
                        self.log.emit(
                            translate(
                                "log_warning",
                                translate(
                                    "thread_already_deleted_during_termination",
                                    thread.__class__.__name__,
                                ),
                            ),
                            "WARNING",
                        )
            except RuntimeError:
                self.log.emit(
                    translate(
                        "log_warning",
                        translate("thread_already_deleted", thread.__class__.__name__),
                    ),
                    "WARNING",
                )

        self.log.emit(
            translate("log_info", translate("cancellation_process_completed")), "INFO"
        )

        if self.is_running:
            self.finished.emit()
