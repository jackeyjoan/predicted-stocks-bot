# 🎄 Deadline Elf — Fly.io Hack-mas 2026

A personal bounty & deadline chief-of-staff that lives on a Fly.io Sprite.
It tracks tasks/deadlines/income on the Sprite's persistent disk, gives a
daily briefing with one next move, and pulls a GitHub pulse through a
**Sprites connector** — the GitHub credential stays outside the Sprite and
is attached by the gateway. No token is ever stored in this code or Sprite.

## Run locally
    python3 agent.py        # http://localhost:8080 (connector: local fallback)

## Run on a Sprite
1. Fly dashboard → organization → **Connectors** → Add connection → **GitHub**, approve OAuth.
2. Connector detail → **Access Configuration**: grant Sprites with name prefix `deadline-elf`, Save.
3. `fly sprites create deadline-elf --skip-console --idle-timeout 10m`
4. Copy `agent.py` into the Sprite, then inside it:
   `sprite-env connectors find github`  (expect match: connected)
   `sprite-env service register http --port 8080 -- python3 agent.py`

Python 3 standard library only. Built during Hack-mas (Dec 26 2026 – Jan 1 2027 PST).
