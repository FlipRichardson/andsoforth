# Iteration log: the cheap loop on step 3

The procedure the owner asked for on 2026-12-27: generate a script, judge it
against `docs/owner-review-20261227.md`, change the prompts, generate again.
Testing skips the parts of the pipeline the question does not touch.

**One round** is `resume <id> --from-step 2 --to-step 3 --max-segments 5`: the
plan, then the first five segments, which on Chinchilla are the cold open, the
problem and all three layers of the key idea. Steps 0 and 1 (OCR and the brief)
are never repeated, so each round costs about one fifth of a full run. Each
round is kept in `data/baselines/r<n>-<paper>/` before the next one overwrites
it, so two drafts can be read side by side.

What the loop is for: the core explanation, the red line between segments,
whether the deepening deepens. Not tone, not humour, not rule-compliance --
the code checks already report those, and the owner judges the sound.

## Round 0 (the paid full run of 2026-12-27, plan 2.1 / dialogue 2)

The baseline the owner reviewed segment by segment. Factually sound and never
explanatory: the key idea took a third of the episode and stated the mechanism
five times at the same depth, while the argument for *why* it works got eleven
words. Two of the causes were rules we had written ourselves -- a 35-word turn
limit with no listening-test evidence behind it, and a check that forbade any
two consecutive turns by one host. Together they made sustained explanation
impossible. Both were changed in phase 0; see `SPEC.md` section 4.

## Round 1 (plan 2.3 / dialogue 3)

First round after the owner's review was turned into prompts and checks.

**Better.** The derivation is in the script for the first time: four turns in
which Nora argues that the two errors must balance, *because* if one were
smaller you could shift budget from the larger to the smaller and lower the
total loss, and you keep shifting until neither can help. The three layers
behave as layers. Every segment ends on a line that earns the next one. A host
holding the floor for three turns reads as explanation, not as a monologue.

**Worse or still wrong.** Four findings, all of which turned out to come from
the plan rather than from the writer:

| What | Where it came from |
|---|---|
| Theo explained the fixed learning-rate schedule and then asked a naive question about it himself, twice | dialogue 3 let a host hold the floor and the model read that as licence everywhere |
| "all the extra compute went into the pan, not the batter" one segment before the cake analogy is introduced | a planned light moment reached forward to a later segment's image |
| the same host got both the setup and the question of a planned exchange | the moment was written onto one host |
| the exponent near one half, the paper's central figure, was in no `spoken_numbers` list and was said three times anyway | the plan did not treat a number the argument turns on as spoken |
| the cold open gave the result in its first sentence and then had to explain that the result was not the interesting part | "may spend one concrete, surprising fact" read as licence for the answer |
| 82 % of the planned words, 78 % in the build layer | the prompt gave a range and the model wrote to its floor |

Two new code checks came out of this round: `self_setup` (a host asking about
his own explanation; a question in a segment's last turn is the handover that
earns the next segment and is left alone) and `unplanned_number` (a figure
spoken that the plan's `spoken_numbers` does not name). `quantities_in()` tells
a figure from a count, so "three terms" and "two fitted numbers" are not
findings.

## Round 2 (plan 2.4 / dialogue 3.1)

**Form fixed, substance lost.** The budget went from 82 % to 93 %, the build
layer from 78 % to 98 %, the cold open now asks instead of answering, nothing
reaches forward to a later analogy, and `self_setup` reported nothing at all.

And the explanation got *worse than round 1's*. Round 1 derived the balance
point by the shifting argument; round 2 only asserts that "the optimum is where
those marginal changes cancel", then fills its budget with breadth: four turns
naming the three estimation methods, and a perturbation stated twice in
near-identical words, once at the end of the build layer and once in the stress
layer. 24 turns of 19 words, 16 of them Nora's, who ends up with 64 % of the
episode.

**The trap was ours.** The plan wrote a genuinely good toy calculation -- fix
the budget so N times D is one hundred, take the penalty as ten over the root
of each, then compare the balanced split against the two lopsided ones -- and
the script contained none of it. `spoken_numbers` said "these three and no
others", the example's numbers were not among them, so the writer kept the
conclusion and dropped the arithmetic. **The one part that teaches nothing is
the one part that survived.** A segment with a `mini_example` may now list up
to seven spoken numbers and the rule says the example's own numbers go in
`spoken_numbers` beside the paper's.

The recap at the top of the stress layer was a planned `interim_summary`, so
the writer was obeying the plan: an interim_summary now belongs where the
listener has lost the thread, never between two layers of one explanation.

**The general shape of this round:** a word target without a depth constraint
buys words, and the model bought breadth. Telling it to fill the budget and
telling it to derive are two different instructions, and only the first was
checkable.

## Round 3 (plan 2.5 / dialogue 3.2)

First attempt failed and cost three plan calls: the new validator rule demanded
more than three `spoken_numbers` wherever a segment carried a `mini_example`,
which is not the same thing as demanding the example's own numbers. The plan
had listed exactly the right ones -- "a hundred", "ten", "twenty" -- and was
rejected three times.

**The lesson, which the table at the top of `llm-notes.md` needs as a
qualifier:** a rule in code holds, but only an *exact* rule belongs in the
validator. Matching spelled-out numbers against digits is a guess, and a guess
in the validator fails the run and bills for every attempt. Guesses go in
`review.md`, where a wrong one costs a line the reader ignores.
