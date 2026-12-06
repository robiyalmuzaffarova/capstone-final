"""
Small Shop Inventory Management System
System Analysis and Design - 2nd Mini Project

A desktop application (Python + Tkinter) that manages the stock of a
small retail shop using a MySQL database.

The interface is built from the design system in theme.py: a dark
sidebar for navigation, white cards on a light background for content,
and flat rounded controls.

Run with:  python app.py
"""

import sys
import tkinter as tk
from tkinter import ttk, messagebox

import auth
import db
from theme import C, T, I, F, Button, Card, StatCard, NavItem, Field, \
    icon_font, round_rect, style_tables


def won(value):
    return f"{int(value):,}"


# =====================================================================
# LOGIN
# =====================================================================
class LoginWindow(tk.Tk):
    """
    Shown before anything else. The main window is only created after
    authenticate() succeeds, so an unauthenticated user never reaches a
    window that can read the inventory.

    There is no 'Register' button by design: accounts belong to the
    staff of one shop and are created by the owner.
    """

    def __init__(self):
        super().__init__()
        self.user = None
        self.title("Sign in - Inventory Management System")
        self.configure(bg=C.CARD)
        self.resizable(False, False)

        w, h = 880, 540
        self.geometry(f"{w}x{h}"
                      f"+{(self.winfo_screenwidth() - w) // 2}"
                      f"+{(self.winfo_screenheight() - h) // 2}")

        self._build_brand_panel(h)
        self._build_form_panel()

        self.bind("<Return>", lambda _e: self.try_login())
        self.user_field.entry.focus_set()

    # -----------------------------------------------------------------
    def _build_brand_panel(self, h):
        """Left side: a dark panel with a soft indigo glow behind it."""
        panel = tk.Canvas(self, width=380, height=h, bg=C.SIDEBAR,
                          highlightthickness=0)
        panel.pack(side="left", fill="y")

        # layered translucent-looking circles for depth
        for r, col in ((230, "#15204A"), (170, "#1B2A5E"), (110, "#242F74")):
            panel.create_oval(190 - r, 300 - r, 190 + r, 300 + r,
                              fill=col, outline=col)

        panel.create_text(44, 92, anchor="w", text=I.BOX,
                          fill=C.ACCENT, font=icon_font(self, 30))
        panel.create_text(44, 150, anchor="w", text="Small Shop",
                          fill="#FFFFFF", font=(("Segoe UI"), 25, "bold"))
        panel.create_text(44, 186, anchor="w", text="Inventory Management",
                          fill="#A5B4FC", font=(("Segoe UI"), 15))

        for i, line in enumerate([
                "Track stock in real time",
                "Automatic low-stock alerts",
                "Full delivery and sales history"]):
            y = 262 + i * 34
            panel.create_text(48, y, anchor="w", text=I.CHECK,
                              fill=C.SUCCESS, font=icon_font(self, 11))
            panel.create_text(72, y, anchor="w", text=line,
                              fill="#CBD5E1", font=F(10))

        panel.create_text(44, h - 46, anchor="w",
                          text="Python  ·  MySQL  ·  Tkinter",
                          fill="#64748B", font=F(9))

    def _build_form_panel(self):
        right = tk.Frame(self, bg=C.CARD)
        right.pack(side="right", fill="both", expand=True)

        box = tk.Frame(right, bg=C.CARD)
        box.place(relx=0.5, rely=0.5, anchor="center", width=360)

        tk.Label(box, text="Welcome back", bg=C.CARD, fg=C.TEXT,
                 font=T.TITLE, anchor="w").pack(fill="x")
        tk.Label(box, text="Sign in with your staff account.", bg=C.CARD,
                 fg=C.TEXT_MUTED, font=F(10), anchor="w").pack(fill="x",
                                                               pady=(2, 22))

        self.user_field = Field(box, "Username", width=30)
        self.user_field.pack(fill="x", pady=(0, 14))

        self.pass_field = Field(box, "Password", width=30, show="•")
        self.pass_field.pack(fill="x")

        row = tk.Frame(box, bg=C.CARD)
        row.pack(fill="x", pady=(8, 0))
        self.show_var = tk.IntVar()
        tk.Checkbutton(row, text="Show password", variable=self.show_var,
                       command=self._toggle, bg=C.CARD, fg=C.TEXT_MUTED,
                       font=F(9), activebackground=C.CARD, bd=0,
                       highlightthickness=0, cursor="hand2").pack(side="left")

        self.msg = tk.Label(box, text="", bg=C.CARD, fg=C.DANGER,
                            font=F(9, "bold"), wraplength=350,
                            justify="left", anchor="w")
        self.msg.pack(fill="x", pady=(10, 0))

        self.btn = Button(box, "Sign in", self.try_login, kind="primary",
                          width=360, height=42, bg=C.CARD)
        self.btn.pack(pady=(14, 0))

        tk.Label(box, text="Accounts are created by the shop owner.",
                 bg=C.CARD, fg=C.TEXT_FAINT, font=F(8)).pack(pady=(14, 0))

    # -----------------------------------------------------------------
    def _toggle(self):
        self.pass_field.entry.config(
            show="" if self.show_var.get() else "•")

    def try_login(self):
        self.msg.config(text="")
        self.update_idletasks()
        try:
            user, error = auth.authenticate(self.user_field.get(),
                                            self.pass_field.get())
        except Exception as e:
            messagebox.showerror(
                "Database connection failed",
                f"Could not reach MySQL.\n\n{e}\n\n"
                "Check that the server is running and schema.sql was imported.")
            return

        if error:
            self.msg.config(text=error)
            self.pass_field.clear()
            self.pass_field.entry.focus_set()
            return

        self.user = user
        self.destroy()


# =====================================================================
# MAIN APPLICATION
# =====================================================================
class InventoryApp(tk.Tk):

    PAGES = [
        ("dashboard", "Dashboard",      I.DASHBOARD),
        ("products",  "Products",       I.PRODUCTS),
        ("stock",     "Stock In / Out", I.STOCK),
        ("low",       "Low Stock",      I.ALERT),
        ("suppliers", "Suppliers",      I.SUPPLIER),
        ("reports",   "Reports",        I.REPORTS),
    ]

    def __init__(self, user=None):
        super().__init__()
        self.user = user or {"full_name": "Unknown", "role": "staff"}
        self.logged_out = False

        self.title("Small Shop Inventory Management System")
        self.geometry("1280x780")
        self.minsize(1180, 720)
        self.configure(bg=C.BG)

        style_tables(self)

        ok, info = db.test_connection()
        if not ok:
            messagebox.showerror("Database connection failed", str(info))
            self.destroy()
            return
        self.db_version = info

        self._build_sidebar()
        self._build_main()

        self.pages = {}
        self.nav_items = {}
        self._build_pages()
        self.show("dashboard")
        self.refresh_all()

    # -----------------------------------------------------------------
    # Shell
    # -----------------------------------------------------------------
    def _build_sidebar(self):
        bar = tk.Frame(self, bg=C.SIDEBAR, width=228)
        bar.pack(side="left", fill="y")
        bar.pack_propagate(False)
        self.sidebar = bar

        head = tk.Frame(bar, bg=C.SIDEBAR, height=78)
        head.pack(fill="x")
        head.pack_propagate(False)
        tk.Label(head, text=I.BOX, bg=C.SIDEBAR, fg=C.ACCENT,
                 font=icon_font(self, 19)).pack(side="left", padx=(18, 8))
        wrap = tk.Frame(head, bg=C.SIDEBAR)
        wrap.pack(side="left", anchor="w")
        tk.Label(wrap, text="Small Shop", bg=C.SIDEBAR, fg="#FFFFFF",
                 font=F(12, "bold")).pack(anchor="w")
        tk.Label(wrap, text="Inventory", bg=C.SIDEBAR, fg="#64748B",
                 font=F(9)).pack(anchor="w")

        tk.Frame(bar, bg="#1E293B", height=1).pack(fill="x", padx=16)
        tk.Label(bar, text="MENU", bg=C.SIDEBAR, fg="#475569",
                 font=T.TINY, anchor="w").pack(fill="x", padx=20,
                                               pady=(16, 6))
        self.nav_host = tk.Frame(bar, bg=C.SIDEBAR)
        self.nav_host.pack(fill="x")

        # account block pinned to the bottom
        foot = tk.Frame(bar, bg=C.SIDEBAR)
        foot.pack(side="bottom", fill="x", pady=16)
        tk.Frame(bar, bg="#1E293B", height=1).pack(side="bottom", fill="x",
                                                   padx=16)

        who = tk.Frame(foot, bg=C.SIDEBAR)
        who.pack(fill="x", padx=16, pady=(4, 10))
        av = tk.Canvas(who, width=36, height=36, bg=C.SIDEBAR,
                       highlightthickness=0)
        av.pack(side="left")
        round_rect(av, 1, 1, 35, 35, 10, fill=C.ACCENT, outline=C.ACCENT)
        initials = "".join(p[0] for p in
                           self.user.get("full_name", "U").split()[:2]).upper()
        av.create_text(18, 18, text=initials, fill="#FFFFFF",
                       font=F(10, "bold"))
        txt = tk.Frame(who, bg=C.SIDEBAR)
        txt.pack(side="left", padx=10)
        tk.Label(txt, text=self.user.get("full_name", ""), bg=C.SIDEBAR,
                 fg="#E2E8F0", font=F(10, "bold")).pack(anchor="w")
        tk.Label(txt, text=self.user.get("role", "staff").capitalize(),
                 bg=C.SIDEBAR, fg=C.ACCENT, font=F(8, "bold")).pack(anchor="w")

        Button(foot, "Sign out", self.logout, kind="ghost", width=196,
               height=34, icon=I.LOGOUT, bg=C.SIDEBAR).pack(padx=16)

    def _build_main(self):
        main = tk.Frame(self, bg=C.BG)
        main.pack(side="right", fill="both", expand=True)

        top = tk.Frame(main, bg=C.BG, height=74)
        top.pack(fill="x", padx=26, pady=(18, 0))
        top.pack_propagate(False)

        left = tk.Frame(top, bg=C.BG)
        left.pack(side="left", anchor="w")
        self.page_title = tk.Label(left, text="", bg=C.BG, fg=C.TEXT,
                                   font=T.DISPLAY, anchor="w")
        self.page_title.pack(anchor="w")
        self.page_sub = tk.Label(left, text="", bg=C.BG, fg=C.TEXT_MUTED,
                                 font=F(10), anchor="w")
        self.page_sub.pack(anchor="w")

        pill = tk.Frame(top, bg=C.BG)
        pill.pack(side="right", anchor="e", pady=10)
        chip = tk.Canvas(pill, width=168, height=32, bg=C.BG,
                         highlightthickness=0)
        chip.pack()
        round_rect(chip, 1, 1, 167, 31, 10, fill=C.SUCCESS_SOFT,
                   outline="#A7F3D0")
        chip.create_oval(14, 13, 22, 21, fill=C.SUCCESS, outline=C.SUCCESS)
        chip.create_text(30, 17, anchor="w",
                         text=f"MySQL {self.db_version}", fill="#047857",
                         font=F(9, "bold"))

        self.body = tk.Frame(main, bg=C.BG)
        self.body.pack(fill="both", expand=True, padx=26, pady=(14, 22))

    # -----------------------------------------------------------------
    def _build_pages(self):
        for key, label, icon in self.PAGES:
            item = NavItem(self.nav_host, label, icon,
                           lambda k=key: self.show(k))
            item.pack(fill="x", padx=10, pady=1)
            self.nav_items[key] = item

            page = tk.Frame(self.body, bg=C.BG)
            page.place(x=0, y=0, relwidth=1, relheight=1)
            self.pages[key] = page

        self._page_dashboard(self.pages["dashboard"])
        self._page_products(self.pages["products"])
        self._page_stock(self.pages["stock"])
        self._page_low(self.pages["low"])
        self._page_suppliers(self.pages["suppliers"])
        self._page_reports(self.pages["reports"])

    SUBTITLES = {
        "dashboard": "Overview of your shop's stock right now",
        "products":  "Add, edit and search the items you sell",
        "stock":     "Record deliveries and sales",
        "low":       "Items that have reached their reorder level",
        "suppliers": "Companies that deliver goods to the shop",
        "reports":   "Where your money is held, and what sells fastest",
    }

    def show(self, key):
        self.pages[key].tkraise()
        for k, item in self.nav_items.items():
            item.set_active(k == key)
        label = dict((k, l) for k, l, _ in self.PAGES)[key]
        self.page_title.config(text=label)
        self.page_sub.config(text=self.SUBTITLES[key])

    def logout(self):
        if messagebox.askyesno("Sign out", "Sign out of the system?"):
            self.logged_out = True
            self.destroy()

    # -----------------------------------------------------------------
    # Shared building blocks
    # -----------------------------------------------------------------
    def _table(self, parent, cols, widths, anchors=None, height=12):
        """A Treeview inside a card, with a scrollbar."""
        card = Card(parent)
        inner = tk.Frame(card, bg=C.CARD)
        inner.pack(fill="both", expand=True, padx=1, pady=1)

        tv = ttk.Treeview(inner, columns=cols, show="headings",
                          style="Modern.Treeview", height=height)
        sb = ttk.Scrollbar(inner, orient="vertical", command=tv.yview,
                           style="Modern.Vertical.TScrollbar")
        tv.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y", pady=2)
        tv.pack(fill="both", expand=True)

        anchors = anchors or {}
        for c, w in zip(cols, widths):
            a = anchors.get(c, "w")
            # the heading follows the column so numbers line up with NUMBERS
            tv.heading(c, text=c.replace("_", " ").upper(), anchor=a)
            tv.column(c, width=w, anchor=a,
                      stretch=(c == cols[1] if len(cols) > 1 else True))

        tv.tag_configure("odd", background=C.ROW_ALT)
        tv.tag_configure("low", background=C.DANGER_SOFT,
                         foreground="#B91C1C")
        tv.tag_configure("in", foreground=C.SUCCESS)
        tv.tag_configure("out", foreground=C.DANGER)
        return card, tv

    def _toolbar(self, parent):
        bar = tk.Frame(parent, bg=C.BG)
        bar.pack(fill="x", pady=(0, 12))
        return bar

    def _search_box(self, parent, placeholder, command):
        shell = tk.Frame(parent, bg=C.BORDER_DARK, padx=1, pady=1)
        inner = tk.Frame(shell, bg="#FFFFFF")
        inner.pack()
        tk.Label(inner, text=I.SEARCH, bg="#FFFFFF", fg=C.TEXT_FAINT,
                 font=icon_font(self, 11)).pack(side="left", padx=(9, 4))
        e = tk.Entry(inner, width=26, relief="flat", font=F(10),
                     bg="#FFFFFF", fg=C.TEXT, insertbackground=C.ACCENT)
        e.pack(side="left", ipady=6, padx=(0, 8))
        e.bind("<Return>", lambda _ev: command())
        e.bind("<FocusIn>", lambda _ev: shell.config(bg=C.ACCENT))
        e.bind("<FocusOut>", lambda _ev: shell.config(bg=C.BORDER_DARK))
        return shell, e

    # =================================================================
    # PAGE - DASHBOARD
    # =================================================================
    def _page_dashboard(self, p):
        stats = tk.Frame(p, bg=C.BG)
        stats.pack(fill="x")
        defs = [
            ("Total products", I.PRODUCTS, C.ACCENT,  C.ACCENT_SOFT),
            ("Units in stock", I.BOX,      "#0EA5E9", "#E0F2FE"),
            ("Stock value",    I.MONEY,    C.SUCCESS, C.SUCCESS_SOFT),
            ("Need reorder",   I.ALERT,    C.DANGER,  C.DANGER_SOFT),
        ]
        self.cards = {}
        for i, (label, icon, tint, soft) in enumerate(defs):
            c = StatCard(stats, label, icon, tint, soft)
            c.grid(row=0, column=i, sticky="ew", padx=(0 if i == 0 else 14, 0))
            stats.columnconfigure(i, weight=1, uniform="k")
            self.cards[label] = c

        cols = tk.Frame(p, bg=C.BG)
        cols.pack(fill="both", expand=True, pady=(18, 0))
        cols.columnconfigure(0, weight=3, uniform="c")
        cols.columnconfigure(1, weight=2, uniform="c")
        cols.rowconfigure(0, weight=1)

        leftc = tk.Frame(cols, bg=C.BG)
        leftc.grid(row=0, column=0, sticky="nsew", padx=(0, 14))
        self._section(leftc, "Needs reordering",
                      "Ordered by how far below the reorder level they are")
        card, self.dash_low = self._table(
            leftc, ("product", "category", "stock", "level", "short"),
            (190, 120, 85, 85, 80),
            {"stock": "center", "level": "center", "short": "center"},
            height=9)
        card.pack(fill="both", expand=True)

        rightc = tk.Frame(cols, bg=C.BG)
        rightc.grid(row=0, column=1, sticky="nsew")
        self._section(rightc, "Recent activity", "Latest stock movements")
        card2, self.dash_mov = self._table(
            rightc, ("product", "type", "qty", "when"),
            (150, 50, 45, 100), {"type": "center", "qty": "center"}, height=9)
        card2.pack(fill="both", expand=True)

    def _section(self, parent, title, sub=""):
        h = tk.Frame(parent, bg=C.BG)
        h.pack(fill="x", pady=(0, 8))
        tk.Label(h, text=title, bg=C.BG, fg=C.TEXT,
                 font=T.H1).pack(anchor="w")
        if sub:
            tk.Label(h, text=sub, bg=C.BG, fg=C.TEXT_FAINT,
                     font=F(9)).pack(anchor="w")

    def load_dashboard(self):
        s = db.report_summary_numbers()
        low = db.get_low_stock()
        self.cards["Total products"].set(str(s["total_products"]),
                                         "items in the catalogue")
        self.cards["Units in stock"].set(f"{int(s['total_units']):,}",
                                         "individual units")
        self.cards["Stock value"].set(won(s["total_value"]),
                                      "KRW  ·  retail value of all stock")
        n = len(low)
        self.cards["Need reorder"].set(
            str(n), "at or below reorder level",
            color=C.DANGER if n else C.SUCCESS)

        self.dash_low.delete(*self.dash_low.get_children())
        for r in low[:12]:
            self.dash_low.insert("", "end", tags=("low",), values=(
                r["name"], r["category"], r["quantity"], r["reorder_level"],
                r["shortage"]))

        self.dash_mov.delete(*self.dash_mov.get_children())
        for i, r in enumerate(db.get_movements(14)):
            tag = "in" if r["movement_type"] == "IN" else "out"
            self.dash_mov.insert("", "end", tags=(tag,), values=(
                r["product_name"], r["movement_type"], r["quantity"],
                r["movement_date"].strftime("%d %b %H:%M")))

    # =================================================================
    # PAGE - PRODUCTS
    # =================================================================
    def _page_products(self, p):
        bar = self._toolbar(p)
        shell, self.p_search = self._search_box(bar, "Search", self.load_products)
        shell.pack(side="left")

        tk.Label(bar, text="CATEGORY", bg=C.BG, fg=C.TEXT_MUTED,
                 font=T.TINY).pack(side="left", padx=(16, 6))
        self.p_cat = ttk.Combobox(bar, width=16, state="readonly",
                                  style="Modern.TCombobox", font=F(10))
        self.p_cat.pack(side="left")
        self.p_cat.bind("<<ComboboxSelected>>", lambda _e: self.load_products())

        Button(bar, "Search", self.load_products, kind="primary",
               width=104, height=34, icon=I.SEARCH, bg=C.BG).pack(side="left",
                                                                  padx=8)
        Button(bar, "Reset", self.clear_product_filter, kind="ghost",
               width=92, height=34, icon=I.CLEAR, bg=C.BG).pack(side="left")

        card, self.p_tree = self._table(
            p, ("id", "name", "category", "price", "qty", "reorder", "supplier"),
            (50, 230, 120, 100, 70, 90, 190),
            {"id": "center", "qty": "center", "reorder": "center",
             "price": "e"}, height=11)
        card.pack(fill="both", expand=True)
        self.p_tree.bind("<<TreeviewSelect>>", self.on_product_select)

        form = Card(p)
        form.pack(fill="x", pady=(14, 0))
        inner = tk.Frame(form, bg=C.CARD)
        inner.pack(fill="x", padx=18, pady=16)

        tk.Label(inner, text="PRODUCT DETAILS", bg=C.CARD, fg=C.TEXT_MUTED,
                 font=T.TINY).pack(anchor="w", pady=(0, 10))

        row = tk.Frame(inner, bg=C.CARD)
        row.pack(fill="x")
        self.p_name = Field(row, "Name", 24);        self.p_name.pack(side="left")
        self.p_category = Field(row, "Category", 14); self.p_category.pack(side="left", padx=10)
        self.p_price = Field(row, "Price", 10);       self.p_price.pack(side="left")
        self.p_qty = Field(row, "Qty", 7);            self.p_qty.pack(side="left", padx=10)
        self.p_reorder = Field(row, "Reorder level", 11); self.p_reorder.pack(side="left")

        sup = tk.Frame(row, bg=C.CARD)
        sup.pack(side="left", padx=10)
        tk.Label(sup, text="SUPPLIER", bg=C.CARD, fg=C.TEXT_MUTED,
                 font=T.TINY, anchor="w").pack(fill="x", pady=(0, 3))
        self.p_supplier = ttk.Combobox(sup, width=22, state="readonly",
                                       style="Modern.TCombobox", font=F(10))
        self.p_supplier.pack(ipady=2)

        btns = tk.Frame(inner, bg=C.CARD)
        btns.pack(fill="x", pady=(14, 0))
        Button(btns, "Add product", self.add_product, kind="primary",
               width=128, height=36, icon=I.ADD).pack(side="left")
        Button(btns, "Save changes", self.update_product, kind="soft",
               width=136, height=36, icon=I.EDIT).pack(side="left", padx=8)
        self.btn_del_product = Button(btns, "Delete", self.delete_product,
                                      kind="danger", width=104, height=36,
                                      icon=I.DELETE)
        self.btn_del_product.pack(side="left")
        Button(btns, "Clear", self.clear_product_form, kind="ghost",
               width=92, height=36, icon=I.CLEAR).pack(side="left", padx=8)

        if not auth.can_delete(self.user):
            self.btn_del_product.set_enabled(False)
            tk.Label(btns, text="Deleting is available to the owner account only.",
                     bg=C.CARD, fg=C.TEXT_FAINT, font=F(9)).pack(side="left",
                                                                 padx=6)
        self.p_selected = None

    def clear_product_filter(self):
        self.p_search.delete(0, "end")
        self.p_cat.set("")
        self.load_products()

    def load_products(self):
        self.p_tree.delete(*self.p_tree.get_children())
        rows = db.get_products(self.p_search.get().strip(),
                               self.p_cat.get().strip())
        for i, r in enumerate(rows):
            tag = "low" if r["quantity"] <= r["reorder_level"] else (
                "odd" if i % 2 else "")
            self.p_tree.insert("", "end", iid=r["product_id"], tags=(tag,),
                               values=(r["product_id"], r["name"],
                                       r["category"], f"{r['price']:,.0f}",
                                       r["quantity"], r["reorder_level"],
                                       r["supplier_name"] or "-"))
        self.p_cat["values"] = [""] + db.get_categories()

    def _supplier_choices(self):
        self._suppliers = db.get_suppliers()
        return ["(none)"] + [s["name"] for s in self._suppliers]

    def _supplier_id_from_choice(self, choice):
        for s in getattr(self, "_suppliers", []):
            if s["name"] == choice:
                return s["supplier_id"]
        return None

    def on_product_select(self, _e=None):
        sel = self.p_tree.selection()
        if not sel:
            return
        self.p_selected = int(sel[0])
        p = db.get_product(self.p_selected)
        if not p:
            return
        self.p_name.set(p["name"])
        self.p_category.set(p["category"])
        self.p_price.set(f"{p['price']:.0f}")
        self.p_qty.set(p["quantity"])
        self.p_reorder.set(p["reorder_level"])
        self.p_supplier.set(p["supplier_name"] or "(none)")

    def clear_product_form(self):
        for w in (self.p_name, self.p_category, self.p_price,
                  self.p_qty, self.p_reorder):
            w.clear()
        self.p_supplier.set("")
        self.p_selected = None
        self.p_tree.selection_remove(*self.p_tree.selection())

    def _read_product_form(self):
        name = self.p_name.get().strip()
        category = self.p_category.get().strip()
        if not name or not category:
            messagebox.showwarning("Missing data", "Name and Category are required.")
            return None
        try:
            price = float(self.p_price.get() or 0)
            qty = int(self.p_qty.get() or 0)
            reorder = int(self.p_reorder.get() or 0)
        except ValueError:
            messagebox.showwarning("Invalid number",
                                   "Price, Qty and Reorder level must be numbers.")
            return None
        if price < 0 or qty < 0 or reorder < 0:
            messagebox.showwarning("Invalid number", "Numbers cannot be negative.")
            return None
        return name, category, price, qty, reorder, \
            self._supplier_id_from_choice(self.p_supplier.get())

    def add_product(self):
        data = self._read_product_form()
        if not data:
            return
        db.add_product(*data)
        messagebox.showinfo("Saved", f"'{data[0]}' was added.")
        self.clear_product_form()
        self.refresh_all()

    def update_product(self):
        if not self.p_selected:
            messagebox.showwarning("No selection", "Select a product in the table first.")
            return
        data = self._read_product_form()
        if not data:
            return
        db.update_product(self.p_selected, *data)
        messagebox.showinfo("Saved", "Product updated.")
        self.refresh_all()

    def delete_product(self):
        if not auth.can_delete(self.user):
            messagebox.showwarning("Not permitted",
                                   "Only the owner account may delete products.")
            return
        if not self.p_selected:
            messagebox.showwarning("No selection", "Select a product first.")
            return
        p = db.get_product(self.p_selected)
        if messagebox.askyesno("Confirm delete",
                               f"Delete '{p['name']}'?\n\n"
                               "Its stock movement history will also be removed."):
            db.delete_product(self.p_selected)
            self.clear_product_form()
            self.refresh_all()

    # =================================================================
    # PAGE - STOCK IN / OUT
    # =================================================================
    def _page_stock(self, p):
        form = Card(p)
        form.pack(fill="x")
        inner = tk.Frame(form, bg=C.CARD)
        inner.pack(fill="x", padx=18, pady=16)
        tk.Label(inner, text="RECORD A MOVEMENT", bg=C.CARD,
                 fg=C.TEXT_MUTED, font=T.TINY).pack(anchor="w", pady=(0, 10))

        row = tk.Frame(inner, bg=C.CARD)
        row.pack(fill="x")

        pc = tk.Frame(row, bg=C.CARD); pc.pack(side="left")
        tk.Label(pc, text="PRODUCT", bg=C.CARD, fg=C.TEXT_MUTED,
                 font=T.TINY, anchor="w").pack(fill="x", pady=(0, 3))
        self.s_product = ttk.Combobox(pc, width=38, state="readonly",
                                      style="Modern.TCombobox", font=F(10))
        self.s_product.pack(ipady=2)

        tc = tk.Frame(row, bg=C.CARD); tc.pack(side="left", padx=12)
        tk.Label(tc, text="DIRECTION", bg=C.CARD, fg=C.TEXT_MUTED,
                 font=T.TINY, anchor="w").pack(fill="x", pady=(0, 3))
        self.s_type = tk.StringVar(value="IN")
        seg = tk.Frame(tc, bg=C.BORDER, padx=1, pady=1)
        seg.pack()
        self._seg_buttons = {}
        for val, text, col in (("IN", "Stock in", C.SUCCESS),
                               ("OUT", "Stock out", C.DANGER)):
            b = tk.Label(seg, text=text, font=F(9, "bold"), width=9,
                         pady=5, cursor="hand2", bg="#FFFFFF",
                         fg=C.TEXT_MUTED)
            b.pack(side="left")
            b.bind("<Button-1>", lambda _e, v=val: self._set_direction(v))
            self._seg_buttons[val] = (b, col)
        self._set_direction("IN")

        self.s_qty = Field(row, "Quantity", 9)
        self.s_qty.pack(side="left")
        self.s_note = Field(row, "Note (optional)", 30)
        self.s_note.pack(side="left", padx=12)

        bwrap = tk.Frame(row, bg=C.CARD)
        bwrap.pack(side="left", padx=(2, 0))
        tk.Label(bwrap, text=" ", bg=C.CARD, font=T.TINY).pack()
        Button(bwrap, "Record", self.record_movement, kind="primary",
               width=118, height=34, icon=I.CHECK).pack()

        self._section(p, "Movement history", "")
        self.body.update_idletasks()
        card, self.m_tree = self._table(
            p, ("id", "product", "type", "qty", "date", "note"),
            (55, 240, 80, 70, 150, 260),
            {"id": "center", "type": "center", "qty": "center"}, height=13)
        card.pack(fill="both", expand=True)

    def _set_direction(self, value):
        self.s_type.set(value)
        for val, (b, col) in self._seg_buttons.items():
            if val == value:
                b.config(bg=col, fg="#FFFFFF")
            else:
                b.config(bg="#FFFFFF", fg=C.TEXT_MUTED)

    def load_movements(self):
        self.m_tree.delete(*self.m_tree.get_children())
        for r in db.get_movements():
            self.m_tree.insert("", "end", tags=(r["movement_type"].lower(),),
                               values=(r["movement_id"], r["product_name"],
                                       r["movement_type"], r["quantity"],
                                       r["movement_date"].strftime("%Y-%m-%d %H:%M"),
                                       r["note"] or ""))

    def record_movement(self):
        choice = self.s_product.get()
        if not choice:
            messagebox.showwarning("No product", "Choose a product first.")
            return
        try:
            qty = int(self.s_qty.get())
            if qty <= 0:
                raise ValueError
        except ValueError:
            messagebox.showwarning("Invalid quantity",
                                   "Quantity must be a positive whole number.")
            return
        pid = int(choice.split(" - ")[0])
        try:
            new_qty = db.record_movement(pid, self.s_type.get(), qty,
                                         self.s_note.get().strip())
        except Exception as e:
            messagebox.showerror("Movement rejected", str(e))
            return
        messagebox.showinfo("Recorded", f"Stock updated. New quantity: {new_qty}")
        self.s_qty.clear()
        self.s_note.clear()
        self.refresh_all()

    # =================================================================
    # PAGE - LOW STOCK
    # =================================================================
    def _page_low(self, p):
        self.low_banner = tk.Canvas(p, height=58, bg=C.BG,
                                    highlightthickness=0)
        self.low_banner.pack(fill="x", pady=(0, 14))
        self.low_banner.bind("<Configure>", self._draw_low_banner)

        card, self.low_tree = self._table(
            p, ("id", "name", "category", "in_stock", "reorder", "shortage",
                "supplier", "contact"),
            (50, 215, 115, 85, 90, 85, 190, 140),
            {"id": "center", "in_stock": "center", "reorder": "center",
             "shortage": "center"}, height=14)
        card.pack(fill="both", expand=True)

    def _draw_low_banner(self, _e=None):
        cv = self.low_banner
        cv.delete("all")
        w = cv.winfo_width() or 900
        n = getattr(self, "_low_count", 0)
        tint = C.DANGER_SOFT if n else C.SUCCESS_SOFT
        edge = "#FECACA" if n else "#A7F3D0"
        col = C.DANGER if n else C.SUCCESS
        round_rect(cv, 1, 1, w - 2, 56, 10, fill=tint, outline=edge)
        cv.create_text(22, 29, anchor="w", text=I.ALERT if n else I.CHECK,
                       fill=col, font=icon_font(self, 17))
        msg = (f"{n} product{'s' if n != 1 else ''} need reordering"
               if n else "All products are sufficiently stocked")
        cv.create_text(52, 21, anchor="w", text=msg, fill=col,
                       font=F(12, "bold"))
        cv.create_text(52, 40, anchor="w",
                       text="Contact the supplier listed on the right of each row.",
                       fill=C.TEXT_MUTED, font=F(9))

    def load_low_stock(self):
        rows = db.get_low_stock()
        self._low_count = len(rows)
        self._draw_low_banner()
        self.low_tree.delete(*self.low_tree.get_children())
        for r in rows:
            self.low_tree.insert("", "end", tags=("low",), values=(
                r["product_id"], r["name"], r["category"], r["quantity"],
                r["reorder_level"], r["shortage"],
                r["supplier_name"] or "-", r["supplier_phone"] or "-"))
        self.nav_items["low"].set_badge(str(len(rows)) if rows else "")

    # =================================================================
    # PAGE - SUPPLIERS
    # =================================================================
    def _page_suppliers(self, p):
        card, self.sup_tree = self._table(
            p, ("id", "name", "phone", "email", "address"),
            (55, 230, 140, 240, 270), {"id": "center"}, height=12)
        card.pack(fill="both", expand=True)
        self.sup_tree.bind("<<TreeviewSelect>>", self.on_supplier_select)

        form = Card(p)
        form.pack(fill="x", pady=(14, 0))
        inner = tk.Frame(form, bg=C.CARD)
        inner.pack(fill="x", padx=18, pady=16)
        tk.Label(inner, text="SUPPLIER DETAILS", bg=C.CARD, fg=C.TEXT_MUTED,
                 font=T.TINY).pack(anchor="w", pady=(0, 10))

        row = tk.Frame(inner, bg=C.CARD)
        row.pack(fill="x")
        self.sup_name = Field(row, "Name", 22);     self.sup_name.pack(side="left")
        self.sup_phone = Field(row, "Phone", 15);   self.sup_phone.pack(side="left", padx=10)
        self.sup_email = Field(row, "Email", 24);   self.sup_email.pack(side="left")
        self.sup_address = Field(row, "Address", 28); self.sup_address.pack(side="left", padx=10)

        btns = tk.Frame(inner, bg=C.CARD)
        btns.pack(fill="x", pady=(14, 0))
        Button(btns, "Add supplier", self.add_supplier, kind="primary",
               width=130, height=36, icon=I.ADD).pack(side="left")
        Button(btns, "Save changes", self.update_supplier, kind="soft",
               width=136, height=36, icon=I.EDIT).pack(side="left", padx=8)
        self.btn_del_supplier = Button(btns, "Delete", self.delete_supplier,
                                       kind="danger", width=104, height=36,
                                       icon=I.DELETE)
        self.btn_del_supplier.pack(side="left")
        Button(btns, "Clear", self.clear_supplier_form, kind="ghost",
               width=92, height=36, icon=I.CLEAR).pack(side="left", padx=8)
        if not auth.can_delete(self.user):
            self.btn_del_supplier.set_enabled(False)
        self.sup_selected = None

    def load_suppliers(self):
        self.sup_tree.delete(*self.sup_tree.get_children())
        for i, s in enumerate(db.get_suppliers()):
            self.sup_tree.insert("", "end", iid=s["supplier_id"],
                                 tags=("odd" if i % 2 else "",),
                                 values=(s["supplier_id"], s["name"],
                                         s["phone"] or "", s["email"] or "",
                                         s["address"] or ""))
        self.s_product["values"] = [f"{p['product_id']} - {p['name']}"
                                    for p in db.get_products()]
        self.p_supplier["values"] = self._supplier_choices()

    def on_supplier_select(self, _e=None):
        sel = self.sup_tree.selection()
        if not sel:
            return
        self.sup_selected = int(sel[0])
        vals = self.sup_tree.item(sel[0], "values")
        for w, v in zip((self.sup_name, self.sup_phone, self.sup_email,
                         self.sup_address), vals[1:]):
            w.set(v)

    def clear_supplier_form(self):
        for w in (self.sup_name, self.sup_phone, self.sup_email,
                  self.sup_address):
            w.clear()
        self.sup_selected = None

    def add_supplier(self):
        if not self.sup_name.get().strip():
            messagebox.showwarning("Missing data", "Supplier name is required.")
            return
        db.add_supplier(self.sup_name.get().strip(), self.sup_phone.get().strip(),
                        self.sup_email.get().strip(), self.sup_address.get().strip())
        self.clear_supplier_form()
        self.refresh_all()

    def update_supplier(self):
        if not self.sup_selected:
            messagebox.showwarning("No selection", "Select a supplier first.")
            return
        db.update_supplier(self.sup_selected, self.sup_name.get().strip(),
                           self.sup_phone.get().strip(),
                           self.sup_email.get().strip(),
                           self.sup_address.get().strip())
        self.refresh_all()

    def delete_supplier(self):
        if not auth.can_delete(self.user):
            messagebox.showwarning("Not permitted",
                                   "Only the owner account may delete suppliers.")
            return
        if not self.sup_selected:
            messagebox.showwarning("No selection", "Select a supplier first.")
            return
        if messagebox.askyesno("Confirm delete", "Delete this supplier?"):
            db.delete_supplier(self.sup_selected)
            self.clear_supplier_form()
            self.refresh_all()

    # =================================================================
    # PAGE - REPORTS
    # =================================================================
    def _page_reports(self, p):
        cols = tk.Frame(p, bg=C.BG)
        cols.pack(fill="both", expand=True)
        cols.columnconfigure(0, weight=1, uniform="r")
        cols.columnconfigure(1, weight=1, uniform="r")
        cols.rowconfigure(0, weight=1)

        a = tk.Frame(cols, bg=C.BG)
        a.grid(row=0, column=0, sticky="nsew", padx=(0, 14))
        self._section(a, "Stock value by category",
                      "GROUP BY category, summing price x quantity")
        self.bars = Card(a)
        self.bars.pack(fill="x")
        self.bar_host = tk.Frame(self.bars, bg=C.CARD)
        self.bar_host.pack(fill="x", padx=18, pady=16)

        card, self.r1 = self._table(
            a, ("category", "products", "units", "value"),
            (125, 75, 80, 120),
            {"products": "center", "units": "center", "value": "e"}, height=7)
        card.pack(fill="both", expand=True, pady=(14, 0))

        b = tk.Frame(cols, bg=C.BG)
        b.grid(row=0, column=1, sticky="nsew")
        self._section(b, "Movement summary",
                      "Total received and sold per product")
        card2, self.r2 = self._table(
            b, ("product", "total_in", "total_out", "in_stock"),
            (180, 80, 85, 80),
            {"total_in": "center", "total_out": "center",
             "in_stock": "center"}, height=16)
        card2.pack(fill="both", expand=True)

    def load_reports(self):
        rows = db.report_stock_value_by_category()
        self.r1.delete(*self.r1.get_children())
        for i, r in enumerate(rows):
            self.r1.insert("", "end", tags=("odd" if i % 2 else "",),
                           values=(r["category"], r["product_count"],
                                   f"{int(r['total_units']):,}",
                                   won(r["stock_value"])))

        # simple horizontal bar chart drawn with plain frames
        for w in self.bar_host.winfo_children():
            w.destroy()
        top = max((float(r["stock_value"]) for r in rows), default=1) or 1
        palette = [C.ACCENT, "#0EA5E9", C.SUCCESS, C.WARN, "#A855F7", "#EC4899"]
        for i, r in enumerate(rows):
            line = tk.Frame(self.bar_host, bg=C.CARD)
            line.pack(fill="x", pady=3)
            tk.Label(line, text=r["category"], bg=C.CARD, fg=C.TEXT,
                     font=F(9, "bold"), width=12, anchor="w").pack(side="left")
            track = tk.Frame(line, bg="#F1F5F9", height=16)
            track.pack(side="left", fill="x", expand=True, padx=(0, 10))
            track.pack_propagate(False)
            frac = float(r["stock_value"]) / top
            fill = tk.Frame(track, bg=palette[i % len(palette)], height=16)
            fill.place(relwidth=max(frac, 0.02), relheight=1)
            tk.Label(line, text=won(r["stock_value"]), bg=C.CARD,
                     fg=C.TEXT_MUTED, font=F(9), width=11,
                     anchor="e").pack(side="right")

        self.r2.delete(*self.r2.get_children())
        for i, r in enumerate(db.report_movement_summary()):
            self.r2.insert("", "end", tags=("odd" if i % 2 else "",),
                           values=(r["product_name"], int(r["total_in"]),
                                   int(r["total_out"]), r["current_stock"]))

    # =================================================================
    def refresh_all(self):
        self.load_products()
        self.load_suppliers()
        self.load_movements()
        self.load_low_stock()
        self.load_reports()
        self.load_dashboard()


# =====================================================================
def main():
    """Show the login window, then the application. Signing out loops back."""
    while True:
        login = LoginWindow()
        login.mainloop()
        if not login.user:
            break

        app = InventoryApp(login.user)
        if not app.winfo_exists():
            break
        if "--page" in sys.argv:
            try:
                app.show(sys.argv[sys.argv.index("--page") + 1])
            except (IndexError, KeyError):
                pass
        app.mainloop()
        if not getattr(app, "logged_out", False):
            break


if __name__ == "__main__":
    main()
