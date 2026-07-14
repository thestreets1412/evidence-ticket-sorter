from tkinter import ttk

from . import palette


def apply_dark_style(root):
    root.option_add("*TCombobox*Listbox.background", palette.SURFACE_ALT)
    root.option_add("*TCombobox*Listbox.foreground", palette.FG)
    root.option_add("*TCombobox*Listbox.selectBackground", palette.ACCENT)
    root.option_add("*TCombobox*Listbox.selectForeground", palette.BG)
    root.option_add("*TCombobox*Listbox.font", palette.FONT)

    style = ttk.Style(root)
    style.theme_use("clam")

    style.configure("TFrame", background=palette.BG)
    style.configure("Card.TFrame", background=palette.SURFACE)

    style.configure("TLabel", background=palette.BG, foreground=palette.FG, font=palette.FONT)
    style.configure(
        "Header.TLabel", background=palette.BG, foreground=palette.FG, font=("Segoe UI", 18, "bold")
    )
    style.configure("Muted.TLabel", background=palette.BG, foreground=palette.MUTED, font=("Segoe UI", 9))
    style.configure("Card.TLabel", background=palette.SURFACE, foreground=palette.FG, font=palette.FONT)
    style.configure(
        "CardMuted.TLabel", background=palette.SURFACE, foreground=palette.MUTED, font=("Segoe UI", 9)
    )

    style.configure(
        "TButton",
        background=palette.SURFACE_ALT,
        foreground=palette.FG,
        borderwidth=0,
        focuscolor=palette.SURFACE_ALT,
        padding=(14, 9),
        font=palette.FONT,
    )
    style.map(
        "TButton",
        background=[("active", palette.ACCENT), ("disabled", palette.DISABLED)],
        foreground=[("active", palette.BG), ("disabled", palette.MUTED)],
    )

    style.configure(
        "Accent.TButton",
        background=palette.ACCENT,
        foreground=palette.BG,
        borderwidth=0,
        focuscolor=palette.ACCENT,
        padding=(18, 12),
        font=("Segoe UI", 12, "bold"),
    )
    style.map(
        "Accent.TButton",
        background=[("active", palette.ACCENT_ACTIVE), ("disabled", palette.DISABLED)],
        foreground=[("disabled", palette.MUTED)],
    )

    style.configure(
        "TCombobox",
        fieldbackground=palette.SURFACE_ALT,
        background=palette.SURFACE_ALT,
        foreground=palette.FG,
        arrowcolor=palette.FG,
        borderwidth=0,
        padding=8,
        selectbackground=palette.SURFACE_ALT,
        selectforeground=palette.FG,
    )
    style.map(
        "TCombobox",
        fieldbackground=[("readonly", palette.SURFACE_ALT)],
        foreground=[("readonly", palette.FG)],
        background=[("readonly", palette.SURFACE_ALT)],
    )

    return style
