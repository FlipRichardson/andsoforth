# Committed scripts

Verbatim copies of a finished episode's `review.md`, so a script can be read
and rated on any machine. `data/` is in `.gitignore`, so without these copies
an episode exists only on the machine that produced it; this folder is the
agreed exception (owner's decision, 2026-12-27), text only and never audio.

Copies are byte-identical to the generated file, so re-running
`python -m andsoforth review <id>` and copying again produces a clean diff.

| File | Episode | Prompts | State |
|---|---|---|---|
| `attention-20261227.md` | `20261227-attention-3df4`, Attention Is All You Need | plan 2.10, dialogue 3.5, editor 1.1, factcheck 2.1 | **Waiting to be rated.** Nine segments, 2,273 words |

`review.md` holds, in order: the code checks on the final script, the fact
check table, the final script, the script as the editor left it, the draft
before the editor, the plan, and the brief with every fact ID. To judge the
episode, the final script and the key-idea segments are the part that matters;
the rest is there to explain where a problem came from.

To add one, after a run worth keeping:

```bash
cp data/episodes/<id>/review.md docs/scripts/<paper>-<date>.md
```

Then add a row above and say which prompt versions produced it.
