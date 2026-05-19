import hashlib
import os
import re
import sys
import threading
import tkinter as tk
from tkinter import filedialog

# Support running as a PyInstaller frozen exe
if getattr(sys, "frozen", False):
    os.environ["TKDND_LIBRARY"] = os.path.join(sys._MEIPASS, "tkinterdnd2", "tkdnd")

try:
    from tkinterdnd2 import TkinterDnD, DND_FILES
    DND_AVAILABLE = True
except ImportError:
    DND_AVAILABLE = False


def compute_hashes(path):
    md5 = hashlib.md5()
    sha256 = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(65536):
            md5.update(chunk)
            sha256.update(chunk)
    return md5.hexdigest(), sha256.hexdigest()


def parse_drop_path(data):
    """Parse first file path from tkinterdnd2 event.data (handles spaces in paths)."""
    data = data.strip()
    if data.startswith("{"):
        m = re.match(r"^\{([^}]+)\}", data)
        return m.group(1) if m else data
    return data.split()[0]


class DropZone(tk.Frame):
    def __init__(self, parent, label, on_file_loaded, **kwargs):
        super().__init__(parent, **kwargs)
        self.on_file_loaded = on_file_loaded
        self.file_path = None

        self.configure(relief="groove", bd=2, bg="#2b2b2b", padx=10, pady=10)

        self.title_lbl = tk.Label(self, text=label, bg="#2b2b2b", fg="#aaaaaa",
                                  font=("Segoe UI", 9, "bold"))
        self.title_lbl.pack()

        self.drop_label = tk.Label(
            self, text="⬇  Drag & Drop file here", bg="#1e1e1e", fg="#555555",
            font=("Segoe UI", 11), relief="flat", bd=0,
            width=50, height=3, cursor="hand2"
        )
        self.drop_label.pack(pady=(6, 4), fill="x")

        self.path_label = tk.Label(self, text="No file selected", bg="#2b2b2b",
                                   fg="#888888", font=("Segoe UI", 8),
                                   wraplength=480, justify="left")
        self.path_label.pack(fill="x")

        self.browse_btn = tk.Button(
            self, text="Browse...", command=self._browse,
            bg="#3c3f41", fg="#bbbbbb", relief="flat",
            font=("Segoe UI", 9), padx=10, pady=4, cursor="hand2",
            activebackground="#4c5052", activeforeground="#ffffff"
        )
        self.browse_btn.pack(pady=(6, 0))

        if DND_AVAILABLE:
            self._register_dnd(self)

    def _register_dnd(self, widget):
        """Recursively register all widgets so drop works anywhere in the zone."""
        try:
            widget.drop_target_register(DND_FILES)
            widget.dnd_bind("<<Drop>>", self._on_drop)
        except Exception:
            pass
        for child in widget.winfo_children():
            self._register_dnd(child)

    def _on_drop(self, event):
        path = parse_drop_path(event.data)
        self._load(path)

    def _browse(self):
        path = filedialog.askopenfilename()
        if path:
            self._load(path)

    def _load(self, path):
        self.file_path = path
        short = path if len(path) <= 60 else "..." + path[-57:]
        self.path_label.config(text=short, fg="#dddddd")
        self.drop_label.config(text="✓  File loaded", fg="#4caf50")
        self.on_file_loaded()


class App(TkinterDnD.Tk if DND_AVAILABLE else tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("File Hash Comparator")
        self.resizable(False, False)
        self.configure(bg="#1e1e1e")

        header = tk.Label(self, text="File Hash Comparator",
                          bg="#1e1e1e", fg="#ffffff",
                          font=("Segoe UI", 14, "bold"))
        header.pack(pady=(16, 8))

        if not DND_AVAILABLE:
            warn = tk.Label(
                self,
                text="Drag & Drop unavailable — run:  pip install tkinterdnd2",
                bg="#1e1e1e", fg="#e57373", font=("Segoe UI", 8)
            )
            warn.pack()

        self.zone1 = DropZone(self, "File 1", self._update, bg="#2b2b2b")
        self.zone1.pack(padx=20, pady=6, fill="x")

        self.zone2 = DropZone(self, "File 2", self._update, bg="#2b2b2b")
        self.zone2.pack(padx=20, pady=6, fill="x")

        hash_frame = tk.Frame(self, bg="#1e1e1e")
        hash_frame.pack(padx=20, pady=10, fill="x")

        self._build_hash_row(hash_frame, "MD5", 0)
        self._build_hash_row(hash_frame, "SHA256", 1)

        self.result_label = tk.Label(self, text="", bg="#1e1e1e",
                                     font=("Segoe UI", 12, "bold"))
        self.result_label.pack(pady=(4, 16))

    def _build_hash_row(self, parent, algo, row):
        col_fg = "#aaaaaa"
        tk.Label(parent, text=algo, bg="#1e1e1e", fg=col_fg,
                 font=("Segoe UI", 9, "bold"), width=7, anchor="e"
                 ).grid(row=row * 2, column=0, sticky="e", pady=(4, 0))
        tk.Label(parent, text="", bg="#1e1e1e", fg=col_fg,
                 font=("Segoe UI", 9, "bold"), width=7, anchor="e"
                 ).grid(row=row * 2 + 1, column=0, sticky="e")

        if algo == "MD5":
            self.md5_1_var = tk.StringVar(value="-" * 32)
            self.md5_2_var = tk.StringVar(value="-" * 32)
            v1, v2 = self.md5_1_var, self.md5_2_var
        else:
            self.sha_1_var = tk.StringVar(value="-" * 64)
            self.sha_2_var = tk.StringVar(value="-" * 64)
            v1, v2 = self.sha_1_var, self.sha_2_var

        for grid_row, var in [(row * 2, v1), (row * 2 + 1, v2)]:
            tk.Entry(parent, textvariable=var, state="readonly",
                     readonlybackground="#2b2b2b", fg="#80cbc4",
                     font=("Courier New", 9), relief="flat",
                     width=66).grid(row=grid_row, column=1, padx=(8, 4), pady=2, sticky="w")

            tk.Button(parent, text="Copy",
                      command=lambda v=var: self._copy(v.get()),
                      bg="#3c3f41", fg="#aaaaaa", relief="flat",
                      font=("Segoe UI", 8), padx=6, cursor="hand2",
                      activebackground="#4c5052", activeforeground="#ffffff"
                      ).grid(row=grid_row, column=2, padx=(0, 4))

    def _copy(self, text):
        self.clipboard_clear()
        self.clipboard_append(text)

    def _update(self):
        threading.Thread(target=self._compute,
                         args=(self.zone1.file_path, self.zone2.file_path),
                         daemon=True).start()

    def _compute(self, f1, f2):
        try:
            if f1:
                m1, s1 = compute_hashes(f1)
                self.md5_1_var.set(m1)
                self.sha_1_var.set(s1)
            if f2:
                m2, s2 = compute_hashes(f2)
                self.md5_2_var.set(m2)
                self.sha_2_var.set(s2)
            if f1 and f2:
                identical = (self.md5_1_var.get() == self.md5_2_var.get() and
                             self.sha_1_var.get() == self.sha_2_var.get())
                if identical:
                    self.result_label.config(text="✓  Files are IDENTICAL", fg="#4caf50")
                else:
                    self.result_label.config(text="✗  Files are DIFFERENT", fg="#e57373")
            else:
                self.result_label.config(text="")
        except Exception as e:
            self.result_label.config(text=f"Error: {e}", fg="#e57373")


if __name__ == "__main__":
    app = App()
    app.mainloop()
