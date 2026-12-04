# Screenshot one application window (e.g. Postman or the Grafana browser tab) for the report
# Omar Tabsh - 202400798 (Sprint II evidence tooling)
#
#   python -m scripts.omar.evidence.grab_window --title Postman --name postman-ti-400

import argparse
import ctypes
import time
from ctypes import wintypes
from pathlib import Path

from PIL import ImageGrab

from scripts.omar.evidence.capture_console import SCREENSHOTS, window_rect

ctypes.windll.shcore.SetProcessDpiAwareness(2)
user32 = ctypes.windll.user32


def find(title_part):
    found = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def visit(handle, _):
        if user32.IsWindowVisible(handle):
            length = user32.GetWindowTextLengthW(handle)
            buffer = ctypes.create_unicode_buffer(length + 1)
            user32.GetWindowTextW(handle, buffer, length + 1)
            if title_part.lower() in buffer.value.lower():
                found.append((handle, buffer.value))
        return True

    user32.EnumWindows(visit, 0)
    if not found:
        raise SystemExit(f"No visible window whose title contains '{title_part}'")
    return found[0]


def grab(title_part, name, crop=None, focus=True):
    handle, title = find(title_part)
    if focus:
        user32.ShowWindow(handle, 9)
        user32.SetForegroundWindow(handle)
        time.sleep(0.7)
    left, top, right, bottom = window_rect(handle)
    if crop:                                   # crop=(dx0, dy0, dx1, dy1) inside the window
        left, top, right, bottom = left + crop[0], top + crop[1], left + crop[2], top + crop[3]
    path = SCREENSHOTS / f"{name}.png"
    SCREENSHOTS.mkdir(parents=True, exist_ok=True)
    ImageGrab.grab(bbox=(left, top, right, bottom), all_screens=True).save(path)
    print(f"{title} -> {path}")
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--title", required=True)
    parser.add_argument("--name", required=True)
    parser.add_argument("--crop", type=int, nargs=4)
    args = parser.parse_args()
    grab(args.title, args.name, args.crop)
