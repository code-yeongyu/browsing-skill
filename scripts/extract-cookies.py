#!/usr/bin/env python3
"""Extract browser cookies and optionally inject into agent-browser via CDP.

Usage:
    # Extract Zen cookies to file:
    python extract-cookies.py --browser zen --domain youtube.com --output /tmp/cookies.json

    # Extract and inject directly:
    python extract-cookies.py --browser zen --domain youtube.com --inject --cdp 9242

    # Extract Brave cookies (requires Keychain approval):
    python extract-cookies.py --browser brave --domain youtube.com --output /tmp/cookies.json

    # Multiple domains:
    python extract-cookies.py --browser zen --domain youtube.com --domain google.com --output /tmp/cookies.json
"""
from __future__ import annotations

import argparse
import json
import shutil
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any


# --- Browser profile paths (macOS) ---

def _zen_cookie_db() -> Path | None:
    base = Path.home() / "Library" / "Application Support" / "zen" / "Profiles"
    if not base.exists():
        return None
    for p in base.iterdir():
        db = p / "cookies.sqlite"
        if db.exists():
            return db
    return None


def _chromium_cookie_db(app_dir: str) -> Path | None:
    base = Path.home() / "Library" / "Application Support" / app_dir
    for profile in ["Default", "Profile 1", "Profile 2"]:
        db = base / profile / "Cookies"
        if db.exists():
            return db
    return None


BROWSER_MAP: dict[str, tuple[str, str | None]] = {
    "zen":    ("firefox", None),
    "brave":  ("chromium", "BraveSoftware/Brave-Browser"),
    "chrome": ("chromium", "Google/Chrome"),
}

SAFE_STORAGE_MAP: dict[str, str] = {
    "brave":  "Brave Safe Storage",
    "chrome": "Chrome Safe Storage",
}


# --- Firefox cookie extraction (unencrypted) ---

def extract_firefox(db_path: Path, domains: list[str]) -> list[dict[str, Any]]:
    tmp = Path(tempfile.mktemp(suffix=".sqlite"))
    shutil.copy2(db_path, tmp)

    where = " OR ".join(f"host LIKE '%{d}%'" for d in domains)
    conn = sqlite3.connect(str(tmp))
    rows = conn.execute(f"""
        SELECT name, value, host, path, expiry, isSecure, isHttpOnly, sameSite
        FROM moz_cookies
        WHERE ({where})
        GROUP BY name, host
        HAVING expiry = MAX(expiry)
        ORDER BY host, name
    """).fetchall()
    conn.close()
    tmp.unlink(missing_ok=True)

    samesite_map = {0: "None", 1: "Lax", 2: "Strict"}
    cookies = []
    for name, value, host, path, expiry, secure, httponly, samesite in rows:
        cookies.append({
            "name": name,
            "value": value,
            "domain": host,
            "path": path,
            "expires": expiry,
            "secure": bool(secure),
            "httpOnly": bool(httponly),
            "sameSite": samesite_map.get(samesite, "Lax"),
        })
    return cookies


# --- Chromium cookie extraction (encrypted on macOS) ---

def _get_chromium_key(browser: str) -> bytes:
    service = SAFE_STORAGE_MAP[browser]
    result = subprocess.run(
        ["security", "find-generic-password", "-s", service, "-w"],
        capture_output=True, text=True, timeout=30,
    )
    if result.returncode != 0:
        print(f"ERROR: Cannot get {service} key from Keychain.", file=sys.stderr)
        print("Grant access in the macOS dialog that appeared.", file=sys.stderr)
        sys.exit(1)

    from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC  # type: ignore[import-untyped]
    from cryptography.hazmat.primitives import hashes  # type: ignore[import-untyped]

    kdf = PBKDF2HMAC(algorithm=hashes.SHA1(), length=16, salt=b"saltysalt", iterations=1003)
    return kdf.derive(result.stdout.strip().encode())


def _decrypt_value(key: bytes, encrypted: bytes) -> str:
    if not encrypted:
        return ""
    if encrypted[:3] != b"v10":
        return encrypted.decode("utf-8", errors="replace")

    from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes  # type: ignore[import-untyped]

    cipher = Cipher(algorithms.AES128(key), modes.CBC(b" " * 16))
    decryptor = cipher.decryptor()
    decrypted = decryptor.update(encrypted[3:]) + decryptor.finalize()
    pad = decrypted[-1]
    if isinstance(pad, int) and 1 <= pad <= 16:
        decrypted = decrypted[:-pad]
    return decrypted.decode("utf-8", errors="replace")


def extract_chromium(db_path: Path, domains: list[str], browser: str) -> list[dict[str, Any]]:
    tmp = Path(tempfile.mktemp(suffix=".sqlite"))
    shutil.copy2(db_path, tmp)

    key = _get_chromium_key(browser)

    where = " OR ".join(f"host_key LIKE '%{d}%'" for d in domains)
    conn = sqlite3.connect(str(tmp))
    rows = conn.execute(f"""
        SELECT name, encrypted_value, host_key, path, expires_utc, is_secure, is_httponly, samesite
        FROM cookies WHERE ({where}) ORDER BY host_key, name
    """).fetchall()
    conn.close()
    tmp.unlink(missing_ok=True)

    samesite_map = {-1: "None", 0: "None", 1: "Lax", 2: "Strict"}
    cookies = []
    for name, enc_value, host, path, expires_utc, secure, httponly, samesite in rows:
        value = _decrypt_value(key, enc_value)
        unix_expires = int((expires_utc / 1_000_000) - 11644473600) if expires_utc > 0 else 0
        cookies.append({
            "name": name,
            "value": value,
            "domain": host,
            "path": path,
            "expires": unix_expires,
            "secure": bool(secure),
            "httpOnly": bool(httponly),
            "sameSite": samesite_map.get(samesite, "Lax"),
        })
    return cookies


# --- Injection ---

IMPORTANT_COOKIES = {
    "SID", "SSID", "HSID", "APISID", "SAPISID",
    "__Secure-1PSID", "__Secure-3PSID",
    "__Secure-1PSIDTS", "__Secure-3PSIDTS",
    "__Secure-1PSIDCC", "__Secure-3PSIDCC",
    "__Secure-1PAPISID", "__Secure-3PAPISID",
    "LOGIN_INFO", "PREF", "VISITOR_INFO1_LIVE", "YSC",
    "NID", "CONSENT", "__Secure-ENID", "AEC", "SOCS",
}


def inject_cookies(cookies: list[dict[str, Any]], cdp_port: int) -> None:
    filtered = [c for c in cookies if c["name"] in IMPORTANT_COOKIES]
    if not filtered:
        filtered = cookies

    ok = 0
    fail = 0
    for c in filtered:
        cmd = ["agent-browser", "--cdp", str(cdp_port), "cookies", "set", c["name"], c["value"]]
        if c["domain"]:
            cmd.extend(["--domain", c["domain"]])
        if c["path"]:
            cmd.extend(["--path", c["path"]])
        if c["secure"]:
            cmd.append("--secure")
        if c["httpOnly"]:
            cmd.append("--httpOnly")
        cmd.extend(["--sameSite", c.get("sameSite", "Lax")])
        if c["expires"] and int(c["expires"]) > 0:
            cmd.extend(["--expires", str(c["expires"])])

        domain = c["domain"]
        if "youtube" in domain:
            cmd.extend(["--url", "https://www.youtube.com/"])
        elif "google" in domain:
            cmd.extend(["--url", "https://www.google.com/"])

        result = subprocess.run(cmd, capture_output=True, text=True, timeout=5)
        if result.returncode == 0:
            ok += 1
        else:
            fail += 1
            print(f"  FAIL: {c['name']} @ {domain}: {result.stderr.strip()}", file=sys.stderr)

    print(f"Injected {ok}/{ok + fail} cookies into agent-browser (CDP {cdp_port})")


# --- Main ---

def main() -> None:
    parser = argparse.ArgumentParser(description="Extract browser cookies")
    parser.add_argument("--browser", required=True, choices=BROWSER_MAP.keys())
    parser.add_argument("--domain", required=True, action="append", dest="domains")
    parser.add_argument("--output", help="Write cookies JSON to file")
    parser.add_argument("--inject", action="store_true", help="Inject into agent-browser")
    parser.add_argument("--cdp", type=int, default=9242, help="CDP port (default: 9242)")
    args = parser.parse_args()

    browser_type, app_dir = BROWSER_MAP[args.browser]

    if browser_type == "firefox":
        db = _zen_cookie_db()
        if not db:
            print(f"ERROR: No Zen cookie DB found", file=sys.stderr)
            sys.exit(1)
        cookies = extract_firefox(db, args.domains)
    else:
        assert app_dir is not None
        db = _chromium_cookie_db(app_dir)
        if not db:
            print(f"ERROR: No {args.browser} cookie DB found", file=sys.stderr)
            sys.exit(1)
        cookies = extract_chromium(db, args.domains, args.browser)

    print(f"Extracted {len(cookies)} cookies from {args.browser}")

    if args.output:
        with open(args.output, "w") as f:
            json.dump(cookies, f, indent=2)
        print(f"Saved to {args.output}")

    if args.inject:
        inject_cookies(cookies, args.cdp)


if __name__ == "__main__":
    main()
