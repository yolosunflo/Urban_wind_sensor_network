"""Switch on Bise's chat: save the team's Swiss AI API key on THIS computer only.

    cd server
    python scripts/set_swissai_key.py

Paste the key Albert shared in the team chat (it is hidden while you type) and press Enter.
The script checks that the key works, then writes it to server/.streamlit/secrets.toml.
That file is in .gitignore: never commit it and never paste the key into code, because
this repository is public. Restarting the dashboard is not needed.
"""
import getpass
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))      # so "import uwsn" works
from uwsn.dashboard.bise_chat import DEFAULT_BASE_URL, DEFAULT_MODEL  # noqa: E402

SECRETS = Path(__file__).resolve().parents[1] / ".streamlit" / "secrets.toml"


def check(key: str) -> str:
    """'' if the key works and the model is there, else what went wrong."""
    try:
        r = requests.get(f"{DEFAULT_BASE_URL}/models", headers={"Authorization": f"Bearer {key}"}, timeout=20)
    except requests.RequestException:
        return "Could not reach the Swiss AI platform. Check your internet connection."
    if r.status_code in (401, 403):
        return "The platform refused this key. Copy it again from the team chat."
    if not r.ok:
        return f"The platform answered with an error ({r.status_code}). Try again in a moment."
    if DEFAULT_MODEL not in {m.get("id") for m in r.json().get("data", [])}:
        return f"The key works, but the model {DEFAULT_MODEL} is not offered to it."
    return ""


def main() -> int:
    key = getpass.getpass("Swiss AI API key (hidden while you type): ").strip().strip('"').strip("'")
    if not key:
        print("No key entered, nothing changed.")
        return 1
    problem = check(key)
    if problem:
        print(problem)
        return 1
    SECRETS.parent.mkdir(exist_ok=True)
    SECRETS.write_text(
        "# Bise's chat: the team's Swiss AI API key, for the prototype demo.\n"
        "# Written by scripts/set_swissai_key.py. Git ignores this file: never commit it.\n\n"
        f'[swissai]\napi_key = "{key}"\n')
    print(f"Key saved in {SECRETS.relative_to(Path.cwd()) if SECRETS.is_relative_to(Path.cwd()) else SECRETS}.")
    print("Bise's chat is on: open the dashboard, click Bise and ask anything about the wind.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
