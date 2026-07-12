# CloakBrowser Setup

Stealth Chromium with 57 C++ source-level fingerprint patches. Passes
Cloudflare Turnstile, FingerprintJS, BrowserScan (30+ detection sites).
`navigator.webdriver` is patched to the boolean `false` at the C++ source —
the same value real Chrome reports — so no JS init-script workaround is needed.

## Install

```bash
# Create dedicated venv (one-time):
uv venv ~/.agents/cloak-venv --python 3.13
source ~/.agents/cloak-venv/bin/activate

# Install package:
uv pip install cloakbrowser

# Download stealth Chromium binary (auto on first import):
python -c "import cloakbrowser; cloakbrowser.ensure_binary()"
```

### Verify

```bash
source ~/.agents/cloak-venv/bin/activate
python -c "
import cloakbrowser
bi = cloakbrowser.binary_info()
print(f'Version: {cloakbrowser.__version__}')
print(f'Chromium: {cloakbrowser.CHROMIUM_VERSION}')
print(f'Binary: {bi[\"binary_path\"]}')
print(f'Installed: {bi[\"installed\"]}')
"
```

Expected output (versions advance; shape is what matters):
```
Version: 0.4.10
Chromium: 146.0.7680.177.5
Binary: ~/.cloakbrowser/chromium-<VER>/Chromium.app/Contents/MacOS/Chromium
Installed: True
```

## CDP Integration with agent-browser

### Launch CloakBrowser

```bash
source ~/.agents/cloak-venv/bin/activate
python ~/.agents/skills/browsing/scripts/cloak-launch.py &
# Starts CloakBrowser with CDP on port 9242
# Script polls until CDP is ready before printing "ready"
```

### Connect agent-browser

```bash
# Only --user-agent is needed. Do NOT pass an --init-script for webdriver:
agent-browser --cdp 9242 \
  --user-agent "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/146.0.7680.177 Safari/537.36" \
  open https://example.com
```

**Why only `--user-agent`?** agent-browser defaults to a HeadlessChrome User-Agent,
so override it to CloakBrowser's real Chrome UA. `navigator.webdriver` needs NO
init-script: CloakBrowser already patches it to the boolean `false` at the C++
source. A `--init-script` that redefines `navigator.webdriver` is a no-op here — the
source patch wins — and the classic `{get: () => undefined}` snippet would make the
fingerprint WORSE if it did apply, because real Chrome returns `false`, not
`undefined`. Pass the UA and nothing else.

## Stealth Test Results (re-verified 2026-07, agent-browser 0.31.1 + CloakBrowser 0.4.10)

| Check | Result |
|------|--------|
| `navigator.webdriver` via `agent-browser eval` (no init-script) | `false` (boolean — matches real Chrome) |
| bot.sannysoft.com | All green — UA normal, WebDriver missing |
| browserscan.net/bot-detection | "Normal" — 15/15 checks passed |
| nowsecure.nl | Cloudflare Turnstile "Success!" |

## Python API

```python
import asyncio
from cloakbrowser import launch_async

async def main():
    browser = await launch_async(
        headless=False,        # headed mode
        stealth_args=True,     # fingerprint patches (default)
        humanize=True,         # human-like mouse/keyboard timing
        args=["--remote-debugging-port=9242"],
    )
    # browser is a Playwright Browser object
    page = await browser.new_page()
    await page.goto("https://example.com")
    await browser.close()

asyncio.run(main())
```

### Key parameters

| Param | Default | Purpose |
|-------|---------|---------|
| `headless` | `True` | Headed vs headless |
| `stealth_args` | `True` | Apply fingerprint + no-sandbox args |
| `humanize` | `False` | Human-like mouse curves, keyboard timing |
| `proxy` | `None` | Proxy string or `ProxySettings` dict |
| `geoip` | `False` | Auto-detect timezone/locale from proxy IP |
| `timezone` | `None` | Override timezone |
| `locale` | `None` | Override locale |

## Files

| Path | Purpose |
|------|---------|
| `~/.agents/cloak-venv/` | Dedicated Python venv |
| `~/.cloakbrowser/` | Downloaded Chromium binaries |
| `~/.agents/skills/browsing/scripts/cloak-launch.py` | CDP launcher script |

## Troubleshooting

### Port 9242 already in use
```bash
lsof -ti:9242 | xargs kill -9
```

### Binary not found
```bash
source ~/.agents/cloak-venv/bin/activate
python -c "import cloakbrowser; cloakbrowser.ensure_binary()"
```

### Update CloakBrowser
```bash
source ~/.agents/cloak-venv/bin/activate
uv pip install --upgrade cloakbrowser
python -c "import cloakbrowser; cloakbrowser.ensure_binary()"
```
