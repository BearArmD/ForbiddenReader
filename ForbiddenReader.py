"""
ForbiddenReader.py — Forbidden Cheese Development
Document-to-speech pipeline: txt / md / docx / pdf -> clean text -> Piper TTS

Dependencies (run once):
    pip install python-docx pymupdf Pillow opencv-python

Run:
    python ForbiddenReader.py
"""

import tkinter as tk
from tkinter import filedialog, messagebox
import subprocess
import configparser
import sys
import os
import re
import time
import wave
import tempfile
import threading
import winsound

# ─── APP DIRECTORY (works both as .py and as PyInstaller .exe) ────────────────
if getattr(sys, "frozen", False):
    APP_DIR = os.path.dirname(sys.executable)   # next to the .exe
else:
    APP_DIR = os.path.dirname(os.path.abspath(__file__))

CONFIG_FILE = os.path.join(APP_DIR, "config.ini")

# ─── CONSTANTS ────────────────────────────────────────────────────────────────
MIN_CHUNK   = 120   # chars — short paragraphs below this get merged with next
LOGO_HEIGHT = 40    # px   — logo height in toolbar

# UI colours (defined early — wizard uses them too)
DARK_BG  = "#1a1a2e"
PANEL_BG = "#16213e"
ACCENT   = "#e94560"
BTN_FG   = "#dde1e7"
TEXT_BG  = "#0f3460"
TEXT_FG  = "#e0e0e0"
STS_BG   = "#0d0d1a"
STS_FG   = "#bbbbbb"

# ─── CONFIG LOAD / SAVE ───────────────────────────────────────────────────────

def load_config():
    """Read config.ini. Returns dict of paths, or None if file missing."""
    if not os.path.exists(CONFIG_FILE):
        return None
    cfg = configparser.ConfigParser()
    cfg.read(CONFIG_FILE, encoding="utf-8")
    p = cfg["paths"] if "paths" in cfg else {}
    return {
        "piper_exe":    p.get("piper_exe",    ""),
        "voice_model":  p.get("voice_model",  ""),
        "logo_path":    p.get("logo_path",    ""),
        "splash_video": p.get("splash_video", ""),
        "splash_wav":   p.get("splash_wav",   ""),
    }

def save_config(d):
    """Write dict of paths to config.ini."""
    cfg = configparser.ConfigParser()
    cfg["paths"] = d
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        cfg.write(f)

# ─── FIRST-RUN WIZARD ─────────────────────────────────────────────────────────

def run_wizard(existing=None):
    """
    Tkinter setup wizard. Runs before the main window.
    existing: dict of current values (for re-config), or None for first run.
    Returns config dict on Save, or None if user cancels.
    """
    # ── Wizard colour scheme (separate from main tool) ──
    WIZ_BG     = "#0a0a0f"       # near-black base
    WIZ_PANEL  = "#1a1a2a"       # dark gray-purple panels
    WIZ_GREEN  = "#39ff14"       # neon green — trim + accents
    WIZ_PURPLE = "#5a2d8a"       # medium-dark purple
    WIZ_FG     = "#cccccc"       # light gray text
    WIZ_ENTRY  = "#141420"       # entry field bg

    result = [None]

    wiz = tk.Tk()
    wiz.title("ForbiddenReader — Setup")
    wiz.geometry("620x480")
    wiz.resizable(False, False)
    wiz.configure(bg=WIZ_BG)

    # ── Logo strip at top ──
    logo_strip = tk.Frame(wiz, bg=WIZ_PURPLE, height=64)
    logo_strip.pack(fill="x")
    logo_strip.pack_propagate(False)

    # Try to load logo — use LOGO_PATH if set, else skip silently
    _logo_path = (existing or {}).get("logo_path", "")
    if _logo_path and os.path.isfile(_logo_path):
        try:
            from PIL import Image, ImageTk
            _img = Image.open(_logo_path).convert("RGBA")
            _ratio = 48 / _img.height
            _img = _img.resize((int(_img.width * _ratio), 48), Image.LANCZOS)
            _logo_ref = ImageTk.PhotoImage(_img)
            tk.Label(logo_strip, image=_logo_ref,
                     bg=WIZ_PURPLE).pack(side="left", padx=14, pady=8)
            logo_strip._logo_ref = _logo_ref   # keep GC reference
        except Exception:
            pass

    tk.Label(logo_strip, text="ForbiddenReader",
             font=("Segoe UI", 16, "bold"),
             fg=WIZ_GREEN, bg=WIZ_PURPLE).pack(side="left", padx=(4, 0), pady=8)
    tk.Label(logo_strip, text="Forbidden Cheese Development",
             font=("Segoe UI", 9), fg="#aaaaaa",
             bg=WIZ_PURPLE).pack(side="left", padx=10, pady=(16, 0))

    # ── Green divider line ──
    tk.Frame(wiz, bg=WIZ_GREEN, height=2).pack(fill="x")

    # ── Subtitle ──
    tk.Label(wiz, text="First Run Setup — locate your Piper installation",
             font=("Segoe UI", 9), fg="#888888",
             bg=WIZ_BG).pack(pady=(10, 4))

    # ── Fields ──
    frm = tk.Frame(wiz, bg=WIZ_BG, padx=30)
    frm.pack(fill="x")

    e = existing or {}

    def make_row(label, default, filetypes, optional=False):
        lbl_text = f"{'  (optional)  ' if optional else ''}  {label}"
        row_color = WIZ_PANEL if not optional else WIZ_BG
        tk.Label(frm, text=label + ("  (optional)" if optional else ""),
                 font=("Segoe UI", 9, "bold" if not optional else "normal"),
                 fg=WIZ_GREEN if not optional else "#666688",
                 bg=WIZ_BG, anchor="w").pack(fill="x", pady=(8, 1))
        row = tk.Frame(frm, bg=WIZ_BG)
        row.pack(fill="x")
        var = tk.StringVar(value=default)
        tk.Entry(row, textvariable=var, font=("Segoe UI", 9),
                 bg=WIZ_ENTRY, fg=WIZ_FG, insertbackground=WIZ_GREEN,
                 relief="flat", bd=4,
                 highlightthickness=1,
                 highlightcolor=WIZ_GREEN,
                 highlightbackground=WIZ_PURPLE
                 ).pack(side="left", fill="x", expand=True, ipady=3)

        def browse():
            path = filedialog.askopenfilename(parent=wiz, filetypes=filetypes)
            if path:
                var.set(path)

        tk.Button(row, text="Browse", command=browse,
                  bg=WIZ_PURPLE, fg=WIZ_FG, relief="flat",
                  font=("Segoe UI", 9), cursor="hand2",
                  padx=10, pady=3,
                  activebackground=WIZ_GREEN, activeforeground="#000000"
                  ).pack(side="left", padx=(6, 0))
        return var

    var_piper  = make_row("piper.exe location",
                          e.get("piper_exe", ""),
                          [("piper.exe", "piper.exe"), ("Executable", "*.exe")])
    var_voice  = make_row("Default voice (.onnx)",
                          e.get("voice_model", ""),
                          [("Piper voice", "*.onnx")])
    var_logo   = make_row("Brand logo (.png)",
                          e.get("logo_path", ""),
                          [("PNG image", "*.png")], optional=True)
    var_splash_video = make_row("Splash video, no audio (.mp4)",
                          e.get("splash_video", ""),
                          [("MP4 video", "*.mp4")], optional=True)
    var_splash_wav = make_row("Splash audio (.wav)",
                          e.get("splash_wav", ""),
                          [("WAV audio", "*.wav")], optional=True)

    # ── Green divider ──
    tk.Frame(wiz, bg=WIZ_GREEN, height=1).pack(fill="x", pady=(14, 0))

    # ── Buttons ──
    btn_row = tk.Frame(wiz, bg=WIZ_PANEL, pady=12)
    btn_row.pack(fill="x")

    def on_save():
        piper = var_piper.get().strip()
        voice = var_voice.get().strip()
        if not piper or not os.path.isfile(piper):
            messagebox.showerror("Missing",
                "Please locate piper.exe before saving.", parent=wiz)
            return
        if not voice or not os.path.isfile(voice):
            messagebox.showerror("Missing",
                "Please select a default voice (.onnx) before saving.", parent=wiz)
            return
        result[0] = {
            "piper_exe":    piper,
            "voice_model":  voice,
            "logo_path":    var_logo.get().strip(),
            "splash_video": var_splash_video.get().strip(),
            "splash_wav":   var_splash_wav.get().strip(),
        }
        save_config(result[0])
        wiz.destroy()

    def on_cancel():
        wiz.destroy()

    tk.Button(btn_row, text="  💾  Save & Launch  ", command=on_save,
              bg=WIZ_GREEN, fg="#000000",
              font=("Segoe UI", 10, "bold"),
              relief="flat", cursor="hand2",
              activebackground="#20cc00", activeforeground="#000000",
              padx=10, pady=5
              ).pack(side="left", padx=(30, 10))
    tk.Button(btn_row, text="Cancel", command=on_cancel,
              bg=WIZ_PANEL, fg="#888888",
              font=("Segoe UI", 9), relief="flat",
              cursor="hand2", padx=10, pady=5,
              activebackground="#2a2a3a", activeforeground=WIZ_FG
              ).pack(side="left")

    wiz.mainloop()
    return result[0]

# ─── GLOBALS (populated by bootstrap inside main()) ──────────────────────────
PIPER_EXE    = ""
VOICE_MODEL  = ""
LOGO_PATH    = ""
SPLASH_VIDEO = ""
SPLASH_WAV   = ""

# UI widgets — declared here so module-level functions can reference them
root        = None
txt         = None
btn_speak   = None
btn_savewav = None
lbl_speed   = None
speed_var   = None
voice_var   = None
status_var  = None
current_file = {"name": None}
# ─────────────────────────────────────────────────────────────────────────────

stop_flag = threading.Event()


# ─── VOICE SCANNER ────────────────────────────────────────────────────────────

def scan_voices():
    """Scan same folder as piper.exe for .onnx voice files. Returns list of full paths."""
    folder = os.path.dirname(PIPER_EXE)
    try:
        voices = sorted([
            os.path.join(folder, f)
            for f in os.listdir(folder)
            if f.lower().endswith(".onnx")
        ])
    except Exception:
        voices = []
    return voices if voices else [VOICE_MODEL]

def voice_label(path):
    """Return just the filename without path or .onnx extension."""
    return os.path.splitext(os.path.basename(path))[0]

# ──────────────────────────────────────────────────────────────────────────────


# ─── SPLASH ───────────────────────────────────────────────────────────────────

def show_splash_overlay(root):
    """
    Plays muted SplashVideo.mp4 as a canvas overlay while SplashSound.wav
    plays simultaneously via winsound. No VLC required.
    Video : opencv -> cv2.resize -> ImageTk -> Canvas itemconfig
    Audio : winsound.SND_ASYNC (WAV, no external dependency)
    Any click or keypress skips early.
    """
    if not SPLASH_VIDEO or not os.path.exists(SPLASH_VIDEO):
        return
    try:
        import cv2
        from PIL import Image, ImageTk
    except ImportError:
        return

    cap = cv2.VideoCapture(SPLASH_VIDEO)
    if not cap.isOpened():
        return

    fps     = cap.get(cv2.CAP_PROP_FPS) or 30
    frame_s = 1.0 / fps
    root.update()
    win_w = root.winfo_width()
    win_h = root.winfo_height()

    # Canvas overlay covers entire window
    overlay = tk.Canvas(root, bg="black", highlightthickness=0)
    overlay.place(x=0, y=0, relwidth=1, relheight=1)
    placeholder = ImageTk.PhotoImage(Image.new("RGB", (win_w, win_h), (0, 0, 0)))
    image_id = overlay.create_image(0, 0, anchor="nw", image=placeholder)
    root.update()

    skipped = [False]
    def skip(_event=None):
        skipped[0] = True
    overlay.bind("<Button-1>", skip)
    root.bind("<KeyPress>", skip)

    # ── Audio: winsound WAV — no VLC, no external dependency ─────────────────
    if SPLASH_WAV and os.path.exists(SPLASH_WAV):
        try:
            winsound.PlaySound(SPLASH_WAV,
                               winsound.SND_ASYNC | winsound.SND_FILENAME)
        except Exception:
            pass

    # ── Frame loop (video plays muted) ────────────────────────────────────────
    photo_ref = [placeholder]
    try:
        while not skipped[0]:
            t0 = time.time()
            ret, frame = cap.read()
            if not ret:
                break
            resized      = cv2.resize(frame, (win_w, win_h),
                                      interpolation=cv2.INTER_LINEAR)
            rgb          = cv2.cvtColor(resized, cv2.COLOR_BGR2RGB)
            photo_ref[0] = ImageTk.PhotoImage(Image.fromarray(rgb))
            overlay.itemconfig(image_id, image=photo_ref[0])
            root.update()
            spent = time.time() - t0
            if frame_s - spent > 0:
                time.sleep(frame_s - spent)
    except Exception:
        pass

    # ── Cleanup ───────────────────────────────────────────────────────────────
    try:
        winsound.PlaySound(None, winsound.SND_PURGE)
    except Exception:
        pass
    cap.release()
    root.unbind("<KeyPress>")
    overlay.destroy()
    root.update()

# ─── FILE CONVERTERS ──────────────────────────────────────────────────────────

def read_txt(path):
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        return f.read()


def read_md(path):
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        raw = f.read()
    raw = re.sub(r"^#{1,6}\s+",    "",     raw, flags=re.MULTILINE)
    raw = re.sub(r"\*\*(.+?)\*\*", r"\1",  raw)
    raw = re.sub(r"\*(.+?)\*",     r"\1",  raw)
    raw = re.sub(r"__(.+?)__",     r"\1",  raw)
    raw = re.sub(r"_(.+?)_",       r"\1",  raw)
    raw = re.sub(r"`{1,3}[^`]*`{1,3}", "", raw)
    raw = re.sub(r"!\[.*?\]\(.*?\)",   "", raw)
    raw = re.sub(r"\[(.+?)\]\(.*?\)",  r"\1", raw)
    raw = re.sub(r"^[-*+]\s+",    "",     raw, flags=re.MULTILINE)
    raw = re.sub(r"^\d+\.\s+",    "",     raw, flags=re.MULTILINE)
    raw = re.sub(r"^>{1,}\s?",    "",     raw, flags=re.MULTILINE)
    raw = re.sub(r"[-_*]{3,}",    "",     raw)
    raw = re.sub(r"\n{3,}",       "\n\n", raw)
    return raw.strip()


def read_docx(path):
    try:
        import docx
    except ImportError:
        return "ERROR: python-docx not installed.\nRun: pip install python-docx"
    doc = docx.Document(path)
    parts = []
    for para in doc.paragraphs:
        t = para.text.strip()
        if t:
            parts.append(t)
    return "\n\n".join(parts)


def read_pdf(path):
    try:
        import fitz
    except ImportError:
        return "ERROR: pymupdf not installed.\nRun: pip install pymupdf"
    doc = fitz.open(path)
    pages = []
    for page in doc:
        t = page.get_text("text").strip()
        if t:
            pages.append(t)
    doc.close()
    text = "\n\n".join(pages)
    text = re.sub(r"(\w)-\n(\w)", r"\1\2", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


LOADERS = {
    ".txt":  read_txt,
    ".md":   read_md,
    ".docx": read_docx,
    ".pdf":  read_pdf,
}


# ─── CHUNKING ─────────────────────────────────────────────────────────────────

def build_chunks(text):
    raw = [c.strip() for c in text.split("\n\n") if c.strip()]
    merged, carry = [], ""
    for chunk in raw:
        if carry:
            chunk = carry + "  " + chunk
            carry = ""
        if len(chunk) < MIN_CHUNK:
            carry = chunk
        else:
            merged.append(chunk)
    if carry:
        merged.append(carry)
    return merged


# ─── AUDIO ────────────────────────────────────────────────────────────────────

def wav_duration(path):
    """Return duration in seconds from WAV header."""
    try:
        with wave.open(path, "rb") as w:
            return w.getnframes() / float(w.getframerate())
    except Exception:
        return 5.0   # fallback


def play_stoppable(wav_path):
    """
    Play a WAV asynchronously and block here until done OR stop_flag is set.
    Returns True if played to completion, False if interrupted.
    """
    duration = wav_duration(wav_path)
    winsound.PlaySound(wav_path, winsound.SND_ASYNC | winsound.SND_FILENAME)
    elapsed  = 0.0
    interval = 0.05   # poll every 50 ms
    while elapsed < duration:
        if stop_flag.is_set():
            winsound.PlaySound(None, winsound.SND_PURGE)
            return False
        time.sleep(interval)
        elapsed += interval
    return True


def concat_wavs(wav_files, out_path):
    """Concatenate a list of WAV file paths into a single output WAV."""
    params = None
    frames = []
    for f in wav_files:
        with wave.open(f, "rb") as w:
            if params is None:
                params = w.getparams()
            frames.append(w.readframes(w.getnframes()))
    if not params:
        return
    with wave.open(out_path, "wb") as out:
        out.setparams(params)
        for f in frames:
            out.writeframes(f)


# ─── ACTIONS ──────────────────────────────────────────────────────────────────


def load_file():
    path = filedialog.askopenfilename(
        title="Select a document",
        filetypes=[
            ("All supported", "*.txt *.md *.docx *.pdf"),
            ("Text",          "*.txt"),
            ("Markdown",      "*.md"),
            ("Word Document", "*.docx"),
            ("PDF",           "*.pdf"),
            ("All files",     "*.*"),
        ]
    )
    if not path:
        return
    ext    = os.path.splitext(path)[1].lower()
    loader = LOADERS.get(ext)
    if not loader:
        set_status(f"Unsupported type: {ext}  — use txt, md, docx, or pdf")
        return
    set_status(f"Converting {os.path.basename(path)} ...")
    root.update_idletasks()
    try:
        content = loader(path)
        txt.delete("1.0", tk.END)
        txt.insert("1.0", content)
        current_file["name"] = os.path.splitext(os.path.basename(path))[0]
        words  = len(content.split())
        chunks = build_chunks(content)
        set_status(
            f"Loaded: {os.path.basename(path)}   |   "
            f"{words:,} words   {len(chunks)} paragraphs"
        )
    except Exception as e:
        set_status(f"Load error: {e}")


def save_txt():
    content = txt.get("1.0", tk.END).strip()
    if not content:
        set_status("Nothing to save.")
        return
    default_name = (current_file["name"] or "output") + "_clean.txt"
    path = filedialog.asksaveasfilename(
        title="Save clean text as...",
        initialfile=default_name,
        defaultextension=".txt",
        filetypes=[("Text file", "*.txt")]
    )
    if not path:
        return
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    set_status(f"Saved: {os.path.basename(path)}")


def save_wav():
    """Generate full audio for all paragraphs and save as a single WAV."""
    text = txt.get("1.0", tk.END).strip()
    if not text:
        set_status("Nothing to convert — load a file first.")
        return
    out_path = filedialog.asksaveasfilename(
        title="Save audio as...",
        initialfile=(current_file["name"] or "output") + ".wav",
        defaultextension=".wav",
        filetypes=[("WAV audio", "*.wav")]
    )
    if not out_path:
        return

    stop_flag.clear()
    chunks = build_chunks(text)
    total  = len(chunks)
    speed  = round(speed_var.get(), 2)

    for b in (btn_speak, btn_savewav):
        b.config(state="disabled")
    set_status(f"Generating WAV — 0 of {total} paragraphs...")

    def _run():
        tmp_files = []
        try:
            for i, chunk in enumerate(chunks):
                if stop_flag.is_set():
                    break
                root.after(0, lambda i=i: set_status(
                    f"Generating WAV — paragraph {i + 1} of {total}..."))
                with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
                    tmp = f.name
                result = subprocess.run(
                    [PIPER_EXE, "--model", voice_var.get(),
                     "--length-scale", f"{speed:.2f}", "--output_file", tmp],
                    input=chunk.encode("utf-8"),
                    capture_output=True,
                    creationflags=subprocess.CREATE_NO_WINDOW
                )
                if result.returncode == 0:
                    tmp_files.append(tmp)
                else:
                    err = result.stderr.decode(errors="replace").strip()
                    root.after(0, lambda err=err: set_status(
                        f"Piper error: {err[:100]}"))

            if tmp_files and not stop_flag.is_set():
                root.after(0, lambda: set_status("Concatenating audio..."))
                concat_wavs(tmp_files, out_path)
                name = os.path.basename(out_path)
                root.after(0, lambda: set_status(f"✅  Saved WAV: {name}"))
                root.after(0, lambda: messagebox.showinfo(
                    "WAV Saved",
                    f"Audio saved successfully:\n{name}",
                ))
            elif stop_flag.is_set():
                root.after(0, lambda: set_status("WAV save cancelled."))

        except Exception as e:
            root.after(0, lambda e=e: set_status(f"Exception: {e}"))
        finally:
            for f in tmp_files:
                try:
                    os.unlink(f)
                except Exception:
                    pass
            root.after(0, lambda: btn_speak.config(state="normal"))
            root.after(0, lambda: btn_savewav.config(state="normal"))

    threading.Thread(target=_run, daemon=True).start()


def speak():
    text = txt.get("1.0", tk.END).strip()
    if not text:
        set_status("Nothing to speak — load a file or type something first.")
        return

    stop_flag.clear()
    btn_speak.config(state="disabled", text="▶  Speaking...")
    chunks = build_chunks(text)
    total  = len(chunks)
    speed  = round(speed_var.get(), 2)
    set_status(f"Generating {total} paragraphs at speed {speed:.2f} (1.0=default)...")

    # Producer-consumer pipeline:
    # Producer thread generates WAV files and fills the queue ahead of playback.
    # Consumer thread plays WAVs as they arrive with no gap between paragraphs.
    # Queue depth of 4 keeps generation comfortably ahead without hoarding disk.
    import queue as _queue
    wav_queue = _queue.Queue(maxsize=8)

    def _producer():
        for i, chunk in enumerate(chunks):
            if stop_flag.is_set():
                break
            try:
                with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
                    tmp_path = f.name
                result = subprocess.run(
                    [PIPER_EXE, "--model", voice_var.get(),
                     "--length-scale", f"{speed:.2f}", "--output_file", tmp_path],
                    input=chunk.encode("utf-8"),
                    capture_output=True,
                    creationflags=subprocess.CREATE_NO_WINDOW
                )
                if result.returncode == 0:
                    wav_queue.put((i, tmp_path))   # blocks if queue full — stays 4 ahead
                else:
                    err = result.stderr.decode(errors="replace").strip()
                    root.after(0, lambda err=err: set_status(f"Piper error: {err[:100]}"))
                    try: os.unlink(tmp_path)
                    except Exception: pass
            except FileNotFoundError:
                root.after(0, lambda: set_status(
                    "ERROR: piper.exe not found — check PIPER_EXE path."))
                break
            except Exception as e:
                root.after(0, lambda e=e: set_status(f"Generator error: {e}"))
                break
        wav_queue.put(None)   # sentinel: generation done

    def _consumer():
        while True:
            item = wav_queue.get()
            if item is None or stop_flag.is_set():
                # drain any remaining queued WAVs and clean up
                while True:
                    try:
                        leftover = wav_queue.get_nowait()
                        if leftover and leftover[1]:
                            try: os.unlink(leftover[1])
                            except Exception: pass
                    except Exception:
                        break
                break

            i, wav_path = item
            queued = wav_queue.qsize()
            if i + 1 >= total:
                state_str = "last paragraph"
            elif queued == 0:
                state_str = "⏳ generating next..."
            else:
                state_str = f"{queued} buffered ahead"
            root.after(0, lambda i=i, s=state_str: set_status(
                f"▶  Paragraph {i + 1} of {total}  —  {s}"))
            play_stoppable(wav_path)
            try: os.unlink(wav_path)
            except Exception: pass

        if stop_flag.is_set():
            root.after(0, lambda: set_status("⏹  Stopped."))
        else:
            root.after(0, lambda: set_status(f"✅  Done — {total} paragraphs read."))
        root.after(0, lambda: btn_speak.config(state="normal", text="▶  Speak"))

    threading.Thread(target=_producer, daemon=True).start()
    threading.Thread(target=_consumer, daemon=True).start()


def stop_audio():
    stop_flag.set()
    winsound.PlaySound(None, winsound.SND_PURGE)
    btn_speak.config(state="normal", text="▶  Speak")
    set_status("Stopping...")


def clear_text():
    txt.delete("1.0", tk.END)
    current_file["name"] = None
    set_status("Cleared.")


def set_status(msg):
    status_var.set(msg)


def update_speed_label(val):
    spd = float(val)
    if spd < 1.0:
        lbl_speed.config(text=f"Speed: {spd:.2f}x  (faster)")
    elif spd > 1.0:
        lbl_speed.config(text=f"Speed: {spd:.2f}x  (slower)")
    else:
        lbl_speed.config(text="Speed: 1.00x  (default)")


def load_logo(path, height):
    """Load logo with Pillow. Returns PhotoImage or None if unavailable."""
    try:
        from PIL import Image, ImageTk
        img = Image.open(path).convert("RGBA")
        ratio = height / img.height
        w = int(img.width * ratio)
        img = img.resize((w, height), Image.LANCZOS)
        return ImageTk.PhotoImage(img)
    except Exception:
        return None


# ─── MAIN ─────────────────────────────────────────────────────────────────────

def main():
    global PIPER_EXE, VOICE_MODEL, LOGO_PATH, SPLASH_VIDEO, SPLASH_WAV
    global root, txt, btn_speak, btn_savewav, lbl_speed
    global speed_var, voice_var, status_var, current_file

    # ── Bootstrap: load config or run first-run wizard ──
    _cfg = load_config()
    if _cfg is None or not os.path.isfile(_cfg.get("piper_exe", "")):
        _cfg = run_wizard(existing=_cfg)
        if _cfg is None:
            sys.exit(0)

    PIPER_EXE    = _cfg["piper_exe"]
    VOICE_MODEL  = _cfg["voice_model"]
    LOGO_PATH    = _cfg["logo_path"]
    SPLASH_VIDEO = _cfg.get("splash_video", "")
    SPLASH_WAV   = _cfg.get("splash_wav",   "")

    # ─── UI ───────────────────────────────────────────────────────────────────
    # (colours defined at top of file — DARK_BG, PANEL_BG, ACCENT, etc.)

    root = tk.Tk()
    try:
        root.iconbitmap(os.path.join(APP_DIR, "ForbiddenReader.ico"))
    except Exception:
        pass
    
    root.title("ForbiddenReader — Forbidden Cheese Development")
    root.geometry("900x660")
    root.minsize(620, 500)
    root.configure(bg=DARK_BG)

    # Show splash overlay (plays inside window, then reveals UI)
    root.update()  # ensure window has rendered dimensions
    show_splash_overlay(root)


    def mkbtn(parent, label, cmd, bg=PANEL_BG, fg=BTN_FG, w=10, bold=False):
        font = ("Segoe UI", 10, "bold") if bold else ("Segoe UI", 10)
        return tk.Button(
            parent, text=label, command=cmd,
            width=w, font=font, relief="flat",
            bg=bg, fg=fg, activebackground="#2e2e50",
            activeforeground=fg, cursor="hand2", padx=4
        )


    # ── Row 1: toolbar ──
    frm_top = tk.Frame(root, bg=DARK_BG, pady=6, padx=10)
    frm_top.pack(fill="x")

    btn_load    = mkbtn(frm_top, "📂  Load",      load_file,  w=10)
    btn_savetxt = mkbtn(frm_top, "💾  Save TXT",  save_txt,   w=12)
    btn_savewav = mkbtn(frm_top, "🔊  Save WAV",  save_wav,   w=12)
    btn_clear   = mkbtn(frm_top, "🗑  Clear",     clear_text, w=9)
    btn_stop    = mkbtn(frm_top, "⏹  Stop",      stop_audio, fg="#ff6b6b", w=9)
    btn_speak   = mkbtn(frm_top, "▶  Speak",     speak,
                        bg=ACCENT, fg="white", w=13, bold=True)
    btn_speak.config(activebackground="#c73652")

    def open_settings():
        updated = run_wizard(existing={
            "piper_exe":    PIPER_EXE,
            "voice_model":  VOICE_MODEL,
            "logo_path":    LOGO_PATH,
            "splash_video": SPLASH_VIDEO,
            "splash_wav":   SPLASH_WAV,
        })
        if updated:
            messagebox.showinfo("Restart required",
                "Settings saved.\nRestart ForbiddenReader for changes to take effect.")

    btn_settings = mkbtn(frm_top, "⚙ Settings", open_settings, w=10)

    for b in (btn_load, btn_savetxt, btn_savewav, btn_clear, btn_settings):
        b.pack(side="left", padx=(0, 4))

    tk.Label(
        frm_top, text="txt · md · docx · pdf",
        font=("Segoe UI", 8), fg="#444", bg=DARK_BG
    ).pack(side="left", padx=8)

    # Logo — right side of toolbar
    logo_img = load_logo(LOGO_PATH, LOGO_HEIGHT)
    if logo_img:
        lbl_logo = tk.Label(frm_top, image=logo_img, bg=DARK_BG, cursor="hand2")
        lbl_logo.image = logo_img   # keep reference so GC doesn't collect it
        lbl_logo.pack(side="right", padx=(6, 2))

    for b in (btn_speak, btn_stop):
        b.pack(side="right", padx=4)

    # ── Row 2: speed slider ──
    frm_speed = tk.Frame(root, bg=DARK_BG, padx=14, pady=0)
    frm_speed.pack(fill="x")

    lbl_speed = tk.Label(
        frm_speed, text="",
        font=("Segoe UI", 9), fg="#aaa", bg=DARK_BG, width=26, anchor="w"
    )
    lbl_speed.pack(side="left")

    speed_var = tk.DoubleVar(value=1.10)

    tk.Scale(
        frm_speed,
        variable=speed_var,
        from_=0.5, to=2.0,
        resolution=0.05,
        orient="horizontal",
        length=260,
        command=update_speed_label,
        bg=DARK_BG, fg=BTN_FG,
        troughcolor=PANEL_BG,
        highlightthickness=0,
        relief="flat",
        showvalue=False,
        sliderlength=16,
    ).pack(side="left", padx=6)

    tk.Label(
        frm_speed, text="faster ◀──────▶ slower",
        font=("Segoe UI", 8), fg="#555", bg=DARK_BG
    ).pack(side="left", padx=4)

    # ── Row 3: voice picker ──
    frm_voice = tk.Frame(root, bg=DARK_BG, padx=14, pady=2)
    frm_voice.pack(fill="x")

    tk.Label(
        frm_voice, text="Voice:",
        font=("Segoe UI", 9), fg="#aaa", bg=DARK_BG
    ).pack(side="left")

    # Build voice list — scans piper folder for all .onnx files
    _available_voices = scan_voices()
    _voice_map = {voice_label(v): v for v in _available_voices}  # name -> full path
    _voice_names = list(_voice_map.keys())

    # Default to VOICE_MODEL if it's in the folder, otherwise first found
    _default_label = voice_label(VOICE_MODEL)
    if _default_label not in _voice_names:
        _default_label = _voice_names[0] if _voice_names else ""

    voice_display_var = tk.StringVar(value=_default_label)
    voice_var         = tk.StringVar(value=_voice_map.get(_default_label, VOICE_MODEL))

    def _on_voice_change(*_args):
        selected = voice_display_var.get()
        voice_var.set(_voice_map.get(selected, VOICE_MODEL))
        set_status(f"Voice: {selected}")

    voice_display_var.trace_add("write", _on_voice_change)

    voice_menu = tk.OptionMenu(frm_voice, voice_display_var, *_voice_names)
    voice_menu.config(
        bg=PANEL_BG, fg=BTN_FG, relief="flat",
        activebackground="#2e2e50", activeforeground=BTN_FG,
        highlightthickness=0, font=("Segoe UI", 9),
        width=36, anchor="w"
    )
    voice_menu["menu"].config(bg=PANEL_BG, fg=BTN_FG, font=("Segoe UI", 9),
                               activebackground=ACCENT, activeforeground="white")
    voice_menu.pack(side="left", padx=6)

    tk.Label(
        frm_voice, text="← voices auto-detected from piper folder",
        font=("Segoe UI", 8), fg="#444", bg=DARK_BG
    ).pack(side="left", padx=4)

    # ── Text area ──
    frm_txt = tk.Frame(root, bg=DARK_BG, padx=10, pady=6)
    frm_txt.pack(fill="both", expand=True)

    sb = tk.Scrollbar(frm_txt, bg=PANEL_BG, troughcolor=DARK_BG, relief="flat")
    sb.pack(side="right", fill="y")

    txt = tk.Text(
        frm_txt,
        wrap="word",
        font=("Segoe UI", 11),
        yscrollcommand=sb.set,
        relief="flat", bd=0,
        padx=12, pady=10,
        bg=TEXT_BG, fg=TEXT_FG,
        insertbackground="white",
        selectbackground=ACCENT,
        undo=True
    )
    txt.pack(fill="both", expand=True)
    sb.config(command=txt.yview)

    # ── Status bar ──
    status_var = tk.StringVar(value="Ready — load a txt, md, docx, or pdf file.")
    tk.Label(
        root,
        textvariable=status_var,
        anchor="w",
        font=("Consolas", 9),
        fg=STS_FG, bg=STS_BG,
        padx=10, pady=4
    ).pack(fill="x", side="bottom")

    update_speed_label(speed_var.get())

    root.mainloop()


if __name__ == "__main__":
    main()
