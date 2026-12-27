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

## A gotcha: the arc share is frozen per episode

`episode.json` holds the resolved profile, and `SPEC.md` is explicit that a
later change to `config/profiles.yaml` does not reach an episode that already
exists. So the key-idea share going from 35 % to 45 % **has not been tested**:
every round on `20261227-chinchilla-12ce` still plans against the 35 % it was
created with, and `review.md` compares it against that same 35 %. The change
takes effect on the next episode created, which will be BatchNorm or Attention
in 1.12. Do not hand-edit an existing `episode.json` to test it sooner; that is
the one thing the design is there to prevent.

The accidental benefit is that rounds 4 and later isolate the prompt changes
from the share change.

## The comprehension test

From round 3 on, each round's draft also goes to a test reader: technically
literate, has not seen the paper, reads the transcript once and is asked to
reconstruct the mechanism, restate the worked example, say why the old answer
was wrong, and name what was asserted without being explained. The instruction
that makes it worth anything is "where the transcript does not let you answer,
say so rather than filling the gap from your own knowledge".

It is the only part of the loop that measures the thing the owner actually
wants, and on round 3 it found what reading the draft myself did not.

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

## Round 3's comprehension test: the mechanism was never there

Round 3's worked example is good and I over-read it. The test reader followed
the arithmetic easily, could restate it from memory, and still could not say
why the two errors must balance -- because the script never says. It computes
three cases and then asserts the law: *"at fixed compute, the two reducible
errors must balance each other"*, with nothing before it that argues for it.

**Round 1 had the argument** -- if one error were smaller you could shift
budget from the larger to the smaller and lower the total loss, and you keep
shifting until neither can help. Round 3 replaced it with the example. Three
sampled points are a table, not a reason.

Two further observations worth keeping, both of which I had missed:

- **The toy proves its own claim and nobody looks.** At the balanced split the
  two error terms both came out ten -- equal, which *is* the claim -- and no
  host says so. The example computes the answer and walks past it.
- **The toy is rigged with the symmetry it means to demonstrate.** Its
  exponents are both exactly one, so balance is baked in by construction, and
  the script then asserts that the conclusion carries over to the real
  exponents "both near a third". Beating "all in on size" also means beating a
  model trained on *one token*, which is not undertrained but untrained, so the
  extremes it beats prove little about the real frontier.

Other findings, in the order they cost the listener most:

| Finding | Status |
|---|---|
| the fixed cosine schedule is the whole case against the old answer, asserted twice in different words and explained neither time | plan 2.7 |
| the cold open spends seventy billion and one point four trillion, which S5 then asks the listener to guess; Theo guesses wrong about a fact he was in the room for | `spent_prediction` |
| Nora asks a question in S2.6 and answers it herself in S2.7, with her catchphrase, which does not address the question | `self_setup` both directions, `pet_phrase` |
| Theo asks "Compared to what?" and answers it in the same breath | `pet_phrase` |
| "double the model, double the data" after "doubling both quadruples the cost" -- the rule as stated invites the wrong arithmetic | open |
| IsoFLOP, envelope, parametric fit, cosine schedule, "the frontier" as a noun -- named, never explained | plan 2.6 moved corroboration out of the key idea; the rest is open |
| S2.9 claims fixing the token count means "any change in loss could come from size alone, and you cannot separate the two effects" -- which is backwards, and points at the wrong defect | open |
| the model is never named; the episode's punchline is anonymous | open |
| four consecutive turns (S5.1 to S5.4) to ask one question | open |

Ratings: understanding the mechanism 4/10, wanted to keep listening 6/10, two
people thinking rather than one split in two 3/10.

**What this changes about how I review a draft.** I had read S3 and S4 closely,
found the example, and called the round a jump forward. S2 and S5 are much
worse than S3 and S4, and the defect in S3 is invisible if you already know the
argument -- which I did, so I supplied it myself while reading and credited the
script with it. A reader who cannot do that is the only instrument that catches
this.

## Round 4 (plan 2.6 / dialogue 3.2, still on the 35 % arc)

By the code checks and by my own reading, the best draft so far: the cold open
hooks without spending the reveal, `spent_prediction` and `self_setup` stay
silent, the IsoFLOP jargon is gone, the cosine-schedule criticism finally says
what was held fixed, and the toy runs a *second* budget so it shows the scaling
rather than only that balance beats the extremes.

Two new false positives it exposed, both mine, both fixed: `numbers_per_turn`
fired on the example's own arithmetic steps (one step of a worked example is
allowed five numbers, not two), and "zero point three four and zero point two
eight" is read by the number regex as a single token, because "and" can join
parts of one number, so a planned pair was reported as unplanned.

## Round 4's comprehension test: the takeaway sentence was false

I rated this round well. The test reader found two errors in the key-idea
segment that I had read past, and the first is serious.

**"At the optimum the two error terms balance" is false.** For a loss
`A/N^a + B/D^b` under `N·D = C`, the optimum satisfies `a·(size error) =
b·(data error)`, so the two terms come out in the ratio `b:a` and are equal
only when the exponents are. Checked numerically at the paper's own `a = 0.34,
b = 0.28`: the ratio is 0.824, which is `b/a`. What is equal at the optimum is
the gain from the last unit of compute spent on each side. **The episode's one
memorable sentence was wrong, and wrong in exactly the asymmetric case the next
segment spends four turns stress-testing.**

**"Now double the budget to forty thousand"** -- the budget had been ten
thousand. Four times, not double, said at the exact moment the square-root
scaling claim lands. I had verified that 4x compute to 2x each knob is
*consistent* and never checked the word attached to it.

Also: the toy uses one half for both exponents, so equal scaling is baked into
its setup; the payoff is "smaller than Gopher" and the script never says how
big Gopher is, so the climax compares against a number the listener was never
given; and the cold open and the prediction ask the same question five turns
apart, with the same host guessing wrong both times.

**What both comprehension tests have in common, and it is about me.** On round
3 I credited the script with an argument I supplied myself while reading. On
round 4 I checked the arithmetic for internal consistency and not against the
sentence describing it. Both times I rated the draft higher than it deserved,
and both times the error was of the same kind: I read as someone who already
knows the paper, which is the one reader the episode is not for. The test
reader is not a nice-to-have in this loop; it is the only instrument that
measures the thing the owner asked for.

## A guarantee worth knowing: prompts are read once per run

`prompting._load` is cached per process, so editing a prompt file while a round
is in flight cannot produce a script with two versions in it -- every call in
one run uses the file as it was when that prompt was first rendered. I nearly
recorded the opposite. Since the guarantee is invisible from the output, each
step now writes its prompt's version into the episode's `prompt_versions.json`.

## Round 5 (plan 2.7 / dialogue 3.3)

**Both explanatory gaps the comprehension tests found are closed.**

The exchange argument is in the script, and Theo names it as an argument:

> NORA: Because of the budget. Compute is proportional to the product of size
> and tokens. If the size error is the big one, shrink the model and spend the
> freed compute on tokens, and the loss falls.
> NORA: If the data error dominates, do the reverse. The only allocation where
> no reallocation helps is where the two reducible errors are exactly equal.
> THEO: So equality isn't assumed, it's forced by the budget.

And the cosine schedule finally says *why*: "the learning rate never finished
decaying, inflating the final loss of smaller, data-heavy models."

**Both came from plan 2.7 alone.** The dialogue rules of 3.3 and 3.4 were never
in the file: three of my string edits matched no anchor and changed only the
changelog, so for two rounds the prompts documented rules the model never saw.
`test_prompting.py` now checks that a named rule is inside the system section
rather than merely mentioned above it. The useful half of the accident is that
it shows the plan's key points carry more of the writing than the dialogue
prompt does.

New in round 5:

| Finding | Fix |
|---|---|
| "double the pan, double the batter" and "double the compute, double both" in one segment, both false where each side grows as the square root of compute | plan 2.9, dialogue 3.5: the sayable true version is "quadruple the compute, double both" |
| the key-idea segment opens with "Compared to what?" answered by "No, no, but listen." | checked in code: two stock phrases in consecutive turns |
| Nora invents a personal history: "I've underbaked real cakes by exactly this mistake" | dialogue 3.5: the hosts have the character cards and nothing else |
| the segment is titled "Why the Two Errors Must Balance", and the toy uses exponents of one, where that happens to be true | plan 2.8 reached the file only after this round |

**Still open after round 5:** the false equality claim is now structural -- it is
the segment's title and its derivation -- and plan 2.8 and dialogue 3.4, which
correct it, have not run. Round 6 is the first clean test of plan 2.9 and
dialogue 3.5 together, on an episode created after the 45 % arc change.

## Attention Is All You Need (plan 2.9 / dialogue 3.5, 45 % arc)

The first run on a second paper, and the first clean test of the current
prompts. Both changes took effect and are recorded in the episode's
`prompt_versions.json`; the key idea got 1010 of 2250 words, 44.9 %.

**Spend:** 8 calls, 156,703 in (73,728 cached), 94,066 out (78,538 reasoning),
13 minutes, plus 15 OCR pages.

**What held.** The cold open has no spoken numbers and ends on a question. The
architecture's own numbers -- six layers, dimension 512, 512 to 2048, eight
heads -- are in the key points and stayed out of `spoken_numbers`, and the
script duly said "the same fixed dimension" and "a wider inner dimension"
instead. The scaling by the square root of the key dimension is explained with
its actual reason (large dot products push the softmax into small gradients).
And plan 2.8's rule produced, on its first outing, exactly the sentence it was
written for:

> NORA: There it is: nine versus one. That gap is the constant path length
> claim standing in the arithmetic. **The toy compares path length only, not
> translation quality.**

**What broke, and Chinchilla could never have shown it.** The build layer came
out as a parts list. Eleven key points, eight of them architecture components in
the order the paper presents them -- encoder stack, query-key-value, the
scaling, multi-head, the decoder mask, the feed-forward block, residuals, layer
norm, positional encodings. Every one true; none of it an argument. The actual
claim (any two positions connect in constant path length) is stated at turn one
and not returned to until turn fourteen.

The cause is in the plan, as usual, and it is a gap in the prompt rather than a
slip: with a quantitative paper "derive the mechanism" has an obvious spine to
follow, and with a structural one it has none, so the parts list fills the
space. **plan 2.10: where the claim is structural, the derivation is still an
argument** -- what the old way costs, what breaks without the new part, what the
alternative would have to do instead. A component earns a key point only if the
claim fails without it.

Second, the plan put the mini example and the search-engine analogy at key
points nine and ten, so the picture that makes query, key and value mean
anything arrived fourteen turns after they were introduced. **plan 2.10: within
a segment, the image leads** -- the companion of the existing rule against
reaching forward to a later segment's image.

**The persistent one, now six rounds running.** "No, no, but listen." was the
*second turn of the episode*, answering a plain factual setup that contradicts
nothing. Every existing pet-phrase rule passed it: said once, by its owner, not
after her own turn, not self-answered, not beside another stock phrase. Code
cannot see whether a turn contradicts the one before it, but it can see whether
the episode means to argue in that segment at all, and the plan says the
disagreement belongs to S6. A disagreement marker outside the segment the plan
gives the disagreement to is now a finding, cold open included, since that is
where it went wrong.

Also fixed: `unspoken_baseline` reported "S1's hook compares against 2017,
three", which are a publication year and a turn count. It now looks at
`prediction` moments only and ignores years.

## Attention, plan 2.10: the prediction, written before the editor's result

Step 3's build layer (S4, 633 words against a 550 budget) is the best the
system has produced. Every component arrives because something breaks without
it rather than in the paper's order: "Then where does word order come from?
Without the chain it is a bag of words", and the positional encodings follow;
the same shape motivates the scaling, multi-head, and the payoff. The analogy
is turn 1, its break turn 3, and the worked example runs turns 9 to 14 with the
hosts alternating, the premise spoken, and a turn at the end pointing back at
what it showed.

Two things are wrong with it:

- **S4.19 and S4.20 are the surviving parts list**, two consecutive turns of
  pure recitation: encoder stack, multi-head, feed-forward, residuals, layer
  norm, decoder, masked self-attention, the encoder-attending sub-layer. No
  question motivates them and nothing in the text breaks without them. They are
  the one key point I flagged in the plan ("the full structure"), and it
  survived into the script as 56 words of dead weight.
- **S4.23 is "Compared to what?" again**, a bare two-word turn interrupting
  Nora mid-explanation, answered by a fragment that belonged in the turn
  before it. Seventh round running for that phrase.

At 115 % of budget the segment sits exactly at the editor's ceiling, so step 4
has to cut something. **The prediction: the right cut is S4.19 and S4.20 plus
the S4.23/S4.24 exchange. Cutting the worked example, or the derivation, while
keeping the recitation is the Phase 4 failure mode** -- it is what happened in
round 0, where the mechanism was cut to feed the recap. This is written down
before the result so that reading it afterwards is a test and not a
rationalisation.

## Attention, the full run through step 5: the result

Run `20261227-attention-3df4`, `resume --to-step 5`. Prompt versions as
recorded in `prompt_versions.json`: metadata 1, brief 2.1, plan 2.10,
dialogue 3.5, editor 1.1, factcheck 2.1. Nine segments, 2,273 words in the
final script. **This is the first complete script since round 0, and the first
time steps 4 and 5 ran against a plan 2.x script at all.**

### The prediction scored

The prediction written in the section above was half right, and the half it
got wrong is the more useful half.

**Right, and it is the result that matters.** The worked example survived the
editor *and* the fact check with its premise and arithmetic intact: dot
products eight and four, key dimension sixteen, divide by four, scaled scores
two and one, softmax about seventy-three and twenty-seven percent. The fact
check's own verdict on the stress layer's reuse of it reads

| Turn | Claim | Kind | Verdict | Basis |
|---|---|---|---|---|
| S5.4 | Toy premise: remove the scaling, raw dot products of sixteen and eight | example | **correct** | Premise stated in the script; example's own numbers, not the paper's |

which is factcheck 2.1's new rule firing on exactly the case that destroyed
round 0, where the fact check substituted the paper's fitted values into a toy
and made it unfollowable. Phase 4 can be called confirmed on this point.
Note that no finding came back `report_only`: the toy was judged correct
outright, which is a better outcome than being reported.

**Right, but smaller than it looks.** "Compared to what?" is gone from S4,
replaced by the specific "And per layer, against recurrence?". But the phrase
*class* survived: the `argues_in` check now reports `S9.10: 'Who would
actually use this on Monday?' is how Theo disagrees, but the disagreement is
planned for S7`. Seven rounds in, the habit moves rather than dies. The check
catches it wherever it lands, which is the point of putting it in code.

**Wrong, and instructive.** The parts list was not cut. The editor turned the
recitation into *Q&A recitation*:

```
S4.28 THEO: Okay, the whole model around that, then.
S4.29 NORA: The encoder is a stack of six identical layers, each with
            multi-head self-attention then a feed-forward network, all in a
            five-hundred-twelve-dimensional space, with residual connections
            and layer normalization around each sub-layer.
S4.30 THEO: And the decoder?
S4.31 NORA: Six layers too, adding masked self-attention...
```

Neither question is a question. **A list split across two speakers is still a
list**, and the `question_run` check did catch it -- it fires at exactly
`S4.30: Theo asks question after question (S4.30 onwards): an interview, not a
conversation`, and again at S5.6. So the gap is not that nothing detects the
pattern. The gap is that the detection arrives too late to matter: checks are
non-blocking by design and feed the *next* run's review, while the step that
created the pattern, the editor, has no rule against it and never sees the
finding. The same shape as the turn-length problem below.

### The regression nobody predicted: the editor chops turns

The editor took S4 from 26 turns / 633 words to **38 turns / 626 words**. It
cut seven words and added twelve turns. Mean turn length across S4 fell from
24 to 16 words, with Theo given turns of three, four, five and seven words.
Across the episode the consequence is measurable: `talk_share` reports **Nora
65 %, Theo 35 %**, outside the 50 +- 10 band, for the first time in any run.

The cause is a rule that exists in one prompt and not the other. `dialogue.md`
3.3 says a turn carrying a step of an argument needs forty words or more.
`editor.md` says nothing about turn length, so the editor optimises for
liveliness and chops. This is the project's standing lesson in its plainest
form yet: **a rule holds only where a code check enforces it, and a rule in
one prompt does not reach the step after it.**

### What the fact check found

86 claims in 84 turns: 82 correct, 1 misleading, 3 wrong. All four findings
were applied to the final script.

| Turn | Claim | Verdict |
|---|---|---|
| S1.3 | The model never reads in order | misleading: the decoder is auto-regressive; only the encoder is fully parallel |
| S3.1 | In every one of those systems attention sat alongside the recurrence, never instead of it | wrong: the paper says "in all but a few cases [27]" |
| S6.2 | A recurrent chain would need nine sequential steps to carry the signal from first word to last | wrong: the sentence the script quotes has eleven words |
| S7.1 | They report both quality and training compute for every competitor they cite, on both language pairs | wrong: ByteNet has no training cost and no EN-FR; Deep-Att has no EN-DE |

**Three of the four are the same failure: a universal quantifier the paper does
not support.** "Never", "every ... never", "every ... both". The hosts reach
for absolutes because they punch, and the paper almost always hedges. This is
one prompt rule away from being fixable and it is not yet written anywhere.

The fourth is different and worth its own note: **"nine sequential steps" came
from the plan.** It is in S6's `spoken_numbers`, so the error was introduced at
step 2 and propagated through step 3 and step 4 untouched. The fact check is
the only net that caught it. That is an argument for keeping step 5 even when
the script looks clean.

### Two check bugs this run exposed

Both in `unplanned_number` (`pipeline/checks.py`), both making the review
noisier than the script deserves:

1. **Years are flagged as spoken numbers.** S1 "twenty fourteen", S2 "twenty
   seventeen", S9 "twenty fourteen". `unspoken_baseline` in `review.py`
   already ignores years via `_is_year`; `unplanned_number` does not. Fix:
   use the same test.
2. **The exemption does not follow a reused example.** `worked` is built in
   `review.py` as the set of segments holding a `mini_example` *moment*. S4 has
   one, so S4 is exempt; S5 takes the same toy into the stress layer and is
   not, so "sixteen and eight" and "ninety-nine point nine percent" are
   reported as unplanned. Fix: a segment that speaks numbers belonging to
   another segment's `mini_example` inherits the exemption.

Note also that `mini_example` as a *field* is empty on all nine segments --
the example lives entirely in the moments. Any future rule that keys on the
field will silently never fire, which is how three prompt rules were lost
earlier in this log.

A third, lesser noise source: `repeated_fact` produced **14 findings**, the
largest being F13 across S4.12-S4.21 and S5.4-S5.7 -- which is the toy being
taught in the build layer and then stressed, exactly as designed. The check's
own message already says "unless this is the same idea taught in another
register", so it is reporting something it knows may be correct. The top of
`review.md` is now a wall of text. Worth a cap or a layer-aware exemption.

### The run crashed after the paid work, on a stale import

The run finished all five steps and then died in `_write_review` with
`ImportError: cannot import name 'as_number' from 'andsoforth.pipeline.checks'`.

Cause: `checks.py` was edited *while the run was in flight* (commit `ea7df49`,
adding `as_number`). `review.py` is imported lazily at the very end of `_run`,
so it was compiled from the new file on disk and asked for `as_number` from
the `checks` module already sitting in `sys.modules` from process start -- the
old one, without it.

**Nothing paid was lost**, because every step writes its output before the
next begins, and `_write_review` makes no API calls. Recovery was
`python -m andsoforth review <id>` in a fresh process.

The lesson is the code counterpart of the prompt-read-once guarantee recorded
earlier in this log: **prompts are safe to edit mid-run, module-level code is
not.** A lazily imported module compiled late against modules imported early is
the specific trap. If code must change during a long run, edit it and let the
run finish on the old objects, or expect to re-run the free tail.

### Spend

27 calls, 709,241 in (417,792 cached), 393,997 out (349,633 reasoning), 52 min
of call time, 15 OCR pages. Roughly $3, against the $2.60 estimated when the
run was approved. By step: metadata 1, brief 1, plan 2, dialogue 14, editor 1,
rewrite 7, factcheck 1.

### What to do next, in order

1. **Give the editor a turn-length floor, backed by a code check.** The rule
   belongs in `editor.md` *and* in `checks.py`, because the editor is the step
   that breaks it. The check should fire when a rewrite raises a segment's
   turn count without raising its word count.
2. **A rule against unsupported absolutes.** "Never", "every", "all", "no" as
   claims about the paper need the paper's own hedge. Three of four fact-check
   findings this run. Belongs in `dialogue.md` and in `plan.md`, since the plan
   is where "nine sequential steps" entered.
3. **Feed `question_run` to the editor.** The check already finds the
   S4.28-S4.31 pattern (it fired at S4.30 and S5.6); the editor just never
   sees it and has no rule against producing it. This is cheaper than a new
   rule: the finding exists, it needs a consumer. Worth checking generally
   which existing findings reach the editor and which only reach `review.md`.
4. Fix the two `unplanned_number` bugs and cap `repeated_fact`.
