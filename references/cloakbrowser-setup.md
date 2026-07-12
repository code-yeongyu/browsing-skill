# CloakBrowser Setup

Stealth Chromium with 57 C++ source-level fingerprint patches. Passes
Cloudflare Turnstile, FingerprintJS, BrowserScan (30+ detection sites).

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

Expected output:
```
Version: 0.3.28
Chromium: 146.0.7680.177.3
Binary: ~/.cloakbrowser/chromium-145.0.7632.109.2/Chromium.app/Contents/MacOS/Chromium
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
# MUST include --user-agent and --init-script for stealth:
agent-browser --cdp 9242 \
  --user-agent "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/146.0.7680.177 Safari/537.36" \
  --init-script "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})" \
  open https://example.com
```

**Why the overrides?** agent-browser's CDP connection sets `navigator.webdriver = true`
and uses a HeadlessChrome User-Agent by default. These overrides restore CloakBrowser's
stealth properties.

## Stealth Test Results (May 2026)

| Site | Result |
|------|--------|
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
