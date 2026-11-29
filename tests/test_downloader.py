import json

import pytest

from transcriber import downloader


@pytest.mark.parametrize("url", [
    "https://www.youtube.com/watch?v=jNQXAC9IVRw",
    "https://youtu.be/jNQXAC9IVRw",
    "https://m.youtube.com/shorts/abc",
    "youtube.com/watch?v=abc",
    "https://www.tiktok.com/@user/video/123",
    "https://vm.tiktok.com/ZMabc/",
])
def test_accepts_youtube_and_tiktok(url):
    assert downloader.validate_url(url).startswith("http")


@pytest.mark.parametrize("url", [
    "", "   ", "not a link", "https://example.com/watch?v=1", "https://youtube.com.evil.example/x",
    "https://evilyoutube.com/x", "file:///C:/secret.txt", "ftp://youtube.com/x",
    "http://localhost:8765/api/jobs", "https://user@evil.example/youtube.com",
])
def test_rejects_everything_else(url):
    with pytest.raises(downloader.DownloadError):
        downloader.validate_url(url)


def test_safe_filename():
    assert downloader.safe_filename('What? A "test": part 1/2 ', "mp4") == "What A test part 1 2.mp4"
    assert downloader.safe_filename("", "mp4") == "video.mp4"
    assert len(downloader.safe_filename("x" * 500, "mp4")) == 154


def test_display_name():
    assert downloader.display_name("https://www.youtube.com/watch?v=abc") == "youtube.com/watch?v=abc"
    assert downloader.display_name("https://www.tiktok.com/@user/video/123/") == "tiktok.com/@user/video/123"


def test_parse_json3_trims_rolling_captions():
    data = json.dumps({"events": [
        {"tStartMs": 0, "dDurationMs": 4000, "segs": [{"utf8": "hello "}, {"utf8": "there"}]},
        {"tStartMs": 2000, "dDurationMs": 1000, "aAppend": 1, "segs": [{"utf8": "\n"}]},
        {"tStartMs": 2500, "dDurationMs": 3000, "segs": [{"utf8": "second\nline"}]},
        {"tStartMs": 9000},
    ]})
    assert downloader.parse_json3(data) == [
        {"start": 0.0, "end": 2.5, "text": " hello there"},
        {"start": 2.5, "end": 5.5, "text": " second line"},
    ]


def _track(name):
    return [{"ext": "vtt", "url": f"{name}.vtt"}, {"ext": "json3", "url": f"{name}.json3"}]


def test_pick_captions_prefers_spoken_language():
    info = {
        "subtitles": {"de": _track("manual-de"), "live_chat": _track("chat")},
        "automatic_captions": {"en-orig": _track("auto-en-orig"), "en": _track("auto-en"), "fr": _track("auto-fr")},
    }
    # Spoken English: the German upload is a translation, so use the auto English track.
    assert downloader.pick_captions(info) == ("en", "auto-en-orig.json3")
    # Asking for German gets the uploaded German track.
    assert downloader.pick_captions(info, "de") == ("de", "manual-de.json3")
    # Machine-translated auto captions are never used.
    assert downloader.pick_captions(info, "fr") is None


def test_pick_captions_without_language_hint():
    assert downloader.pick_captions({"subtitles": {"es": _track("es")}}) == ("es", "es.json3")
    both = {"subtitles": {"en": _track("en"), "de": _track("de")}}
    assert downloader.pick_captions(both) == ("en", "en.json3")
    assert downloader.pick_captions({"subtitles": {"fr": _track("fr"), "de": _track("de")}}) is None
    assert downloader.pick_captions({}) is None
