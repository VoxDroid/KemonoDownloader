import os
from types import SimpleNamespace

from kemonodownloader.creator_downloader import CreatorDownloadThread, ThreadSettings
from kemonodownloader.download_utils import format_publish_date
from kemonodownloader.kd_language import KDLanguage


def make_settings(template=None, strategy="per_post", use_publish_date=False):
    settings_tab = SimpleNamespace(
        get_creator_filename_template=lambda: template,
        get_creator_folder_strategy=lambda: strategy,
        get_use_publish_date_in_filename=lambda: use_publish_date,
    )
    return ThreadSettings(
        creator_posts_max_attempts=1,
        post_data_max_retries=1,
        file_download_max_retries=1,
        api_request_max_retries=1,
        simultaneous_downloads=1,
        settings_tab=settings_tab,
    )


def make_thread(tmp_path, file_url, settings, dates=None):
    thread = CreatorDownloadThread(
        service="svc",
        creator_id="creator123",
        download_folder=str(tmp_path),
        selected_posts=["1"],
        files_to_download=[file_url],
        files_to_posts_map={file_url: "1"},
        console=None,
        other_files_dir=str(tmp_path / "other"),
        post_titles_map={("svc", "creator123", "1"): "My Post"},
        auto_rename_enabled=False,
        settings=settings,
        download_text=False,
        post_dates_map=dates or {},
    )
    thread.log = SimpleNamespace(emit=lambda *a, **k: None)
    thread.creator_name = "Alice"
    return thread


def test_format_publish_date():
    assert format_publish_date("2026-01-07T17:20:52") == "2026-01-07"
    assert format_publish_date("2026-01-07T17:20:52Z") == "2026-01-07"
    assert format_publish_date("not a date") == ""
    assert format_publish_date(None) == ""


def test_publish_date_prefix_when_enabled(tmp_path):
    url = "https://kemono.cr/files/image.png"
    settings = make_settings(template="{orig_name}", use_publish_date=True)
    thread = make_thread(
        tmp_path,
        url,
        settings,
        dates={("svc", "creator123", "1"): "2026-01-07T17:20:52"},
    )
    _, filename = thread.generate_filename_and_folder(
        url, str(tmp_path), 0, 1, "1", "My Post"
    )
    assert filename == "2026-01-07_image.png"


def test_publish_date_placeholder_in_template(tmp_path):
    url = "https://kemono.cr/files/image.png"
    settings = make_settings(template="{published}_{orig_name}")
    thread = make_thread(
        tmp_path,
        url,
        settings,
        dates={("svc", "creator123", "1"): "2026-01-07T17:20:52"},
    )
    _, filename = thread.generate_filename_and_folder(
        url, str(tmp_path), 0, 1, "1", "My Post"
    )
    assert filename == "2026-01-07_image.png"


def test_publish_date_prefix_not_duplicated(tmp_path):
    url = "https://kemono.cr/files/image.png"
    settings = make_settings(
        template="{published}_{orig_name}", use_publish_date=True
    )
    thread = make_thread(
        tmp_path,
        url,
        settings,
        dates={("svc", "creator123", "1"): "2026-01-07T17:20:52"},
    )
    _, filename = thread.generate_filename_and_folder(
        url, str(tmp_path), 0, 1, "1", "My Post"
    )
    assert filename == "2026-01-07_image.png"


def test_publish_date_missing_is_safe(tmp_path):
    url = "https://kemono.cr/files/image.png"
    settings = make_settings(template="{orig_name}", use_publish_date=True)
    thread = make_thread(tmp_path, url, settings)
    _, filename = thread.generate_filename_and_folder(
        url, str(tmp_path), 0, 1, "1", "My Post"
    )
    assert filename == "image.png"


def test_new_publish_date_keys_are_translated():
    keys = [
        "tmpl_published_orig",
        "use_publish_date_in_filename",
        "tip_use_publish_date_in_filename",
    ]
    lang = KDLanguage()
    for key in keys:
        entry = lang.translations[key]
        for language in lang.get_available_languages():
            assert entry[language]
