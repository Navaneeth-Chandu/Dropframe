<p align="center">
  <img src="data/icons/dropframe-wordmark.svg" alt="Dropframe" width="460">
</p>

<p align="center">
  <strong>Native Linux OSINT Media Acquisition, Evidence Sealing &amp; Frame Review Suite</strong><br>
  Built with Python, GTK 4, Libadwaita, <code>yt-dlp</code>, FFmpeg, OpenSSH &amp; LibVLC
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Platform-Linux%20%7C%20GTK4%20%2F%20Wayland-0d9488?style=flat-square" alt="Linux GTK4 Wayland">
  <img src="https://img.shields.io/badge/Mode-OSINT%20%26%20Evidence%20Capture-14b8a6?style=flat-square" alt="OSINT Evidence Capture">
  <img src="https://img.shields.io/badge/Integrity-SHA--256%20%2B%20OpenSSH%20Ed25519-0284c7?style=flat-square" alt="SHA-256 and OpenSSH">
  <img src="https://img.shields.io/badge/Player-LibVLC%203.x%20(RV32)-f59e0b?style=flat-square" alt="LibVLC Player">
  <img src="https://img.shields.io/badge/License-MIT-22c55e?style=flat-square" alt="MIT License">
</p>

---

**Dropframe** is a desktop tool for capturing, archiving, verifying, and reviewing online video and audio media on Linux. It combines a fast quality-first downloader and embedded **LibVLC** player with a dedicated **Evidence Mode** designed for OSINT and digital-media preservation workflows.

---

## Screenshots

### Evidence Capture & Format Analysis
| Evidence Mode (Raw Acquisition) | Format Probe (Up to 4K / 2160p) |
| :---: | :---: |
| ![Dropframe Evidence Mode](docs/screenshots/01-fetch-evidence.png) | ![Dropframe Format Analysis](docs/screenshots/02-fetch-probe.png) |

### Case Verification & Live Transfers
| Evidence Cases (`Verify` / `Report` / `Export`) | Concurrent Transfer Queue |
| :---: | :---: |
| ![Dropframe Evidence Cases](docs/screenshots/03-cases.png) | ![Dropframe Transfer Queue](docs/screenshots/04-queue.png) |

### Built-in LibVLC Frame Review (Wayland Native)
![Dropframe Built-in VLC Player](docs/screenshots/05-player.png)

---

## Evidence Acquisition Pipeline

```mermaid
flowchart LR
    A["Target URL<br/>(http / https)"] --> B["Raw yt-dlp Capture<br/>--ignore-config --fixup never<br/>-f 'bv*,ba' -- &lt;url&gt;"]
    B --> C["Local Case Folder<br/>~/Dropframe-Cases/&lt;id&gt;/"]
    C --> D["Static report.html<br/>(CSP-locked, escaped)"]
    D --> E["manifest.json<br/>(SHA-256 + byte size)"]
    E --> F["manifest.json.sig<br/>(ssh-keygen -Y sign)"]
    F --> G["Seal Read-Only (0444)"]
    G --> H["Verify<br/>PASS / MODIFIED / MISSING<br/>ADDED / BAD SIGNATURE"]
    G --> I["Redacted Export Copy<br/>(strips headers, tokens, IPv4)"]
```

### Case Folder Layout

```text
~/Dropframe-Cases/<YYYYMMDDTHHMMSSZ-8hex>/
├── media/              # Untouched raw streams: capture.<format_id>.<ext>
├── metadata/           # Sidecar .info.json & thumbnail
├── capture.json        # Redacted URL, UTC start/end, tool versions, yt-dlp args
├── report.html         # Self-contained HTML report (zero JS, zero remote assets)
├── manifest.json       # SHA-256 & byte size of every file except itself and .sig
└── manifest.json.sig   # Detached OpenSSH signature (namespace: dropframe)
```

Signing keys and `allowed_signers` are stored **outside** case folders at `~/.config/dropframe/evidence/` (`0700` dir, `0600` private key).

---

## Capabilities

- **Evidence Mode (OSINT Preservation):**
  - Captures raw untouched video/audio streams with no merging, remuxing, transcoding, trimming, or tag embedding.
  - Generates local timestamp + random hex case IDs — **never** built from untrusted remote titles.
  - Rejects symlinks and path escapes (`os.walk(..., followlinks=False)` + `O_NOFOLLOW` hashing).
  - Marks failed or cancelled captures `incomplete` and refuses to seal them.
  - Produces a static, CSP-locked `report.html` before hashing, seals files read-only (`0444`), and signs `manifest.json` with `ssh-keygen -Y sign`.
  - Exports **redacted copies** for sharing (scrubbing HTTP headers, cookies, signed URL query params, and IPv4 addresses) clearly labeled as *not the signed original*.
- **Format, Playlist & Metadata Analysis:**
  - Instant oEmbed / OpenGraph previews while `yt-dlp` probes resolutions (`2160p` down to `360p`), FPS, codecs, and sizes.
  - Audio extraction (`MP3`, `M4A`, `OPUS`, `FLAC`, `WAV`), thumbnail capture (`JPG`), and clip trimming (`start → end`).
  - Smart playlist downloader (up to **500 items**, YouTube/Music, SoundCloud sets, Vimeo showcases, Bandcamp albums): auto-loads pasted playlist links (normalizing bare URLs), shows a loading spinner card, offers `Best (Auto)` / `1440p`–`360p MP4` / `MP3` / `M4A` / `FLAC` presets, folder picker, optional `01 - Title` file numbering, **ID-based (`.dropframe-archive.json`) + Unicode/fullwidth-safe duplicate filtering** (auto-skips already-saved and queued items with `Download Missing (N)`), skipped unavailable counts, and ordered `1 → 2 → 3` queue downloads.
- **Built-in LibVLC Player:**
  - Plays any downloaded or local video, audio file, or stream right inside Dropframe using LibVLC `RV32` callbacks rendered straight to native GTK 4 `Gdk.MemoryTexture` (works on Wayland & X11).
  - Automatically crops decoder padding, locks true Display Aspect Ratio (`16:9`, `9:16`, `4:3`, `21:9`, anamorphic, rotated video), and syncs desired volume/mute over **PipeWire / PulseAudio** (prevents silent `0%` playback from stale WirePlumber stream volume), with manual Fit/Fill/Ratio overrides, speed (`0.5×–2.0×`), audio/subtitle track switching, external `.srt`/`.ass`/`.vtt` loading, drag-and-drop, and fullscreen (`F`).
- **Library, Queue & Authentication:**
  - 1–5 parallel transfers with live progress, speed, ETA, cancel, persistent history, and **immediate auto-restart for failed downloads** (configurable `1–10` retries in *Preferences → General*, skipping non-retryable folder and sign-in errors).
  - Optional **Use Browser Cookies** (`Brave`, including `Brave-Browser-Nightly`, `Chrome`, `Chromium`, `Firefox`, `Edge`, `Vivaldi`) or **`cookies.txt`** in *Preferences → Engine* for signing in with your own browser session when YouTube asks to verify sign-in, paired with gentler `--concurrent-fragments 4` burst limits.
  - Searchable/filterable local library with async `ffmpeg` thumbnails and `ffprobe` metadata — **Evidence case files are protected from Library deletion**.

---

## Troubleshooting YouTube Sign-In Prompts

If a download shows **`YouTube asked for sign-in to verify your session`**, click **`Sign In…`** directly on the failed row in **Queue** (or open **Preferences → Engine → YouTube Account Session → Sign in to YouTube…**):

1. Click **Open YouTube** to sign in inside your regular browser *(Google blocks embedded login windows, and Dropframe never sees or stores your password)*.
2. Select your signed-in browser (e.g., **Brave** / **Chrome** / **Firefox** — auto-detects `Brave-Browser-Nightly`) or import an exported **`cookies.txt`**.
3. Click **Test Sign-In** (optional) and **Save & Use**.
4. Under **General**, lower **Parallel Downloads** to **`1`** for large playlists — signing in clears signed-out prompts, but YouTube still rate-limits heavy bursts.

*(Sign-in/verification errors are intentionally not auto-retried so Dropframe won't hammer YouTube in a loop.)*

---

## Manual CLI Signature Verification

You can verify any sealed case independently without Dropframe:

```bash
ssh-keygen -Y verify \
  -f ~/.config/dropframe/evidence/allowed_signers \
  -I dropframe-local \
  -n dropframe \
  -s manifest.json.sig < manifest.json
```

---

## Requirements & Install

- Linux with **GTK 4**, **Libadwaita 1**, **PyGObject (`gi`)**, Python 3.10+
- **`yt-dlp`**, **`ffmpeg` / `ffprobe`**, **`openssh` (`ssh-keygen`)**
- **`vlc` / `libvlc`** and **`python3-vlc`** (for the built-in VLC player)
- Python **`requests`**
- *(Optional, for signed-in YouTube downloads)* Python **`secretstorage`** (GNOME Keyring Chromium/Brave cookie decryption), **`yt-dlp-ejs`** (matching your `yt-dlp` version), and **`deno`** or **`node`**

```bash
git clone https://github.com/Navaneeth-Chandu/Dropframe.git
cd Dropframe
chmod +x install.sh && ./install.sh
dropframe
```

To open any media file directly in the built-in VLC player:

```bash
dropframe "/path/to/capture.mkv"
```

### Signed-In YouTube Setup on a Fresh System

If you plan to use **Sign in to YouTube…** (browser cookies on Linux/GNOME), install these optional helper tools so `yt-dlp` can decrypt browser cookies and resolve signed-in video formats:

```bash
# 1. GNOME Keyring cookie decryption + yt-dlp challenge solver
#    (add --break-system-packages on Fedora/Debian externally-managed Python)
python3 -m pip install --user secretstorage yt-dlp-ejs

# 2. JavaScript runtime (install Node.js from your distro, or Deno into ~/.local/bin)
curl -fsSL https://github.com/denoland/deno/releases/latest/download/deno-x86_64-unknown-linux-gnu.zip -o /tmp/deno.zip \
  && python3 -m zipfile -e /tmp/deno.zip ~/.local/bin \
  && chmod +x ~/.local/bin/deno && rm -f /tmp/deno.zip
```

> **Note:** If `yt-dlp` warns that your `yt-dlp-ejs` version is newer than it supports, pin the exact version it names (for example: `python3 -m pip install --user "yt-dlp-ejs==0.8.0"` for `yt-dlp 2026.11.23`).

---

## Security Documentation & Limits

- [docs/evidence-mode.md](docs/evidence-mode.md) — Evidence Mode threat model, design, test results, and limits
- [SECURITY_JOURNAL.md](SECURITY_JOURNAL.md) — Threat model, PoC-verified findings, and ongoing hardening journal

> **Known Limits:** Shows files match what was signed. Does not prove content is true or when it was captured. Not certified for court use.

---

## License

Licensed under the [MIT License](LICENSE).
