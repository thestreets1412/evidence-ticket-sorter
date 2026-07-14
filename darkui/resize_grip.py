from tkinter import Label

from . import palette


class ResizeGrip(Label):
    def __init__(self, window, size=16, min_width=360, min_height=400):
        super().__init__(
            window,
            bg=palette.SURFACE,
            fg=palette.MUTED,
            text="⋰",
            font=("Segoe UI", 10),
            cursor="size_nw_se",
        )
        self.window = window
        self.size = size
        self.min_width = min_width
        self.min_height = min_height
        self._start_x = 0
        self._start_y = 0
        self._start_w = 0
        self._start_h = 0

        self.bind("<ButtonPress-1>", self._start_resize)
        self.bind("<B1-Motion>", self._do_resize)

    def _start_resize(self, event):
        self._start_x = event.x_root
        self._start_y = event.y_root
        self._start_w = self.window.winfo_width()
        self._start_h = self.window.winfo_height()

    def _do_resize(self, event):
        dx = event.x_root - self._start_x
        dy = event.y_root - self._start_y
        new_w = max(self.min_width, self._start_w + dx)
        new_h = max(self.min_height, self._start_h + dy)
        self.window.geometry(f"{new_w}x{new_h}")
