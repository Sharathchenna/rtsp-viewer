# rtsp-viewer
<ins>**rtsp-viewer**</ins><br/>
FFmpeg Tkinter-based RTSP viewer for IP cameras or rtsp streams. Features a scrollable stream sidebar, hotkey support, active feed highlighting, and threaded OpenCV video playback.<br/>
Configurable by config.json: url, stream name, hotkeys, and comments. <br/>
<br/>
<ins>**rtsp-viewer-vlc**</ins><br/>
VLC TKinter-based RTSP viewer for IP cameras or rtsp streams. Basically the original version was having my Raspberry pi limping along, and using embedded VLC increased performance significantly. <br/>
Shows two cameras side by side (1x2), remembers the last streams you had open and auto-plays them on launch, and the video resizes with the window. <br/>
Configurable by config.json: url, stream name, and hotkeys. <br/>
<br/>
<ins>**Hotkeys**</ins><br/>
F - Fullscreen<br/>
ESC - Escape Fullscreen<br/>
A - Aspect Ratio: Aspect/Fill toggle<br/>
<br/>
<ins>**Installation (Linux / Raspberry Pi)**</ins><br/>
The VLC version needs Python's Tkinter, the VLC player, and the Python VLC bindings.<br/>
<br/>
On Debian / Ubuntu / Raspberry Pi OS:

```bash
sudo apt update
sudo apt install -y python3 python3-tk vlc python3-vlc
git clone https://github.com/Sharathchenna/rtsp-viewer.git
cd rtsp-viewer/rtsp-viewer-vlc
python3 rtsp-viewer.py
```

Put your camera RTSP URLs in `rtsp-viewer-vlc/config.json`. The first two streams load automatically on the first run; after that it remembers whatever you last had on screen (stored in `last_session.json`).<br/>
<br/>
<ins>**Raspberry Pi desktop icon (for non-technical users)**</ins><br/>
To get a double-click "Camera Viewer" icon on the desktop, run this once on the Pi:

```bash
cd rtsp-viewer/rtsp-viewer-vlc
bash install-desktop.sh
```

This creates a **Camera Viewer** icon on the Desktop (and in the Sound & Video menu). Double-click it to open the cameras — no terminal needed.<br/>
<br/>
To open the cameras automatically on boot, copy the launcher into autostart:

```bash
mkdir -p ~/.config/autostart
cp ~/Desktop/camera-viewer.desktop ~/.config/autostart/
```

<br/>
<ins>**FULL AI TRANSPARENCY:**</ins><br/>
This was AI-aided by Google Gemini and ChatGPT.</br>
<br/>
Also in the config.json are a bunch of actual rtsp streams from South Korean traffic cameras https://www.data.go.kr/data/15063717/fileData.do which is pretty cool.
