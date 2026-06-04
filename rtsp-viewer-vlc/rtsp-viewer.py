import tkinter as tk
import json
import os
import platform
import vlc
import time

# Resolve paths relative to this script, not the current working directory,
# so it works no matter where you launch it from.
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_FILE = os.path.join(BASE_DIR, "config.json")
STATE_FILE = os.path.join(BASE_DIR, "last_session.json")

WINDOW_WIDTH = 1100
WINDOW_HEIGHT = 650
SIDEBAR_WIDTH = 240
SIDEBAR_COLLAPSED = 32

NUM_SLOTS = 2  # two cameras side by side

BTN_FONT = ("Arial", 11)
BTN_HEIGHT = 2


class rtspviewer:
    def __init__(self, root):
        self.root = root
        self.root.title("rtsp-viewer")
        self.root.geometry(f"{WINDOW_WIDTH}x{WINDOW_HEIGHT}")
        self.root.minsize(WINDOW_WIDTH, WINDOW_HEIGHT)

        self.sidebar_visible = True
        self.fullscreen = False
        self.stream_buttons = {}

        # Which slots are showing which URL, and which slot the next click fills.
        self.slot_urls = [None] * NUM_SLOTS
        self.selected_slot = 0

        # ---------- Layout ----------
        self.sidebar_container = tk.Frame(root, width=SIDEBAR_WIDTH, bg="#1e1e1e")
        self.sidebar_container.pack(side="left", fill="y")
        self.sidebar_container.pack_propagate(False)

        # Toggle button
        self.toggle_btn = tk.Button(
            self.sidebar_container,
            text="◀",
            command=self.toggle_sidebar,
            bg="#1e1e1e",
            fg="white",
            relief="flat",
            font=("Arial", 12, "bold"),
        )
        self.toggle_btn.pack(anchor="ne", padx=4, pady=4)

        # Scrollable sidebar
        self.canvas = tk.Canvas(
            self.sidebar_container,
            bg="#1e1e1e",
            highlightthickness=0
        )
        self.scrollbar = tk.Scrollbar(
            self.sidebar_container,
            orient="vertical",
            command=self.canvas.yview
        )
        self.scrollable_frame = tk.Frame(self.canvas, bg="#1e1e1e")

        self.scrollable_frame.bind(
            "<Configure>",
            lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        )

        self.canvas_window = self.canvas.create_window(
            (0, 0),
            window=self.scrollable_frame,
            anchor="nw"
        )
        self.canvas.configure(yscrollcommand=self.scrollbar.set)

        self.canvas.pack(side="left", fill="both", expand=True)
        self.scrollbar.pack(side="right", fill="y")

        # Mouse enter/leave bindings (reliable on Linux/Pi)
        self.canvas.bind("<Enter>", self._bind_mousewheel)
        self.canvas.bind("<Leave>", self._unbind_mousewheel)
        self.canvas.bind("<Configure>", self._resize_sidebar)

        # ---------- Video area: two slots side by side ----------
        self.video_container = tk.Frame(root, bg="black")
        self.video_container.pack(side="right", fill="both", expand=True)

        # Equal-weight columns so each slot fills half and resizes with the window.
        self.video_container.grid_rowconfigure(0, weight=1)
        for c in range(NUM_SLOTS):
            self.video_container.grid_columnconfigure(c, weight=1, uniform="slot")

        self.slot_frames = []
        for i in range(NUM_SLOTS):
            frame = tk.Frame(
                self.video_container,
                bg="black",
                highlightthickness=2,
                highlightbackground="#222",
            )
            frame.grid(row=0, column=i, sticky="nsew", padx=1, pady=1)
            frame.bind("<Button-1>", lambda e, idx=i: self.select_slot(idx))
            self.slot_frames.append(frame)

        # ---------- VLC ----------
        self.instance = vlc.Instance(
            "--network-caching=400",
            "--rtsp-tcp",
            "--no-video-title-show",
            "--drop-late-frames",
            "--skip-frames",
            "--clock-jitter=0",
            "--clock-synchro=0",
        )

        # One player per slot.
        self.players = [self.instance.media_player_new() for _ in range(NUM_SLOTS)]

        # The video surface must exist before we hand its window id to VLC.
        self.root.update_idletasks()
        for player, frame in zip(self.players, self.slot_frames):
            self._embed_player(player, frame)

        # ---------- Load config ----------
        self.streams = self.load_config()
        self.build_sidebar()
        self.bind_hotkeys()

        # Fullscreen key
        self.root.bind("f", self.toggle_fullscreen)
        self.root.bind("<Escape>", self.exit_fullscreen)

        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

        self.update_highlight()

        # Restore the last session (or fall back to the first cameras).
        self.restore_session()

    # ================================
    # Embed a VLC player into a Tk frame (cross-platform)
    # ================================
    def _embed_player(self, player, frame):
        handle = frame.winfo_id()
        system = platform.system()
        if system == "Linux":          # Raspberry Pi / X11
            player.set_xwindow(handle)
        elif system == "Windows":
            player.set_hwnd(handle)
        elif system == "Darwin":        # macOS
            player.set_nsobject(handle)

    # ================================
    # Sidebar toggle
    # ================================
    def toggle_sidebar(self):
        if self.sidebar_visible:
            self.sidebar_container.config(width=SIDEBAR_COLLAPSED)
            self.canvas.pack_forget()
            self.scrollbar.pack_forget()
            self.toggle_btn.config(text="▶")
            self.sidebar_visible = False
        else:
            self.sidebar_container.config(width=SIDEBAR_WIDTH)
            self.canvas.pack(side="left", fill="both", expand=True)
            self.scrollbar.pack(side="right", fill="y")
            self.toggle_btn.config(text="◀")
            self.sidebar_visible = True

    def _resize_sidebar(self, event):
        # Force inner frame to match canvas width
        self.canvas.itemconfig(self.canvas_window, width=event.width)

    # ================================
    # Fullscreen
    # ================================
    def toggle_fullscreen(self, event=None):
        self.fullscreen = not self.fullscreen
        self.root.attributes("-fullscreen", self.fullscreen)

    def exit_fullscreen(self, event=None):
        self.fullscreen = False
        self.root.attributes("-fullscreen", False)

    # ================================
    # Config
    # ================================
    def load_config(self):
        with open(CONFIG_FILE, "r") as f:
            data = json.load(f)
        return data.get("streams", [])

    # ================================
    # Session persistence (remember last cameras)
    # ================================
    def save_session(self):
        try:
            with open(STATE_FILE, "w") as f:
                json.dump({"slots": self.slot_urls}, f, indent=2)
        except Exception as e:
            print(f"Could not save session: {e}")

    def restore_session(self):
        urls = None
        try:
            with open(STATE_FILE, "r") as f:
                data = json.load(f)
            saved = data.get("slots", [])
            # Pad/trim to the number of slots.
            urls = [saved[i] if i < len(saved) else None for i in range(NUM_SLOTS)]
        except Exception:
            urls = None

        # First run (no saved session): default to the first cameras in config.
        if not urls or not any(urls):
            urls = [None] * NUM_SLOTS
            for i in range(min(NUM_SLOTS, len(self.streams))):
                urls[i] = self.streams[i]["url"]

        for i, url in enumerate(urls):
            if url:
                self.play_on_slot(i, url, save=False)

        self.save_session()

    # ================================
    # Sidebar buttons
    # ================================
    def build_sidebar(self):
        title = tk.Label(
            self.scrollable_frame,
            text="CAMERAS",
            fg="white",
            bg="#1e1e1e",
            font=("Arial", 13, "bold"),
        )
        title.pack(pady=10)

        for stream in self.streams:
            url = stream["url"]
            btn = tk.Button(
                self.scrollable_frame,
                text=stream["name"],
                anchor="w",
                command=lambda u=url: self.assign_to_selected(u),
                bg="#2b2b2b",
                fg="white",
                relief="flat",
                font=("Arial", 12),
                height=2,
                padx=14,
                pady=6,
                bd=0,
                highlightthickness=0,
            )
            btn.pack(fill="x", padx=8, pady=4)
            self.stream_buttons[url] = btn

    # ================================
    # Hotkeys
    # ================================
    def bind_hotkeys(self):
        for stream in self.streams:
            key = f"<{stream['hotkey']}>"
            self.root.bind(
                key,
                lambda e, url=stream["url"]: self.assign_to_selected(url),
            )

    # ================================
    # Slot selection + assignment
    # ================================
    def select_slot(self, index):
        self.selected_slot = index
        self.update_highlight()

    def update_highlight(self):
        # Blue border on the slot that the next camera click will fill.
        for i, frame in enumerate(self.slot_frames):
            frame.config(
                highlightbackground="#3a6ea5" if i == self.selected_slot else "#222"
            )
        # Blue button background for cameras currently on screen.
        for url, btn in self.stream_buttons.items():
            btn.config(bg="#3a6ea5" if url in self.slot_urls else "#2b2b2b")

    def assign_to_selected(self, url):
        """Put a camera in the selected slot, then advance to the next slot."""
        self.play_on_slot(self.selected_slot, url)
        self.selected_slot = (self.selected_slot + 1) % NUM_SLOTS
        self.update_highlight()

    # ================================
    # Playback
    # ================================
    def play_on_slot(self, slot, url, save=True):
        if self.slot_urls[slot] == url:
            return

        print(f"Slot {slot}: {url}")
        self.slot_urls[slot] = url

        player = self.players[slot]
        player.stop()
        media = self.instance.media_new(url)
        player.set_media(media)
        # Small delay so VLC releases the previous stream cleanly before replaying.
        self.root.after(150, player.play)

        if save:
            self.save_session()
        self.update_highlight()

    # ================================
    # Cleanup
    # ================================
    def on_close(self):
        for player in self.players:
            player.stop()
        time.sleep(0.2)
        self.root.destroy()

    # ================================
    # Scroll wheel
    # ================================
    def _bind_mousewheel(self, event=None):
        # Windows / Mac
        self.canvas.bind_all("<MouseWheel>", self._on_mousewheel)
        # Linux (Raspberry Pi)
        self.canvas.bind_all("<Button-4>", self._on_mousewheel_linux)
        self.canvas.bind_all("<Button-5>", self._on_mousewheel_linux)

    def _unbind_mousewheel(self, event=None):
        self.canvas.unbind_all("<MouseWheel>")
        self.canvas.unbind_all("<Button-4>")
        self.canvas.unbind_all("<Button-5>")

    def _on_mousewheel(self, event):
        self.canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    def _on_mousewheel_linux(self, event):
        if event.num == 4:
            self.canvas.yview_scroll(-1, "units")
        elif event.num == 5:
            self.canvas.yview_scroll(1, "units")


if __name__ == "__main__":
    root = tk.Tk()
    app = rtspviewer(root)
    root.mainloop()
