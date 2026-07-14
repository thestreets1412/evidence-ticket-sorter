import os
from tkinter import Frame, Label

from PIL import Image, ImageTk

from . import palette


class TitleBar(Frame):
    def __init__(self, window, title="", icon_path="", height=36, on_minimize=None, on_close=None):
        super().__init__(window, bg=palette.SURFACE, height=height)
        self.window = window
        self.icon_image = None
        self._drag_x = 0
        self._drag_y = 0

        self.bind("<ButtonPress-1>", self._start_move)
        self.bind("<B1-Motion>", self._do_move)

        icon_label = Label(self, bg=palette.SURFACE, bd=0)
        if icon_path and os.path.isfile(icon_path):
            icon = Image.open(icon_path).resize((20, 20), Image.Resampling.LANCZOS)
            self.icon_image = ImageTk.PhotoImage(icon)
            icon_label.config(image=self.icon_image)
        icon_label.place(x=10, y=(height - 20) // 2, width=20, height=20)
        icon_label.bind("<ButtonPress-1>", self._start_move)
        icon_label.bind("<B1-Motion>", self._do_move)

        title_label = Label(
            self,
            text=title,
            bg=palette.SURFACE,
            fg=palette.FG,
            font=("Segoe UI", 10, "bold"),
            anchor="w",
        )
        title_label.place(x=40, y=0, relwidth=1.0, width=-(40 + height * 2), height=height)
        title_label.bind("<ButtonPress-1>", self._start_move)
        title_label.bind("<B1-Motion>", self._do_move)

        close_btn = Label(
            self, text="×", bg=palette.SURFACE, fg=palette.FG, font=("Segoe UI", 14), cursor="hand2"
        )
        close_btn.place(relx=1.0, x=-height, y=0, width=height, height=height)
        close_btn.bind("<Button-1>", lambda e: (on_close or window.destroy)())
        close_btn.bind("<Enter>", lambda e: close_btn.config(bg=palette.CLOSE_HOVER, fg=palette.BG))
        close_btn.bind("<Leave>", lambda e: close_btn.config(bg=palette.SURFACE, fg=palette.FG))

        min_btn = Label(
            self, text="−", bg=palette.SURFACE, fg=palette.FG, font=("Segoe UI", 12), cursor="hand2"
        )
        min_btn.place(relx=1.0, x=-height * 2, y=0, width=height, height=height)
        min_btn.bind("<Button-1>", lambda e: (on_minimize or self._default_minimize)())
        min_btn.bind("<Enter>", lambda e: min_btn.config(bg=palette.SURFACE_ALT))
        min_btn.bind("<Leave>", lambda e: min_btn.config(bg=palette.SURFACE))

    def _default_minimize(self):
        self.window.overrideredirect(False)
        self.window.iconify()

    def _start_move(self, event):
        self._drag_x = event.x
        self._drag_y = event.y

    def _do_move(self, event):
        x = self.window.winfo_pointerx() - self._drag_x
        y = self.window.winfo_pointery() - self._drag_y
        self.window.geometry(f"+{x}+{y}")
