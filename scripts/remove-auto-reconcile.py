#!/usr/bin/env python3
"""Remove the old extension scheduler entry, if present."""

import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys

NAME = "ocx-extensions-reconcile"
LABEL = "com.ocx-extensions.reconcile"


def run(args, **kwargs):
    return subprocess.run(args, text=True, capture_output=True,
                          creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                          **kwargs)


def clean_cron(existing):
    return "".join(line for line in existing.splitlines(keepends=True)
                   if not line.rstrip().endswith("# " + NAME))


def remove():
    system = platform.system()
    if system == "Windows":
        command = (
            "$ErrorActionPreference='Stop'; "
            "$task=Get-ScheduledTask -TaskPath '\\' | "
            "Where-Object TaskName -eq 'ocx-extensions-reconcile'; "
            "if ($task) { $task | Unregister-ScheduledTask -Confirm:$false }"
        )
        run(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", command],
            check=True)
    elif system == "Darwin":
        plist = Path.home() / "Library" / "LaunchAgents" / f"{LABEL}.plist"
        target = f"gui/{os.getuid()}/{LABEL}"
        if run(["launchctl", "print", target]).returncode == 0:
            run(["launchctl", "bootout", target], check=True)
        plist.unlink(missing_ok=True)
    elif shutil.which("crontab"):
        listed = run(["crontab", "-l"], env={**os.environ, "LC_ALL": "C"})
        if listed.returncode:
            if "no crontab" in listed.stderr.lower():
                return
            listed.check_returncode()
        cleaned = clean_cron(listed.stdout)
        if cleaned != listed.stdout:
            run(["crontab", "-"], input=cleaned, check=True)


def main():
    try:
        remove()
    except (OSError, subprocess.CalledProcessError) as error:
        print(f"legacy scheduler removal failed: {getattr(error, 'stderr', None) or error}",
              file=sys.stderr)
        return 1
    print("legacy periodic reconcile removed (if present)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
