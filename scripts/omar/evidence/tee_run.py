# Run one command inside a visible console, showing its output live and saving it to a log
# Omar Tabsh - 202400798 (Sprint II evidence tooling; used by capture_console.py)

import argparse
import os
import subprocess
import sys
import time
from pathlib import Path


def request_snapshot(marker, name, timeout=60):
    """Ask capture_console.py to screenshot the window now and wait until it has."""
    acknowledged = Path(f"{marker}.{name}.ack")
    Path(f"{marker}.{name}.req").write_text(name)
    deadline = time.time() + timeout
    while not acknowledged.exists() and time.time() < deadline:
        time.sleep(0.1)
    acknowledged.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--log", required=True)
    parser.add_argument("--marker", required=True)
    parser.add_argument("--cwd", required=True)
    parser.add_argument("--cols", type=int, default=150)
    parser.add_argument("--lines", type=int, default=48)
    parser.add_argument("--title", required=True)
    parser.add_argument("--show", default="")
    parser.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args()

    os.system(f"mode con cols={args.cols} lines={args.lines}")
    os.system(f"title {args.title}")
    os.system("color 0F")
    command = " ".join(args.command[1:] if args.command[:1] == ["--"] else args.command)
    shown = args.show or command
    prompt = f"{args.cwd}> {shown}"
    print(prompt, flush=True)
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUNBUFFERED="1", COLUMNS=str(args.cols - 2))
    with open(args.log, "w", encoding="utf-8", newline="\n") as log:
        log.write(prompt + "\n")
        process = subprocess.Popen(command, cwd=args.cwd, shell=True, env=env, stdout=subprocess.PIPE,
                                   stderr=subprocess.STDOUT)
        for raw in iter(process.stdout.readline, b""):
            line = raw.decode("utf-8", errors="replace").rstrip("\r\n")
            marker = line.strip()                          # cmd's echo leaves a trailing space before &&
            if marker == "[[clear]]":                      # start a fresh screen for the next section
                os.system("cls")
                print(f"{prompt}   (continued)", flush=True)
                continue
            if marker.startswith("[[snapshot:") and marker.endswith("]]"):
                request_snapshot(args.marker, marker[11:-2])   # screenshot this section, then go on
                continue
            print(line, flush=True)
            log.write(line + "\n")
        code = process.wait()
        footer = f"[exit code {code}]"
        print(footer, flush=True)
        log.write(footer + "\n")
    Path(args.marker).write_text(str(code))
    input()   # keep the window open until the capture script closes it


if __name__ == "__main__":
    main()
