"""
theme.py - The visual design system for the application.

Tkinter's default widgets look dated, so this module defines one place
where the colours, typography, spacing and custom widgets live. app.py
imports from here instead of hard-coding colours, which keeps the
interface consistent and makes a restyle a one-file change.
"""

import tkinter as tk
from tkinter import font as tkfont


# =====================================================================
# Colour palette
# =====================================================================
class C:
    # surfaces
    SIDEBAR      = "#0F172A"   # deep navy
    SIDEBAR_HOV  = "#1E293B"
    SIDEBAR_ACT  = "#1E1B4B"
    BG           = "#F1F5F9"   # page background
    CARD         = "#FFFFFF"
    BORDER       = "#E2E8F0"
    BORDER_DARK  = "#CBD5E1"

    # brand
    ACCENT       = "#6366F1"   # indigo
    ACCENT_HOV   = "#4F46E5"
    ACCENT_SOFT  = "#EEF2FF"

    # semantic
    SUCCESS      = "#10B981"
    SUCCESS_SOFT = "#ECFDF5"
    DANGER       = "#EF4444"
    DANGER_SOFT  = "#FEF2F2"
    WARN         = "#F59E0B"
    WARN_SOFT    = "#FFFBEB"

    # text
    TEXT         = "#0F172A"
    TEXT_MUTED   = "#64748B"
    TEXT_FAINT   = "#94A3B8"
    TEXT_ON_DARK = "#E2E8F0"
    TEXT_ON_ACC  = "#FFFFFF"

    # table
    ROW_ALT      = "#F8FAFC"
    ROW_SEL      = "#E0E7FF"


# =====================================================================
# Typography
# =====================================================================
UI = "Segoe UI"
MONO = "Consolas"


def F(size, weight="normal"):
    return (UI, size, weight)


class T:
    DISPLAY = F(26, "bold")
    TITLE   = F(19, "bold")
    H1      = F(15, "bold")
    H2      = F(12, "bold")
    BODY    = F(10)
    BODY_B  = F(10, "bold")
    SMALL   = F(9)
    TINY    = F(8, "bold")
    NUMBER  = F(24, "bold")


ICON_FONT = "Segoe Fluent Icons"
ICON_FALLBACK = "Segoe MDL2 Assets"


def icon_font(root, size=13):
    """Return whichever Windows icon font is available."""
    families = set(tkfont.families(root))
    for name in (ICON_FONT, ICON_FALLBACK):
        if name in families:
            return (name, size)
    return (UI, size)       # glyphs will not render, but nothing crashes


class I:
    """Segoe Fluent Icons glyph codes (verified present on Windows 11)."""
    DASHBOARD = "\uE80F"   # home
    PRODUCTS  = "\uE7BF"   # shopping bag
    STOCK     = "\uE8AB"   # two-way arrows
    ALERT     = "\uE7BA"   # warning triangle
    SUPPLIER  = "\uE716"   # people
    REPORTS   = "\uEB05"   # pie chart
    LOGOUT    = "\uF3B1"   # exit
    SEARCH    = "\uE721"
    ADD       = "\uE710"
    EDIT      = "\uE70F"
    DELETE    = "\uE74D"
    CLEAR     = "\uE8BB"
    LOCK      = "\uE72E"
    USER      = "\uE77B"
    CHECK     = "\uE73E"
    BOX       = "\uE7B8"
    MONEY     = "\uE825"


# =====================================================================
# Drawing helpers
# =====================================================================
def round_rect(canvas, x1, y1, x2, y2, r, **kw):
    """Draw a rounded rectangle on a canvas using a smoothed polygon."""
    pts = [
        x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r,
        x2, y2 - r, x2, y2, x2 - r, y2, x1 + r, y2,
        x1, y2, x1, y2 - r, x1, y1 + r, x1, y1,
    ]
    return canvas.create_polygon(pts, smooth=True, **kw)


# =====================================================================
# Custom widgets
# =====================================================================
class Button(tk.Canvas):
    """
    A flat, rounded button with a hover state.

    Tkinter's own Button cannot have rounded corners, so this draws the
    shape on a small canvas and handles the mouse events itself.
    """

    STYLES = {
        "primary":  (C.ACCENT,  C.ACCENT_HOV, C.TEXT_ON_ACC, None),
        "danger":   (C.DANGER,  "#DC2626",    C.TEXT_ON_ACC, None),
        "success":  (C.SUCCESS, "#059669",    C.TEXT_ON_ACC, None),
        "ghost":    (C.CARD,    C.BG,         C.TEXT,        C.BORDER_DARK),
        "soft":     (C.ACCENT_SOFT, "#E0E7FF", C.ACCENT_HOV, None),
    }

    def __init__(self, parent, text, command=None, kind="primary",
                 width=130, height=36, icon=None, bg=None, **kw):
        bg = bg or parent.cget("bg")
        super().__init__(parent, width=width, height=height, bg=bg,
                         highlightthickness=0, bd=0, **kw)
        self.command = command
        self.enabled = True
        self.fill, self.hover, self.fg, self.outline = self.STYLES[kind]
        # NOTE: do not name these _w / _h - tkinter uses self._w internally
        # for the widget path, and overwriting it breaks every canvas call.
        self.btn_w, self.btn_h = width, height

        self.shape = round_rect(self, 1, 1, width - 1, height - 1, 9,
                                fill=self.fill,
                                outline=self.outline or self.fill)

        label = (f"{icon}  {text}" if icon else text)
        self.label = self.create_text(width / 2, height / 2, text=label,
                                      fill=self.fg, font=T.BODY_B)
        if icon:
            # draw the glyph separately so it can use the icon font
            self.delete(self.label)
            fnt = icon_font(parent, 12)
            tw = 8 + 15 + 6
            self.create_text(16, height / 2, text=icon, fill=self.fg, font=fnt)
            self.label = self.create_text(16 + 13, height / 2, text=text,
                                          fill=self.fg, font=T.BODY_B,
                                          anchor="w")

        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<Button-1>", self._on_click)
        self.config(cursor="hand2")

    def _on_enter(self, _e=None):
        if self.enabled:
            self.itemconfig(self.shape, fill=self.hover)

    def _on_leave(self, _e=None):
        if self.enabled:
            self.itemconfig(self.shape, fill=self.fill)

    def _on_click(self, _e=None):
        if self.enabled and self.command:
            self.command()

    def set_enabled(self, on):
        self.enabled = on
        if on:
            self.itemconfig(self.shape, fill=self.fill,
                            outline=self.outline or self.fill)
            self.itemconfig(self.label, fill=self.fg)
            self.config(cursor="hand2")
        else:
            self.itemconfig(self.shape, fill="#F1F5F9", outline=C.BORDER)
            self.itemconfig(self.label, fill=C.TEXT_FAINT)
            self.config(cursor="arrow")


class Card(tk.Frame):
    """A white panel with a hairline border - the basic layout block."""

    def __init__(self, parent, **kw):
        super().__init__(parent, bg=C.CARD, bd=0,
                         highlightthickness=1,
                         highlightbackground=C.BORDER,
                         highlightcolor=C.BORDER, **kw)


class StatCard(tk.Frame):
    """A card showing one large number with a caption and an icon."""

    def __init__(self, parent, label, icon, tint=C.ACCENT, soft=C.ACCENT_SOFT):
        super().__init__(parent, bg=C.CARD, bd=0, highlightthickness=1,
                         highlightbackground=C.BORDER)
        pad = tk.Frame(self, bg=C.CARD)
        pad.pack(fill="both", expand=True, padx=16, pady=14)

        top = tk.Frame(pad, bg=C.CARD)
        top.pack(fill="x")

        chip = tk.Canvas(top, width=34, height=34, bg=C.CARD,
                         highlightthickness=0)
        chip.pack(side="right")
        round_rect(chip, 1, 1, 33, 33, 9, fill=soft, outline=soft)
        chip.create_text(17, 17, text=icon, fill=tint,
                         font=icon_font(parent, 14))

        tk.Label(top, text=label.upper(), bg=C.CARD, fg=C.TEXT_MUTED,
                 font=T.TINY).pack(side="left", anchor="w", pady=(4, 0))

        self.value = tk.Label(pad, text="-", bg=C.CARD, fg=C.TEXT,
                              font=T.NUMBER, anchor="w")
        self.value.pack(fill="x", pady=(6, 0))

        self.sub = tk.Label(pad, text="", bg=C.CARD, fg=C.TEXT_FAINT,
                            font=T.SMALL, anchor="w")
        self.sub.pack(fill="x")

    def set(self, value, sub="", color=C.TEXT):
        self.value.config(text=value, fg=color)
        self.sub.config(text=sub)


class NavItem(tk.Frame):
    """One row in the sidebar, with hover and selected states."""

    def __init__(self, parent, text, icon, command):
        super().__init__(parent, bg=C.SIDEBAR, cursor="hand2", height=42)
        self.command = command
        self.active = False
        self.pack_propagate(False)

        self.bar = tk.Frame(self, bg=C.SIDEBAR, width=3)
        self.bar.pack(side="left", fill="y")

        self.ico = tk.Label(self, text=icon, bg=C.SIDEBAR, fg="#94A3B8",
                            font=icon_font(parent, 14), width=3)
        self.ico.pack(side="left", padx=(8, 0))

        self.txt = tk.Label(self, text=text, bg=C.SIDEBAR, fg="#CBD5E1",
                            font=T.BODY_B, anchor="w")
        self.txt.pack(side="left", fill="x", expand=True)

        self.badge = tk.Label(self, text="", bg=C.SIDEBAR, fg=C.DANGER,
                              font=T.TINY)
        self.badge.pack(side="right", padx=10)

        for w in (self, self.ico, self.txt, self.badge):
            w.bind("<Enter>", self._enter)
            w.bind("<Leave>", self._leave)
            w.bind("<Button-1>", lambda _e: self.command())

    def _paint(self, bg, fg, ico):
        for w in (self, self.ico, self.txt, self.badge):
            w.config(bg=bg)
        self.bar.config(bg=C.ACCENT if self.active else bg)
        self.txt.config(fg=fg)
        self.ico.config(fg=ico)

    def _enter(self, _e=None):
        if not self.active:
            self._paint(C.SIDEBAR_HOV, "#FFFFFF", "#CBD5E1")

    def _leave(self, _e=None):
        if not self.active:
            self._paint(C.SIDEBAR, "#CBD5E1", "#94A3B8")

    def set_active(self, on):
        self.active = on
        if on:
            self._paint(C.SIDEBAR_ACT, "#FFFFFF", C.ACCENT)
        else:
            self._paint(C.SIDEBAR, "#CBD5E1", "#94A3B8")

    def set_badge(self, text):
        self.badge.config(text=text)


class Field(tk.Frame):
    """A labelled input with a focus ring, used on the forms."""

    def __init__(self, parent, label, width=18, show=None, bg=C.CARD):
        super().__init__(parent, bg=bg)
        tk.Label(self, text=label.upper(), bg=bg, fg=C.TEXT_MUTED,
                 font=T.TINY, anchor="w").pack(fill="x", pady=(0, 3))
        self.box = tk.Frame(self, bg=C.BORDER_DARK, padx=1, pady=1)
        self.box.pack(fill="x")
        self.entry = tk.Entry(self.box, width=width, relief="flat",
                              font=F(10), bg="#FFFFFF", fg=C.TEXT,
                              insertbackground=C.ACCENT, show=show or "")
        self.entry.pack(fill="x", ipady=5, ipadx=6)
        self.entry.bind("<FocusIn>", lambda _e: self.box.config(bg=C.ACCENT))
        self.entry.bind("<FocusOut>", lambda _e: self.box.config(bg=C.BORDER_DARK))

    # convenience pass-throughs
    def get(self):
        return self.entry.get()

    def set(self, value):
        self.entry.delete(0, "end")
        self.entry.insert(0, str(value))

    def clear(self):
        self.entry.delete(0, "end")


def style_tables(root):
    """Modern flat styling for ttk.Treeview, Combobox and Scrollbar."""
    from tkinter import ttk
    s = ttk.Style(root)
    s.theme_use("clam")

    s.configure("Modern.Treeview",
                background=C.CARD,
                fieldbackground=C.CARD,
                foreground=C.TEXT,
                rowheight=34,
                borderwidth=0,
                font=F(10))
    s.configure("Modern.Treeview.Heading",
                background=C.CARD,
                foreground=C.TEXT_MUTED,
                relief="flat",
                borderwidth=0,
                padding=(10, 9),
                font=T.TINY)
    s.map("Modern.Treeview.Heading",
          background=[("active", C.BG)])
    s.map("Modern.Treeview",
          background=[("selected", C.ROW_SEL)],
          foreground=[("selected", C.TEXT)])
    s.layout("Modern.Treeview", [("Modern.Treeview.treearea",
                                  {"sticky": "nswe"})])

    s.configure("Modern.Vertical.TScrollbar",
                background=C.BORDER_DARK, troughcolor=C.BG,
                bordercolor=C.BG, arrowcolor=C.TEXT_MUTED,
                borderwidth=0, relief="flat")

    s.configure("Modern.TCombobox",
                fieldbackground="#FFFFFF", background="#FFFFFF",
                bordercolor=C.BORDER_DARK, arrowcolor=C.TEXT_MUTED,
                foreground=C.TEXT, padding=5)
    s.map("Modern.TCombobox",
          fieldbackground=[("readonly", "#FFFFFF")],
          bordercolor=[("focus", C.ACCENT)])
    return s
