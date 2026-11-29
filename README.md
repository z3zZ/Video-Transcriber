# Video Transcriber

Turn any video (or audio file) into a text transcript, entirely on your own computer.
Drop a file into the browser, or paste a YouTube or TikTok link to download the video as
well. Watch the transcript appear line by line, then copy it or download it as plain text,
subtitles (SRT/VTT) or JSON.

![Video Transcriber screenshot](docs/screenshot.jpg)

- **Private and offline.** Speech recognition runs locally with
  [faster-whisper](https://github.com/SYSTRAN/faster-whisper) (OpenAI's Whisper model).
  Your videos never leave your machine. The internet is only used to download each model
  once, and to fetch a video when you paste a link.
- **YouTube and TikTok links.** Paste a link and the app downloads the video (up to 1080p
  MP4), keeps it for playback and saving, and transcribes it.
- **Fast on NVIDIA GPUs**, and still works on any CPU.
- **No ffmpeg install needed.** Audio is decoded with the bundled PyAV libraries, and link
  downloads use an ffmpeg binary that is installed with the other dependencies.
- **Auto-detects the spoken language** (Whisper supports about 99) and can translate any of them to English.
- **Web app and command line**, which share the same engine.
- **Klokd styling with a high-contrast mode.** The toggle in the top-right corner switches
  to a black, white and yellow theme with thicker borders and focus outlines. Your choice is remembered.

---

## Quick start

### Windows installer (easiest)

Download **`VideoTranscriber-Setup-x.y.z.exe`** from the
[latest release](https://github.com/z3zZ/Video-Transcriber/releases/latest) and run it.

- The wizard installs the app for your user account (no administrator rights needed) and
  adds a Start menu entry, an optional desktop shortcut, and an uninstaller.
- If Python isn't installed, the wizard offers to install it for you.
- The first start takes a few minutes while the app downloads its components. After
  that it starts in seconds.
- Windows may show a "Windows protected your PC" notice because the installer isn't
  code-signed. Choose **More info → Run anyway**.

To update, run a newer installer over the top; your transcripts are kept. Uninstalling
asks whether to delete your transcripts and downloaded videos as well.

### Windows (from source)

1. Install **Python 3.10 or newer** from [python.org](https://www.python.org/downloads/).
   During setup, tick **"Add python.exe to PATH"**.
2. Download or clone this repository.
3. Double-click **`start.bat`**.

The first launch takes a few minutes. It creates a private Python environment in `.venv`,
installs the dependencies, and adds the GPU libraries if it finds an NVIDIA card. Your
browser then opens at **http://localhost:8765**. Later launches start in seconds. After you
update the app, the launcher installs any newly required dependencies by itself.

**Desktop shortcut (optional):** to get a *Video Transcriber* icon on your desktop, run:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\create_shortcut.ps1
```

Add `-StartMenu` to put it in the Start menu as well. The shortcut can also be pinned to the
taskbar. It starts the app in a minimised console window, and closing that window stops the app.
If the app is already running, the shortcut just opens it in your browser again.

### macOS / Linux

```bash
./start.sh
```

### Manual setup (any OS)

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate      macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
pip install -r requirements-gpu.txt     # optional, NVIDIA GPUs only
python -m transcriber
```

---

## Using the web app

1. **Drop one or more videos** on the upload box, or click it to browse. You can also
   drop files anywhere on the page. Or **paste a YouTube or TikTok link** in the box
   underneath and press *Add* (see [Video links](#video-links)).
2. **Choose your options** (they're remembered for next time):
   | Option | What it does |
   | --- | --- |
   | **Model** | Bigger models are more accurate but slower. The recommended one is pre-selected for your hardware (see [Choosing a model](#choosing-a-model)). |
   | **Language** | Leave on *Auto-detect*, or pick the spoken language for slightly better accuracy. |
   | **Output** | *Original language* transcribes as spoken. *Translate to English* produces an English transcript from any language. |
   | **Skip silence** | Skips silent and music-only stretches. This is faster and stops Whisper inventing text during silence. Leave it on. |
3. **Watch it work.** Files are processed one at a time in a queue. The progress bar and
   transcript update live while it runs. Cancel stops a job at any point.
4. **Use the transcript:**
   - **Search** filters the transcript to matching lines and highlights the matches.
   - **Click a timestamp** to jump the video preview to that moment. The line being spoken
     is highlighted as the video plays.
   - **Copy text** copies the whole transcript, with or without timestamps (follows the
     *Timestamps* checkbox).
   - **Download** as:

     | Format | Use it for |
     | --- | --- |
     | Plain text `.txt` | Reading, notes, pasting into documents or AI tools |
     | Text with timestamps `.txt` | `[1:23] line…`, easy to scan and cite |
     | Subtitles `.srt` | Video players (VLC etc.), YouTube, video editors |
     | Web subtitles `.vtt` | HTML5 `<video>` captions |
     | JSON `.json` | Programs: segments with start and end times in seconds |

**High contrast:** the *High contrast* switch in the top bar swaps the Klokd theme for
pure black, white and yellow with 2–3px borders, bold focus rings and solid search
highlights. The setting is saved in your browser.

<img src="docs/screenshot-contrast.jpg" alt="High contrast mode" width="560">

Finished transcripts stay in the **Transcripts** list (saved in `data/jobs/`), so they're
still there after a restart. Delete any you don't need. Uploaded videos are deleted as
soon as transcription finishes, so their video preview is only available in the browser
tab you uploaded from.

### Video links

Paste a YouTube or TikTok link (videos, Shorts, `youtu.be` and `vm.tiktok.com` short links)
and press **Add**. The app then:

1. **Downloads the video** as an MP4, up to 1080p, into `data/media/`. Up to two downloads
   run at once, and they don't hold up transcriptions that are already queued.
2. **Transcribes it** with the options you chose, exactly like an uploaded file.
3. **Keeps the video.** The preview and click-to-seek timestamps keep working after a
   restart, and **Save video** stores the MP4 wherever you like. Deleting the transcript
   deletes the video as well.

**Use YouTube captions when available** skips speech recognition and uses the video's own
captions, which takes seconds instead of minutes. Quality depends on the captions: ones
written by the uploader are usually good, auto-generated ones have no punctuation. If the
video has none in the spoken language, the app transcribes as normal. Set **Language** to
ask for a specific caption language.

Only single videos are supported, not playlists or live streams. Private, age-restricted
and members-only videos can't be downloaded.

YouTube and TikTok change their sites often, and downloads can stop working until the
downloader ([yt-dlp](https://github.com/yt-dlp/yt-dlp)) catches up. Update it with:

```
start.bat update          (macOS/Linux: ./start.sh update)
```

YouTube downloads also need a JavaScript runtime. [Node.js](https://nodejs.org/) or
[Deno](https://deno.com/) is picked up automatically if it is installed.

> Downloading from YouTube or TikTok is against their terms of service. Use this for your
> own videos or ones you have permission to download.

> **Stopping the app:** close the console window, or press `Ctrl+C` in it.

---

## Command line

Process files without the browser, for example a whole folder in one go:

```bash
python -m transcriber transcribe lecture.mp4
python -m transcriber transcribe *.mp4 -f srt -f txt -o transcripts/
python -m transcriber transcribe interview.mkv --language de --translate --verbose
python -m transcriber transcribe https://youtu.be/VIDEO_ID -f srt -o downloads/
```

A link is downloaded into the output folder (the current folder if you don't pass `-o`)
and then transcribed next to it.

| Flag | Meaning |
| --- | --- |
| `-m, --model` | `tiny`, `base`, `small`, `medium`, `large-v3-turbo`, `large-v3`, `distil-large-v3` |
| `-l, --language` | Spoken language code (`en`, `es`, `de`, …). Default: auto-detect |
| `-f, --format` | `txt`, `timestamped`, `srt`, `vtt`, `json`. Repeat for several. Default: `txt` |
| `-o, --output-dir` | Where to write files. Default: next to each video |
| `--translate` | Output English, whatever the spoken language |
| `--no-vad` | Don't skip silence |
| `--device` | `auto` (default), `cuda` or `cpu` |
| `-v, --verbose` | Print each line as it's transcribed |

On Windows without activating the environment, use `.venv\Scripts\python -m transcriber …`
(or `start.bat transcribe …`).

### Server options

```bash
python -m transcriber --port 9000          # different port
python -m transcriber --no-browser         # don't open a browser tab
python -m transcriber --host 0.0.0.0       # allow other devices on your network (see Security)
python -m transcriber --device cpu         # force CPU
python -m transcriber --data-dir D:\transcripts
```

The environment variables `VT_DATA_DIR` and `VT_DEVICE` work too.

---

## Choosing a model

The first time you use a model it downloads automatically from Hugging Face and is
cached in `~/.cache/huggingface`.

| Model | Download | Speed | Accuracy | Good for |
| --- | --- | --- | --- | --- |
| `tiny` | 75 MB | ★★★★★ | ★☆☆☆☆ | Quick tests |
| `base` | 145 MB | ★★★★☆ | ★★☆☆☆ | Clear speech on slow PCs |
| `small` | 490 MB | ★★★☆☆ | ★★★☆☆ | **Default on CPU** |
| `medium` | 1.5 GB | ★★☆☆☆ | ★★★★☆ | Accuracy on CPU, if you can wait |
| `large-v3-turbo` | 1.6 GB | ★★★★☆ (GPU) | ★★★★★ | **Default on GPU** |
| `large-v3` | 3 GB | ★☆☆☆☆ | ★★★★★ | Maximum accuracy, hard audio |
| `distil-large-v3` | 1.5 GB | ★★★★☆ (GPU) | ★★★★☆ | English only |

Rough speed: on an RTX 3060, `large-v3-turbo` transcribes an hour of video in a few
minutes. On a CPU, `small` runs at about real-time speed or faster, depending on the processor.

---

## How it works

```
 Browser (static/index.html + app.js)
   │  1. POST /api/jobs (multipart upload + options)
   │     or POST /api/jobs/url (a link: downloaded by transcriber/downloader.py with yt-dlp)
   │  2. GET  /api/jobs/{id}?since=N   ← polled every second; returns new segments only
   │  3. GET  /api/jobs/{id}/download/{txt|timestamped|srt|vtt|json}
   ▼
 FastAPI server (transcriber/server.py)
   │  saves the upload to data/uploads/, queues a job
   ▼
 JobManager (transcriber/jobs.py)
   │  one background worker thread, FIFO queue, cancel flags,
   │  job history persisted as JSON in data/jobs/
   ▼
 Engine (transcriber/engine.py)
   │  • picks the GPU (CUDA float16) if cuBLAS/cuDNN can be loaded, otherwise CPU (int8)
   │  • keeps one Whisper model loaded in memory and reuses it between jobs
   │  • faster-whisper → PyAV decodes the audio track straight from the video
   │  • Silero VAD skips silence; segments stream back with progress
   │  • if the GPU fails mid-run, it retries automatically on CPU
   ▼
 Formatters (transcriber/formats.py) → TXT / SRT / VTT / JSON
```

### Project layout

```
video-transcriber/
├── start.bat / start.sh       one-click launchers (first run installs everything)
├── requirements*.txt          runtime, GPU and dev dependencies
├── pyproject.toml             packaging (`pip install .` gives a `video-transcriber` command)
├── transcriber/
│   ├── __main__.py            entry point: web server (default) and CLI
│   ├── server.py              REST API and static file serving
│   ├── jobs.py                background queue and history
│   ├── downloader.py          YouTube/TikTok downloads and captions (yt-dlp)
│   ├── engine.py              faster-whisper wrapper, GPU detection, fallback
│   ├── formats.py             transcript renderers
│   └── static/                web UI (plain HTML/CSS/JS, no build step) + bundled JetBrains Mono
├── installer/                 Inno Setup script for the Windows setup wizard (built by GitHub Actions)
├── tests/                     pytest suite (the API tests use a fake engine, so no model is needed)
├── scripts/make_sample_video.py   builds a test MP4 from a WAV without ffmpeg
└── data/                      created at runtime: uploads, downloaded videos, transcript history (git-ignored)
```

### REST API

| Method | Path | Description |
| --- | --- | --- |
| `GET` | `/api/info` | Device, default model, available models, languages, formats |
| `POST` | `/api/jobs` | Multipart form: `file`, optional `model`, `language`, `task` (`transcribe`/`translate`), `vad` |
| `POST` | `/api/jobs/url` | JSON: `url` (YouTube or TikTok), optional `model`, `language`, `task`, `vad`, `captions` |
| `GET` | `/api/jobs/{id}/media` | The video kept for a link job. Add `?download=1` to save it |
| `GET` | `/api/jobs` | All jobs (summaries, newest first) |
| `GET` | `/api/jobs/{id}?since=N` | Status, progress, and segments from index `N` |
| `POST` | `/api/jobs/{id}/cancel` | Cancel a queued or running job |
| `DELETE` | `/api/jobs/{id}` | Delete a job and its transcript |
| `GET` | `/api/jobs/{id}/download/{fmt}` | Download as `txt`, `timestamped`, `srt`, `vtt` or `json` |

Interactive API docs are at http://localhost:8765/docs while the app is running.

---

## Development

```bash
pip install -r requirements-dev.txt
python -m pytest
```

To try the engine end-to-end without a real video, generate one. On Windows, PowerShell's
`System.Speech` can produce a speech WAV:

```bash
python scripts/make_sample_video.py speech.wav sample.mp4
python -m transcriber transcribe sample.mp4 -m tiny -v
```

---

## Troubleshooting

| Problem | Fix |
| --- | --- |
| Badge says **"Running on CPU"** but you have an NVIDIA GPU | Install the GPU libraries with `.venv\Scripts\python -m pip install -r requirements-gpu.txt` and restart. Also update your NVIDIA driver (CUDA 12 support needed). |
| First transcription seems stuck on "Loading model" | It's downloading the model (up to 3 GB for `large-v3`). Later runs start in seconds. |
| "No readable audio track was found in this file" | The file has no audio stream, or it's damaged or DRM-protected. |
| Out of GPU memory | Use `large-v3-turbo` or `small` instead of `large-v3`, or close other GPU-heavy apps. |
| Text repeats or appears during silence | Keep **Skip silence** on, and set the language explicitly. |
| Last words like "thanks for watching" are missing | Whisper models often skip typical video outros. It's a known model quirk. |
| Port 8765 already in use | `python -m transcriber --port 9000` |
| A link fails with "Could not download this video" | Check the video plays in your browser without signing in. Then update the downloader with `start.bat update` and restart the app. |
| No box for pasting links | The downloader isn't installed. Start the app with `start.bat` / `start.sh` once so it installs the new dependencies. |

## Security

The app listens only on `127.0.0.1` by default, so only your computer can reach it. It has
no login. If you start it with `--host 0.0.0.0`, anyone on your network can upload files
and read your transcripts, so do that only on networks you trust.

Other websites open in your browser can't use the app behind your back: requests that
come from another site, or that reach the app under a name other than `localhost` /
`127.0.0.1`, are refused. Links are only accepted for YouTube and TikTok.

## License

MIT. See [LICENSE](LICENSE). Whisper models are released by OpenAI under the MIT license.
JetBrains Mono is bundled under the SIL Open Font License (`transcriber/static/fonts/OFL.txt`).
