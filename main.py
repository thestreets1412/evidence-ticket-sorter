import os
import shutil
from tkinter import Label, StringVar, filedialog, messagebox
from tkinter import ttk

from darkui import FONT, MUTED, SURFACE, SURFACE_ALT, FramelessWindow
import cv2
from PIL import ImageTk
from PIL import Image as IM

TICKERS = ['AMZN', 'GOOG', 'IONQ', 'LAES', 'META', 'NVDA', 'OKLO', 'PEP', 'QBTS', 'RBLX', 'SGOV', 'SPCX', 'TSLA']
ACTIONS = ["Buy", "Sell"]
IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".gif", ".bmp"}
PREVIEW_SCALE = 0.8
ICON_PATH = "assets/icon.png"  # set path to your icon image (png/ico), e.g. "assets/icon.png"

BOTTOM_PANEL_H = 310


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
        self._preview_drag_start_y = 0
        self._preview_drag_start_offset = 0

        self.folder_var = StringVar(value="No folder selected")
        self.status_var = StringVar(value="0 / 0")
        self.ticker_var = StringVar(value=TICKERS[0])
        self.action_var = StringVar(value=ACTIONS[0])

        self._build_widgets()
        self._refresh_controls()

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
            highlightthickness=1,
            highlightbackground=SURFACE_ALT,
            cursor="sb_v_double_arrow",
        )
        self.previewLabel.place(
            x=40, y=140, relwidth=1.0, width=-80, relheight=1.0, height=-(140 + BOTTOM_PANEL_H)
        )
        self.previewLabel.bind("<ButtonPress-1>", self._on_preview_drag_start)
        self.previewLabel.bind("<B1-Motion>", self._on_preview_drag)
        self.previewLabel.bind("<Configure>", self._on_preview_resize)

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
        self.prevButton.place(relx=0.5, x=-156, y=184, width=150, height=38)

        self.skipButton = ttk.Button(bottom_panel, text="Skip >", command=self.on_skip)
        self.skipButton.place(relx=0.5, x=6, y=184, width=150, height=38)

        self.submitButton = ttk.Button(
            bottom_panel, text="Submit", command=self.on_submit, style="Accent.TButton"
        )
        self.submitButton.place(x=0, y=238, relwidth=1.0, height=52)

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

    def on_submit(self):
        if not self.image_files:
            return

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
            return

        self._count_ticker_submission(ticker)

        del self.image_files[self.index]
        if self.index >= len(self.image_files):
            self.index = max(0, len(self.image_files) - 1)

        self._refresh_controls()

    def _count_ticker_submission(self, ticker):
        self.ticker_counts[ticker] = self.ticker_counts.get(ticker, 0) + 1

        ordered = sorted(
            TICKERS,
            key=lambda t: (-self.ticker_counts.get(t, 0), TICKERS.index(t)),
        )
        self.tickerDropdown["values"] = ordered

    def _refresh_controls(self):
        total = len(self.image_files)
        has_images = total > 0

        self.status_var.set(f"{self.index + 1} / {total}" if has_images else "0 / 0")
        self.submitButton.config(state="normal" if has_images else "disabled")
        self.prevButton.config(state="normal" if has_images and self.index > 0 else "disabled")
        self.skipButton.config(
            state="normal" if has_images and self.index < total - 1 else "disabled"
        )

        self._show_preview()

    def _show_preview(self):
        if not self.image_files:
            self.previewLabel.config(image="", text="No images loaded")
            self.tk_image = None
            self.preview_full_img = None
            return

        filename = self.image_files[self.index]
        path = os.path.join(self.root_folder, filename)

        img = cv2.imread(path, cv2.IMREAD_COLOR)
        if img is None:
            self.previewLabel.config(image="", text=f"Cannot preview {filename}")
            self.tk_image = None
            self.preview_full_img = None
            return

        height, width = img.shape[:2]
        new_size = (round(width * PREVIEW_SCALE), round(height * PREVIEW_SCALE))
        img = cv2.resize(img, new_size, interpolation=cv2.INTER_AREA)
        img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)

        self.preview_full_img = img
        self.preview_offset_y = 0
        self._render_preview()

    def _render_preview(self):
        img = self.preview_full_img
        if img is None:
            return

        display_h = max(1, self.previewLabel.winfo_height())
        max_offset = max(0, img.shape[0] - display_h)
        self.preview_offset_y = max(0, min(self.preview_offset_y, max_offset))

        y0 = self.preview_offset_y
        crop = img[y0 : y0 + display_h, :, :]
        self.tk_image = ImageTk.PhotoImage(image=IM.fromarray(crop))
        self.previewLabel.config(image=self.tk_image, text="")

    def _on_preview_drag_start(self, event):
        self._preview_drag_start_y = event.y
        self._preview_drag_start_offset = self.preview_offset_y

    def _on_preview_drag(self, event):
        if self.preview_full_img is None:
            return

        delta = event.y - self._preview_drag_start_y
        self.preview_offset_y = self._preview_drag_start_offset - delta
        self._render_preview()

    def _on_preview_resize(self, event):
        self._render_preview()


if __name__ == "__main__":
    root = MainApp()
    root.mainloop()
