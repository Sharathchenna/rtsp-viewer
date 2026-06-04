#!/usr/bin/env bash
#
# Creates a double-click "Camera Viewer" icon on the Raspberry Pi desktop.
# Run this ONCE, from the rtsp-viewer-vlc folder:
#
#     bash install-desktop.sh
#
# After that, your parents just double-click the icon to open the cameras.

set -e

# Absolute path to this app's folder (works no matter where it was cloned).
APP_DIR="$(cd "$(dirname "$0")" && pwd)"

# Find the real Desktop folder (handles non-English Pi setups too).
DESKTOP_DIR="$(xdg-user-dir DESKTOP 2>/dev/null || true)"
[ -z "$DESKTOP_DIR" ] && DESKTOP_DIR="$HOME/Desktop"
mkdir -p "$DESKTOP_DIR" "$HOME/.local/share/applications"

# Make the launch script runnable.
chmod +x "$APP_DIR/launch.sh"

LAUNCHER="$DESKTOP_DIR/camera-viewer.desktop"

cat > "$LAUNCHER" <<EOF
[Desktop Entry]
Type=Application
Version=1.0
Name=Camera Viewer
Comment=Open the home cameras
Exec=bash "$APP_DIR/launch.sh"
Path=$APP_DIR
Icon=$APP_DIR/icon.png
Terminal=false
Categories=AudioVideo;Video;
EOF

chmod +x "$LAUNCHER"

# Also add it to the application menu (so it shows under "Sound & Video").
cp "$LAUNCHER" "$HOME/.local/share/applications/camera-viewer.desktop"

# Tell the file manager the icon is trusted, so double-click runs it
# without the "Execute / Display" prompt (works on most Pi OS versions).
gio set "$LAUNCHER" metadata::trusted true 2>/dev/null || true

echo "Done."
echo "A 'Camera Viewer' icon is now on the Desktop: $LAUNCHER"
echo "Double-click it to open the cameras."
