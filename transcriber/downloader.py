"""Download videos from YouTube / TikTok links with yt-dlp (and optionally their captions)."""

from __future__ import annotations

import json
import logging
import re
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Callable
from urllib.parse import urlsplit

log = logging.getLogger(__name__)

# Site name -> domains (subdomains are accepted too).
SITES: dict[str, tuple[str, ...]] = {
    "YouTube": ("youtube.com", "youtu.be", "youtube-nocookie.com"),
    "TikTok": ("tiktok.com",),
}

CAPTIONS_MODEL = "YouTube captions"
UPDATE_HINT = "If this keeps happening, update the downloader: run `start.bat update` (or `./start.sh update`)."


class DownloadError(Exception):
    pass


class DownloadCancelled(Exception):
    pass


@dataclass
class DownloadResult:
    path: Path
    title: str
    filename: str  # safe display/download name, e.g. "My video.mp4"
    duration: float = 0.0
    segments: list[dict] | None = None  # set when captions were requested and found
    language: str | None = None


def available() -> bool:
    try:
        import yt_dlp  # noqa: F401
    except ImportError:
        return False
    return True


def is_url(text: str) -> bool:
    return bool(re.match(r"https?://", text.strip(), re.I))


def validate_url(url: str) -> str:
    """Return the cleaned URL, or raise DownloadError if it isn't a supported link."""
    url = (url or "").strip()
    if not url:
        raise DownloadError("Paste a YouTube or TikTok link.")
    if "://" not in url:
        url = "https://" + url
    parts = urlsplit(url)
    host = (parts.hostname or "").lower()
    if parts.scheme not in ("http", "https") or not host:
        raise DownloadError("That doesn't look like a link.")
    domains = [d for group in SITES.values() for d in group]
    if not any(host == d or host.endswith("." + d) for d in domains):
        raise DownloadError(f"Only {' and '.join(SITES)} links are supported.")
    return parts.geturl()


def display_name(url: str) -> str:
    """Short placeholder name for a link until the real title is known."""
    parts = urlsplit(url)
    host = (parts.hostname or "").removeprefix("www.")
    tail = parts.path.rstrip("/")
    if parts.query and "v=" in parts.query:
        tail += "?" + parts.query
    return (host + tail)[:80]


def safe_filename(title: str, ext: str) -> str:
    name = re.sub(r'[\\/:*?"<>|\x00-\x1f]', " ", title or "")
    name = re.sub(r"\s+", " ", name).strip(" .")[:150].rstrip(" .")
    return f"{name or 'video'}.{ext}"


# --------------------------------------------------------------------------------------
# Captions
# --------------------------------------------------------------------------------------


def parse_json3(data: bytes | str) -> list[dict]:
    """Convert YouTube's json3 caption format into transcript segments."""
    events = json.loads(data).get("events") or []
    segments: list[dict] = []
    for ev in events:
        text = "".join(s.get("utf8", "") for s in ev.get("segs") or [])
        text = re.sub(r"\s+", " ", text).strip()
        if not text:
            continue
        start = (ev.get("tStartMs") or 0) / 1000
        end = start + (ev.get("dDurationMs") or 0) / 1000
        segments.append({"start": round(start, 3), "end": round(end, 3), "text": " " + text})
    # Auto-generated captions overlap (rolling lines): end each one where the next begins.
    for seg, nxt in zip(segments, segments[1:]):
        if seg["end"] > nxt["start"] > seg["start"]:
            seg["end"] = nxt["start"]
    return segments


def _json3_url(tracks: list[dict] | None) -> str | None:
    for track in tracks or []:
        if track.get("ext") == "json3" and track.get("url"):
            return track["url"]
    return None


def pick_captions(info: dict, language: str | None = None) -> tuple[str, str] | None:
    """Choose a caption track in the spoken language. Returns (language code, json3 url)."""
    manual = {k: v for k, v in (info.get("subtitles") or {}).items() if k != "live_chat"}
    auto = info.get("automatic_captions") or {}
    original = next((k[: -len("-orig")] for k in auto if k.endswith("-orig")), None) or info.get("language")
    target = (language or original or "").lower()

    def base(code: str) -> str:
        return code.lower().split("-")[0]

    if target:
        for code, tracks in manual.items():
            if base(code) == base(target) and (url := _json3_url(tracks)):
                return base(code), url
        # Auto captions exist for ~150 languages via machine translation; only trust the
        # spoken language's own track.
        if original and base(original) == base(target):
            for code in (f"{original}-orig", original):
                if url := _json3_url(auto.get(code)):
                    return base(original), url
    else:
        # Spoken language unknown: take the only uploaded track, or English if there are several.
        codes = list(manual) if len(manual) == 1 else [c for c in manual if base(c) == "en"]
        for code in codes:
            if url := _json3_url(manual[code]):
                return base(code), url
    return None


# --------------------------------------------------------------------------------------
# Download
# --------------------------------------------------------------------------------------


def _ffmpeg_path() -> str | None:
    try:
        import imageio_ffmpeg

        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return shutil.which("ffmpeg")


def _js_runtimes() -> dict:
    # YouTube needs a JavaScript runtime; yt-dlp only looks for Deno unless told otherwise.
    return {name: {} for name in ("deno", "node", "bun") if shutil.which(name)} or {"deno": {}}


def _friendly(exc: Exception) -> str:
    msg = re.sub(r"^ERROR:\s*", "", str(exc)).strip()
    msg = re.sub(r"^\[[^\]]+\]\s*[\w-]+:\s*", "", msg)  # drop the "[youtube] <id>: " prefix
    msg = msg.split("\n")[0][:300]
    return f"Could not download this video: {msg or exc.__class__.__name__}. {UPDATE_HINT}"


def download(
    url: str,
    dest_dir: str | Path,
    stem: str | None = None,
    *,
    want_captions: bool = False,
    language: str | None = None,
    on_progress: Callable[[float], None] | None = None,
    should_cancel: Callable[[], bool] | None = None,
    on_status: Callable[[str], None] | None = None,
    on_title: Callable[[str], None] | None = None,
) -> DownloadResult:
    """Download one video as MP4 into `dest_dir`.

    The file is named `<stem>.mp4`, or after the video's title when `stem` is None.
    """
    try:
        import yt_dlp
        from yt_dlp.utils import DownloadCancelled as YtCancelled
        from yt_dlp.utils import DownloadError as YtError
        from yt_dlp.utils import match_filter_func
    except ImportError as exc:
        raise DownloadError("Link downloads need the 'yt-dlp' package. Restart the app with "
                            "start.bat / start.sh to install it.") from exc

    url = validate_url(url)
    dest_dir = Path(dest_dir)
    dest_dir.mkdir(parents=True, exist_ok=True)
    parts_done = 0
    title_sent = False

    def progress_hook(d: dict) -> None:
        nonlocal parts_done, title_sent
        if should_cancel and should_cancel():
            raise YtCancelled()
        if on_title and not title_sent and (d.get("info_dict") or {}).get("title"):
            title_sent = True
            on_title(d["info_dict"]["title"])
        if d.get("status") == "finished":
            parts_done += 1
        elif d.get("status") == "downloading" and on_progress:
            total = d.get("total_bytes") or d.get("total_bytes_estimate")
            frac = min(d.get("downloaded_bytes", 0) / total, 1.0) if total else 0.0
            # The first file (video) is nearly all of the download; audio is the last 5%.
            on_progress(0.95 * frac if parts_done == 0 else min(0.95 + 0.05 * frac, 1.0))

    def postprocessor_hook(d: dict) -> None:
        if should_cancel and should_cancel():
            raise YtCancelled()
        if d.get("status") == "started" and on_status:
            on_status("Finishing the video file")

    name = stem.replace("%", "%%") if stem else "%(title).150B [%(id)s]"
    opts = {
        "outtmpl": str(dest_dir / f"{name}.%(ext)s"),
        "format": "bv*+ba/b",
        # Up to 1080p, preferring H.264 + AAC so the file plays everywhere.
        "format_sort": ["res:1080", "vcodec:h264", "acodec:aac"],
        "merge_output_format": "mp4",
        "noplaylist": True,
        "playlist_items": "1",
        "match_filter": match_filter_func("!is_live"),
        "windowsfilenames": True,
        "quiet": True,
        "no_warnings": True,
        "noprogress": True,
        "socket_timeout": 20,
        "retries": 3,
        "progress_hooks": [progress_hook],
        "postprocessor_hooks": [postprocessor_hook],
        "js_runtimes": _js_runtimes(),
        "logger": log,
    }
    if ffmpeg := _ffmpeg_path():
        opts["ffmpeg_location"] = ffmpeg

    if on_status:
        on_status("Looking up the video")
    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=True)
            if info and info.get("entries"):
                info = next((e for e in info["entries"] if e), None)
            downloads = (info or {}).get("requested_downloads") or []
            if not downloads:
                raise DownloadError("Nothing was downloaded. Live streams and playlists without "
                                    "videos aren't supported.")
            path = Path(downloads[0]["filepath"])
            result = DownloadResult(
                path=path,
                title=info.get("title") or path.stem,
                filename=safe_filename(info.get("title") or path.stem, path.suffix.lstrip(".") or "mp4"),
                duration=float(info.get("duration") or 0.0),
            )
            if want_captions and (picked := pick_captions(info, language)):
                try:
                    lang, caption_url = picked
                    segments = parse_json3(ydl.urlopen(caption_url).read())
                    if segments:
                        result.segments, result.language = segments, lang
                except Exception as exc:  # fall back to speech recognition
                    log.warning("Could not fetch captions (%s); transcribing instead", exc)
            return result
    except YtCancelled as exc:
        raise DownloadCancelled() from exc
    except YtError as exc:
        raise DownloadError(_friendly(exc)) from exc
