#!/usr/bin/env python3
"""Launch CloakBrowser with CDP remote debugging for agent-browser.

Usage:
    source ~/.agents/cloak-venv/bin/activate
    python cloak-launch.py              # default port 9242
    python cloak-launch.py --port 9243  # custom port
    python cloak-launch.py --kill       # kill existing on port

CloakBrowser launches with ZERO tabs, so open the first tab over CDP before any
agent-browser command:
    curl -s -X PUT "http://127.0.0.1:9242/json/new?https://example.com"

Then connect. Only --user-agent is needed; navigator.webdriver is already
false (C++ source patch), so pass NO webdriver --init-script:
    agent-browser --cdp 9242 \\
      --user-agent "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/146.0.7680.177 Safari/537.36" \\
      open https://example.com
"""
from __future__ import annotations

import argparse
import asyncio
import signal
import subprocess
import sys
import urllib.request


def kill_port(port: int) -> None:
    result = subprocess.run(
        ["lsof", f"-ti:{port}"],
        capture_output=True, text=True,
    )
    pids = result.stdout.strip()
    if pids:
        for pid in pids.split("\n"):
            subprocess.run(["kill", "-9", pid], capture_output=True)
        print(f"[cloak] Killed existing processes on port {port}")


def check_port(port: int) -> bool:
    try:
        req = urllib.request.urlopen(f"http://127.0.0.1:{port}/json/version", timeout=2)
        return req.status == 200
    except Exception:
        return False


async def main(port: int) -> None:
    from cloakbrowser import launch_async  # type: ignore[import-untyped]

    print(f"[cloak] Launching CloakBrowser with CDP on port {port}...")
    browser = await launch_async(
        headless=False,
        stealth_args=True,
        humanize=True,
        args=[
            f"--remote-debugging-port={port}",
            "--no-first-run",
            "--no-default-browser-check",
        ],
    )

    # Poll until CDP is ready
    for _ in range(30):
        if check_port(port):
            break
        await asyncio.sleep(0.5)

    if check_port(port):
        print(f"[cloak] CDP ready at http://127.0.0.1:{port}")
    else:
        print(f"[cloak] WARNING: CDP port {port} not responding after 15s")

    # Wait for signal
    stop = asyncio.Event()
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        loop.add_signal_handler(sig, stop.set)

    await stop.wait()
    print("\n[cloak] Shutting down...")
    await browser.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Launch CloakBrowser with CDP")
    parser.add_argument("--port", type=int, default=9242, help="CDP port (default: 9242)")
    parser.add_argument("--kill", action="store_true", help="Kill existing process on port first")
    args = parser.parse_args()

    if args.kill or check_port(args.port):
        kill_port(args.port)

    asyncio.run(main(args.port))
