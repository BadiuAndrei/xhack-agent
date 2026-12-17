#!/usr/bin/env python3
"""
Launcher XHack Free: avvia il bridge locale (se non attivo) e poi XHack AI
con le variabili d'ambiente che puntano validazione e usage al bridge.
Gli argomenti passati vengono inoltrati a xhack.exe.
"""
from __future__ import annotations

import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
BRIDGE = HERE / "xhack_bridge.py"
BRIDGE_PORT = int(os.environ.get("XHACK_BRIDGE_PORT", "19387"))
BRIDGE_URL = f"http://127.0.0.1:{BRIDGE_PORT}"
XHACK_EXE = Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "xhack" / "xhack.exe"
LOG_FILE = HERE / "bridge.log"
CREATE_NO_WINDOW = 0x08000000
DETACHED_PROCESS = 0x00000008


def bridge_alive() -> bool:
    try:
        with urllib.request.urlopen(BRIDGE_URL + "/health", timeout=0.7) as r:
            return r.status == 200
    except Exception:
        return False


def ensure_bridge() -> bool:
    if bridge_alive():
        return True
    try:
        logf = open(LOG_FILE, "ab")
    except OSError:
        logf = subprocess.DEVNULL
    flags = CREATE_NO_WINDOW | DETACHED_PROCESS
    try:
        subprocess.Popen(
            [sys.executable, str(BRIDGE)],
            cwd=str(HERE),
            stdin=subprocess.DEVNULL,
            stdout=logf,
            stderr=subprocess.STDOUT,
            creationflags=flags,
            close_fds=True,
        )
    except Exception as exc:
        try:
            logf.write(f"launcher spawn bridge error: {exc!r}\n".encode())
        except Exception:
            pass
        return False
    for _ in range(40):
        time.sleep(0.15)
        if bridge_alive():
            return True
    return False


def main() -> int:
    if not XHACK_EXE.is_file():
        # fallback: cerca xhack.exe in Program Files o Percorso
        alt = Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "xhack" / "xhack.exe"
        if not alt.is_file():
            return 2
    if not ensure_bridge():
        return 3

    env = dict(os.environ)
    env["XHACK_VALIDATION_ENDPOINT"] = BRIDGE_URL + "/validate/"
    env["XHACK_API_BASE"] = BRIDGE_URL + "/api"

    args = sys.argv[1:]
    try:
        if args:
            # modalita' CLI/programmatica: attende e restituisce l'exit code
            r = subprocess.run([str(XHACK_EXE), *args], cwd=str(XHACK_EXE.parent), env=env)
            return r.returncode
        # GUI: lancia e termina il launcher
        subprocess.Popen(
            [str(XHACK_EXE)],
            cwd=str(XHACK_EXE.parent),
            env=env,
            stdin=subprocess.DEVNULL,
            creationflags=CREATE_NO_WINDOW,
            close_fds=True,
        )
        return 0
    except Exception as exc:
        try:
            with open(LOG_FILE, "a", encoding="utf-8") as f:
                f.write(f"launcher error: {exc!r}\n")
        except OSError:
            pass
        return 4


if __name__ == "__main__":
    sys.exit(main())
