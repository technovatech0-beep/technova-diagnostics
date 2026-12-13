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
            logo_path = get_logo_path(name)
            if logo_path and Path(logo_path).is_file():
                import cairosvg
                from PIL import Image, ImageTk
                import io

                png = cairosvg.svg2png(
                    url=str(logo_path),
                    output_width=size,
                    output_height=size
                )
                image = Image.open(io.BytesIO(png)).convert("RGBA")
                photo = ImageTk.PhotoImage(image)
                self.brand_images[key] = photo
                return photo
        except Exception:
            pass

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

        tiles_outer, tiles_frame, _tiles_canvas = self._scroll_panel(
            self.page_area, bg=PANEL
        )
        tiles_outer.pack(fill="x", expand=False)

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
            text="Reference catalogue • Available without a connected device",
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

        grid = tk.Frame(self.page_area, bg=PANEL)
        grid.pack(fill="both", expand=True)

        icons = ["▣", "▤", "▦", "◎", "◇", "◈", "▧", "▩"]

        for index, category in enumerate(categories):
            full_text = str(category)
            heading = full_text.split("(")[0].split(" - ")[0].strip()

            card = tk.Frame(
                grid, bg=PANEL2, padx=13, pady=12,
                highlightthickness=1,
                highlightbackground="#293657"
            )
            card.grid(
                row=index // 2, column=index % 2,
                sticky="nsew", padx=5, pady=5
            )

            top = tk.Frame(card, bg=PANEL2)
            top.pack(fill="x")

            tk.Label(
                top, text=f"{icons[index % len(icons)]}  {index + 1:02d}",
                fg=CYAN, bg=PANEL2,
                font=("Arial", 12, "bold")
            ).pack(side="left")

            tk.Label(
                card, text=heading.upper(),
                fg=WHITE, bg=PANEL2,
                font=("Arial", 10, "bold"),
                justify="left", anchor="w",
                wraplength=290
            ).pack(fill="x", anchor="w", pady=(9, 5))

            tk.Label(
                card, text=full_text,
                fg=MUTED, bg=PANEL2,
                font=("Arial", 9), justify="left",
                anchor="w", wraplength=290
            ).pack(fill="x", anchor="w")

            tk.Label(
                card, text="INFORMATION ONLY",
                fg=CYAN, bg=PANEL2,
                font=("Arial", 8, "bold")
            ).pack(anchor="w", pady=(10, 0))

        grid.grid_columnconfigure(0, weight=1)
        grid.grid_columnconfigure(1, weight=1)

        tk.Label(
            self.page_area,
            text="These are reference labels only. This page does not perform "
                 "unlocking, wiping or security-bypass operations.",
            fg=MUTED, bg=PANEL, wraplength=700,
            justify="left"
        ).pack(anchor="w", pady=(12, 5))

    def clear_output(self):
        self.output.configure(state="normal")
        self.output.delete("1.0", "end")
        self.output.configure(state="disabled")

    def append_output(self, text):
        self.output.configure(state="normal")
        self.output.insert("end", text + "\n")
        self.output.see("end")
        self.output.configure(state="disabled")

    def run_command(self, label, args):
        self.append_output(f"\n===== {label} =====\nRunning: python -m technova {' '.join(args)}\n")
        def worker():
            try:
                result = subprocess.run([sys.executable, "-m", "technova", *args], cwd=ROOT, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=180)
                output = result.stdout or "(No output)"
                status = f"Exit code: {result.returncode}"
            except subprocess.TimeoutExpired:
                output, status = "Command timed out after 180 seconds.", "TIMEOUT"
            except Exception as exc:
                output, status = str(exc), "ERROR"
            self.after(0, lambda: self.append_output(output + "\n" + status))
        threading.Thread(target=worker, daemon=True).start()


if __name__ == "__main__":
    app = TechnovaGUI()
    app.mainloop()
