# and so on and so forth

Automatically generated English podcast episodes about scientific papers, hosted by Nora and Theo. Self-hosted on a Raspberry Pi 5 and reachable only via Tailscale.

- Specification: [`SPEC.md`](SPEC.md)
- Working rules for Claude Code: [`CLAUDE.md`](CLAUDE.md)
- Current milestone, plan and progress: [`docs/milestone-1.md`](docs/milestone-1.md)
- Findings from real LLM calls: [`docs/llm-notes.md`](docs/llm-notes.md)
- Voicing: [`renderer/README.md`](renderer/README.md) and [`docs/tuning-log.md`](docs/tuning-log.md)

## Status

Concept done, renderer finished and tested. In progress: milestone 1 (skeleton and script, steps 0 to 5); see [`docs/milestone-1.md`](docs/milestone-1.md).

## Local development (Linux)

Requirements: Python 3.12 and Docker Engine. Tested on Linux Mint 22.3 (Ubuntu noble base).

### Once

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -e "backend[dev]"

cp .env.example .env            # then fill in MISTRAL_API_KEY (never commit .env)

sudo apt-get install -y docker.io docker-compose-v2
sudo usermod -aG docker $USER   # takes effect after the next login
```

### Every day

```bash
docker compose up -d db                  # PostgreSQL 16 (pgvector image), localhost:5432
.venv/bin/python -m andsoforth migrate   # bring the schema up to date
.venv/bin/python -m andsoforth doctor    # check key, config, database (never prints the key)
.venv/bin/python -m pytest backend       # tests; never call real APIs
```

Use `.venv/bin/python` rather than the system `python3`, so the pinned dependencies are used.

## Local development (Windows)

The project ran on Windows until 2026-12-26 and still works there; Linux is
only what it is developed on now. Older notes in `docs/` show Windows commands,
so a command there with a backslash path is not out of date, just from that
machine.

### Once

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -e "backend[dev]"

copy .env.example .env           # then fill in MISTRAL_API_KEY (never commit .env)
```

Docker: either Docker Desktop, or Docker Engine inside WSL2, in which case every
`docker` command below is prefixed with `wsl `.

### Every day

```powershell
wsl docker compose up -d db                      # or: docker compose up -d db
.venv\Scripts\python.exe -m andsoforth migrate
.venv\Scripts\python.exe -m andsoforth doctor
.venv\Scripts\python.exe -m pytest backend
```

Everywhere below, read `.venv/bin/python` as `.venv\Scripts\python.exe`.

### Moving a machine: what Git does and does not carry

Git carries the whole system: code, prompts, `config/`, Alembic migrations,
tests, the renderer and all of `docs/`. **It does not carry any episode**, because
`data/` is in `.gitignore` by design -- and that includes `review.md`, the file
an episode is read and judged from. The database is also local; it lives in a
Docker volume, so a fresh machine starts with no episode rows.

So on a second machine you can develop, run the tests and start new episodes,
but you cannot read or resume an existing one until its folder travels with it.
To carry one episode, copy `data/episodes/<id>/` (a few MB; most of it is
`llm_log/` and `input/`, which only matter for debugging and for re-OCR). To
carry only the reading, copy that folder's `review.md` alone. Resuming also
needs the episode's database row, so a copied folder on a fresh database is
good for reading, not for `resume`.

## Usage

Put PDFs in `data/inbox/<channel>/` (not in Git). An optional director's note goes into a `.txt` with the same name next to the PDF.

```bash
.venv/bin/python -m andsoforth run data/inbox/ml/chinchilla.pdf --channel ml --profile standard
.venv/bin/python -m andsoforth status                     # all episodes
.venv/bin/python -m andsoforth status <id>                # one episode: steps, error, tokens
.venv/bin/python -m andsoforth resume <id>                # continue; done steps are skipped
.venv/bin/python -m andsoforth resume <id> --from-step 3  # redo step 3 and later
.venv/bin/python -m andsoforth review <id>                # rebuild review.md (no API call)
```

Long paid steps: run with `python -u` and redirect to a log, so progress stays visible.

Options for `run`: `--note "..."`, `--note-file`, `--listener curious|practitioner|expert`, `--banter off|light|playful`, `--no-cold-open`, `--minutes N`, `--to-step N` (stop early, e.g. to read the plan before the dialogue is written).

Everything an episode produces is in `data/episodes/<id>/` (file names in SPEC section 4), including `llm_log/` with every prompt and response and `review.md` for reading. `review.md` is rebuilt after every run from whatever exists so far: checks and questions first, then the script, the plan and the brief.

Work in progress and the next steps: `docs/milestone-1.md`. What we learned from real runs: `docs/llm-notes.md`.
