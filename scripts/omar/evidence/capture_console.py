# Run a command in a new visible Windows console, save the full transcript and screenshot the window
# Omar Tabsh - 202400798 (Sprint II evidence tooling)
#
#   python -m scripts.omar.evidence.capture_console --name ti-make-test --cwd services/threat_intelligence -- make test
#
# Writes docs/omar/evidence/<name>.txt (complete output) and docs/omar/screenshots/<name>.png
# (the console window exactly as displayed on screen when the command finished).

import argparse
import ctypes
import subprocess
import sys
import tempfile
import time
import uuid
from pathlib import Path

from PIL import ImageGrab

ROOT = Path(__file__).resolve().parents[3]
EVIDENCE = ROOT / "docs" / "omar" / "evidence"
SCREENSHOTS = ROOT / "docs" / "omar" / "screenshots"

ctypes.windll.shcore.SetProcessDpiAwareness(2)
user32 = ctypes.windll.user32


class RECT(ctypes.Structure):
    _fields_ = [("left", ctypes.c_long), ("top", ctypes.c_long), ("right", ctypes.c_long), ("bottom", ctypes.c_long)]


def find_window(title, timeout=30):
    deadline = time.time() + timeout
    while time.time() < deadline:
        handle = user32.FindWindowW(None, title)
        if handle:
            return handle
        time.sleep(0.2)
    raise RuntimeError(f"console window '{title}' did not appear")


def window_rect(handle):
    rect = RECT()
    # DWMWA_EXTENDED_FRAME_BOUNDS = 9: the visible frame without the invisible resize border
    ctypes.windll.dwmapi.DwmGetWindowAttribute(handle, 9, ctypes.byref(rect), ctypes.sizeof(rect))
    return rect.left, rect.top, rect.right, rect.bottom


def grab(handle, path):
    user32.ShowWindow(handle, 9)            # restore if minimized
    user32.SetForegroundWindow(handle)
    time.sleep(0.4)
    ImageGrab.grab(bbox=window_rect(handle), all_screens=True).save(path)
    return path


def capture(name, cwd, command, cols=150, lines=46, timeout=1800, show=""):
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    SCREENSHOTS.mkdir(parents=True, exist_ok=True)
    title = f"Omar Tabsh Sprint II - {name} - {uuid.uuid4().hex[:6]}"
    marker = Path(tempfile.gettempdir()) / f"omar-capture-{uuid.uuid4().hex}.done"
    log = EVIDENCE / f"{name}.txt"
    work_dir = (ROOT / cwd).resolve()
    console = subprocess.Popen(
        ["conhost.exe", sys.executable, "-m", "scripts.omar.evidence.tee_run", "--log", str(log), "--marker", str(marker),
         "--cwd", str(work_dir), "--cols", str(cols), "--lines", str(lines), "--title", title, "--show", show,
         "--", *command],
        cwd=ROOT, stdin=None)
    handle = find_window(title)
    user32.SetWindowPos(handle, 0, 0, 0, 0, 0, 0x0001 | 0x0004)   # move to the top-left, keep its size
    deadline = time.time() + timeout
    while not marker.exists():
        if time.time() > deadline:
            raise RuntimeError(f"{name} did not finish within {timeout} s")
        # tee_run asks for a screenshot of a finished section by writing <marker>.<part>.req
        for request in sorted(marker.parent.glob(marker.name + ".*.req")):
            part = request.name[len(marker.name) + 1:-4]
            request.unlink()
            time.sleep(0.6)
            grab(handle, SCREENSHOTS / f"{name}-{part}.png")
            Path(f"{marker}.{part}.ack").write_text("ok")
        time.sleep(0.2)
    time.sleep(0.8)
    path = grab(handle, SCREENSHOTS / f"{name}.png")
    user32.PostMessageW(handle, 0x0010, 0, 0)   # WM_CLOSE
    try:
        console.wait(timeout=10)
    except subprocess.TimeoutExpired:
        console.kill()
    marker.unlink(missing_ok=True)
    print(f"{name}: {log.read_text(encoding='utf-8').splitlines()[-1]} -> {path.relative_to(ROOT)}")
    return path, log


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--name", required=True)
    parser.add_argument("--cwd", default=".")
    parser.add_argument("--cols", type=int, default=150)
    parser.add_argument("--lines", type=int, default=46)
    parser.add_argument("--show", default="")
    parser.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    command = args.command[1:] if args.command[:1] == ["--"] else args.command
    capture(args.name, args.cwd, command, args.cols, args.lines, show=args.show)


if __name__ == "__main__":
    main()
