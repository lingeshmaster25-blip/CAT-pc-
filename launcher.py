"""
Image Recognition Server Launcher
----------------------------------
Single-button GUI that starts/stops server.py without ever showing a
terminal window. Works both as a plain Python script and after being
compiled by PyInstaller into a standalone .exe (see build.yml / build_exe.bat).

HOW IT WORKS
  - The GUI (this process) never runs server.py directly in-process.
  - Instead, clicking "Start Server" relaunches THIS SAME executable with
    a hidden --run-server flag, as a separate background process with no
    console window.
  - When the exe/script is started with --run-server, the block near the
    top of this file fires immediately: it runs server.py and exits,
    skipping the GUI entirely. This trick is what lets a single frozen
    .exe act as both "the app" and "the server process" with no need for
    a system Python interpreter to be installed on the end user's machine.

BEFORE BUILDING THE EXE
  1. Put your real server.py next to this file.
  2. Add whatever server.py imports to requirements.txt AND uncomment /
     add matching `import` lines in the SERVER DEPENDENCIES block below.
     This is required so PyInstaller's static analysis bundles them —
     server.py is executed dynamically via runpy, so PyInstaller can't
     see its imports on its own.
"""

import os
import sys
import runpy
import threading
import subprocess

SERVER_SCRIPT = "server.py"
RUN_FLAG = "--run-server"

# ---------------------------------------------------------------------
# SERVER DEPENDENCIES (edit this before building the .exe)
# Add plain `import` statements for every package server.py imports, so
# PyInstaller bundles them into the exe. Example:
#
#   import flask
#   import cv2
#   import numpy
#   import tensorflow
#
# ---------------------------------------------------------------------
import torch
import torchvision
import transformers
from transformers import Qwen2VLForConditionalGeneration, AutoProcessor
import qwen_vl_utils
import fastapi
import uvicorn
import PIL
import multipart  # python-multipart — needed internally by FastAPI's UploadFile
import accelerate  # needed by transformers' device_map="auto"
import packaging
import numpy
import requests


def resource_path(filename):
    """Path to a bundled resource; works both unfrozen and in a PyInstaller onefile exe."""
    if getattr(sys, "frozen", False):
        base = sys._MEIPASS  # PyInstaller onefile extraction dir
    else:
        base = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base, filename)


def app_dir():
    """Folder the exe/script lives in (for writing server.log next to it)."""
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


SERVER_PATH = resource_path(SERVER_SCRIPT)
LOG_PATH = os.path.join(app_dir(), "server.log")

# ---------------------------------------------------------------------
# Child mode: if relaunched with --run-server, just run server.py and exit.
# This must happen before any Tkinter import/use.
# ---------------------------------------------------------------------
if RUN_FLAG in sys.argv:
    runpy.run_path(SERVER_PATH, run_name="__main__")
    sys.exit(0)

# ---------------------------------------------------------------------
# Parent mode: the GUI.
# ---------------------------------------------------------------------
import tkinter as tk
from tkinter import messagebox

process = None


def get_relaunch_command():
    if getattr(sys, "frozen", False):
        return [sys.executable, RUN_FLAG]
    return [sys.executable, os.path.abspath(__file__), RUN_FLAG]


def start_server():
    global process
    if process is not None and process.poll() is None:
        return
    if not os.path.exists(SERVER_PATH):
        messagebox.showerror("Not found", f"Could not find {SERVER_SCRIPT}")
        return

    kwargs = {}
    if os.name == "nt":
        si = subprocess.STARTUPINFO()
        si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        kwargs["startupinfo"] = si
        kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW

    log_file = open(LOG_PATH, "a", buffering=1)
    log_file.write("\n--- server started ---\n")

    try:
        process = subprocess.Popen(
            get_relaunch_command(),
            cwd=app_dir(),
            stdin=subprocess.DEVNULL,
            stdout=log_file,
            stderr=log_file,
            **kwargs,
        )
    except Exception as e:
        messagebox.showerror("Failed to start server", str(e))


def stop_server():
    global process
    if process is None or process.poll() is not None:
        return
    process.terminate()
    try:
        process.wait(timeout=5)
    except subprocess.TimeoutExpired:
        process.kill()


def on_start_click():
    threading.Thread(target=start_server, daemon=True).start()


def on_stop_click():
    threading.Thread(target=stop_server, daemon=True).start()


def refresh_status():
    running = process is not None and process.poll() is None
    if running:
        status_label.config(text="Server is running", fg="#1a7f37")
        start_btn.config(state=tk.DISABLED)
        stop_btn.config(state=tk.NORMAL)
    else:
        status_label.config(text="Server is stopped", fg="#b91c1c")
        start_btn.config(state=tk.NORMAL)
        stop_btn.config(state=tk.DISABLED)
    root.after(800, refresh_status)


def on_close():
    if process is not None and process.poll() is None:
        if messagebox.askyesno(
            "Server still running",
            "The server is still running. Stop it before closing?",
        ):
            stop_server()
    root.destroy()


root = tk.Tk()
root.title("Image Recognition Server")
root.geometry("320x200")
root.resizable(False, False)

tk.Label(root, text="Image Recognition Server", font=("Segoe UI", 12, "bold")).pack(pady=(20, 4))

status_label = tk.Label(root, text="Server is stopped", font=("Segoe UI", 10), fg="#b91c1c")
status_label.pack(pady=(0, 16))

start_btn = tk.Button(
    root, text="Start Server", font=("Segoe UI", 12, "bold"),
    width=18, height=2, bg="#2563eb", fg="white", relief="flat",
    command=on_start_click,
)
start_btn.pack(pady=4)

stop_btn = tk.Button(
    root, text="Stop Server", font=("Segoe UI", 10),
    width=18, state=tk.DISABLED,
    command=on_stop_click,
)
stop_btn.pack(pady=4)

root.protocol("WM_DELETE_WINDOW", on_close)
refresh_status()
root.mainloop()
