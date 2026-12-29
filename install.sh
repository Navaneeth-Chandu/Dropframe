#!/usr/bin/env bash
set -euo pipefail

APP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
APP_ID="io.github.dropframe.App"
BIN_DIR="${HOME}/.local/bin"
APPS_DIR="${HOME}/.local/share/applications"
ICON_DIR="${HOME}/.local/share/icons/hicolor/scalable/apps"

mkdir -p "$BIN_DIR" "$APPS_DIR" "$ICON_DIR"

# Install icon
cp "${APP_DIR}/data/icons/${APP_ID}.svg" "${ICON_DIR}/${APP_ID}.svg"

# Install launcher script
cat > "${BIN_DIR}/dropframe" <<EOF
#!/usr/bin/env bash
export PATH="\${HOME}/.local/bin:\${PATH}"
export PYTHONPATH="${APP_DIR}\${PYTHONPATH:+:\$PYTHONPATH}"
exec python3 "${APP_DIR}/main.py" "\$@"
EOF
chmod +x "${BIN_DIR}/dropframe"

# Install desktop entry
cat > "${APPS_DIR}/${APP_ID}.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=Dropframe
GenericName=Media Downloader
Comment=Fast native Linux media & audio downloader powered by yt-dlp and FFmpeg
Exec=${BIN_DIR}/dropframe %U
Icon=${APP_ID}
Terminal=false
Categories=AudioVideo;Network;Utility;
Keywords=video;audio;download;youtube;mp4;mp3;playlist;yt-dlp;
StartupWMClass=${APP_ID}
StartupNotify=true
EOF

# Refresh icon and desktop caches if available
if command -v gtk-update-icon-cache >/dev/null 2>&1; then
  gtk-update-icon-cache -f -t "${HOME}/.local/share/icons/hicolor" >/dev/null 2>&1 || true
fi
if command -v update-desktop-database >/dev/null 2>&1; then
  update-desktop-database "$APPS_DIR" >/dev/null 2>&1 || true
fi

echo "Dropframe installed successfully!"
echo "  Launcher: ${BIN_DIR}/dropframe"
echo "  Desktop:  ${APPS_DIR}/${APP_ID}.desktop"
echo "  Icon:     ${ICON_DIR}/${APP_ID}.svg"

missing=()
for cmd in python3 yt-dlp ffmpeg ffprobe ssh-keygen vlc; do
  command -v "$cmd" >/dev/null 2>&1 || missing+=("$cmd")
done
if command -v python3 >/dev/null 2>&1; then
  python3 -c "import gi; gi.require_version('Gtk', '4.0'); gi.require_version('Adw', '1'); from gi.repository import Gtk, Adw" >/dev/null 2>&1 || missing+=("python3-gi/GTK4/Libadwaita")
  python3 -c "import requests" >/dev/null 2>&1 || missing+=("python3-requests")
  python3 -c "import vlc" >/dev/null 2>&1 || missing+=("python3-vlc")
fi
if (( ${#missing[@]} > 0 )); then
  echo ""
  echo "Warning: missing runtime dependencies: ${missing[*]}"
  echo "Install them with your distro package manager before running 'dropframe'."
fi

optional_yt=()
if command -v python3 >/dev/null 2>&1; then
  python3 -c "import secretstorage" >/dev/null 2>&1 || optional_yt+=("secretstorage (GNOME Keyring browser cookies)")
  python3 -c "import yt_dlp_ejs" >/dev/null 2>&1 || optional_yt+=("yt-dlp-ejs (YouTube JS challenge solver)")
fi
if ! command -v deno >/dev/null 2>&1 \
   && [[ ! -x "${HOME}/.local/bin/deno" && ! -x "${HOME}/.deno/bin/deno" ]] \
   && ! command -v node >/dev/null 2>&1 \
   && ! command -v bun >/dev/null 2>&1; then
  optional_yt+=("deno or node (JS runtime for signed-in YouTube formats)")
fi
if (( ${#optional_yt[@]} > 0 )); then
  echo ""
  echo "Optional (recommended for signed-in YouTube downloads):"
  for item in "${optional_yt[@]}"; do
    echo "  - ${item}"
  done
  echo "See README.md ('Signed-In YouTube Setup on a Fresh System') for install commands."
fi
