from __future__ import annotations

import hashlib
import json
import os
import secrets
import subprocess
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, simpledialog
from technova.catalog import get_brands, get_models, get_icon, get_logo_path

ROOT = Path(__file__).resolve().parent
LOGO = ROOT / "assets" / "technova_company_logo.png"
AUTH_DIR = Path.home() / ".config" / "technova"
AUTH_FILE = AUTH_DIR / "gui_auth.json"
BG = "#080b18"
PANEL = "#11172b"
PANEL2 = "#18213a"
CYAN = "#28d9ff"
PURPLE = "#9b6cff"
WHITE = "#f4f7ff"
MUTED = "#9aa8c7"

# Deliberately limited to read-only diagnostics and device information.
SAFE_COMMANDS = {
    "Device list": ["devices"],
    "Device information": ["info"],
    "Full diagnostics": ["diagnostics"],
    "Security & Recovery Status": ["security-status"],
    "Network diagnostics": ["network"],
    "Official network unlock check": ["network-unlock-check"],
    "Chipset identification": ["chipset"],
    "Firmware information": ["firmware"],
    "Device profile": ["profile"],
    "Connectivity": ["connectivity"],
    "Device health": ["health"],
    "Installed app inventory": ["apps"],
}


def derive(password: str, salt: bytes) -> str:
    return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 240_000).hex()


def load_auth():
    try:
        data = json.loads(AUTH_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) and data.get("username") and data.get("salt") and data.get("hash") else None
    except (OSError, ValueError, TypeError):
        return None


def save_auth(username: str, password: str):
    AUTH_DIR.mkdir(parents=True, exist_ok=True)
    os.chmod(AUTH_DIR, 0o700)
    salt = secrets.token_bytes(16)
    data = {"username": username, "salt": salt.hex(), "hash": derive(password, salt)}
    AUTH_FILE.write_text(json.dumps(data), encoding="utf-8")
    os.chmod(AUTH_FILE, 0o600)


class TechnovaGUI(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("TECHNOVA TECHNOLOGIES")
        self.geometry("1080x720")
        self.minsize(900, 620)
        self.configure(bg=BG)
        self.logo_image = None
        if LOGO.exists():
            try:
                self.logo_image = tk.PhotoImage(file=str(LOGO))
                factor = max(1, self.logo_image.width() // 720)
                if factor > 1:
                    self.logo_image = self.logo_image.subsample(factor, factor)
            except tk.TclError:
                self.logo_image = None
        self.show_login()

    def clear(self):
        for child in self.winfo_children():
            child.destroy()

    def brand(self, parent, compact=False):
        if self.logo_image:
            tk.Label(parent, image=self.logo_image, bg=parent.cget("bg")).pack(pady=(8, 12))
        else:
            tk.Label(parent, text="✦", font=("Arial", 54), fg=CYAN, bg=parent.cget("bg")).pack()
            tk.Label(parent, text="TECHNOVA", font=("Arial", 30, "bold"), fg=WHITE, bg=parent.cget("bg")).pack()
            tk.Label(parent, text="TECHNOLOGIES", font=("Arial", 10, "bold"), fg=PURPLE, bg=parent.cget("bg")).pack(pady=(0, 12))

    def show_login(self):
        self.clear()
        outer = tk.Frame(self, bg=BG)
        outer.pack(fill="both", expand=True)
        self.brand(outer)
        card = tk.Frame(outer, bg=PANEL, padx=34, pady=28, highlightthickness=1, highlightbackground="#26345c")
        card.pack(pady=8)
        tk.Label(card, text="SECURE WORKSPACE", font=("Arial", 17, "bold"), fg=WHITE, bg=PANEL).pack(pady=(0, 5))
        tk.Label(card, text="Sign in to TECHNOVA", font=("Arial", 10), fg=MUTED, bg=PANEL).pack(pady=(0, 22))
        self.username = tk.Entry(card, font=("Arial", 12), width=30, bg=PANEL2, fg=WHITE, insertbackground=WHITE, relief="flat")
        self.username.pack(ipady=10, pady=7)
        self.username.insert(0, "Username")
        self.username.bind("<FocusIn>", lambda _e: self._placeholder(self.username, "Username"))
        self.password = tk.Entry(card, font=("Arial", 12), width=30, bg=PANEL2, fg=WHITE, insertbackground=WHITE, relief="flat", show="●")
        self.password.pack(ipady=10, pady=7)
        self.password.insert(0, "Password")
        self.password.bind("<FocusIn>", lambda _e: self._placeholder(self.password, "Password", True))
        tk.Button(card, text="SIGN IN", command=self.login, font=("Arial", 11, "bold"), bg="#087fce", fg="white", activebackground=PURPLE, activeforeground="white", relief="flat", cursor="hand2", padx=30, pady=11).pack(fill="x", pady=(18, 8))
        tk.Label(outer, text="Innovating Today, Empowering Tomorrow", font=("Arial", 10, "italic"), fg=MUTED, bg=BG).pack(pady=12)
        self.bind("<Return>", lambda _e: self.login())
        self.username.focus_set()

    @staticmethod
    def _placeholder(entry, value, secret=False):
        if entry.get() == value:
            entry.delete(0, "end")

    def login(self):
        username = self.username.get().strip()
        password = self.password.get()
        if not username or username == "Username" or not password or password == "Password":
            messagebox.showwarning("Sign in", "Enter your username and password.")
            return
        auth = load_auth()
        if auth is None:
            if len(password) < 10:
                messagebox.showwarning("Create local account", "For first-time setup, choose a password with at least 10 characters.")
                return
            if not messagebox.askyesno("First-time setup", "No local TECHNOVA GUI account exists. Create this username and password on this computer?"):
                return
            save_auth(username, password)
            messagebox.showinfo("Account created", "Local TECHNOVA GUI account created. You are now signed in on this computer.")
            self.show_dashboard(username)
            return
        try:
            valid = secrets.compare_digest(auth["username"], username) and secrets.compare_digest(auth["hash"], derive(password, bytes.fromhex(auth["salt"])))
        except (KeyError, ValueError, TypeError):
            valid = False
        if valid:
            self.show_dashboard(username)
        else:
            messagebox.showerror("Sign in failed", "Username or password is incorrect.")


    def _scroll_panel(self, parent, bg=PANEL, horizontal=False):
        outer = tk.Frame(parent, bg=bg)
        canvas = tk.Canvas(
            outer, bg=bg, highlightthickness=0,
            yscrollincrement=30
        )
        ybar = tk.Scrollbar(
            outer, orient="vertical", command=canvas.yview
        )
        canvas.configure(yscrollcommand=ybar.set)

        canvas.grid(row=0, column=0, sticky="nsew")
        ybar.grid(row=0, column=1, sticky="ns")
        outer.grid_rowconfigure(0, weight=1)
        outer.grid_columnconfigure(0, weight=1)

        inner = tk.Frame(canvas, bg=bg)
        window = canvas.create_window(
            (0, 0), window=inner, anchor="nw"
        )

        def update_region(_event=None):
            canvas.configure(scrollregion=canvas.bbox("all"))

        def update_width(event):
            if not horizontal:
                canvas.itemconfigure(window, width=event.width)

        inner.bind("<Configure>", update_region)
        canvas.bind("<Configure>", update_width)

        if horizontal:
            xbar = tk.Scrollbar(
                outer, orient="horizontal", command=canvas.xview
            )
            canvas.configure(xscrollcommand=xbar.set)
            xbar.grid(row=1, column=0, sticky="ew")

        return outer, inner, canvas

    def _brand_image(self, name, size=54):
        if not hasattr(self, "brand_images"):
            self.brand_images = {}
        key = (name, size)
        if key in self.brand_images:
            return self.brand_images[key]

        try:
            from PIL import Image, ImageTk
            import io

            logo_path = get_logo_path(name)
            if not logo_path:
                extra = {
                    "Oukitel": "oukitel.jpg",
                    "DOOGEE": "doogee.png",
                    "Blackview": "blackview.png",
                    "Ulefone": "ulefone.png",
                    "BLU": "blu.png",
                    "Walton": "walton.png",
                    "M-HORSE": "mhorse.png",
                    "MOBICEL": "mobicel.jpg",
                    "VODACOM": "vodacom.png",
                    "DCODE": "dcode.png",
                }
                filename = extra.get(name)
                if filename:
                    candidate = Path("assets/brands") / filename
                    if candidate.is_file():
                        logo_path = str(candidate)

            if logo_path and Path(logo_path).is_file():
                if str(logo_path).lower().endswith(".svg"):
                    import cairosvg
                    data = cairosvg.svg2png(
                        url=str(logo_path),
                        output_width=size,
                        output_height=size
                    )
                    image = Image.open(io.BytesIO(data)).convert("RGBA")
                else:
                    image = Image.open(logo_path).convert("RGBA")

                image.thumbnail((size, size), Image.Resampling.LANCZOS)
                photo = ImageTk.PhotoImage(image)
                self.brand_images[key] = photo
                return photo
        except Exception as error:
            print("Logo load failed:", name, error)

        return None

    def _brand_tile(self, parent, name, command, compact=False):
        tile = tk.Frame(
            parent, bg=PANEL2, padx=8, pady=7,
            highlightthickness=1, highlightbackground="#293657"
        )
        if compact:
            tile.configure(width=112, height=96)
            tile.pack_propagate(False)

        image_size = 42 if compact else 58
        photo = self._brand_image(name, image_size)

        if photo:
            image_label = tk.Label(
                tile, image=photo, bg=PANEL2
            )
            image_label.image = photo
            image_label.pack(pady=(1, 5))
        else:
            tk.Label(
                tile, text=get_icon(name),
                font=("Arial", 25 if compact else 32, "bold"),
                fg=CYAN, bg=PANEL2
            ).pack(pady=(1, 5))

        tk.Label(
            tile, text=name, fg=WHITE, bg=PANEL2,
            font=("Arial", 8 if compact else 9, "bold"),
            wraplength=95, justify="center"
        ).pack()

        for widget in (tile, *tile.winfo_children()):
            widget.bind("<Button-1>", lambda _e, n=name: command(n))
            widget.configure(cursor="hand2")

        return tile

    def show_dashboard(self, username):
        self.unbind("<Return>")
        self.clear()
        self.brand_images = {}

        header = tk.Frame(self, bg=PANEL, padx=22, pady=10)
        header.pack(fill="x")

        tk.Label(
            header, text="✦  TECHNOVA",
            font=("Arial", 21, "bold"), fg=CYAN, bg=PANEL
        ).pack(side="left")

        tk.Label(
            header, text=f"TECHNOLOGIES   •   Welcome, {username}",
            font=("Arial", 10), fg=MUTED, bg=PANEL
        ).pack(side="right")

        body = tk.Frame(self, bg=BG, padx=16, pady=12)
        body.pack(fill="both", expand=True)

        tk.Label(
            body, text="TECHNOVA SERVICE CONSOLE",
            font=("Arial", 19, "bold"), fg=WHITE, bg=BG
        ).pack(anchor="w")

        tk.Label(
            body,
            text="Manufacturer catalogue  •  Device information  •  Diagnostics",
            font=("Arial", 9), fg=MUTED, bg=BG
        ).pack(anchor="w", pady=(2, 8))

        # Horizontal brand strip across the top of the dashboard.
        strip_outer = tk.Frame(body, bg=PANEL, padx=5, pady=5)
        strip_outer.pack(fill="x", pady=(0, 10))

        tk.Label(
            strip_outer, text="PHONE BRANDS",
            font=("Arial", 9, "bold"), fg=CYAN, bg=PANEL
        ).pack(anchor="w", padx=6, pady=(1, 4))

        strip_canvas = tk.Canvas(
            strip_outer, height=105, bg=PANEL,
            highlightthickness=0
        )
        strip_xbar = tk.Scrollbar(
            strip_outer, orient="horizontal",
            command=strip_canvas.xview
        )
        strip_canvas.configure(xscrollcommand=strip_xbar.set)
        strip_canvas.pack(fill="x")
        strip_xbar.pack(fill="x")

        strip_frame = tk.Frame(strip_canvas, bg=PANEL)
        strip_window = strip_canvas.create_window(
            (0, 0), window=strip_frame, anchor="nw"
        )
        strip_frame.bind(
            "<Configure>",
            lambda _e: strip_canvas.configure(
                scrollregion=strip_canvas.bbox("all")
            )
        )
        strip_canvas.bind(
            "<Configure>",
            lambda e: strip_canvas.itemconfigure(
                strip_window, height=e.height
            )
        )

        for name in get_brands():
            tile = self._brand_tile(
                strip_frame, name,
                lambda selected: self.show_manufacturer_page(selected),
                compact=True
            )
            tile.pack(side="left", padx=3, pady=2)

        content = tk.Frame(body, bg=BG)
        content.pack(fill="both", expand=True)

        # Independently scrollable left navigation.
        menu_outer, menu, _menu_canvas = self._scroll_panel(
            content, bg=PANEL
        )
        menu_outer.configure(width=220)
        menu_outer.pack_propagate(False)
        menu_outer.pack(side="left", fill="y", padx=(0, 10))

        tk.Label(
            menu, text="WORKSPACE",
            font=("Arial", 11, "bold"), fg=CYAN, bg=PANEL
        ).pack(anchor="w", padx=12, pady=(14, 10))

        buttons = [
            ("Manufacturer Center", self.show_manufacturer_page),
            ("Lock Categories", self.show_lock_categories),
            ("Diagnostics", self.show_diagnostics),
            ("Security & Recovery", self.show_security_recovery),
            ("Purchase / Activate", self.show_purchase_activate),
            ("License Status", self.show_license_status),
        ]

        for label, action in buttons:
            tk.Button(
                menu, text=label, command=action,
                anchor="w", bg=PANEL2, fg=WHITE,
                activebackground="#164a76",
                activeforeground="white", relief="flat",
                padx=10, pady=10, cursor="hand2"
            ).pack(fill="x", padx=9, pady=4)

        tk.Label(
            menu, text="READ-ONLY WORKSPACE",
            font=("Arial", 8, "bold"), fg=MUTED, bg=PANEL
        ).pack(anchor="w", padx=12, pady=(18, 5))

        # Independently scrollable right content.
        page_outer, self.page_area, self.page_canvas = self._scroll_panel(
            content, bg=PANEL
        )
        page_outer.pack(side="left", fill="both", expand=True)

        tk.Label(
            body,
            text="TECHNOVA catalogue and diagnostics. Lock categories are informational only.",
            font=("Arial", 9), fg=MUTED, bg=BG
        ).pack(anchor="w", pady=(8, 0))

        self.show_diagnostics()

    def clear_page(self):
        for child in self.page_area.winfo_children():
            child.destroy()

    def show_diagnostics(self):
        self.clear_page()

        tk.Label(
            self.page_area, text="DIAGNOSTICS",
            font=("Arial", 16, "bold"), fg=CYAN, bg=PANEL
        ).pack(anchor="w", pady=(0, 3))

        tk.Label(
            self.page_area,
            text="Read-only device information and diagnostic tools",
            fg=MUTED, bg=PANEL
        ).pack(anchor="w", pady=(0, 10))

        monitor = tk.Frame(self.page_area, bg=PANEL2, padx=12, pady=9)
        monitor.pack(fill="x", pady=(0, 9))
        self.operation_label = tk.Label(
            monitor, text="CURRENT OPERATION: IDLE",
            fg=CYAN, bg=PANEL2, font=("Arial", 10, "bold")
        )
        self.operation_label.pack(anchor="w")
        self.progress_label = tk.Label(
            monitor, text="PROGRESS: Waiting",
            fg=MUTED, bg=PANEL2
        )
        self.progress_label.pack(anchor="w", pady=(4, 0))
        self.result_label = tk.Label(
            monitor, text="RESULT: NOT VERIFIED",
            fg=MUTED, bg=PANEL2
        )
        self.result_label.pack(anchor="w", pady=(4, 0))

        row = tk.Frame(self.page_area, bg=PANEL)
        row.pack(fill="x")

        tk.Label(
            row, text="DIAGNOSTICS OUTPUT",
            font=("Arial", 10, "bold"), fg=CYAN, bg=PANEL
        ).pack(side="left")

        tk.Button(
            row, text="Clear", command=self.clear_output,
            bg=PANEL2, fg=WHITE, relief="flat",
            padx=12, cursor="hand2"
        ).pack(side="right")

        command_grid = tk.Frame(self.page_area, bg=PANEL)
        command_grid.pack(fill="x", pady=(8, 10))

        for index, (label, args) in enumerate(SAFE_COMMANDS.items()):
            button = tk.Button(
                command_grid, text=label,
                command=lambda a=args, n=label: self.run_command(n, a),
                anchor="w", bg=PANEL2, fg=WHITE,
                activebackground="#164a76",
                activeforeground="white", relief="flat",
                padx=10, pady=8, cursor="hand2"
            )
            button.grid(
                row=index // 2, column=index % 2,
                sticky="ew", padx=3, pady=3
            )

        command_grid.grid_columnconfigure(0, weight=1)
        command_grid.grid_columnconfigure(1, weight=1)

        output_frame = tk.Frame(self.page_area, bg="#070b14")
        output_frame.pack(fill="both", expand=True, pady=(3, 0))

        output_scroll = tk.Scrollbar(
            output_frame, orient="vertical"
        )
        output_scroll.pack(side="right", fill="y")

        self.output = tk.Text(
            output_frame, bg="#070b14", fg="#d9e7ff",
            insertbackground=WHITE,
            font=("DejaVu Sans Mono", 10),
            relief="flat", wrap="word", height=13,
            yscrollcommand=output_scroll.set
        )
        self.output.pack(side="left", fill="both", expand=True)
        output_scroll.configure(command=self.output.yview)

        self.output.insert(
            "end",
            "TECHNOVA is ready. Connect an authorized Android device "
            "through USB, then choose a diagnostic.\n"
        )
        self.output.configure(state="disabled")

    def show_security_recovery(self):
        """Open security/recovery status and run read-only checks."""
        self.show_diagnostics()
        self.run_command(
            "Security & Recovery Status",
            ["security-status"]
        )

    def show_purchase_activate(self):
        """TECHNOVA purchase flow: quote, order, explicit collection, verify."""
        self.clear_page()
        tk.Label(
            self.page_area, text="PURCHASE / ACTIVATE TECHNOVA",
            font=("Arial", 17, "bold"), fg=CYAN, bg=PANEL
        ).pack(anchor="w", padx=18, pady=(18, 6))
        tk.Label(
            self.page_area,
            text=("Malawi payments use INFI PAY through Airtel Money or Mpamba. "
                  "International prices are quote-only until USD collection is configured.\n"
                  "Only use a payment number with the account holder's permission."),
            font=("Arial", 10), fg=MUTED, bg=PANEL, justify="left", wraplength=680
        ).pack(anchor="w", padx=18, pady=(0, 12))

        form = tk.Frame(self.page_area, bg=PANEL)
        form.pack(anchor="w", padx=18, fill="x")

        def field(label, default=""):
            tk.Label(form, text=label, font=("Arial", 10, "bold"), fg=WHITE, bg=PANEL).pack(anchor="w", pady=(7, 2))
            entry = tk.Entry(form, width=42, font=("Arial", 10), bg=PANEL2, fg=WHITE,
                             insertbackground=WHITE, relief="flat")
            entry.pack(anchor="w", ipady=7)
            if default:
                entry.insert(0, default)
            return entry

        customer_entry = field("Customer name")
        phone_entry = field("Mobile money number (e.g. 0991234567)")

        def choice(label, values, default):
            tk.Label(form, text=label, font=("Arial", 10, "bold"), fg=WHITE, bg=PANEL).pack(anchor="w", pady=(9, 2))
            variable = tk.StringVar(value=default)
            menu = tk.OptionMenu(form, variable, *values)
            menu.configure(bg=PANEL2, fg=WHITE, activebackground="#164a76", relief="flat", width=28)
            menu["menu"].configure(bg=PANEL2, fg=WHITE)
            menu.pack(anchor="w")
            return variable

        provider_var = choice("Payment provider", ["Airtel Money", "Mpamba"], "Airtel Money")
        plan_var = choice("Plan", ["WEEK", "MONTH", "YEAR"], "MONTH")
        tier_var = choice("Tier", ["1", "2", "3", "4", "5"], "1")
        region_var = choice("Pricing region", ["MALAWI_ONLY", "INTERNATIONAL"], "MALAWI_ONLY")

        quote_label = tk.Label(self.page_area, text="Select options and request a price quote.",
                               font=("Arial", 11, "bold"), fg=CYAN, bg=PANEL, justify="left")
        quote_label.pack(anchor="w", padx=18, pady=(14, 8))
        status_label = tk.Label(self.page_area, text="No payment order created.",
                                font=("Arial", 10), fg=WHITE, bg=PANEL, justify="left", wraplength=700)
        status_label.pack(anchor="w", padx=18, pady=6)
        self._technova_payment_order = None

        actions = tk.Frame(self.page_area, bg=PANEL)
        actions.pack(anchor="w", padx=18, pady=10)

        def set_status(message, color=WHITE):
            if status_label.winfo_exists():
                status_label.configure(text=message, fg=color)

        def run_background(work, on_success, button=None):
            if button:
                button.configure(state="disabled")
            def worker():
                try:
                    result = work()
                    error = None
                except Exception as exc:
                    result, error = None, str(exc)
                def finish():
                    if not self.winfo_exists() or not status_label.winfo_exists():
                        return
                    if button:
                        button.configure(state="normal")
                    if error:
                        set_status(error, "#ff9b9b")
                    else:
                        on_success(result)
                self.after(0, finish)
            threading.Thread(target=worker, daemon=True).start()

        def selected():
            return plan_var.get(), int(tier_var.get()), region_var.get()

        def request_quote():
            from technova.licensing import get_technova_quote, LicensingServiceError
            plan, tier, region = selected()
            def success(quote):
                quote_label.configure(
                    text=(f"{quote.get('price_display')}  |  {plan}  |  Tier {tier}\n"
                          f"Increase over PRT base: {quote.get('increase_percent')}%\n"
                          f"{quote.get('payment_status')}"),
                    fg=CYAN,
                )
                if region == "INTERNATIONAL":
                    set_status("International USD is quote-only. No payment will be collected.", MUTED)
                else:
                    set_status("Quote received. Create an order when ready.", WHITE)
            run_background(lambda: get_technova_quote(plan, tier, region), success)

        def create_order():
            from technova.licensing import create_technova_payment_order
            if region_var.get() != "MALAWI_ONLY":
                set_status("USD collection is not configured. International orders cannot be created.", "#ffcf70")
                return
            name, phone = customer_entry.get().strip(), phone_entry.get().strip()
            if not name or not phone:
                set_status("Enter the customer name and mobile money number.", "#ffcf70")
                return
            provider = "airtel" if provider_var.get() == "Airtel Money" else "mpamba"
            plan, tier, _region = selected()
            def success(order):
                self._technova_payment_order = order
                set_status(
                    f"ORDER CREATED — {order.get('order_id')}\n"
                    f"Reference: {order.get('transaction_reference')}\n"
                    f"Amount: {order.get('currency')} {order.get('amount')}\n"
                    f"Provider: {provider_var.get()}\n"
                    "No money has been collected yet. Review the amount before continuing.",
                    CYAN,
                )
                collect_button.configure(state="normal")
            run_background(lambda: create_technova_payment_order(
                name, provider, phone, plan, tier, region="MALAWI_ONLY"
            ), success, order_button)

        def start_collection():
            from technova.licensing import start_technova_payment_collection
            order = self._technova_payment_order
            if not order:
                set_status("Create a payment order first.", "#ffcf70")
                return
            amount = f"{order.get('currency')} {order.get('amount')}"
            if not messagebox.askyesno(
                "Confirm mobile money request",
                f"INFI PAY will request {amount} from {order.get('provider')} number ending "
                f"{str(phone_entry.get())[-4:]}.\n\nProceed only if the account holder has approved this payment.",
            ):
                return
            def success(result):
                set_status(
                    f"Collection request submitted.\nReference: {result.get('transaction_reference')}\n"
                    "Check the phone for the provider prompt. Then select VERIFY PAYMENT. "
                    "A request submission is not proof of payment.", CYAN
                )
                verify_button.configure(state="normal")
            run_background(lambda: start_technova_payment_collection(order["order_id"]), success, collect_button)

        def verify_payment():
            from technova.licensing import verify_technova_payment_order, get_local_license_path
            order = self._technova_payment_order
            if not order:
                set_status("Create a payment order first.", "#ffcf70")
                return
            def success(result):
                if result.get("license_key_returned"):
                    set_status(
                        "PAYMENT VERIFIED — TECHNOVA LICENSE ACTIVATED.\n"
                        f"License ID: {result.get('license_id')}\n"
                        f"Key saved securely at: {get_local_license_path()}\n"
                        "Open License Status to validate it.", "#68e0a3"
                    )
                elif result.get("success") and result.get("already_processed"):
                    set_status("This order was already processed. The one-time key is not reissued. Check License Status.", CYAN)
                else:
                    set_status(
                        f"Payment not yet verified ({result.get('payment_status', 'PENDING')}). "
                        "No license has been activated. You may verify again after payment completes.",
                        "#ffcf70",
                    )
            run_background(lambda: verify_technova_payment_order(order["order_id"]), success, verify_button)

        quote_button = tk.Button(actions, text="GET PRICE QUOTE", command=request_quote,
                                 bg="#087fce", fg="white", relief="flat", padx=12, pady=9)
        quote_button.pack(side="left", padx=(0, 7))
        order_button = tk.Button(actions, text="CREATE ORDER", command=create_order,
                                 bg=PANEL2, fg=WHITE, relief="flat", padx=12, pady=9)
        order_button.pack(side="left", padx=7)
        collect_button = tk.Button(actions, text="START COLLECTION", command=start_collection,
                                   bg=PANEL2, fg=WHITE, relief="flat", padx=12, pady=9, state="disabled")
        collect_button.pack(side="left", padx=7)
        verify_button = tk.Button(actions, text="VERIFY PAYMENT", command=verify_payment,
                                  bg="#087fce", fg="white", relief="flat", padx=12, pady=9, state="disabled")
        verify_button.pack(side="left", padx=7)

    def show_license_status(self):
        """Show TECHNOVA license status using the isolated licensing API."""
        self.clear_page()
        tk.Label(
            self.page_area, text="TECHNOVA LICENSE",
            font=("Arial", 17, "bold"), fg=CYAN, bg=PANEL
        ).pack(anchor="w", padx=18, pady=(18, 8))
        tk.Label(
            self.page_area,
            text=("Validate a TECHNOVA license with the official licensing server.\n"
                  "Set TECHNOVA_LICENSING_URL before using online validation."),
            font=("Arial", 10), fg=MUTED, bg=PANEL, justify="left"
        ).pack(anchor="w", padx=18, pady=6)
        key_entry = tk.Entry(
            self.page_area, show="•", width=54, font=("Arial", 11),
            bg=PANEL2, fg=WHITE, insertbackground=WHITE, relief="flat"
        )
        key_entry.pack(anchor="w", padx=18, pady=10, ipady=8)
        result_label = tk.Label(
            self.page_area, text="No validation performed yet.",
            font=("Arial", 11), fg=WHITE, bg=PANEL, justify="left"
        )
        result_label.pack(anchor="w", padx=18, pady=12)

        def validate_key():
            from technova.licensing import (
                LicensingServiceError, load_local_license_key,
                save_local_license_key, validate_technova_license,
            )
            key = key_entry.get().strip() or load_local_license_key()
            if not key:
                result_label.configure(text="No saved license key. Enter a TECHNOVA key.", fg=MUTED)
                return
            try:
                status = validate_technova_license(key)
                if status.get("valid"):
                    save_local_license_key(key)
                    result_label.configure(
                        text=(f"STATUS: ACTIVE\nPlan: {status.get('plan')}\n"
                              f"Tier: {status.get('tier')}\n"
                              f"Expires: {status.get('expires_at') or 'Lifetime'}"),
                        fg="#68e0a3",
                    )
                else:
                    result_label.configure(
                        text=f"LICENSE NOT VALID\nReason: {status.get('reason', 'UNKNOWN')}",
                        fg="#ff9b9b",
                    )
            except LicensingServiceError as exc:
                result_label.configure(text=str(exc), fg="#ff9b9b")

        tk.Button(
            self.page_area, text="VALIDATE LICENSE", command=validate_key,
            font=("Arial", 10, "bold"), bg="#087fce", fg="white",
            activebackground=PURPLE, relief="flat", padx=18, pady=10,
        ).pack(anchor="w", padx=18, pady=6)

    def show_manufacturer_page(self, selected_name=None):
        self.clear_page()

        tk.Label(
            self.page_area, text="MANUFACTURER CENTER",
            font=("Arial", 17, "bold"), fg=CYAN, bg=PANEL
        ).pack(anchor="w")

        tk.Label(
            self.page_area,
            text="Search manufacturers, select a logo and view available models.",
            fg=MUTED, bg=PANEL
        ).pack(anchor="w", pady=(3, 10))

        search = tk.Entry(
            self.page_area, bg=PANEL2, fg=WHITE,
            insertbackground=WHITE, relief="flat",
            font=("Arial", 11)
        )
        search.pack(fill="x", ipady=9, pady=(0, 10))

        all_brands = get_brands()
        selected_title = tk.Label(
            self.page_area, text="SELECT A MANUFACTURER",
            fg=CYAN, bg=PANEL, font=("Arial", 11, "bold")
        )
        selected_title.pack(anchor="w", pady=(5, 7))

        models_title = tk.Label(
            self.page_area, text="AVAILABLE MODELS",
            fg=CYAN, bg=PANEL, font=("Arial", 11, "bold")
        )
        models_title.pack(anchor="w", pady=(12, 5))

        models_box = tk.Listbox(
            self.page_area, bg="#070b14", fg=WHITE,
            selectbackground="#164a76", relief="flat",
            font=("Arial", 10), height=10
        )
        models_box.pack(fill="both", expand=True)

        tiles_outer, tiles_frame, _tiles_canvas = self._scroll_panel(
            self.page_area, bg=PANEL
        )
        tiles_outer.pack(fill="x", expand=False)

        def choose_brand(name):
            selected_title.configure(
                text=f"{get_icon(name)}  {name.upper()}"
            )
            models_box.delete(0, "end")
            for model in get_models(name):
                models_box.insert("end", model)

        def refresh_tiles(_event=None):
            query = search.get().strip().lower()
            for child in tiles_frame.winfo_children():
                child.destroy()

            matches = [
                name for name in all_brands
                if query in name.lower()
            ]

            for index, name in enumerate(matches):
                tile = self._brand_tile(
                    tiles_frame, name, choose_brand
                )
                tile.grid(
                    row=index // 4, column=index % 4,
                    padx=5, pady=5, sticky="nsew"
                )

            for column in range(4):
                tiles_frame.grid_columnconfigure(column, weight=1)

            if not matches:
                tk.Label(
                    tiles_frame, text="No matching manufacturer found.",
                    fg=MUTED, bg=PANEL
                ).pack(anchor="w", pady=10)

        search.bind("<KeyRelease>", refresh_tiles)
        refresh_tiles()

        tk.Label(
            self.page_area,
            text=f"{len(all_brands)} manufacturers  •  "
                 f"{sum(len(get_models(b)) for b in all_brands)} models",
            fg=MUTED, bg=PANEL
        ).pack(anchor="w", pady=(10, 2))

        if selected_name in all_brands:
            choose_brand(selected_name)

    def show_lock_categories(self):
        self.clear_page()

        tk.Label(
            self.page_area, text="LOCK CATEGORIES",
            font=("Arial", 17, "bold"), fg=CYAN, bg=PANEL
        ).pack(anchor="w")

        tk.Label(
            self.page_area,
            text="Reference catalogue • All 8 types on one page",
            fg=MUTED, bg=PANEL
        ).pack(anchor="w", pady=(4, 12))

        lock_file = ROOT / "technova" / "lock_catalog.json"
        try:
            categories = json.loads(
                lock_file.read_text(encoding="utf-8")
            )
            if not isinstance(categories, list):
                raise ValueError("Lock catalogue must be a list.")
        except (OSError, ValueError, TypeError) as exc:
            tk.Label(
                self.page_area,
                text=f"Could not load lock catalogue: {exc}",
                fg="#ff8888", bg=PANEL
            ).pack(anchor="w")
            return

        search_var = tk.StringVar()
        search_box = tk.Frame(self.page_area, bg=PANEL)
        search_box.pack(fill="x", pady=(0, 8))

        tk.Label(
            search_box, text="SEARCH:",
            fg=CYAN, bg=PANEL,
            font=("Arial", 9, "bold")
        ).pack(side="left", padx=(0, 8))

        search_entry = tk.Entry(
            search_box, textvariable=search_var,
            bg=PANEL2, fg=WHITE,
            insertbackground=WHITE,
            relief="flat", font=("Arial", 10)
        )
        search_entry.pack(
            side="left", fill="x", expand=True, ipady=7
        )

        result_label = tk.Label(
            self.page_area, text="",
            fg=MUTED, bg=PANEL, font=("Arial", 9)
        )
        result_label.pack(anchor="w", pady=(0, 5))

        grid = tk.Frame(self.page_area, bg=PANEL)
        grid.pack(fill="both", expand=True)

        icons = ["▣", "▤", "▦", "◎", "◇", "◈", "▧", "▩"]
        selected_category = {"index": None}

        for column in range(2):
            grid.grid_columnconfigure(column, weight=1)

        def select_category(index, full_text):
            confirmed = messagebox.askyesno(
                "Confirm Category Selection",
                f"You selected:\\n\\n{full_text}"
                "\\n\\nDo you want to confirm this selection?",
                parent=self.page_area
            )
            if confirmed:
                selected_category["index"] = index
                render_categories()

        def render_categories(*_):
            for child in grid.winfo_children():
                child.destroy()

            query = search_var.get().strip().casefold()
            matches = [
                (index, str(category))
                for index, category in enumerate(categories)
                if query in str(category).casefold()
            ]

            result_label.configure(
                text=f"Showing {len(matches)} of {len(categories)} types"
            )

            if not matches:
                tk.Label(
                    grid, text="No matching reference types",
                    fg=MUTED, bg=PANEL, font=("Arial", 10)
                ).grid(row=0, column=0, columnspan=2, pady=20)
                return

            for position, (index, full_text) in enumerate(matches):
                heading = (
                    full_text.split("(")[0].split(" - ")[0].strip()
                )

                is_selected = selected_category["index"] == index
                card_bg = "#203451" if is_selected else PANEL2
                border_color = CYAN if is_selected else "#293657"

                card = tk.Frame(
                    grid, bg=card_bg, padx=13, pady=10,
                    highlightthickness=2 if is_selected else 1,
                    highlightbackground=border_color,
                    cursor="hand2"
                )
                card.grid(
                    row=position // 2,
                    column=position % 2,
                    sticky="nsew", padx=5, pady=5
                )

                labels = [
                    tk.Label(
                        card,
                        text=f"{icons[index % len(icons)]}  {index + 1:02d}",
                        fg=CYAN, bg=card_bg,
                        font=("Arial", 12, "bold"),
                        cursor="hand2"
                    ),
                    tk.Label(
                        card, text=heading.upper(),
                        fg=WHITE, bg=card_bg,
                        font=("Arial", 10, "bold"),
                        justify="left", anchor="w",
                        wraplength=290, cursor="hand2"
                    ),
                    tk.Label(
                        card, text=full_text,
                        fg=MUTED, bg=card_bg,
                        font=("Arial", 9),
                        justify="left", anchor="w",
                        wraplength=290, cursor="hand2"
                    ),
                    tk.Label(
                        card,
                        text="SELECTED ✓" if is_selected else "CLICK TO SELECT",
                        fg=CYAN, bg=card_bg,
                        font=("Arial", 8, "bold"),
                        cursor="hand2"
                    )
                ]

                labels[0].pack(anchor="w")
                labels[1].pack(
                    fill="x", anchor="w", pady=(8, 4)
                )
                labels[2].pack(fill="x", anchor="w")
                labels[3].pack(anchor="w", pady=(8, 0))

                callback = (
                    lambda event, i=index, text=full_text:
                    select_category(i, text)
                )

                card.bind("<Button-1>", callback)
                for label in labels:
                    label.bind("<Button-1>", callback)

        search_var.trace_add("write", render_categories)
        render_categories()

        tk.Label(
            self.page_area,
            text="These are reference labels only. This page does not "
                 "perform unlocking, wiping or security-bypass operations.",
            fg=MUTED, bg=PANEL, wraplength=700,
            justify="left"
        ).pack(anchor="w", pady=(10, 5))

    def clear_output(self):
        self.output.configure(state="normal")
        self.output.delete("1.0", "end")
        self.output.configure(state="disabled")

    def append_output(self, text):
        self.output.configure(state="normal")
        self.output.insert("end", text + "\n")
        self.output.see("end")
        self.output.configure(state="disabled")

    def finish_operation(self, status):
        self._operation_running = False
        self.progress_label.configure(text="PROGRESS: Finished")
        self.result_label.configure(text="RESULT: " + status)

    def run_command(self, label, args):
        if getattr(self, "_operation_running", False):
            self.append_output("A diagnostic is already running.")
            return

        self._operation_running = True
        self.operation_label.configure(text="CURRENT OPERATION: " + label)
        self.progress_label.configure(text="PROGRESS: RUNNING — receiving live logs")
        self.result_label.configure(text="RESULT: NOT VERIFIED — awaiting result")
        self.append_output(
            f"\n===== {label} =====\n"
            f"Running: python -m technova {' '.join(args)}"
        )

        def worker():
            import queue
            import time

            process = None
            status = "NOT VERIFIED — no confirmed result received"
            messages = queue.Queue()
            lines = []

            try:
                process = subprocess.Popen(
                    [sys.executable, "-u", "-m", "technova", *args],
                    cwd=ROOT, text=True, stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT, bufsize=1
                )

                def read_logs():
                    try:
                        for line in process.stdout:
                            messages.put(line.rstrip("\r\n"))
                    finally:
                        messages.put(None)

                threading.Thread(target=read_logs, daemon=True).start()
                started = time.monotonic()
                reader_done = False

                while not reader_done:
                    if time.monotonic() - started > 180:
                        process.kill()
                        process.wait()
                        raise TimeoutError("Diagnostic timed out after 180 seconds.")

                    try:
                        item = messages.get(timeout=0.2)
                    except queue.Empty:
                        continue

                    if item is None:
                        reader_done = True
                    else:
                        lines.append(item)
                        self.after(0, lambda value=item: self.append_output(value))

                code = process.wait()
                self.after(0, lambda c=code: self.append_output(f"Exit code: {c}"))

                failures = [x for x in lines if "[FAIL]" in x]
                if code == 0 and any("RESULT: PASS" in x for x in lines):
                    status = "SUCCESS — diagnostic reported PASS; device functions are not independently verified"
                elif code != 0:
                    reason = failures[-1] if failures else next(
                        (x for x in reversed(lines) if x.strip()),
                        f"Process exited with code {code}"
                    )
                    status = "FAILED — " + reason
                else:
                    status = "NOT VERIFIED — no explicit RESULT: PASS marker"

            except Exception as exc:
                message = str(exc)
                status = "FAILED — " + message
                self.after(0, lambda value=message: self.append_output(value))
            finally:
                if process is not None:
                    if process.poll() is None:
                        process.kill()
                        process.wait()
                    if process.stdout:
                        process.stdout.close()
                self.after(0, lambda value=status: self.finish_operation(value))

        threading.Thread(target=worker, daemon=True).start()


if __name__ == "__main__":
    app = TechnovaGUI()
    app.mainloop()
