import configparser
import os
import shutil
import sys
from tkinter import Label, StringVar, filedialog, messagebox
from tkinter import ttk

from darkui import FONT, MUTED, SURFACE, SURFACE_ALT, FramelessWindow, InfoDialog, Tooltip
import cv2
from PIL import ImageDraw, ImageTk
from PIL import Image as IM


def _app_dir():
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


APP_DIR = _app_dir()
CONFIG_PATH = os.path.join(APP_DIR, "config.ini")

_DEFAULT_TICKERS = ['AMZN', 'GOOG', 'IONQ', 'LAES', 'META', 'NVDA', 'OKLO', 'PEP', 'QBTS', 'RBLX', 'SGOV', 'SPCX', 'TSLA']
_DEFAULT_IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".gif", ".bmp"}
_DEFAULT_PREVIEW_SCALE = 0.8
_DEFAULT_BBOX_COLOR = "#F54927"


def _load_config(path):
    parser = configparser.ConfigParser()
    parser.read(path, encoding="utf-8")
    section = parser["general"] if parser.has_section("general") else {}

    tickers_raw = section.get("tickers", "")
    tickers = [t.strip().upper() for t in tickers_raw.split(",") if t.strip()] or _DEFAULT_TICKERS

    exts_raw = section.get("image_extensions", "")
    image_exts = {e.strip().lower() for e in exts_raw.split(",") if e.strip()} or _DEFAULT_IMAGE_EXTS

    try:
        preview_scale = float(section.get("preview_scale", _DEFAULT_PREVIEW_SCALE))
    except (TypeError, ValueError):
        preview_scale = _DEFAULT_PREVIEW_SCALE

    bbox_color = section.get("bbox_color", _DEFAULT_BBOX_COLOR).strip() or _DEFAULT_BBOX_COLOR

    return tickers, image_exts, preview_scale, bbox_color


TICKERS, IMAGE_EXTS, PREVIEW_SCALE, BBOX_COLOR = _load_config(CONFIG_PATH)
ACTIONS = ["Buy", "Sell"]
ICON_PATH = os.path.join(APP_DIR, "assets", "icon.png")

BOTTOM_PANEL_H = 310

BBOX_W = 80
BBOX_H = 40
BBOX_RATIO = BBOX_W / BBOX_H
BBOX_MIN_H = 2
OCR_UPSCALE = 8
CLICK_MOVE_THRESHOLD = 4
RIGHT_CLICK_INTERVAL_MS = 400
NEXT_LOADING_DELAY_MS = 250
BBOX_BLINK_INTERVAL_MS = 150
BBOX_BLINK_COUNT = 3


class MainApp(FramelessWindow):
    def __init__(self):
        super().__init__(
            title="Evidence Ticket Sorter",
            width=580,
            height=900,
            icon_path=ICON_PATH,
            min_width=480,
            min_height=650,
        )

        self.root_folder = None
        self.image_files = []
        self.index = 0
        self.tk_image = None
        self.ticker_counts = {}
        self.preview_full_img = None
        self.preview_offset_y = 0
        self.preview_offset_x = 0
        self.dragHori = True
        self._preview_drag_start_x = 0
        self._preview_drag_start_y = 0
        self._preview_drag_start_offset = 0
        self._preview_drag_start_offset_x = 0
        self._preview_crop_rgb = None
        self._preview_crop_pil = None
        self._hover_pos = None
        self.bbox_w = BBOX_W
        self.bbox_h = BBOX_H
        self._ocr_reader = None
        self.use_gpu = False
        self._right_click_count = 0
        self._right_click_after_id = None

        self.folder_var = StringVar(value="No folder selected")
        self.status_var = StringVar(value="0 / 0")
        self.ticker_var = StringVar(value=TICKERS[0])
        self.action_var = StringVar(value=ACTIONS[0])

        self._build_widgets()
        self._refresh_controls()
        self.after(200, self._init_gpu_check)

    @staticmethod
    def _detect_gpu():
        try:
            import torch

            return bool(torch.cuda.is_available())
        except Exception:
            return False

    def _init_gpu_check(self):
        self.use_gpu = self._detect_gpu()
        if self.use_gpu:
            self._show_gpu_notice()

    def _show_gpu_notice(self):
        InfoDialog(self, title="GPU Detected", message="OCR was predicted by GPU")

    def _build_widgets(self):
        parent = self.content

        header = ttk.Label(parent, text="Evidence Ticket Sorter", style="Header.TLabel", anchor="w")
        header.place(x=20, y=20, relwidth=1.0, width=-40, height=32)

        subtitle = ttk.Label(
            parent,
            text="Sort screenshot evidence into Buy / Sell / Ticker folders",
            style="Muted.TLabel",
            anchor="w",
        )
        subtitle.place(x=20, y=56, relwidth=1.0, width=-40, height=20)

        self.browseButton = ttk.Button(parent, text="Browse Folder", command=self.on_browse)
        self.browseButton.place(x=20, y=90, width=150, height=36)

        folderLabel = ttk.Label(parent, textvariable=self.folder_var, style="Muted.TLabel", anchor="w")
        folderLabel.place(x=182, y=98, relwidth=1.0, width=-202, height=20)

        self.previewLabel = Label(
            parent,
            bg=SURFACE,
            fg=MUTED,
            font=FONT,
            anchor="nw",
            highlightthickness=1,
            highlightbackground=SURFACE_ALT,
            cursor="fleur" if self.dragHori else "sb_v_double_arrow",
        )
        self.previewLabel.place(
            x=40, y=140, relwidth=1.0, width=-80, relheight=1.0, height=-(140 + BOTTOM_PANEL_H)
        )
        self.previewLabel.bind("<ButtonPress-1>", self._on_preview_drag_start)
        self.previewLabel.bind("<B1-Motion>", self._on_preview_drag)
        self.previewLabel.bind("<ButtonRelease-1>", self._on_preview_release)
        self.previewLabel.bind("<Motion>", self._on_preview_hover)
        self.previewLabel.bind("<Leave>", self._on_preview_leave)
        self.previewLabel.bind("<MouseWheel>", self._on_preview_scroll)
        self.previewLabel.bind("<Configure>", self._on_preview_resize)
        self.previewLabel.bind("<Button-3>", self._on_preview_right_click)

        bottom_panel = ttk.Frame(parent)
        bottom_panel.place(x=20, rely=1.0, y=-BOTTOM_PANEL_H, relwidth=1.0, width=-40, height=BOTTOM_PANEL_H)

        statusLabel = ttk.Label(bottom_panel, textvariable=self.status_var, style="Muted.TLabel", anchor="center")
        statusLabel.place(x=0, y=0, relwidth=1.0, height=20)

        form_card = ttk.Frame(bottom_panel, style="Card.TFrame")
        form_card.place(x=0, y=36, relwidth=1.0, height=132)

        ttk.Label(form_card, text="Ticker", style="CardMuted.TLabel", anchor="w").place(
            x=18, y=18, width=90, height=32
        )
        self.tickerDropdown = ttk.Combobox(
            form_card, textvariable=self.ticker_var, values=TICKERS, state="readonly"
        )
        self.tickerDropdown.place(x=120, y=18, relwidth=1.0, width=-138, height=32)

        ttk.Label(form_card, text="Action", style="CardMuted.TLabel", anchor="w").place(
            x=18, y=66, width=90, height=32
        )
        self.actionDropdown = ttk.Combobox(
            form_card, textvariable=self.action_var, values=ACTIONS, state="readonly"
        )
        self.actionDropdown.place(x=120, y=66, relwidth=1.0, width=-138, height=32)

        self.prevButton = ttk.Button(bottom_panel, text="< Prev", command=self.on_prev)
        self.prevButton.place(relx=0.5, x=-220, y=184, width=140, height=38)

        self.notRelatedButton = ttk.Button(
            bottom_panel, text="Not Related", command=self.on_not_related
        )
        self.notRelatedButton.place(relx=0.5, x=-70, y=184, width=140, height=38)
        # self.notRelatedButton.bind("<KeyPress-x>", lambda e: self.on_not_related())
        self.bind("<Button-2>", lambda e: self.on_not_related())
        Tooltip(self.notRelatedButton, "Scroll-mouse clicking to take image out.")

        self.skipButton = ttk.Button(bottom_panel, text="Skip >", command=self.on_skip)
        self.skipButton.place(relx=0.5, x=80, y=184, width=140, height=38)

        self.submitButton = ttk.Button(
            bottom_panel, text="Submit", command=self.on_submit, style="Accent.TButton"
        )
        self.submitButton.place(x=0, y=238, relwidth=1.0, height=52)
        Tooltip(self.submitButton, "Double right-click for BUY\nTriple right-click for SELL")

    def on_browse(self):
        folder = filedialog.askdirectory(title="Select folder containing evidence images")
        self.lift()
        self.focus_force()
        if not folder:
            return

        self.root_folder = folder
        self.folder_var.set(folder)
        self.image_files = self._scan_images(folder)
        self.index = 0
        self._refresh_controls()

    def _scan_images(self, folder):
        files = []
        for name in sorted(os.listdir(folder)):
            path = os.path.join(folder, name)
            if os.path.isfile(path) and os.path.splitext(name)[1].lower() in IMAGE_EXTS:
                files.append(name)
        return files

    def on_prev(self):
        if self.index > 0:
            self.index -= 1
            self._refresh_controls()

    def on_skip(self):
        if self.index < len(self.image_files) - 1:
            self.index += 1
            self._refresh_controls()

    def on_not_related(self):
        if not self.image_files:
            return

        filename = self.image_files[self.index]
        dest_dir = os.path.join(self.root_folder, "NotRelated")
        os.makedirs(dest_dir, exist_ok=True)

        src_path = os.path.join(self.root_folder, filename)
        dest_path = os.path.join(dest_dir, filename)

        try:
            shutil.move(src_path, dest_path)
        except OSError as exc:
            messagebox.showerror("Move failed", f"Could not move {filename}:\n{exc}")
            self.lift()
            self.focus_force()
            return

        del self.image_files[self.index]
        if self.index >= len(self.image_files):
            self.index = max(0, len(self.image_files) - 1)

        self._refresh_controls()

    def on_submit(self):
        if self._perform_submit():
            self._refresh_controls()

    def _perform_submit(self):
        if not self.image_files:
            return False

        ticker = self.ticker_var.get()
        action = self.action_var.get()
        filename = self.image_files[self.index]

        dest_dir = os.path.join(self.root_folder, action, ticker)
        os.makedirs(dest_dir, exist_ok=True)

        src_path = os.path.join(self.root_folder, filename)
        dest_path = os.path.join(dest_dir, filename)

        try:
            shutil.move(src_path, dest_path)
        except OSError as exc:
            messagebox.showerror("Move failed", f"Could not move {filename}:\n{exc}")
            self.lift()
            self.focus_force()
            return False

        self._count_ticker_submission(ticker)

        del self.image_files[self.index]
        if self.index >= len(self.image_files):
            self.index = max(0, len(self.image_files) - 1)

        return True

    def _count_ticker_submission(self, ticker):
        self.ticker_counts[ticker] = self.ticker_counts.get(ticker, 0) + 1

        ordered = sorted(
            TICKERS,
            key=lambda t: (-self.ticker_counts.get(t, 0), TICKERS.index(t)),
        )
        self.tickerDropdown["values"] = ordered

    def _refresh_controls(self):
        self._update_status_and_nav()
        self._show_preview()

    def _update_status_and_nav(self):
        total = len(self.image_files)
        has_images = total > 0

        self.status_var.set(f"{self.index + 1} / {total}" if has_images else "0 / 0")
        self.submitButton.config(state="normal" if has_images else "disabled")
        self.prevButton.config(state="normal" if has_images and self.index > 0 else "disabled")
        self.skipButton.config(
            state="normal" if has_images and self.index < total - 1 else "disabled"
        )

    def _show_preview(self):
        if not self.image_files:
            self.previewLabel.config(image="", text="No images loaded")
            self.tk_image = None
            self.preview_full_img = None
            self._preview_crop_rgb = None
            self._preview_crop_pil = None
            return

        filename = self.image_files[self.index]
        path = os.path.join(self.root_folder, filename)

        img = cv2.imread(path, cv2.IMREAD_COLOR)
        if img is None:
            self.previewLabel.config(image="", text=f"Cannot preview {filename}")
            self.tk_image = None
            self.preview_full_img = None
            self._preview_crop_rgb = None
            self._preview_crop_pil = None
            return

        height, width = img.shape[:2]
        new_size = (round(width * PREVIEW_SCALE), round(height * PREVIEW_SCALE))
        img = cv2.resize(img, new_size, interpolation=cv2.INTER_AREA)
        img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)

        self.preview_full_img = img
        self.preview_offset_y = 0
        self.preview_offset_x = 0
        self._render_preview()

    def _render_preview(self):
        img = self.preview_full_img
        if img is None:
            return

        display_h = max(1, self.previewLabel.winfo_height())
        max_offset_y = max(0, img.shape[0] - display_h)
        self.preview_offset_y = max(0, min(self.preview_offset_y, max_offset_y))

        display_w = max(1, self.previewLabel.winfo_width())
        max_offset_x = max(0, img.shape[1] - display_w)
        self.preview_offset_x = max(0, min(self.preview_offset_x, max_offset_x))

        y0 = self.preview_offset_y
        x0 = self.preview_offset_x if self.dragHori else 0
        crop = img[y0 : y0 + display_h, x0 : x0 + display_w, :]
        self._preview_crop_rgb = crop
        self._preview_crop_pil = IM.fromarray(crop)
        self.tk_image = ImageTk.PhotoImage(image=self._preview_crop_pil)
        self.previewLabel.config(image=self.tk_image, text="")

    def _on_preview_drag_start(self, event):
        self._preview_drag_start_x = event.x
        self._preview_drag_start_y = event.y
        self._preview_drag_start_offset = self.preview_offset_y
        self._preview_drag_start_offset_x = self.preview_offset_x

    def _on_preview_drag(self, event):
        if self.preview_full_img is None:
            return

        delta = event.y - self._preview_drag_start_y
        self.preview_offset_y = self._preview_drag_start_offset - delta

        if self.dragHori:
            self.dragingHorizontal(event)

        self._render_preview()

    def dragingHorizontal(self, event):
        delta_x = event.x - self._preview_drag_start_x
        self.preview_offset_x = self._preview_drag_start_offset_x - delta_x

    def _on_preview_release(self, event):
        dx = abs(event.x - self._preview_drag_start_x)
        dy = abs(event.y - self._preview_drag_start_y)
        if dx <= CLICK_MOVE_THRESHOLD and dy <= CLICK_MOVE_THRESHOLD:
            self._on_preview_click(event)

    def _on_preview_resize(self, event):
        self._render_preview()
        self._redraw_hover_box()

    def _current_bbox(self, cx, cy):
        if self._preview_crop_rgb is None:
            return None

        crop_h, crop_w = self._preview_crop_rgb.shape[:2]
        left = int(round(cx - self.bbox_w / 2))
        top = int(round(cy - self.bbox_h / 2))
        left = max(0, min(left, max(0, crop_w - self.bbox_w)))
        top = max(0, min(top, max(0, crop_h - self.bbox_h)))
        right = min(crop_w, left + self.bbox_w)
        bottom = min(crop_h, top + self.bbox_h)
        return left, top, right, bottom

    def _on_preview_hover(self, event):
        self._hover_pos = (event.x, event.y)
        self._redraw_hover_box()

    def _on_preview_leave(self, _event):
        self._hover_pos = None
        if self._preview_crop_pil is not None:
            self.tk_image = ImageTk.PhotoImage(image=self._preview_crop_pil)
            self.previewLabel.config(image=self.tk_image, text="")

    def _redraw_hover_box(self):
        if self._preview_crop_pil is None or self._hover_pos is None:
            return

        box = self._current_bbox(*self._hover_pos)
        self._draw_box(box)

    def _draw_box(self, box):
        if self._preview_crop_pil is None or box is None:
            return

        left, top, right, bottom = box
        frame = self._preview_crop_pil.copy()
        ImageDraw.Draw(frame).rectangle([left, top, right - 1, bottom - 1], outline=BBOX_COLOR, width=2)
        self.tk_image = ImageTk.PhotoImage(image=frame)
        self.previewLabel.config(image=self.tk_image, text="")

    def _blink_bbox(self, box, ticks=None):
        if ticks is None:
            ticks = BBOX_BLINK_COUNT * 2

        if ticks <= 0:
            self._redraw_hover_box()
            return

        if ticks % 2 == 0:
            self._draw_box(box)
        elif self._preview_crop_pil is not None:
            self.tk_image = ImageTk.PhotoImage(image=self._preview_crop_pil)
            self.previewLabel.config(image=self.tk_image, text="")

        self.after(BBOX_BLINK_INTERVAL_MS, lambda: self._blink_bbox(box, ticks - 1))

    def _on_preview_scroll(self, event):
        direction = 1 if event.delta > 0 else -1
        self.bbox_h = max(BBOX_MIN_H, self.bbox_h + direction)
        self.bbox_w = max(round(BBOX_MIN_H * BBOX_RATIO), round(self.bbox_h * BBOX_RATIO))
        self._redraw_hover_box()

    def _on_preview_click(self, event):
        if self._preview_crop_rgb is None:
            return

        box = self._current_bbox(event.x, event.y)
        if box is None:
            return

        left, top, right, bottom = box
        region = self._preview_crop_rgb[top:bottom, left:right]
        if region.size == 0:
            return

        self._run_ocr_and_select(region, box)

    def _on_preview_right_click(self, event):
        self._right_click_count += 1
        if self._right_click_after_id is not None:
            self.after_cancel(self._right_click_after_id)
        self._right_click_after_id = self.after(RIGHT_CLICK_INTERVAL_MS, self._resolve_right_click)

    def _resolve_right_click(self):
        count = self._right_click_count
        self._right_click_count = 0
        self._right_click_after_id = None

        if count == 2:
            self._quick_submit("Buy")
        elif count == 3:
            self._quick_submit("Sell")

    def _quick_submit(self, action):
        self.action_var.set(action)
        if not self._perform_submit():
            return

        self._update_status_and_nav()

        self.tk_image = None
        self.preview_full_img = None
        self._preview_crop_rgb = None
        self._preview_crop_pil = None
        self._hover_pos = None
        self.previewLabel.config(image="", text="Loading next . . .")

        self.after(NEXT_LOADING_DELAY_MS, self._show_preview)

    def _get_ocr_reader(self):
        if self._ocr_reader is None:
            import easyocr

            self._ocr_reader = easyocr.Reader(["en"], gpu=self.use_gpu)
        return self._ocr_reader

    def _run_ocr_and_select(self, region_rgb, box):
        try:
            reader = self._get_ocr_reader()
        except Exception as exc:
            messagebox.showerror("OCR unavailable", f"EasyOCR could not be loaded:\n{exc}")
            self.lift()
            self.focus_force()
            return

        upscaled = cv2.resize(region_rgb, None, fx=OCR_UPSCALE, fy=OCR_UPSCALE, interpolation=cv2.INTER_CUBIC)
        bgr = cv2.cvtColor(upscaled, cv2.COLOR_RGB2BGR)

        results = reader.readtext(bgr, detail=0)
        for text in results:
            candidate = text.strip().upper()
            if candidate in TICKERS:
                self.ticker_var.set(candidate)
                break

        self._blink_bbox(box)


if __name__ == "__main__":
    root = MainApp()
    root.mainloop()
