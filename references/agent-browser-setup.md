# agent-browser Setup

Browser automation CLI for AI agents. Native Rust, CDP-based, no Playwright/Puppeteer.

## Install

```bash
npm i -g agent-browser && agent-browser install
agent-browser --version   # 0.31.1 (or later)
```

## Core Loop

```bash
agent-browser open <url>       # 1. Navigate
agent-browser snapshot -i      # 2. See interactive elements (@eN refs)
agent-browser click @e3        # 3. Act on a ref
agent-browser snapshot -i      # 4. Re-snapshot (refs are stale after page change)
```

## Key Flags

### Stealth integration (CloakBrowser)

```bash
# Connect to external Chrome/CloakBrowser via CDP:
agent-browser --cdp 9242 open https://example.com

# Override UA (agent-browser defaults to HeadlessChrome). That is the ONLY
# override needed — CloakBrowser patches navigator.webdriver=false at the C++
# source, so a webdriver --init-script is a no-op and must be omitted:
agent-browser --cdp 9242 \
  --user-agent "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/146.0.7680.177 Safari/537.36" \
  open https://example.com
```

### Session & auth

| Flag | Purpose |
|------|---------|
| `--session <name>` | Isolated named session |
| `--session-name <name>` | Auto-save/restore cookies + localStorage |
| `--state <path>` | Load auth state from JSON file |
| `--profile <name\|path>` | Reuse Chrome profile login state |
| `--headed` | Show browser window (not headless) |
| `--auto-connect` | Attach to already-running Chrome |

### Cookie management

```bash
agent-browser cookies get                         # list all
agent-browser cookies get --json                  # JSON output
agent-browser cookies set name value --domain .example.com --secure --httpOnly
agent-browser cookies set --curl /path/to/cookies.txt   # bulk import
agent-browser cookies clear                       # wipe all
```

### State management

```bash
agent-browser state save ./auth.json    # export cookies + localStorage
agent-browser state load ./auth.json    # import
agent-browser state list                # show saved states
```

### Screenshots

```bash
agent-browser screenshot /tmp/page.png
agent-browser screenshot /tmp/page.jpg --quality 80   # JPEG
```

## Environment Variables

| Variable | Purpose |
|----------|---------|
| `CHROME_PATH` | Path to Chrome/Chromium binary |
| `AGENT_BROWSER_USER_AGENT` | Default User-Agent override |
| `AGENT_BROWSER_HEADED` | `1` to always show browser window |
| `AGENT_BROWSER_SESSION` | Default session name |
| `AGENT_BROWSER_SCREENSHOT_QUALITY` | JPEG quality 0-100 |

## Specialized Skills

```bash
agent-browser skills list                    # all available
agent-browser skills get core                # core usage guide
agent-browser skills get core --full         # full command reference
agent-browser skills get electron            # Electron apps (VS Code, Slack, ...)
agent-browser skills get slack               # Slack automation
agent-browser skills get dogfood             # QA / exploratory testing
agent-browser skills get vercel-sandbox      # Vercel Sandbox microVMs
agent-browser skills get agentcore           # AWS Bedrock AgentCore
```

## Cleanup

```bash
agent-browser close           # close current session
agent-browser close --all     # close all sessions
```
