# CLAUDE.md: working rules for "and so forth"

Read `SPEC.md` first. It is the binding specification. If something deviates from it or is missing, ask, and then update `SPEC.md`.

## The project in three sentences

Scientific papers are automatically turned into English podcast episodes hosted by Nora and Theo. The pipeline runs on Mistral (OCR, LLM, Voxtral TTS 3) and is deployed on a Raspberry Pi 5 with Docker Compose, reachable only via Tailscale. The owner listens to the episodes as a private podcast feed.

## How we work

- **Plan before code:** for each milestone (see `SPEC.md`, section 10), present a short plan first and wait for approval.
- **Small steps,** each one testable. At the end of a milestone: a short summary of what is done, what is open and what the owner should check.
- **Record decisions:** new or changed decisions go into `SPEC.md`. What we learn while testing goes into `docs/`.
- **The owner judges content and sound.** For scripts: produce a readable Markdown version. For audio: numbered clips and a report as the renderer does, plus specific listening questions.

## Language

Everything is in **English**: code, identifiers, comments, commit messages, prompts, podcast content and documentation. The owner may write to you in German; answer in the language he uses, but keep all files in English.

## Secrets and costs

- `MISTRAL_API_KEY` comes from the environment or from `.env`. **Never print, log or commit it.** `.env` is in `.gitignore`; `.env.example` holds placeholders only.
- **Tests never call real APIs.** The Mistral client has a mock; real calls only in explicit runs.
- **Budget per session without asking:** at most 5 complete episodes or 50,000 TTS characters. Keep count and state the total in your report.
- Paid results are never lost: every pipeline step saves its output, and the renderer has a cache. After an interruption, the next start resumes where it stopped.

## Technology

- **Backend:** Python 3.12, FastAPI, SQLAlchemy 2, Alembic **from the very first table** (no `init_db.py` shortcut), httpx, Pydantic for every LLM output.
- **Database:** PostgreSQL 16, **also locally** via `docker compose up -d db`. No SQLite (it does not enforce foreign keys by default; in PaperPulse this caused a bug that only showed up on the Pi).
- **Frontend (milestone 4):** React 19, Vite, Tailwind CSS v4, JavaScript without TypeScript. **One file per component**, not everything in `App.jsx`.
- **Renderer:** `renderer/` is finished and tested (see `docs/tuning-log.md`). Standard library only. Do not rewrite it, only integrate it; changes to the sound only after asking and with a listening test.
- **Audio:** ffmpeg for MP3 export, ID3 chapters and true peak.
- **Tests:** pytest for the backend, Playwright for the UI.
- **Ports on the Pi:** `127.0.0.1:80` and Tailscale `8443` belong to PaperPulse. We use `127.0.0.1:8081` and `tailscale serve --https=8444`, configurable via `.env`.
- **Development machine:** Linux Mint 22.3 (Ubuntu noble base) since 2026-12-26. Use the project venv: `.venv/bin/python` (Python 3.12). Docker Engine and the compose plugin come from apt (`docker.io`, `docker-compose-v2`). The Pi runs Linux (arm64): Docker images must build for `linux/arm64`. Sessions before 2026-12-26 ran on Windows with `.venv\Scripts\python.exe` and `wsl docker ...`; older notes in `docs/` still show those commands.
- **Progress:** the current milestone's plan and status are in `docs/milestone-<n>.md`. Read it at the start of a session and keep it up to date after each step.

## Structure

```
backend/andsoforth/     Python package: cli.py, config.py, settings.py, db.py, episodes.py,
                        llm/ (Mistral client, structured output, call log, fake),
                        pipeline/ (runner, workspace, one module per step), prompts/, models/,
                        later api/ and worker.py
backend/alembic/        migrations
backend/tests/
renderer/               Voxtral renderer (taken over from the tuning work)
frontend/               from milestone 4
config/                 show.yaml, cast.yaml, profiles.yaml, pipeline.yaml, channels/*.yaml
docker/                 files for the containers (db init script)
docs/                   milestone-<n>.md (plan and progress), llm-notes.md, tuning-log.md,
                        voxtral-handover.md, further findings
examples/               example scripts in the renderer format
data/                   local or Docker volume only, never in Git
```

## Prompts

- Each pipeline step has its own prompt file in `backend/andsoforth/prompts/`. Prompts are code: versioned, reviewed, with a short description at the top.
- Context in XML tags, output as a JSON schema, validation with Pydantic.
- Every LLM call is saved per episode in `llm_log/` (prompt, response, model, temperature, tokens).
- The prompt for step 6 is `renderer/PERFORMANCE_PROMPT.md`. It is based on 13 rounds of listening tests; do not relax its rules without a listening test.
- Rules from the listening tests that already apply when writing (step 3): no one-word sentence with a full stop at the start of a turn ("So."), no ellipses, spell out numbers, at most about 35 words per turn.

## Git

- Small commits with clear messages, one per plan step. Never commit `data/`, `runs/`, `cache/`, audio files or `.env`.
- **One exception, decided by the owner on 2026-12-27:** a finished episode's `review.md` is copied to `docs/scripts/<paper>-<date>.md` and committed, because otherwise a script can only be read on the machine that produced it. Text only, never audio, and the copy stays byte-identical to the generated file. See `docs/scripts/README.md`.
- **Never push without asking the owner first.**
