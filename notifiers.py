"""
Pluggable notifier — picks Slack / Discord / stdout based on env vars.

Set ONE of:
  SLACK_WEBHOOK_URL    — Slack incoming webhook (https://api.slack.com/messaging/webhooks)
  DISCORD_WEBHOOK_URL  — Discord webhook
  (none)               — print to stdout

No bot tokens, no OAuth, no SDK dependencies. Just a webhook URL.
"""

import json
import os
import sys
import urllib.request
import urllib.error


def _post_json(url: str, payload: dict, timeout: int = 10) -> bool:
    data = json.dumps(payload).encode()
    req = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return 200 <= resp.status < 300
    except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError) as e:
        print(f"[notifier] webhook failed: {e}", file=sys.stderr)
        return False


def notify(message: str) -> bool:
    """Send `message` via whichever backend is configured."""
    slack_url = os.getenv("SLACK_WEBHOOK_URL")
    if slack_url:
        return _post_json(slack_url, {"text": message})

    discord_url = os.getenv("DISCORD_WEBHOOK_URL")
    if discord_url:
        # Discord has a 2000-char message limit; truncate defensively.
        return _post_json(discord_url, {"content": message[:1900]})

    # Fallback: print to stdout. Useful for cron-with-email or just testing.
    print(message)
    return True
