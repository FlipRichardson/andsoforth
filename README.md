# and so on and so forth

Automatically generated English podcast episodes about scientific papers, hosted by Nora and Theo. Self-hosted on a Raspberry Pi 5 and reachable only via Tailscale.

- Specification: [`SPEC.md`](SPEC.md)
- Working rules for Claude Code: [`CLAUDE.md`](CLAUDE.md)
- Current milestone, plan and progress: [`docs/milestone-1.md`](docs/milestone-1.md)
- Findings from real LLM calls: [`docs/llm-notes.md`](docs/llm-notes.md)
- Voicing: [`renderer/README.md`](renderer/README.md) and [`docs/tuning-log.md`](docs/tuning-log.md)

## Status

Concept done, renderer finished and tested. In progress: milestone 1 (skeleton and script, steps 0 to 5); see [`docs/milestone-1.md`](docs/milestone-1.md).

## Local development (Windows)

Requirements: Python 3.12 and Docker Engine inside WSL Ubuntu (no Docker Desktop needed).

### Once

```powershell
# Python 3.12 next to other versions (Python install manager, no admin rights)
pymanager install 3.12
& "$env:LOCALAPPDATA\Python\pythoncore-3.12-64\python.exe" -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e "backend[dev]"

copy .env.example .env          # then fill in MISTRAL_API_KEY (never commit .env)
```

Docker Engine in WSL Ubuntu (Docker's apt repository), in the Ubuntu terminal:

```bash
sudo apt-get update && sudo apt-get install -y ca-certificates curl
sudo install -m 0755 -d /etc/apt/keyrings
sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
sudo chmod a+r /etc/apt/keyrings/docker.asc
echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo $VERSION_CODENAME) stable" | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null
sudo apt-get update
sudo apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
sudo usermod -aG docker $USER
```

### Every day

```powershell
wsl docker compose up -d db                       # PostgreSQL 16 (pgvector image), localhost:5432
.\.venv\Scripts\python.exe -m andsoforth migrate  # bring the schema up to date
.\.venv\Scripts\python.exe -m andsoforth doctor   # check key, config, database (never prints the key)
.\.venv\Scripts\python.exe -m pytest backend      # tests; never call real APIs
```

Note: `py` starts a different Python version; always use `.venv\Scripts\python.exe`.

## Usage

Put PDFs in `data/inbox/<channel>/` (not in Git). An optional director's note goes into a `.txt` with the same name next to the PDF.

```powershell
.\.venv\Scripts\python.exe -m andsoforth run data/inbox/ml/chinchilla.pdf --channel ml --profile standard
.\.venv\Scripts\python.exe -m andsoforth status                     # all episodes
.\.venv\Scripts\python.exe -m andsoforth status <id>                # one episode: steps, error, tokens
.\.venv\Scripts\python.exe -m andsoforth resume <id>                # continue; done steps are skipped
.\.venv\Scripts\python.exe -m andsoforth resume <id> --from-step 3  # redo step 3 and later
.\.venv\Scripts\python.exe -m andsoforth review <id>                # rebuild review.md (no API call)
```

Options for `run`: `--note "..."`, `--note-file`, `--listener curious|practitioner|expert`, `--banter off|light|playful`, `--no-cold-open`, `--minutes N`, `--to-step N` (stop early, e.g. to read the plan before the dialogue is written).

Everything an episode produces is in `data/episodes/<id>/` (file names in SPEC section 4), including `llm_log/` with every prompt and response and `review.md` for reading. `review.md` is rebuilt after every run from whatever exists so far: checks and questions first, then the script, the plan and the brief.

Work in progress and the next steps: `docs/milestone-1.md`. What we learned from real runs: `docs/llm-notes.md`.
