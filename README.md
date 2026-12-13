# and so on and so forth

Automatically generated English podcast episodes about scientific papers, hosted by Nora and Theo. Self-hosted on a Raspberry Pi 5 and reachable only via Tailscale.

- Specification: [`SPEC.md`](SPEC.md)
- Working rules for Claude Code: [`CLAUDE.md`](CLAUDE.md)
- Voicing: [`renderer/README.md`](renderer/README.md) and [`docs/tuning-log.md`](docs/tuning-log.md)

## Status

Concept done, renderer finished and tested. In progress: milestone 1 (skeleton and script, steps 0 to 5).

## Local development (Windows)

Requirements: Python 3.12, Docker Engine (here: inside WSL Ubuntu).

```powershell
# once
<path-to-python3.12> -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e "backend[dev]"
copy .env.example .env          # then fill in MISTRAL_API_KEY

# database (PostgreSQL 16 with pgvector image)
wsl docker compose up -d db

# check the setup (never prints the key)
.\.venv\Scripts\python.exe -m andsoforth doctor

# tests (never call real APIs)
.\.venv\Scripts\python.exe -m pytest backend
```
