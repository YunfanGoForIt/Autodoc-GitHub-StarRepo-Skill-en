#!/usr/bin/env python3
"""
GitHub Stars Webhook Poller for OpenClaw

Features:
- Check GitHub starred repositories every 60 seconds
- Wake OpenClaw via webhook to generate documentation for new repositories
- Automatically track processed repositories to avoid duplicates

Usage:
1. Modify configuration below (TOKEN, WEBHOOK_URL, OPENCLAW_URL)
2. python3 webhook_poller.py
3. Use systemd or screen for long-term operation
"""

import os
import json
import time
import asyncio
import logging
from datetime import datetime
from pathlib import Path

import httpx
from dotenv import load_dotenv

# ========== Configuration ==========
load_dotenv()  # Load .env file

# GitHub Token
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN")
if not GITHUB_TOKEN:
    raise ValueError("Please set GITHUB_TOKEN environment variable")

# OpenClaw Webhook Configuration
OPENCLAW_URL = os.getenv("OPENCLAW_URL", "http://127.0.0.1:18789")
WEBHOOK_TOKEN = os.getenv("WEBHOOK_TOKEN")  # OpenClaw webhook token
WEBHOOK_PATH = "/hooks/agent"

# Optional notification configuration (Discord)
DISCORD_CHANNEL_ID = os.getenv("DISCORD_CHANNEL_ID")

# Polling interval (seconds)
POLL_INTERVAL = int(os.getenv("POLL_INTERVAL", "60"))

# Default working directory (repository root/workspace)
REPO_ROOT = Path(__file__).resolve().parent.parent
WORKSPACE_DIR = REPO_ROOT / "workspace"

# State file
STATE_FILE = os.getenv("STATE_FILE", str(WORKSPACE_DIR / "github_stars_state.json"))

# Log configuration
LOG_FILE = os.getenv("LOG_FILE", str(WORKSPACE_DIR / "logs" / "github_poller.log"))

# ========== Logging Setup ==========
os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler(LOG_FILE, encoding='utf-8', delay=True)
    ]
)
logger = logging.getLogger(__name__)


# ========== GitHub Client ==========
class GitHubMonitor:
    def __init__(self, token: str):
        self.headers = {
            "Accept": "application/vnd.github.v3+json",
            "Authorization": f"token {token}",
        }
        self.api_url = "https://api.github.com/user/starred"

    async def fetch_recent_stars(self, limit: int = 30):
        """Fetch recently starred repositories"""
        async with httpx.AsyncClient() as client:
            response = await client.get(
                self.api_url,
                headers=self.headers,
                params={"per_page": limit, "sort": "created", "direction": "desc"},
                timeout=30.0
            )
            response.raise_for_status()
            return response.json()

    async def fetch_all_stars(self):
        """Fetch all starred repositories (with pagination)"""
        all_stars = []
        page = 1
        per_page = 100

        async with httpx.AsyncClient() as client:
            while True:
                try:
                    logger.info(f"Fetching stars page {page}...")
                    response = await client.get(
                        self.api_url,
                        headers=self.headers,
                        params={"per_page": per_page, "page": page, "sort": "created", "direction": "desc"},
                        timeout=30.0
                    )
                    response.raise_for_status()
                    stars = response.json()

                    if not stars:
                        break

                    all_stars.extend(stars)

                    if len(stars) < per_page:
                        break

                    page += 1
                    await asyncio.sleep(1)  # Avoid API rate limiting

                except Exception as e:
                    logger.error(f"Failed to fetch stars page {page}: {e}")
                    break

        return all_stars


# ========== State Management ==========
class StateManager:
    def __init__(self, state_file: str):
        self.state_file = state_file
        self.processed_ids = self.load_state()

    def load_state(self) -> set:
        """Load processed repository IDs"""
        if os.path.exists(self.state_file):
            try:
                with open(self.state_file, "r") as f:
                    data = json.load(f)
                    return set(data.get("processed_ids", []))
            except Exception as e:
                logger.warning(f"Failed to load state file: {e}")
        return set()

    def save_state(self):
        """Save state"""
        try:
            os.makedirs(os.path.dirname(self.state_file), exist_ok=True)
            with open(self.state_file, "w") as f:
                json.dump({
                    "processed_ids": list(self.processed_ids),
                    "last_update": datetime.now().isoformat()
                }, f, indent=2)
        except Exception as e:
            logger.error(f"Failed to save state file: {e}")

    def add_processed(self, repo_id: int):
        self.processed_ids.add(str(repo_id))
        self.save_state()


# ========== Webhook Client ==========
class OpenClawWebhook:
    def __init__(self, base_url: str, token: str):
        self.base_url = base_url.rstrip("/")
        self.token = token
        self.headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json"
        }

    async def trigger_agent(self, repo_info: dict) -> bool:
        """
        Trigger OpenClaw via webhook to generate documentation

        Args:
            repo_info: Repository info dict

        Returns:
            bool: Whether successful
        """
        repo_name = repo_info["full_name"]
        repo_url = repo_info.get("html_url", f"https://github.com/{repo_name}")
        description = repo_info.get("description", "")

        payload = {
            "message": f"""New GitHub starred repository detected!

**Repository**: {repo_name}
**Description**: {description}
**Link**: {repo_url}

Please execute the following tasks:
1. Fetch the repository README and DeepWiki documentation
2. Use AI to generate high-quality documentation
3. Auto-classify to appropriate GitWiki directory
4. Save to Obsidian vault

Please start processing.""",
            "name": "GitHub Stars Webhook",
            "sessionKey": f"hook:github-stars:{repo_info['id']}",
            "wakeMode": "now",
            "deliver": True,
            "timeoutSeconds": 600  # 10 minute timeout
        }

        if DISCORD_CHANNEL_ID:
            payload["channel"] = "discord"
            payload["to"] = DISCORD_CHANNEL_ID

        url = f"{self.base_url}{WEBHOOK_PATH}"

        try:
            async with httpx.AsyncClient() as client:
                json_content = json.dumps(payload, ensure_ascii=False).encode('utf-8')
                response = await client.post(
                    url,
                    content=json_content,
                    headers=self.headers,
                    timeout=30.0
                )

                if response.status_code in [200, 202]:
                    logger.info(f"Webhook triggered successfully: {repo_name}")
                    return True
                else:
                    logger.error(f"Webhook trigger failed [{response.status_code}]: {response.text}")
                    return False

        except Exception as e:
            import traceback
            import sys
            print(f"[ERROR] Webhook request exception: {e}", file=sys.stderr)
            print(f"[DEBUG] Detailed error: {traceback.format_exc()}", file=sys.stderr)
            safe_error = str(e).encode('ascii', 'replace').decode('ascii')
            logger.error(f"Webhook request exception: {safe_error}")
            return False


# ========== Main Program ==========
async def main():
    logger.info("=" * 60)
    logger.info("GitHub Stars Webhook Poller Started")
    logger.info(f"Polling interval: {POLL_INTERVAL} seconds")
    logger.info("=" * 60)

    github = GitHubMonitor(GITHUB_TOKEN)
    state = StateManager(STATE_FILE)
    webhook = OpenClawWebhook(OPENCLAW_URL, WEBHOOK_TOKEN)

    iteration = 0
    while True:
        iteration += 1
        logger.info(f"\nIteration {iteration} - {datetime.now().strftime('%H:%M:%S')}")

        try:
            # Fetch recently starred repositories
            stars = await github.fetch_recent_stars(limit=10)

            new_count = 0
            for star in stars:
                repo_id = str(star["id"])
                repo_name = star["full_name"]

                # Check if already processed
                if repo_id in state.processed_ids:
                    logger.debug(f"Skipping already processed: {repo_name}")
                    continue

                # New repository discovered
                logger.info(f"New repository found: {repo_name}")
                new_count += 1

                # Trigger webhook
                success = await webhook.trigger_agent(star)

                if success:
                    state.add_processed(repo_id)
                    logger.info(f"Recorded: {repo_name}")
                else:
                    logger.warning(f"Webhook failed, will retry later: {repo_name}")

            if new_count == 0:
                logger.info("No new repositories")
            else:
                logger.info(f"Processed {new_count} new repositories this round")

        except Exception as e:
            logger.error(f"Polling exception: {e}")

        # Wait for next polling
        logger.info(f"\nWaiting {POLL_INTERVAL} seconds for next poll...")
        await asyncio.sleep(POLL_INTERVAL)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("\nProgram stopped")
    except Exception as e:
        logger.error(f"Program exited with error: {e}")
