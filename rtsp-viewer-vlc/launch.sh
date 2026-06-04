#!/usr/bin/env bash
# Launch the RTSP viewer from its own folder, no matter where it's called from.
cd "$(dirname "$0")" || exit 1
exec python3 rtsp-viewer.py
