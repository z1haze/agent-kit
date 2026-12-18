#!/usr/bin/env python3
"""Send one line to the user's phone for /agent-kit:auto, without Remote Control.

  notify.py send "<line>"
      POSTs the line as a plain-text body to the user's notify URL: an ntfy topic (https://ntfy.sh/<topic>) or any
      endpoint that takes one. Exit 2 when no URL is stored, 4 when the request fails.
  notify.py check
      Exit 0 when a URL is stored, 2 when none is.

The URL comes from AGENT_KIT_NOTIFY_URL, or the macOS keychain (service "agent-kit-notify").
"""
import os
import subprocess
import sys
import urllib.request


def url():
    if os.environ.get("AGENT_KIT_NOTIFY_URL"):
        return os.environ["AGENT_KIT_NOTIFY_URL"]
    try:
        r = subprocess.run(["security", "find-generic-password", "-s", "agent-kit-notify", "-w"],
                           capture_output=True, text=True)
    except FileNotFoundError:
        return None
    return r.stdout.strip() if r.returncode == 0 and r.stdout.strip() else None


def send(line):
    req = urllib.request.Request(url(), data=line.encode(), method="POST")
    try:
        with urllib.request.urlopen(req, timeout=15):
            pass
    except OSError as e:
        print(f"not sent: {e}", file=sys.stderr)
        sys.exit(4)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a not in (["check"],) and not (len(a) == 2 and a[0] == "send"):
        sys.exit(__doc__)
    if not url():
        print("no notify URL stored")
        sys.exit(2)
    if a[0] == "send":
        send(a[1])
