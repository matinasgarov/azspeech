"""
╔══════════════════════════════════════════════════════╗
║        AzSpeech — PDF to Azerbaijani Voice           ║
║        github.com/yourname/azspeech                  ║
╚══════════════════════════════════════════════════════╝

Voices:
  • az-AZ-BabekNeural  (kishi / male)
  • az-AZ-BanuNeural   (qadin / female)

Install:
    pip install pypdf edge-tts pygame

Run:
    python azerbaijani_pdf_tts.py
"""

import asyncio
import os
import shutil
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

try:
    from pypdf import PdfReader
except ImportError:
    raise SystemExit("pypdf tapilmadi  →  pip install pypdf")

try:
    import edge_tts
except ImportError:
    raise SystemExit("edge-tts tapilmadi  →  pip install edge-tts")


# ═══════════════════════════════════════════════════════════════
#  DESIGN TOKENS  —  monochrome gray palette
# ═══════════════════════════════════════════════════════════════
C = {
    # backgrounds (dark → light)
    "bg"          : "#111416",   # deepest background
    "surface"     : "#1a1d21",   # panels / titlebar
    "surface2"    : "#22262b",   # toolbar / elevated
    "surface3"    : "#2a2f36",   # input fields, gutter

    # borders
    "border"      : "#333940",
    "border_hi"   : "#555d66",   # focused border

    # text
    "txt"         : "#dce3ea",   # primary
    "txt_muted"   : "#7c8894",   # secondary
    "txt_dim"     : "#454d57",   # placeholders / line numbers

    # buttons — all gray tones
    "btn_primary" : "#454d57",   # Upload / Convert  (medium gray)
    "btn_save"    : "#374048",   # Save              (slightly cooler)
    "btn_play"    : "#3d464f",   # Play
    "btn_hover"   : "#5a6472",   # hover highlight
    "btn_press"   : "#343c45",   # pressed

    # disabled state
    "btn_disabled": "#252a30",   # disabled fill
    "txt_disabled": "#4a5260",   # disabled text  ← contrast against btn_disabled

    # semantic (kept subtle)
    "ok"          : "#5a9e6f",   # success green
    "warn"        : "#a07c3a",   # warning amber
    "err"         : "#9e4a4a",   # error red

    # editor accent stripe — single touch of color
    "stripe"      : "#5a6e82",   # muted steel blue stripe only
}

FONT_UI   = ("Segoe UI",  "Helvetica Neue", "sans-serif")
FONT_MONO = ("Consolas",  "Courier New",    "monospace")


# ═══════════════════════════════════════════════════════════════
#  BACKEND
# ═══════════════════════════════════════════════════════════════

def extract_text(pdf_path: str) -> str:
    reader = PdfReader(pdf_path)
    return "\n\n".join(
        p.extract_text().strip()
        for p in reader.pages if p.extract_text()
    )

async def _synthesize(text: str, voice: str, out: str):
    await edge_tts.Communicate(text, voice).save(out)

def convert_to_mp3(text: str, voice: str, out: str):
    asyncio.run(_synthesize(text, voice, out))

def play_file(filepath: str):
    def _play():
        try:
            import pygame
            pygame.mixer.init()
            pygame.mixer.music.load(filepath)
            pygame.mixer.music.play()
            while pygame.mixer.music.get_busy():
                pygame.time.Clock().tick(10)
            pygame.mixer.quit()
            return
        except Exception:
            pass
        if os.name == "nt":
            os.system(f'start "" "{filepath}"')
        elif os.path.exists("/usr/bin/mpg123"):
            os.system(f'mpg123 -q "{filepath}"')
        elif os.path.exists("/usr/bin/ffplay"):
            os.system(f'ffplay -nodisp -autoexit "{filepath}" -loglevel quiet')
        else:
            os.system(f'xdg-open "{filepath}"')
    threading.Thread(target=_play, daemon=True).start()


# ═══════════════════════════════════════════════════════════════
#  ROUNDED BUTTON WIDGET
# ═══════════════════════════════════════════════════════════════

class RoundedButton(tk.Canvas):
    """Canvas-based button with rounded corners.
    
    Text is ALWAYS clearly visible:
      • enabled   → C["txt"]          on btn fill
      • disabled  → C["txt_disabled"] on C["btn_disabled"]  (different, always readable)
      • hover     → C["txt"]          on lighter fill
    """

    def __init__(self, parent, text, command, fill=None,
                 width=148, height=34, radius=7, icon="", **kw):
        super().__init__(parent, width=width, height=height,
                         bg=C["surface2"], bd=0, highlightthickness=0,
                         cursor="hand2", **kw)
        self.command  = command
        self.fill     = fill or C["btn_primary"]
        self.text     = text
        self.icon     = icon
        self.radius   = radius
        self.w        = width
        self.h        = height
        self._enabled = True
        self._draw()
        self.bind("<Enter>",           self._on_enter)
        self.bind("<Leave>",           self._on_leave)
        self.bind("<ButtonPress-1>",   self._on_press)
        self.bind("<ButtonRelease-1>", self._on_release)

    # ── color helpers ─────────────────────────────────────────────────────────

    @staticmethod
    def _to_rgb(hex_c):
        h = hex_c.lstrip("#")
        return int(h[0:2],16), int(h[2:4],16), int(h[4:6],16)

    @staticmethod
    def _shift(hex_c, delta):
        r, g, b = RoundedButton._to_rgb(hex_c)
        return "#{:02x}{:02x}{:02x}".format(
            max(0, min(255, r+delta)),
            max(0, min(255, g+delta)),
            max(0, min(255, b+delta)))

    # ── draw ──────────────────────────────────────────────────────────────────

    def _draw(self, fill=None, txt_color=None, offset=0):
        self.delete("all")

        if not self._enabled:
            bg_col  = C["btn_disabled"]
            txt_col = C["txt_disabled"]          # clearly readable on btn_disabled
        else:
            bg_col  = fill or self.fill
            txt_col = txt_color or C["txt"]      # always white-ish on gray buttons

        r    = self.radius
        w, h = self.w, self.h
        x0 = y0 = offset
        x1, y1  = w - offset, h - offset

        # rounded rectangle (4 arcs + 2 rects)
        for ax, ay, start in [(x0, y0, 90), (x1-2*r, y0, 0),
                               (x0, y1-2*r, 180), (x1-2*r, y1-2*r, 270)]:
            self.create_arc(ax, ay, ax+2*r, ay+2*r,
                            start=start, extent=90, fill=bg_col, outline="")
        self.create_rectangle(x0+r, y0,   x1-r, y1,   fill=bg_col, outline="")
        self.create_rectangle(x0,   y0+r, x1,   y1-r, fill=bg_col, outline="")

        label = f"{self.icon}  {self.text}" if self.icon else self.text
        self.create_text(w//2, h//2, text=label,
                         font=(FONT_UI[0], 9, "bold"),
                         fill=txt_col, anchor="center")

    # ── events ────────────────────────────────────────────────────────────────

    def _on_enter(self, _=None):
        if self._enabled:
            self._draw(fill=self._shift(self.fill, +18))

    def _on_leave(self, _=None):
        if self._enabled:
            self._draw()

    def _on_press(self, _=None):
        if self._enabled:
            self._draw(fill=self._shift(self.fill, -12), offset=1)

    def _on_release(self, _=None):
        if self._enabled:
            self._draw()
            self.command()

    def set_state(self, state: str):
        self._enabled = (state == "normal")
        self._draw()


# ═══════════════════════════════════════════════════════════════
#  STATUS BAR
# ═══════════════════════════════════════════════════════════════

class StatusBar(tk.Frame):
    def __init__(self, parent, **kw):
        super().__init__(parent, bg=C["surface"], height=26, **kw)
        self.pack_propagate(False)

        self._dot = tk.Label(self, text="●", font=(FONT_UI[0], 8),
                             bg=C["surface"], fg=C["txt_dim"])
        self._dot.pack(side="left", padx=(10, 3))

        self._msg = tk.Label(self, text="Hazır", font=(FONT_UI[0], 8),
                             bg=C["surface"], fg=C["txt_muted"])
        self._msg.pack(side="left")

        self._wc = tk.Label(self, text="", font=(FONT_MONO[0], 8),
                            bg=C["surface"], fg=C["txt_dim"])
        self._wc.pack(side="right", padx=10)

        s = ttk.Style()
        s.configure("SB.Horizontal.TProgressbar",
                    troughcolor=C["surface"], background=C["border_hi"],
                    bordercolor=C["surface"])
        self._prog = ttk.Progressbar(self, mode="indeterminate", length=80,
                                     style="SB.Horizontal.TProgressbar")

    def set(self, msg, kind="idle"):
        dot_colors = {"idle": C["txt_dim"], "ok": C["ok"],
                      "busy": C["warn"],    "err": C["err"]}
        self._dot.config(fg=dot_colors.get(kind, C["txt_dim"]))
        self._msg.config(text=msg)

    def set_wc(self, words, chars):
        self._wc.config(text=f"{words:,} söz · {chars:,} hərf" if words else "")

    def start_progress(self):
        self._prog.pack(side="right", padx=6)
        self._prog.start(10)

    def stop_progress(self):
        self._prog.stop()
        self._prog.pack_forget()


# ═══════════════════════════════════════════════════════════════
#  VOICES
# ═══════════════════════════════════════════════════════════════

VOICES = {
    "Babək  —  Kişi (Male)"  : "az-AZ-BabekNeural",
    "Banu   —  Qadın (Female)": "az-AZ-BanuNeural",
}


# ═══════════════════════════════════════════════════════════════
#  MAIN APP
# ═══════════════════════════════════════════════════════════════

class AzSpeechApp(tk.Tk):

    def __init__(self):
        super().__init__()
        self.title("AzSpeech — PDF to Azerbaijani Voice")
        self.geometry("740x580")
        self.minsize(580, 460)
        self.configure(bg=C["bg"])

        self.pdf_path     = None
        self.audio_path   = os.path.join(os.path.expanduser("~"), "azspeech_output.mp3")
        self._audio_ready = False
        self._is_placeholder = True

        self._apply_styles()
        self._build_titlebar()
        self._build_toolbar()
        self._build_prog_strip()
        self._build_editor()
        self._build_statusbar()

    # ── styles ────────────────────────────────────────────────────────────────

    def _apply_styles(self):
        s = ttk.Style(self)
        s.theme_use("clam")
        s.configure("Az.TCombobox",
                    fieldbackground=C["surface3"], background=C["surface3"],
                    foreground=C["txt"], selectbackground=C["border_hi"],
                    selectforeground=C["txt"], arrowcolor=C["txt_muted"],
                    bordercolor=C["border"], relief="flat", padding=5)
        s.map("Az.TCombobox",
              fieldbackground=[("readonly", C["surface3"])],
              foreground      =[("readonly", C["txt"])],
              bordercolor     =[("focus",    C["border_hi"])])
        s.configure("Main.Horizontal.TProgressbar",
                    troughcolor=C["surface2"], background=C["border_hi"],
                    bordercolor=C["surface2"], relief="flat")

    # ── title bar ─────────────────────────────────────────────────────────────

    def _build_titlebar(self):
        bar = tk.Frame(self, bg=C["surface"], height=48)
        bar.pack(fill="x")
        bar.pack_propagate(False)

        # left accent stripe
        tk.Frame(bar, bg=C["stripe"], width=4).pack(side="left", fill="y")

        left = tk.Frame(bar, bg=C["surface"])
        left.pack(side="left", padx=14, fill="y")
        tk.Label(left, text="AzSpeech",
                 font=(FONT_UI[0], 13, "bold"),
                 bg=C["surface"], fg=C["txt"]).pack(anchor="w", pady=(10, 0))
        tk.Label(left, text="PDF  →  Azerbaijani Neural Voice",
                 font=(FONT_UI[0], 8),
                 bg=C["surface"], fg=C["txt_muted"]).pack(anchor="w")

        right = tk.Frame(bar, bg=C["surface"])
        right.pack(side="right", padx=16)
        tk.Label(right, text="az-AZ  ·  edge-tts",
                 font=(FONT_MONO[0], 8),
                 bg=C["surface"], fg=C["txt_dim"]).pack()

        tk.Frame(self, bg=C["border"], height=1).pack(fill="x")

    # ── toolbar ───────────────────────────────────────────────────────────────

    def _build_toolbar(self):
        bar = tk.Frame(self, bg=C["surface2"], height=50)
        bar.pack(fill="x")
        bar.pack_propagate(False)

        # ── left: upload + filename ───────────────────────────────────────────
        left = tk.Frame(bar, bg=C["surface2"])
        left.pack(side="left", padx=14, pady=8)

        self.upload_btn = RoundedButton(
            left, text="PDF Yüklə", command=self._select_file,
            fill=C["btn_primary"], icon="↑", width=126, height=32)
        self.upload_btn.pack(side="left")

        self.file_lbl = tk.Label(left, text="fayl seçilməyib",
                                 font=(FONT_UI[0], 8), fg=C["txt_dim"],
                                 bg=C["surface2"])
        self.file_lbl.pack(side="left", padx=10)

        # divider
        tk.Frame(bar, bg=C["border"], width=1).pack(side="left", fill="y", pady=8)

        # ── center: voice selector ────────────────────────────────────────────
        mid = tk.Frame(bar, bg=C["surface2"])
        mid.pack(side="left", padx=14)
        tk.Label(mid, text="SƏS", font=(FONT_UI[0], 7, "bold"),
                 fg=C["txt_dim"], bg=C["surface2"]).pack(anchor="w")
        self.voice_var = tk.StringVar(value=list(VOICES.keys())[0])
        ttk.Combobox(mid, textvariable=self.voice_var,
                     values=list(VOICES.keys()),
                     state="readonly", width=25,
                     font=(FONT_UI[0], 9),
                     style="Az.TCombobox").pack()

        # ── right: action buttons ─────────────────────────────────────────────
        right = tk.Frame(bar, bg=C["surface2"])
        right.pack(side="right", padx=14, pady=8)

        self.play_btn = RoundedButton(
            right, text="Oxu", command=self._play_audio,
            fill=C["btn_play"], icon="▶", width=90, height=32)
        self.play_btn.pack(side="right", padx=(4, 0))
        self.play_btn.set_state("disabled")

        self.save_btn = RoundedButton(
            right, text="MP3 Saxla", command=self._save_audio,
            fill=C["btn_save"], icon="↓", width=116, height=32)
        self.save_btn.pack(side="right", padx=4)
        self.save_btn.set_state("disabled")

        self.conv_btn = RoundedButton(
            right, text="Nitqə Çevir", command=self._start_convert,
            fill=C["btn_primary"], icon="♪", width=130, height=32)
        self.conv_btn.pack(side="right", padx=4)
        self.conv_btn.set_state("disabled")

        tk.Frame(self, bg=C["border"], height=1).pack(fill="x")

    # ── progress strip (always in layout, bar hidden when idle) ───────────────

    def _build_prog_strip(self):
        self._prog_container = tk.Frame(self, bg=C["bg"], height=3)
        self._prog_container.pack(fill="x")
        self._prog_container.pack_propagate(False)
        self.main_prog = ttk.Progressbar(
            self._prog_container, mode="indeterminate",
            style="Main.Horizontal.TProgressbar")

    # ── editor ────────────────────────────────────────────────────────────────

    def _build_editor(self):
        # header row
        hdr = tk.Frame(self, bg=C["bg"])
        hdr.pack(fill="x", padx=16, pady=(10, 4))

        tk.Label(hdr, text="MƏTİN REDAKTORU",
                 font=(FONT_UI[0], 7, "bold"),
                 fg=C["txt_dim"], bg=C["bg"]).pack(side="left")

        tk.Label(hdr,
                 text="✎  PDF yüklədikdən sonra mətni redaktə edə bilərsiniz",
                 font=(FONT_UI[0], 7), fg=C["txt_dim"], bg=C["bg"]
                 ).pack(side="left", padx=12)

        self.clear_lbl = tk.Label(hdr, text="✕  Təmizlə",
                                  font=(FONT_UI[0], 8),
                                  fg=C["err"], bg=C["bg"], cursor="hand2")
        self.clear_lbl.pack(side="right")
        self.clear_lbl.bind("<Button-1>", lambda _: self._clear_text())

        # editor frame — stripe on left
        ef = tk.Frame(self, bg=C["border"])
        ef.pack(fill="both", expand=True, padx=16, pady=(0, 6))

        tk.Frame(ef, bg=C["stripe"], width=3).pack(side="left", fill="y")

        inner = tk.Frame(ef, bg=C["surface"])
        inner.pack(side="left", fill="both", expand=True)

        # gutter
        gutter_wrap = tk.Frame(inner, bg=C["surface3"], width=44)
        gutter_wrap.pack(side="left", fill="y")
        gutter_wrap.pack_propagate(False)

        self.gutter = tk.Text(
            gutter_wrap, width=4, bg=C["surface3"], fg=C["txt_dim"],
            font=(FONT_MONO[0], 10), relief="flat", state="disabled",
            cursor="arrow", selectbackground=C["surface3"],
            selectforeground=C["txt_dim"], padx=4, pady=10, spacing1=2)
        self.gutter.pack(fill="both", expand=True)

        # scrollbar
        sb = tk.Scrollbar(inner, bg=C["surface3"], troughcolor=C["surface"],
                          activebackground=C["border"],
                          bd=0, relief="flat", width=8)
        sb.pack(side="right", fill="y")

        # main text area
        self.text_box = tk.Text(
            inner, wrap="word",
            font=(FONT_MONO[0], 10),
            bg=C["surface"], fg=C["txt"],
            insertbackground=C["txt_muted"],
            selectbackground=C["border_hi"],
            selectforeground=C["txt"],
            relief="flat", padx=14, pady=10,
            spacing1=2, spacing3=3,
            undo=True,
            yscrollcommand=self._on_scroll)
        self.text_box.pack(fill="both", expand=True)
        sb.config(command=self._on_sb_scroll)

        self._sb = sb

        # placeholder
        self.text_box.insert("1.0",
            "← PDF faylı yükləmək üçün yuxarıdakı düyməni basın.\n\n"
            "Mətn avtomatik olaraq buraya yüklənəcək.\n"
            "İstənilən hissəni silə, dəyişdirə və ya əlavə edə bilərsiniz\n"
            "— sonra 'Nitqə Çevir' düyməsini basın.")
        self.text_box.config(fg=C["txt_dim"])
        self.text_box.bind("<FocusIn>",   self._clear_placeholder)
        self.text_box.bind("<KeyRelease>", self._on_text_change)
        self._update_gutter()

    # ── status bar ────────────────────────────────────────────────────────────

    def _build_statusbar(self):
        tk.Frame(self, bg=C["border"], height=1).pack(fill="x")
        self.statusbar = StatusBar(self)
        self.statusbar.pack(fill="x", side="bottom")

    # ── editor helpers ────────────────────────────────────────────────────────

    def _on_scroll(self, *args):
        self._sb.set(*args)
        self._update_gutter()

    def _on_sb_scroll(self, *args):
        self.text_box.yview(*args)
        self.gutter.yview(*args)

    def _update_gutter(self):
        try:
            self.gutter.config(state="normal")
            self.gutter.delete("1.0", "end")
            lines = int(self.text_box.index("end-1c").split(".")[0])
            self.gutter.insert("1.0", "\n".join(str(i) for i in range(1, lines+1)))
            self.gutter.config(state="disabled")
            self.gutter.yview_moveto(self.text_box.yview()[0])
        except Exception:
            pass

    def _on_text_change(self, _=None):
        self._update_gutter()
        self._update_wc()

    def _update_wc(self):
        if self._is_placeholder:
            self.statusbar.set_wc(0, 0)
            return
        content = self.text_box.get("1.0", "end").strip()
        self.statusbar.set_wc(len(content.split()), len(content))

    def _set_preview(self, text: str):
        self.text_box.config(fg=C["txt"])
        self.text_box.delete("1.0", "end")
        self.text_box.insert("1.0", text)
        self._is_placeholder = False
        self._update_gutter()
        self._update_wc()

    def _clear_placeholder(self, _=None):
        if self._is_placeholder:
            self.text_box.delete("1.0", "end")
            self.text_box.config(fg=C["txt"])
            self._is_placeholder = False
            self._update_gutter()

    def _clear_text(self):
        self.text_box.delete("1.0", "end")
        self._is_placeholder  = False
        self._audio_ready     = False
        self.save_btn.set_state("disabled")
        self.play_btn.set_state("disabled")
        self.conv_btn.set_state("disabled")
        self.statusbar.set("Mətn silindi", "idle")
        self.statusbar.set_wc(0, 0)
        self._update_gutter()

    # ── busy / idle ───────────────────────────────────────────────────────────

    def _busy(self, msg: str):
        self.main_prog.pack(fill="x", expand=True)
        self.main_prog.start(12)
        self.statusbar.start_progress()
        self.statusbar.set(msg, "busy")

    def _idle(self, msg: str = "Hazır", kind: str = "ok"):
        self.main_prog.stop()
        self.main_prog.pack_forget()
        self.statusbar.stop_progress()
        self.statusbar.set(msg, kind)

    # ── file selection ────────────────────────────────────────────────────────

    def _select_file(self):
        path = filedialog.askopenfilename(
            title="PDF faylınızı seçin",
            filetypes=[("PDF files", "*.pdf"), ("All files", "*.*")])
        if not path:
            return
        self.pdf_path     = path
        self.file_lbl.config(text=f"  {os.path.basename(path)}", fg=C["ok"])
        self._audio_ready = False
        self.save_btn.set_state("disabled")
        self.play_btn.set_state("disabled")
        self.conv_btn.set_state("disabled")
        self._busy("Mətn çıxarılır...")
        threading.Thread(target=self._do_extract, daemon=True).start()

    def _do_extract(self):
        try:
            text = extract_text(self.pdf_path)
            if not text.strip():
                self.after(0, lambda: messagebox.showwarning(
                    "Mətn tapılmadı",
                    "Bu PDF-dən mətn oxumaq alınmadı.\n"
                    "Skan (şəkil) PDF ola bilər — OCR lazımdır."))
                self.after(0, lambda: self._idle("Mətn tapılmadı", "err"))
                return
            self.after(0, lambda: self._on_extract_done(text))
        except Exception as e:
            self.after(0, lambda: messagebox.showerror("Xəta", str(e)))
            self.after(0, lambda: self._idle("Xəta baş verdi", "err"))

    def _on_extract_done(self, text: str):
        self._set_preview(text)
        self.conv_btn.set_state("normal")
        self._idle("PDF yükləndi  ·  redaktə edib çevirə bilərsiniz", "ok")

    # ── conversion ────────────────────────────────────────────────────────────

    def _start_convert(self):
        if self._is_placeholder:
            return
        text = self.text_box.get("1.0", "end").strip()
        if not text:
            messagebox.showwarning("Boş mətn", "Çevrilməli mətn yoxdur.")
            return
        voice = VOICES[self.voice_var.get()]
        self._busy("MP3 yaradılır… (internet lazımdır)")
        self.conv_btn.set_state("disabled")
        self.save_btn.set_state("disabled")
        self.play_btn.set_state("disabled")
        threading.Thread(target=self._do_convert, args=(text, voice), daemon=True).start()

    def _do_convert(self, text: str, voice: str):
        try:
            convert_to_mp3(text, voice, self.audio_path)
            self._audio_ready = True
            self.after(0, self._on_convert_done)
        except Exception as e:
            self.after(0, lambda: messagebox.showerror("Xəta", str(e)))
            self.after(0, lambda: self._idle("Çevirmə uğursuz oldu", "err"))
            self.after(0, lambda: self.conv_btn.set_state("normal"))

    def _on_convert_done(self):
        self._idle("MP3 hazırdır  ·  indi saxlaya və ya dinləyə bilərsiniz", "ok")
        self.conv_btn.set_state("normal")
        self.save_btn.set_state("normal")
        self.play_btn.set_state("normal")

    # ── save ──────────────────────────────────────────────────────────────────

    def _save_audio(self):
        if not self._audio_ready or not os.path.exists(self.audio_path):
            messagebox.showwarning("Hazır deyil", "Əvvəlcə 'Nitqə Çevir' basın.")
            return
        dest = filedialog.asksaveasfilename(
            initialfile="azspeech_output.mp3",
            defaultextension=".mp3",
            filetypes=[("MP3 audio", "*.mp3")],
            title="MP3 faylını hara saxlamaq istəyirsiniz?")
        if dest:
            shutil.copy2(self.audio_path, dest)
            self.statusbar.set(f"Saxlanıldı: {os.path.basename(dest)}", "ok")
            messagebox.showinfo("Uğurlu ✓", f"Fayl saxlanıldı:\n{dest}")

    # ── play ──────────────────────────────────────────────────────────────────

    def _play_audio(self):
        if not self._audio_ready or not os.path.exists(self.audio_path):
            messagebox.showwarning("Hazır deyil", "Əvvəlcə 'Nitqə Çevir' basın.")
            return
        self.statusbar.set("Oxunur…  (arxa planda)", "ok")
        play_file(self.audio_path)


# ═══════════════════════════════════════════════════════════════
#  ENTRY POINT
# ═══════════════════════════════════════════════════════════════

if __name__ == "__main__":
    app = AzSpeechApp()
    app.mainloop()