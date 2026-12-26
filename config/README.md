# config

Show configuration, read at startup and validated with Pydantic (`backend/andsoforth/config.py`). A broken file fails immediately with a message naming the field; `python -m andsoforth doctor` checks everything.

| File | Content |
|---|---|
| `show.yaml` | name, catchphrase, hosts, words per minute, maximum turn length, style rules, banned phrases |
| `cast.yaml` | character cards (Nora, Theo, Iris), their relationship, voices and stereo pan, guest voice pool |
| `profiles.yaml` | arc parts, listener modes, banter levels, cold-open types, and the profiles `briefing`, `standard`, `deep_dive`, `debate` |
| `pipeline.yaml` | model and temperature per step, OCR model, retries, length tolerances |
| `channels/<slug>.yaml` | one file per channel: name, colour, default profile, feed title; `slug` must equal the file name |

## Rules

- Unknown keys are errors, so a typo cannot silently fall back to a default.
- Checked across files: hosts have character cards, each channel's default profile exists, arc shares sum to 100 and use known parts, every profile has a `wrap_up` (the sign-off), at most two pet phrases per character.
- Only `true`/`false` are booleans (YAML 1.2). `off`, `on`, `yes`, `no` stay words, so `banter: off` works.
- An episode copies its resolved profile into `episode.json` when it is created. Edits here affect new episodes only.

## Reviewed by the owner (2026-12-26)

All three proposals are approved and now count as decided:

- `show.yaml`: the banned phrases beyond SPEC section 5.
- `cast.yaml`: Nora's pet phrase "No, no, but listen." and the card fields inferred from the roles (expertise, excited by, annoyed by, how they disagree, would never).
- `profiles.yaml`: the arc shares of `briefing`, `deep_dive` and `debate` (`standard` follows SPEC 4.2). They have still not been heard as audio, so they may change after the first listening test.
