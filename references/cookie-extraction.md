# Browser Cookie Extraction

Extract cookies from local browsers for injection into CloakBrowser sessions.

## Quick Start

```bash
# Extract + inject in one command:
python3 ~/.agents/skills/browsing/scripts/extract-cookies.py \
  --browser zen --domain youtube.com --inject --cdp 9242

# Extract to file only:
python3 ~/.agents/skills/browsing/scripts/extract-cookies.py \
  --browser zen --domain youtube.com --output /tmp/cookies.json
```

## Browser Support

| Browser | Cookie DB Format | Encrypted | Path |
|---------|-----------------|-----------|------|
| **Zen** | Firefox (cookies.sqlite) | No | `~/Library/Application Support/zen/Profiles/*/cookies.sqlite` |
| **Brave** | Chromium (Cookies) | Yes (AES-128-CBC) | `~/Library/Application Support/BraveSoftware/Brave-Browser/Default/Cookies` |
| **Chrome** | Chromium (Cookies) | Yes (AES-128-CBC) | `~/Library/Application Support/Google/Chrome/Default/Cookies` |

## Zen (Firefox-based) — Unencrypted

Simplest path. No Keychain access needed.

```bash
# Copy DB (original may be locked by running Zen):
cp ~/Library/Application\ Support/zen/Profiles/*.Default\ \(release\)/cookies.sqlite /tmp/zen_cookies.sqlite

# Query YouTube/Google cookies:
sqlite3 /tmp/zen_cookies.sqlite "
SELECT name, value, host, path, expiry, isSecure, isHttpOnly
FROM moz_cookies
WHERE host LIKE '%youtube.com%' OR host LIKE '%google.com%'
ORDER BY host, name;"
```

### Key auth cookies to look for

| Cookie | Domain | Purpose |
|--------|--------|---------|
| `SID`, `SSID`, `HSID` | .google.com, .youtube.com | Session ID |
| `SAPISID`, `APISID` | .google.com, .youtube.com | API auth |
| `__Secure-1PSID`, `__Secure-3PSID` | .google.com, .youtube.com | Secure session |
| `LOGIN_INFO` | .youtube.com | YouTube login token |
| `PREF` | .youtube.com | User preferences |
| `VISITOR_INFO1_LIVE` | .youtube.com | Visitor tracking |

## Brave/Chrome (Chromium-based) — Encrypted

Requires macOS Keychain access. A GUI dialog will appear on first run.

```bash
# Get encryption key from Keychain (prompts for approval):
security find-generic-password -s "Brave Safe Storage" -w    # Brave
security find-generic-password -s "Chrome Safe Storage" -w   # Chrome
```

Decryption: PBKDF2-SHA1 (1003 iterations, salt "saltysalt") → AES-128-CBC (IV = 16 spaces).
Cookie values prefixed with `v10` in the DB.

The `extract-cookies.py` script handles this automatically.

## Injecting into agent-browser

### Per-cookie method

```bash
agent-browser --cdp 9242 cookies set <name> <value> \
  --domain .youtube.com \
  --path / \
  --secure \
  --httpOnly \
  --sameSite None \
  --url https://www.youtube.com/
```

### Bulk method (from extract script)

```bash
python3 ~/.agents/skills/browsing/scripts/extract-cookies.py \
  --browser zen --domain youtube.com --inject --cdp 9242
```

Then reload the page for cookies to take effect:
```bash
agent-browser --cdp 9242 reload
```

## Caveats

- **DB locked**: Copy the sqlite file first if the browser is running
- **Cross-browser tokens**: Google SIDTS/PSIDTS cookies are fingerprint-bound — may
  not authenticate in a different browser profile. Best results with same-origin cookies.
- **Keychain dialog**: Brave/Chrome decryption triggers macOS "allow access" dialog.
  Grant once; cached for subsequent runs.
- **Secure cookies**: Must use `--secure` and `--url https://...` flags when setting
- **Reload required**: Cookies set via CDP don't apply to already-loaded pages
