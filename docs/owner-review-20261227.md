# Owner's review of the Chinchilla script (2026-12-27)

Episode `20261227-chinchilla-12ce`, the final script after step 5. Written down
while reading it segment by segment with the owner. This is the input for the
next editor and dialogue prompt versions; the engineering findings from the same
run are in `docs/llm-notes.md`.

## S1, cold open ("Bigger Is Better, Right?")

Verdict: not bad, but it must improve. It tells the listener the topic, which the
owner valued, and it gives nothing away. It does not make him **curious**: it
makes him aware of a question, which is not the same thing.

- **A concrete hint belongs in the cold open, even if the problem segment says it
  again.** The owner's decision, and it overrides the "each thing said once" rule
  for this one place: curiosity beats tidiness in the first twenty seconds. The
  surprising result is available and unused (a four times smaller model beat the
  biggest one), and naming it does not give away the **answer**, which is *why*
  it won.
- **A pet phrase needs something to bite on.** Theo's "Compared to what?" closes
  the cold open with no referent: S1.3 describes practice ("we scale the model up
  and keep the data roughly the same"), it makes no comparative claim, so the
  question has no object and the owner could not tell what Theo meant. The phrase
  is a challenge to a comparison; without one it is a verbal tic. It works as soon
  as a comparison exists: *"Compared to what, exactly? Same hardware, or same
  compute?"* after a claim that the smaller model won.
  The code check cannot catch this (it only enforces at most once per episode and
  only by its owner), so it belongs in the character cards and the dialogue and
  editor prompts: a pet phrase is used where it does work, never as decoration.
- The question is asked three times in four turns (S1.1, S1.2, S1.4) and S1.2
  restates S1.1 almost word for word, including "for a fixed budget" in both. In
  the tightest twenty seconds of the episode, one of the three does the work.

## S2, problem ("Two Knobs, One Budget")

- **The greeting is right as it is.** It reads like a podcast intro: show, both
  hosts, year, authors, institution, topic. Keep it.
- **The segment must not close on its own opening question.** S2.4 asks the
  research question, S2.13 restates it and S2.14 asks it again as the last line,
  after the cold open already asked it three times: six askings in about ninety
  seconds with no answer. A segment ends on something that pulls the listener
  into the next one.
- **A prediction needs air, and a tease instead of an answer.** Nora commits ("My
  gut says bigger model", S2.7) and Theo gives Kaplan's numbers in the very next
  turn, so the commitment is buried and nothing is revealed as wrong yet. The
  owner's wording: invite thinking, or say something interesting rather than
  answering directly, e.g. *"the paper hints it is rather different, more of a
  combination"*. The answer comes later, where it is worked out.
- **Second pet phrase without a referent** (after Theo's in S1): Nora's "No, no,
  but listen." prefaces S2.11, which then agrees with Theo's point and expands it.
  The owner: the point itself is fine, adding the phrase for the sake of it is not.
  Two of two pet phrases in this episode are decoration, so this is a pattern.

### Decided: what "lead" means (owner, 2026-12-27, may be revisited)

**Leading a segment means guiding the conversation towards the segment's aim, not
speaking the most words.** If the lead only steers at a few points and the result
is a good narrative, that is fine.

- The swapped feel (Theo giving the formal setup, Nora the naive gut answer) does
  **not** bother the owner: both hosts are scientists and may think alike; the
  character cards are not a cage.
- The `talk_share` finding on S2 (Theo leads but speaks 46 %) is **not critical**
  and must not become a hard rule.
- Consequence for the code: `checks.py` reads `lead` as 55 to 65 % of the words
  (margin 50 to 70). That encodes the wrong definition. Loosen it a long way or
  drop the per-segment part, keeping only the episode-level balance between the
  two hosts. SPEC section 4.2 ("leading host") should say what lead means.

## S3 to S5, the key idea: the central problem of this episode

**Three segments, one depth.** S3 states the mechanism, S4 states it again, S5
applies it to numbers. The idea is restated five times (S3.1, S3.7, S4.7 to S4.8,
S4.17 to S4.18, S5.7) and never once deepened. 788 words of key-idea budget went
on saying it once, cross-checking it, and listing consequences.

**The owner's priority, binding from now on:** the core explanation outranks
coverage. A missing or rushed *result* is acceptable; a core idea that is not
explained well is not. The whole point is that he understands the paper.

### What is wrong in detail

- **S3 is conclusion-first exposition.** Nine turns, strictly alternating, every
  turn an assertion, nobody confused, nobody asking "why does that follow?". The
  real argument (if either error dominates, moving budget to the starved knob
  lowers the total, so the optimum is the balance point) is **eleven words** in
  S3.7, arriving seventh of nine.
- **The analogy arrives last and is not load-bearing.** Baking is in S3.8 to S3.9,
  after seven turns of abstraction. Baking gives *starvation* (undercooked cake)
  but nothing about *margins*, which is the actual idea.
- **S4 is thirteen words per turn** (21 turns, 272 words): bullet points volleyed
  back and forth. S4.2 to S4.4 list three method results that S4.5 then summarises;
  by ear "zero point four nine and zero point five one" is noise. The prediction
  payoff ("So my gut from earlier was wrong", S4.6) gets one line and no reaction.
  The broken mini example takes eight of twenty-one turns.
- **S5 denies the biggest surprise its beat.** "Four times smaller than Gopher
  with four times the data" (S5.7) is the most compelling fact in the paper and
  neither host reacts. Side projections (S5.8 to S5.11) eat a third of the segment.
- **The plan allocated by topic, not by depth.** "Three terms in the loss", "Three
  methods, one answer", "Predictions for real budgets" are subject headings. None
  is "here is the part you did not believe the first time".

### Decided: how an explanation is built

**Depth means resolving a tension, not adding facts.** A second pass earns its
place only if it answers an objection the first pass provoked, makes an asserted
step feel necessary, or shows the idea under stress. S4 was "deeper" by the
topic reading (more methods, more precision) and taught nothing.

The key idea runs in three layers:

1. **Build** - the mechanism as a derivation, concrete before abstract, with an
   analogy that carries the argument rather than illustrating it, and its break
   placed on something that teaches (for Chinchilla: the budget is multiplicative,
   not additive, which is where the square-root scaling comes from). Numbers last,
   as confirmation, not as premises. The largest budget in the episode.
2. **Stress** - the objection. For Chinchilla: *"if it is that simple, how was the
   whole field wrong for two years?"* The answer (Kaplan's single fixed
   learning-rate schedule marked short runs down unfairly) is in the brief and was
   thrown away as half a sentence in S2.11. It explains the error, justifies the
   400 training runs, and makes the result feel earned.
   **Perturbing an equation belongs here:** what if the size exponent were much
   larger than the data exponent? Then bigger-is-better would have been right. It
   is wrong *only* because the measured exponents are close - which makes 0.34 and
   0.28 the most interesting numbers in the episode instead of trivia.
3. **Land** - the concrete payoff, with a beat on the surprise.

**Re-saying one idea in another register is explanation, not repetition.** The
`repeated_fact` check and "each thing said once" must not suppress it.

### Correction: the 35-word turn cap has no evidence behind it

`docs/tuning-log.md:466` lists it among the performance rules, and it is the only
rule there **without an R-number**: one-word sentences cite R04, numbers R05,
ellipses R01 to R03, spoken language R08 to R16. The 35-word line length cites
nothing. It was an assumption written next to findings, and it inherited their
authority.

It is also a rule about **spoken lines at step 6**, and its own wording says
"spread longer explanations over several lines **or** build in a reaction". It
became a cap on script *turns*, which is mechanically why S4 reads at thirteen
words a turn.

**Decision:** raise the script turn cap to about 70 words (`show.yaml`
`max_turn_words`) and let step 6 split a long turn into roughly 35-word spoken
lines by the same speaker. A host may hold the floor for two or three consecutive
turns during an explanation; nothing ever forbade it, and this script never does
it once. To be confirmed in milestone 2's listening test.

## Agreed procedure for improving the writing (2026-12-27)

Claude iterates on generated scripts and brings the owner a small number of
genuinely different approaches, rather than the owner reading every variant.

- **Scope: whole episodes, every part**, not only the key idea; driven by the
  findings in this file.
- **Cheap loop:** reuse the paid brief and plan, regenerate segments with step 3
  and 4 variants. About 40k in / 10k out per segment, so roughly ten variants per
  episode's worth of cost. Report the spend.
- **The comprehension test is a naive reader, not Claude.** Claude already knows
  these papers and cannot un-know them, so his satisfaction is not evidence. A
  fresh agent gets **only the script**, never the paper, prompted as a
  technically literate person who has not read it (the `curious` to
  `practitioner` listener), and answers the 1.11 comprehension questions.
- **Claude scores structure**, but not as box-ticking: coherence of the story
  across segments and whether the deepening deepens count alongside the
  checkable properties (analogy placement, numbers as confirmation, the surprise
  getting a reaction, the mechanism holding the largest budget).
- **Three papers from the start**, including the owner's solar-cell paper, where
  Claude's own knowledge is weakest and the prompts therefore have to do the work.
- **Out of the loop: tone, humour and the hosts' voices.** Iterating those against
  Claude's judgement converges on Claude's taste. They stay with the owner.
- **The real acceptance test** is the owner reading an episode and being able to
  explain the mechanism afterwards. Until then this optimises a proxy.

## S6, does it work ("Same Compute, Better Model")

A scoreboard read aloud: five benchmark pairs, twelve numbers in 230 words, and
the second number parade in a row after S5. The content of the segment is its
last line (S6.12: at identical compute the smaller model trained longer wins).

- **The best item is buried at position ten.** Forecasters expected the mid-2023
  state of the art to reach 63.4 % on MMLU; Chinchilla beat that in 2022. It
  converts a score into a span of time, and it is delivered flatly after five
  benchmark pairs with no reaction - the same failure as S5.7.
- **The scoreboard belongs in the show notes**, which SPEC already defines as a
  study sheet. A table of benchmark scores is useful there and useless by ear.
- **The planned light moment never materialised** and nothing checks it: light
  moments are validated in the plan, but no check asks whether they reached the
  script.
- **Two things work and should be kept:** S6.9's forward reference ("we will come
  back to that", and it does, in S7) is a real thread; and two fact-check
  corrections (S6.1, S6.7) landed invisibly, so corrections are not always
  destructive.

### Decided: answer the question first, in reporting segments only

**The episode withholds its answer; each segment answers its own question at
once.** The owner's framing, and it is the topic-sentence idea from expository
writing: state the point, then give the detail. S6 does the opposite, holding its
verdict to the final turn, so the listener meets six percentages without knowing
which matter. S2 breaks the same rule the other way, ending on the question it
opened with.

**The boundary matters, or the two rules fight each other:**

- **Reporting segments** (does it work, so what) open with the verdict, then work
  out nuances, with numbers as representatives.
- **Explaining segments** (the key idea) must not. A derivation needs the listener
  holding a question; announcing the conclusion first produces S3, where every
  turn is an assertion and nothing is earned. Build/stress/land applies there.

### Decided: which numbers a listener hears

A number earns its place if it licenses a conclusion the sentence without it
would not. This is the selection rule for the planned "numbers the listener
hears" field, which previously had a count but no criterion.

- "67.6 against 60" - fails: "it won clearly" carries the same information.
- "51 of 57 tasks" - earns it: that is breadth, and no adjective supplies it.
- "forecasters expected 63.4 % by mid-2023" - earns it: it converts a score into
  eighteen months of progress.

### Open: the result is announced twice

S5 closes the key idea on the payoff (Chinchilla won, four times smaller), so by
the time "does it work?" arrives the result is not news. Either the key idea ends
on the **prediction** (the frontier says Gopher should have been 70 billion) and
leaves the outcome open - Claude's preference, as it gives S6 a real question - or
S6 stops asking whether it won and asks how convincingly and where it did not.

## S7, does it work ("Corroboration and Caveats")

**The best segment in the episode, confirmed by the owner ("its good"). Protect
this pattern and replicate it.** Why it works: both hosts argue from the paper's
own evidence, neither folds after one turn, and it resolves into a **scoped**
agreement rather than a winner (the rule holds at practical budgets; how far past
Gopher's scale to trust the extrapolation stays open). That is what an honest
disagreement between two competent people looks like.

- **A character trait works when it has content.** "Here's where I brake" / "My
  brake stands" lands, where "Compared to what?" did not, because it is attached
  to a real objection. The traits are not the problem; firing them at nothing is.
- **The paper's best evidence is buried in S7.3.** They trained both candidates at
  a fixed budget: the 2.86B model their method predicted beat the 4.68B that
  Kaplan's exponents would have picked. That is a direct experimental refutation
  of the rival method - the claim actually in dispute - and it arrives as an
  answer to a passing question. **It should be the headline of "does it work?",
  with the benchmark table as supporting detail.**
- **The segment resolves and then adds a footnote.** S7.8 is the real ending (the
  scoped agreement); S7.9 bolts on an optimiser quirk, opening with "while we're
  listing caveats", which announces that the segment has become a list.
- **Humour is still thin** (second run with this finding). S7.9's "Late, but
  better" is the planned light moment; S6's never appeared. Banter is `playful`,
  which asks for two to four.

### Decided: how a segment ends

**A segment ends on the line that earns the next one.** SPEC has no rule about
segment endings, and every segment's weakest line is its last: S2 ends by
re-asking its own opening question, S6 ends with the verdict that should have
opened it, S7 ends after its real ending.

## S8, so what ("What Builders Should Do")

**The owner's verdict: the section is ok.** The points below are valid but not a
priority; do not redesign this segment. The real problem attached to S8 is the
budget it was given, which is the plan's doing, not the segment's.

- **It opens exactly right, and it is the only segment that does.** S8.1 asks "so
  what actually changes for someone building with a fixed budget?" and answers it
  in the same turn. Keep this as the model for reporting segments.
- It then runs four unrelated "so whats" in a row (frontier choice, serving cost,
  operational details, toxicity), which is a checklist rather than a point. The
  plan's goal field asked for exactly that list.
- Four of thirteen turns are recap (S8.3, S8.5, S8.7, S8.10). The callbacks are
  good craft in themselves, but a segment largely built from them goes nowhere new.
- S8.12 recites toxicity means by ear (0.087 against 0.081) one turn after the
  fact check had made S8.11 say "negligible differences". Fails the number rule.
- **The budget inversion, in one line:** this segment got 370 words and is largely
  recap and side detail; the mechanism got 236. Plan budgets were 382 and 260.

## S9, wrap-up ("And So On, and So Forth")

**What works:** the cold-open callback is explicit and closes the loop (S9.1); the
sign-off is worked into the sentence rather than bolted on, with Nora taking it as
the plan specified; and the baking analogy's reprise in S9.2 ("the field has been
baking huge pans with too little batter") is **better than its debut** in S3.8.
That is evidence for moving the analogy earlier: the image works as shorthand once
the idea is held, which is exactly why it should precede the abstraction.

- **The rule is stated five times in seven turns** (S9.1, S9.2, S9.3, S9.4, S9.7),
  and the caveats twice back to back (S9.5 lists the three open edges, S9.6
  restates the same three compressed). A wrap-up says the one thing once, in fresh
  words. **S9.3 does that well**; everything around it is the loop.
- **Evidence that plan 2.2's 25-word cap will work.** The plan's own 38-word
  `one_thing_to_remember` appears nowhere in the script - it could not - and what
  S9.3 invented instead is tighter and better: *"as compute grows, grow parameters
  and tokens at the same rate, because today's giants are oversized for the roughly
  three hundred billion tokens they saw."* 26 words. The script independently
  produced the version the cap will now force.
- **Nothing makes the listener keep thinking.** SPEC asks the wrap-up "what
  stays?", and what stays is a rule heard eight times. The open edges are named but
  framed defensively as limitations, when "does this hold past Gopher's scale?" is
  a live research question. Framed as something to watch, it would send the
  listener off curious rather than merely informed.
