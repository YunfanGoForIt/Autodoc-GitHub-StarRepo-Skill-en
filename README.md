# Autodoc-GitHub-StarRepo-Skill
**Triggered proactively, understood now, retrievable forever. Turn your Star list into your personal knowledge base.**

# Skill Overview

You starred countless open-source projects, thinking "I'll definitely use this someday." But when you actually need it later, all that's left is a vague memory: there was a library that could do this. Social media posts usually just present conclusions without details, and reading through READMEs, documentation, and source code from scratch takes too much time. The result? More collections, less reusable understanding.

The goal of Autodoc-GitHub-StarRepo-Skill is to make "starring a new repository" automatically become a retrievable, reviewable, and reusable knowledge entry. Once you star a new repository, it proactively triggers OpenClaw's webhook, so the subsequent "detailed reading and archiving" process runs automatically—no more waiting until you remember to dig through history.

The mechanism is straightforward: `scripts/webhook_poller.py` reads the `.env` file in the repository root, periodically calls the GitHub API (`GET /user/starred`) to fetch recent stars, uses a local state file to track processed repository IDs and avoid duplicate triggers, and sends a webhook message containing the repository name, description, and link to OpenClaw's `hooks/agent` when a new repository is detected. Upon receiving the task, OpenClaw generates structured, high-quality English documentation based on the DeepWiki overview and README, then saves it to your knowledge base (e.g., Obsidian/GitWiki).

Its value lies in turning "having seen" into "being able to use": you don't need to understand every project from scratch each time, nor rely on memory to find your collections. The documentation output follows a consistent structure (positioning, highlights, architecture, quick start, limitations, etc.). In the future, you can search keywords or browse by category to quickly return to your original assessment and usage notes. Additionally, it supports running as a system-level service for continuous operation, turning open-source intelligence into a continuously accumulating personal/team asset.

# Skill Structure

```text
Autodoc-GitHub-StarRepo-Skill/
├── README.md
├── .env.example
├── SKILL.md
├── scripts/
│   └── webhook_poller.py
└── references/
    ├── classification.md
    ├── deepwiki_mcp.md
    ├── doc_template.md
    └── github_stars.md
```

# Project Introduction

This is a GitHub Stars Poller: periodically checks your starred repository list and triggers automatic documentation generation via OpenClaw's webhook when new repositories are discovered. It addresses the pain point of "many collections, difficult to find later," turning "Stars" into retrievable knowledge assets.

Core Features:
1. Poll GitHub Stars (default: 60 seconds, configurable)
2. Trigger OpenClaw webhook when new repositories are discovered
3. Automatically track processed repositories to avoid duplicates
4. Support running as a system-level service across platforms

Workflow:
1. Script reads `.env` configuration (GitHub Token, Webhook, Polling interval, etc.)
2. Request GitHub `GET /user/starred` to get recent stars
3. Compare with local state file, filter already processed items
4. Trigger OpenClaw webhook, delegate documentation generation to the skill

Target Use Cases:
1. Individuals or teams with many Stars
2. Those who need to systematically organize open-source projects into a knowledge base
3. Wanting to reduce "collecting equals forgetting" through automation

# Quick Setup

**Just hand README.md to OpenClaw or Claude Code, and let it help you configure everything.**

## Install Dependencies

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Windows (PowerShell):

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Webhook Configuration

1. Confirm OpenClaw gateway address
   - Default: `http://127.0.0.1:18789`
   - If changed, set `OPENCLAW_URL` in environment variables
2. Get Webhook Token
   - Configure `hooks.token` in OpenClaw's `openclaw.json`
   - Fill it into the `WEBHOOK_TOKEN` environment variable

Example configuration in `openclaw.json`:
```json
{
  "hooks": {
    "enabled": true,
    "path": "/hooks",
    "token": "YOUR_WEBHOOK_TOKEN",
    "_comment_webhook_token": "Generate via openssl rand -hex 24",
    "internal": {
      "enabled": true,
      "entries": {
        "boot-md": { "enabled": true },
        "command-logger": { "enabled": true },
        "session-memory": { "enabled": true }
      }
    }
  },
  "gateway": {
    "port": 18789,
    "mode": "local",
    "bind": "loopback",
    "auth": {
      "mode": "token",
      "token": "YOUR_GATEWAY_TOKEN"
    },
    "tailscale": {
      "mode": "off",
      "resetOnExit": false
    }
  }
}
```

Note: `WEBHOOK_TOKEN` corresponds to `hooks.token`, and is unrelated to `gateway.auth.token`.

## Environment Variables Configuration

Create `.env` in the repository root with at least the following:

```
GITHUB_TOKEN=your_github_token
OPENCLAW_URL=http://127.0.0.1:18789
WEBHOOK_TOKEN=your_webhook_token
DISCORD_CHANNEL_ID=your_discord_channel_id (optional)
```

Getting a GitHub Token (Fine-grained PAT recommended):

1. Go to GitHub Settings -> Developer settings -> Personal access tokens -> Fine-grained tokens
2. Click Generate new token, select account and expiration time
3. In Permissions, check User permissions -> Starring: Read
4. Generate and copy the Token, fill into `GITHUB_TOKEN`

Note: The `GET /user/starred` endpoint requires "Starring: Read" permission; you may skip authorization if only accessing public resources, but this script uses the logged-in user's starred list, so a Token is required.

Optional Configuration:

```
POLL_INTERVAL=120
STATE_FILE=./workspace/github_stars_state.json
LOG_FILE=./workspace/logs/github_poller.log
```

Notes:
- `GITHUB_TOKEN` needs permission to read starred repositories
- `STATE_FILE` and `LOG_FILE` should use relative paths for cross-platform compatibility
- `DISCORD_CHANNEL_ID` can be left empty to disable Discord notifications. Use OpenClaw to help find and fill this variable
- Discord notifications are now configured via environment variables, no longer using `config.json`

Environment Variable Template:

Copy `.env.example` to `.env`, then fill in your actual values.

## Setup System Service (macOS / Linux / Windows)

Choose one of the three methods below. Path examples assume repository directory is `~/Autodoc-GitHub-StarRepo-Skill`.

### Linux (systemd)

Template file: `services/linux-systemd.service`

1. Copy template to: `~/.config/systemd/user/autodoc-gh-star.service`
2. Replace username and paths according to template comments

```ini
[Unit]
Description=Autodoc GitHub Star Poller
After=network.target

[Service]
Type=simple
WorkingDirectory=/home/youruser/Autodoc-GitHub-StarRepo-Skill
Environment=PYTHONUNBUFFERED=1
ExecStart=/usr/bin/env python3 /home/youruser/Autodoc-GitHub-StarRepo-Skill/scripts/webhook_poller.py
Restart=always
RestartSec=10

[Install]
WantedBy=default.target
```

3. Start and enable on boot:

```bash
systemctl --user daemon-reload
systemctl --user enable --now autodoc-gh-star.service
```

Note: This method reads the `.env` in the repository root (handled by `load_dotenv()` in the script).

### macOS (launchd)

Template file: `services/macos-launchd.plist`

1. Copy template to: `~/Library/LaunchAgents/com.autodoc.ghstar.plist`
2. Replace username and paths according to template comments

```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
  <dict>
    <key>Label</key>
    <string>com.autodoc.ghstar</string>
    <key>ProgramArguments</key>
    <array>
      <string>/usr/bin/python3</string>
      <string>/Users/youruser/Autodoc-GitHub-StarRepo-Skill/scripts/webhook_poller.py</string>
    </array>
    <key>WorkingDirectory</key>
    <string>/Users/youruser/Autodoc-GitHub-StarRepo-Skill</string>
    <key>RunAtLoad</key>
    <true/>
    <key>KeepAlive</key>
    <true/>
    <key>StandardOutPath</key>
    <string>/Users/youruser/Autodoc-GitHub-StarRepo-Skill/workspace/logs/github_poller.out.log</string>
    <key>StandardErrorPath</key>
    <string>/Users/youruser/Autodoc-GitHub-StarRepo-Skill/workspace/logs/github_poller.err.log</string>
  </dict>
</plist>
```

3. Load and start:

```bash
launchctl load ~/Library/LaunchAgents/com.autodoc.ghstar.plist
launchctl start com.autodoc.ghstar
```

### Windows (Task Scheduler)

Template file: `services/windows-task.xml`
One-click script: `services/windows-register.ps1`

1. Open Task Scheduler -> Create Task
2. General: Check "Run with highest privileges", configure for current user
3. Triggers: Select "At computer startup" or "At logon"
4. Action: Start program
   - Program: `C:\Python39\python.exe` (replace with your Python path)
   - Arguments: `C:\Path\Autodoc-GitHub-StarRepo-Skill\scripts\webhook_poller.py`
   - Start in: `C:\Path\Autodoc-GitHub-StarRepo-Skill`

Note: On Windows, the repository root `.env` is also used. Ensure the file exists and the path has no spaces or is properly escaped.
