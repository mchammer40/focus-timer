"""
Focus Timer — background Pomodoro timer with Windows notifications.

Usage:
  python timer.py              Start a session (asks task + duration, then exits)
  python timer.py --summary    Show today's completed sessions
  python timer.py --history    Show all past sessions
"""

import sys
import json
import os
import subprocess
import time
from datetime import datetime, date

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

# ── ANSI colours ──────────────────────────────────────────────────────────────
RESET  = "\033[0m"
BOLD   = "\033[1m"
DIM    = "\033[2m"
GREEN  = "\033[92m"
YELLOW = "\033[93m"
CYAN   = "\033[96m"
RED    = "\033[91m"

def c(color, text):
    return f"{color}{text}{RESET}"

# ── Config ────────────────────────────────────────────────────────────────────
FOCUS_MINUTES = 25
SCRIPT_DIR    = os.path.dirname(os.path.abspath(__file__))
LOG_FILE      = os.path.join(SCRIPT_DIR, "sessions.json")

# ── Log helpers ───────────────────────────────────────────────────────────────
def load_log():
    if not os.path.exists(LOG_FILE):
        return []
    with open(LOG_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def save_log(entries):
    with open(LOG_FILE, "w", encoding="utf-8") as f:
        json.dump(entries, f, indent=2, ensure_ascii=False)

def append_session(task, minutes, interrupted=False):
    entries = load_log()
    entries.append({
        "task": task,
        "minutes": minutes,
        "interrupted": interrupted,
        "timestamp": datetime.now().isoformat(timespec="seconds"),
    })
    save_log(entries)

# ── Windows notification (no external deps) ───────────────────────────────────
def notify(title, message):
    ps = (
        'Add-Type -AssemblyName System.Windows.Forms; '
        '$n = New-Object System.Windows.Forms.NotifyIcon; '
        '$n.Icon = [System.Drawing.SystemIcons]::Information; '
        '$n.Visible = $true; '
        f'$n.ShowBalloonTip(10000, "{title}", "{message}", '
        '[System.Windows.Forms.ToolTipIcon]::Info); '
        'Start-Sleep -Seconds 4; '
        '$n.Dispose()'
    )
    subprocess.Popen(
        ["powershell", "-WindowStyle", "Hidden", "-Command", ps],
        creationflags=0x08000000,  # CREATE_NO_WINDOW
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

# ── Background worker (called by --run, runs via pythonw) ─────────────────────
def run_worker(task, total_minutes):
    time.sleep(total_minutes * 60)
    append_session(task, total_minutes, interrupted=False)
    notify("Focus Timer", f"Done! {total_minutes}m on: {task}")

# ── Summary display ───────────────────────────────────────────────────────────
def format_duration(total_minutes):
    h, m = divmod(int(total_minutes), 60)
    return f"{h}h {m}m" if h else f"{m}m"

def print_header():
    print()
    print(c(CYAN + BOLD, "  +----------------------------+"))
    print(c(CYAN + BOLD, "  |      [*]  Focus Timer      |"))
    print(c(CYAN + BOLD, "  +----------------------------+"))
    print()

def show_summary(filter_date=None, title="Today's sessions"):
    entries = load_log()
    if filter_date:
        entries = [e for e in entries if e["timestamp"].startswith(str(filter_date))]
    if not entries:
        print(c(DIM, "  No sessions recorded yet."))
        return
    completed  = [e for e in entries if not e.get("interrupted")]
    interrupted = [e for e in entries if e.get("interrupted")]
    total = sum(e["minutes"] for e in completed)

    print(c(BOLD, f"\n  {title}"))
    print(c(DIM, "  " + "-" * 44))
    for e in entries:
        ts   = e["timestamp"][11:16]
        flag = c(RED + DIM, " (partial)") if e.get("interrupted") else ""
        print(f"  {c(DIM, ts)}  {c(YELLOW, e['task'][:30]):<30}  "
              f"{c(CYAN, format_duration(e['minutes']))}{flag}")
    print(c(DIM, "  " + "-" * 44))
    print(f"  {c(BOLD, 'Completed:')} {len(completed)} session(s)   "
          f"{c(BOLD, 'Total focus:')} {c(GREEN + BOLD, format_duration(total))}"
          + (f"   {c(DIM, f'({len(interrupted)} partial)')}" if interrupted else ""))
    print()

# ── GUI launcher (tkinter — no terminal needed) ───────────────────────────────
def find_pythonw():
    pythonw = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
    return pythonw if os.path.exists(pythonw) else sys.executable

def start_session():
    import tkinter as tk
    from tkinter import ttk
    from datetime import timedelta

    result = {}

    root = tk.Tk()
    root.title("Focus Timer")
    root.resizable(False, False)
    root.attributes("-topmost", True)

    # Centre on screen
    root.update_idletasks()
    w, h = 320, 160
    x = (root.winfo_screenwidth()  - w) // 2
    y = (root.winfo_screenheight() - h) // 2
    root.geometry(f"{w}x{h}+{x}+{y}")
    root.lift()
    root.focus_force()

    pad = {"padx": 14, "pady": 6}

    tk.Label(root, text="What are you working on?", anchor="w").grid(
        row=0, column=0, columnspan=2, sticky="w", **pad)
    task_var = tk.StringVar(value="")
    task_entry = tk.Entry(root, textvariable=task_var, width=34)
    task_entry.grid(row=1, column=0, columnspan=2, **pad)
    task_entry.focus()

    tk.Label(root, text="Minutes:", anchor="w").grid(row=2, column=0, sticky="w", padx=14)
    mins_var = tk.StringVar(value=str(FOCUS_MINUTES))
    mins_entry = tk.Entry(root, textvariable=mins_var, width=6)
    mins_entry.grid(row=2, column=1, sticky="w", pady=6)

    def on_start(event=None):
        task = task_var.get().strip() or "Focus session"
        try:
            minutes = max(1, int(mins_var.get()))
        except ValueError:
            minutes = FOCUS_MINUTES
        result["task"]    = task
        result["minutes"] = minutes
        root.destroy()

    def on_cancel(event=None):
        root.destroy()

    btn_frame = tk.Frame(root)
    btn_frame.grid(row=3, column=0, columnspan=2, pady=(4, 10))
    ttk.Button(btn_frame, text="Start", command=on_start, width=10).pack(side="left", padx=6)
    ttk.Button(btn_frame, text="Cancel", command=on_cancel, width=10).pack(side="left", padx=6)

    task_entry.bind("<Return>", on_start)
    mins_entry.bind("<Return>", on_start)
    root.bind("<Escape>", on_cancel)
    root.mainloop()

    if not result:
        return

    task          = result["task"]
    total_minutes = result["minutes"]

    pythonw = find_pythonw()
    subprocess.Popen(
        [pythonw, os.path.abspath(__file__), "--run", task, str(total_minutes)],
        creationflags=0x08000000,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

# ── Entry point ───────────────────────────────────────────────────────────────
def main():
    args = sys.argv[1:]

    if args and args[0] == "--run":
        # Background worker: --run <task> <minutes>
        task    = args[1] if len(args) > 1 else "Focus session"
        minutes = int(args[2]) if len(args) > 2 else FOCUS_MINUTES
        run_worker(task, minutes)
    elif "--summary" in args or "-s" in args:
        print_header()
        show_summary(filter_date=date.today(), title="Today's sessions")
    elif "--history" in args or "-h" in args:
        print_header()
        show_summary(filter_date=None, title="All sessions")
    else:
        start_session()

if __name__ == "__main__":
    main()
