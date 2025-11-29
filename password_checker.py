"""
typing_logger.py
Safe, visible keystroke recorder for the active app window only.
Logs keys typed into this window to a local file with timestamps.
Use only on machines/accounts where you have consent to record input.
"""

import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime
from pathlib import Path

LOG_DIR = Path("logs")
LOG_DIR.mkdir(exist_ok=True)
LOG_FILE = LOG_DIR / f"typing_log_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"

class TypingLoggerApp:
    def __init__(self, root):
        self.root = root
        root.title("Typing Logger — Visible & Consensual")
        root.geometry("700x400")

        # Consent / instruction label
        consent_text = (
            "This program WILL record keys typed into the box below and save them to a file.\n"
            "Do NOT use it to record other people's input without explicit consent.\n"
            "Use only for testing, accessibility, or debugging on machines you control."
        )
        self.label = ttk.Label(root, text=consent_text, wraplength=660, foreground="darkred")
        self.label.pack(padx=10, pady=(10,6))

        # Controls frame
        frm = ttk.Frame(root)
        frm.pack(fill="x", padx=10)

        self.start_btn = ttk.Button(frm, text="Start Logging", command=self.start_logging)
        self.start_btn.pack(side="left", padx=(0,8))
        self.stop_btn = ttk.Button(frm, text="Stop Logging", command=self.stop_logging, state="disabled")
        self.stop_btn.pack(side="left")
        ttk.Label(frm, text="  ").pack(side="left")
        self.show_file_btn = ttk.Button(frm, text="Open Log File", command=self.open_log_file)
        self.show_file_btn.pack(side="left")

        # Text input area where keystrokes are captured
        self.text = tk.Text(root, height=15, wrap="word")
        self.text.pack(fill="both", expand=True, padx=10, pady=10)
        self.text.insert("end", "Click here and type. Only keys typed while this window is focused will be logged.\n")
        self.text.focus_set()

        # status
        self.status_var = tk.StringVar(value=f"Log file: {LOG_FILE}")
        self.status = ttk.Label(root, textvariable=self.status_var, relief="sunken", anchor="w")
        self.status.pack(fill="x", padx=0, pady=0)

        # logging flag and file handle
        self.logging = False
        self.log_fh = None

        # Bind key events to the Text widget (only captures when widget / window focused)
        # Use both KeyPress and KeyRelease if you want; KeyPress is enough.
        self.text.bind("<Key>", self.on_key_press)

        # Handle window close to flush/close file properly
        root.protocol("WM_DELETE_WINDOW", self.on_close)

    def start_logging(self):
        if self.logging:
            return
        try:
            self.log_fh = open(LOG_FILE, "a", encoding="utf-8")
            self.logging = True
            self.start_btn.config(state="disabled")
            self.stop_btn.config(state="normal")
            self.status_var.set(f"Logging to: {LOG_FILE} (started {datetime.now().strftime('%H:%M:%S')})")
            messagebox.showinfo("Logging started", f"Keystrokes will be saved to:\n{LOG_FILE}")
        except Exception as e:
            messagebox.showerror("Error", f"Cannot open log file: {e}")

    def stop_logging(self):
        if not self.logging:
            return
        self._close_log()
        self.logging = False
        self.start_btn.config(state="normal")
        self.stop_btn.config(state="disabled")
        self.status_var.set(f"Logging stopped. Last file: {LOG_FILE}")

    def _close_log(self):
        if self.log_fh:
            try:
                self.log_fh.flush()
                self.log_fh.close()
            except Exception:
                pass
            self.log_fh = None

    def on_key_press(self, event):
        """Called for every key pressed while focus is in the Text widget."""
        # Build a readable representation for special keys
        key = event.keysym  # readable name, e.g., 'a', 'Return', 'space', 'BackSpace'
        char = event.char   # actual character, might be '' for non-printable
        timestamp = datetime.now().isoformat(sep=' ', timespec='seconds')
        focused = self.root.focus_get() is not None

        # Only log when logging is enabled AND the window is focused (extra safety)
        if not self.logging or not focused:
            return

        # Create a safe log entry
        if char and char.isprintable():
            entry = f"{timestamp}    CHAR    {repr(char)}    keysym={key}\n"
        else:
            entry = f"{timestamp}    SPECIAL {key}\n"

        # Write to file (append)
        try:
            self.log_fh.write(entry)
        except Exception as e:
            # Try to recover by closing file and disabling logging
            self._close_log()
            self.logging = False
            self.start_btn.config(state="normal")
            self.stop_btn.config(state="disabled")
            messagebox.showerror("Logging error", f"Failed to write to log file: {e}")

    def open_log_file(self):
        # Open the log file in the default editor — platform dependent
        import webbrowser, os, sys
        if not LOG_FILE.exists():
            messagebox.showinfo("No log", "No log file yet. Start logging first.")
            return
        path = LOG_FILE.resolve()
        if sys.platform.startswith("darwin"):
            os.system(f"open {path}")
        elif os.name == "nt":
            os.startfile(path)
        else:
            # try xdg-open on many linux systems
            try:
                os.system(f"xdg-open {path}")
            except Exception:
                webbrowser.open(str(path))

    def on_close(self):
        # ask user
        if self.logging:
            if not messagebox.askyesno("Quit", "Logging is active. Stop logging and exit?"):
                return
        self._close_log()
        self.root.destroy()

if __name__ == "__main__":
    root = tk.Tk()
    app = TypingLoggerApp(root)
    root.mainloop()
