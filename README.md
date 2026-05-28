# Focus Timer

A lightweight Pomodoro-style focus timer for Windows with desktop notifications and a session log.

## Requirements

- Python 3.x (standard library only — no pip installs needed)
- Windows (uses PowerShell for desktop notifications and `tkinter` for the GUI)

## Usage

```
python timer.py              # Open the GUI, set a task and duration, start a session
python timer.py --summary    # Show today's completed sessions  (-s also works)
python timer.py --history    # Show all past sessions           (-h also works)
```

## How it works

1. Running `python timer.py` opens a small dialog — enter what you're working on and how many minutes (default 25).
2. Hit **Start** and the window closes. A background process counts down silently.
3. When the time is up a Windows balloon notification pops up.
4. The session is saved to `sessions.json` next to the script.

## Session log

Sessions are stored in `sessions.json` in the same folder as the script. Each entry records the task name, duration in minutes, whether it was interrupted, and a timestamp. You can view them any time with `--summary` or `--history`.
