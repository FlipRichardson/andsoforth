# LLM notes (Mistral, script steps 0 to 5)

Findings from real calls. Newest first.

**The lesson across all runs so far: a rule in code holds, a rule in prose drifts.** Every hard rule checked in code (arc order, required moments and their place, fact IDs from the brief, the length windows, the catchphrase exactly once) has held in every run. Every rule stated only as prose in a prompt has been ignored sooner or later: "about three numbers per segment" four times out of four, "each argument in one place only" in three runs, and the one thing to remember came back as a 38-word summary because a prose sentence in a field description was its only instruction. When a prompt rule matters, give it a schema field and a check; prose is for taste, not for limits.

**The qualifier, from round 3 of the iteration loop (`docs/iteration-log.md`):** only an *exact* rule belongs in the validator. A heuristic there fails the run and bills for every retry - round 3 lost three plan calls to a rule that guessed at whether a worked example's numbers were listed. Guesses belong in `review.md`, where a wrong one costs a line the reader ignores.

## 2026-12-27: Chinchilla rebuilt on Linux, steps 0 to 5

First run on the owner's Linux laptop, and the first run of **editor 1.1**. The Windows machine kept the earlier episode, so this is a fresh `20261227-chinchilla-12ce`, not a resume. Prompts: metadata 1, brief 2.1, plan 2.1, dialogue 2, editor 1.1, factcheck 2.

**Run:** 22 calls, 880,240 tokens in (563,200 cached), 312,289 out (275,335 reasoning), 36 minutes of call time, plus 36 OCR pages (about $0.14). Finished through step 5 as `finished`. Per step, from the new `status` report:

| Step | Calls | In (cached) | Out (reasoning) | Time |
|---|---|---|---|---|
| metadata | 1 | 2,529 (0) | 1,985 (1,754) | 13 s |
| brief | 1 | 32,100 (0) | 10,522 (3,239) | 76 s |
| plan | 1 | 11,056 (0) | 18,446 (13,942) | 3 min |
| dialogue | 9 | 357,017 (271,872) | 87,617 (82,183) | 10 min |
| editor notes | 1 | 43,778 (0) | 19,439 (15,260) | 154 s |
| rewrite | 8 | 396,201 (291,328) | 107,468 (102,073) | 12 min |
| fact check | 1 | 37,559 (0) | 66,812 (56,884) | 8 min |

**Two cost facts.** Reasoning is **88 % of all output tokens** (275,335 of 312,289), which settles the open point: it is the cost driver, and the plan step is the worst offender (13,942 of 18,446). The **cache worked far better than on Windows**: 76 % of the dialogue input and 74 % of the rewrite input were cached, where the 2026-12-14 run got no hits on the notes call and the first two rewrites. The warm-up still costs: every step that makes a single call (metadata, brief, plan, notes, fact check) got **zero** cache hits, so the shared prefix is only paid off by steps that loop over segments.

**Step 0 and 1.** OCR of the 36-page PDF and the metadata call behaved exactly as on Windows. Brief 2.1: **40 facts, 8 key results** (the 2026-12-14 run gave 40 and 9), in 76 s.

**Step 2, plan 2.1: nine segments this time, against seven before.** Title *The Equal Scaling Rule*, cold open type *Theo's skepticism*, sign-off Nora, 2,251 words for a target of 2,250. The arc put three segments in the key idea (S3, S4, S5) and two in "does it work?" (S6, S7). Nine is the hard maximum (arc parts plus three), so the plan took every segment it was allowed. The consequence is small segments: six of the nine have budgets of 225 to 264 words, barely above the 150-word floor, which makes choppy chapters and leaves little room to work an idea out.

**Three problems in the plan, two of them already known:**

1. **Numbers per segment are still ignored** (third run in a row). S2 has 13 numbers in its key points, S6 has 12, S8 has 7, S4 and S7 have 5 each. Plan 2.1's prose rule "about three numbers per segment at most" has now failed on every run it has had, with the numbers simply moved around between runs (plan 2.1 on 2026-12-14: S5 had 20, S6 had 11). The prose rule does not work. The open design point stands and should be built: give the plan a **separate field for the numbers the listener actually hears**, and check it in code, instead of asking for restraint in prose.

2. **S8 ("so what?") is a dumping ground.** It is the one oversized segment (382 words) and it reuses F3, F5, F6, F10 and F28, every one of them already placed in an earlier segment — which is where all five repeated-fact flags come from. Its four key points restate the allocation rule (S4's job), restate "four times smaller than Gopher" (S5's job), and then add data-mixture trivia (Wikipedia seen about 3.4 times, GitHub 0.13) and the toxicity caveat. The plan prompt's "each argument or limitation in one place only" is being read as applying to arguments but not to the closing segment. The repetition pattern differs from the 2026-12-14 run, where the main rule was spread over S3, S4, S6 and S7; here it is concentrated in one segment, which is easier for the editor to fix but just as wrong in the plan.

3. **S5 has no planned moment at all** (264 words), and its three key points are nothing but model sizes and token counts (40 to 70 billion, 70 billion on 1.4 trillion, 280 billion). A dry stretch in the middle of the key idea, flagged by the plan check.

**New finding: the one thing to remember is not one sentence.** Plan 2.1 produced 38 words in three clauses joined by an em dash: *"When you get more training compute, grow the model and the training data at the same rate — today's biggest models are under-trained, and a smaller model trained on much more data with the same budget performs better."* The prompt asks for "the key message in one sentence, in the hosts' own words", and `review.md` asks the owner whether a listener could repeat it; this one cannot be repeated, and it bundles three claims, so "say it in its four planned places only" cannot be checked against it meaningfully either. It also contains an **em dash**, which the script checks ban — the dialogue step has to rephrase it rather than quote it. The field needs a word cap and the same no-dash rule as the script, both checkable in code.


**Step 3, dialogue 2: the length shortfall is much smaller.** 2,039 words for a plan of 2,251 (**91 %**, against 82 % on 2026-12-14), every segment inside the 70 to 130 % window, no length retry. The likely reason is the nine smaller segments: a 225-word budget is easier to fill than a 790-word one. Per-segment: S1 70/68, S2 256/338, S3 276/260, S4 242/264, S5 271/264, S6 209/225, S7 223/225, S8 274/382, S9 218/225.

**Step 4, editor 1.1 (first real run): it hits length and it keeps.** 2,225 words for 2,251 (**99 %**), every segment inside 90 to 115 %, **no length retry at all** (v1 needed one on S5). For the first time a segment was **kept as drafted**: S1, the cold open, at 70 words for a 68-word budget. Eight of nine were rewritten. The editor both adds and cuts: S2 256 to 317, S8 274 to 369, but S3 276 to 236. So the `keep` path and the tighter length range both work on real data.

**Step 5, fact check 2: 92 claims in 87 turns, 7 findings** (4 wrong, 2 imprecise, 1 unsupported), against 5 findings on 2026-12-14. Three of them are the same mini example, and they are the story of this run (below). The other four are good catches:
- **S5.5 (unsupported), an invented cause again.** "The authors picked the top of the predicted range *to be conservative*" — Section 4 page 9 gives "dataset and computational efficiency considerations". The editor invented a reason for a choice, exactly as it invented "because each one matches the learning-rate cycle" on 2026-12-14. **This is now a pattern, not an accident: the editor supplies missing *why* by making one up.** The editor prompt forbids claims the paper does not make; it needs a rule aimed specifically at causes and motives.
- **S6.1 (imprecise), "changed only the split".** Section 4.1 lists AdamW instead of Adam, a different tokenizer and a different MassiveText mixture. The same "one cause presented as the only one" shape.
- **S6.7 (wrong), abstract against table.** Gopher's closed-book Natural Questions score given as 21 %, which is the prose figure on page 13; Table 9 says 24.5 %. An explicit target of factcheck 2, caught.
- **S8.11 (imprecise), "statistically indistinguishable"** for toxicity, where the paper reports only means and percentiles and calls the difference negligible, with no test.

### The mini example: the fact check was right and the correction made it worse

This is the most important finding of the run, and it is new.

The plan asked for a toy example with round numbers: *"suppose loss = 1 + 100/sqrt(N) + 100/sqrt(D) and compute is fixed at 6ND = 6,000,000. Balanced N = D = 1000 gives about 7.3; N = 4000, D = 250 gives about 8.9."* Checkable by ear, and it compares like with like, which was the fix the 2026-12-15 run asked for.

**The editor dropped the premise.** The script says only "Let me check that with toy arithmetic. Fix the compute bill so size times tokens equals one million" (S4.9) and then states the results: a loss near seven, about nine, near one hundred. The toy loss function itself is never spoken, so the numbers stand with no stated basis.

**The fact check therefore read them as claims about the paper**, evaluated them against the real fitted loss (Appendix D.2, Eq. 10: L = 1.69 + 406.4/N^0.34 + 410.7/D^0.28) and corrected all three turns:

| Turn | Before | After |
|---|---|---|
| S4.11 | a loss near seven | a loss near one hundred |
| S4.13 | about nine | about one hundred thirteen |
| S4.15 | near one hundred | near four hundred sixteen |

Each correction is arithmetically right and each one is useless to a listener. The script now claims a thousand-parameter model on a thousand tokens has a loss near one hundred: true of the paper's fitted curve far outside the range it was fitted on, and meaningless as a "round numbers you can check by ear" moment. The ordering still holds (balanced beats unbalanced), so the point survives, but the numbers no longer teach anything and nobody can check them by ear.

**The lesson is not that the fact check misbehaved** — given a bare number with no premise, flagging it is correct, and the audit's arithmetic is sound. Two changes follow:
1. **The script must state the premise of a toy example out loud** ("say we had a toy loss of one plus a hundred over the square root of each"). The plan already contains the formula; the editor compressed it away. A rule for the editor: a worked example keeps its premise in the script, or it is not a worked example.
2. **The fact check needs a verdict for "a toy example whose premise is missing"** that says *state the premise*, instead of substituting the paper's numbers into a toy frame. Its correction can only rewrite one turn, so it cannot add a premise two turns earlier, and it chose the only move available to it.

This is the third run in a row where the mini example is the weakest moment in the episode (v1: beat a straw man; v2: ignored the all-data option; now: premise dropped, then "corrected" into nonsense). It is also the second time a fact-check correction has damaged a planned moment, which is the failure mode the 1.11 questions were built to surface, and they do: the question for the mini example names S4.11, S4.13 and S4.15 as rewritten by the fact check.

### Remaining code checks on the final script

`repeated_fact` **8**, `numbers` **7 segments over the limit** (S4 has 16 numbers in 272 words, S6 12 in 230), `turn_length` 3, `numbers_per_turn` 1, `talk_share` 2 (S2 and S6: Theo leads but speaks 46 % and 44 %).

The number density did **not** improve through the editor, which answers the open design point's condition ("if the editor cannot thin them out"): **it cannot**. The plan put 13 numbers in S2's key points and 12 in S6's, and the script carries 9 and 12. The next step is the separate plan field for the numbers the listener hears, checked in code.

The `repeated_fact` count went up (8, was 12 before the editor on the last run but on a 7-segment script). Note that two of the eight are an artefact worth fixing: F19 and F18 are listed as repeated because the mini example's turns (S4.11 to S4.18) all carry them, which is one moment, not a repetition across segments.

## 2026-12-15: fact check v2 on the edited Chinchilla script (step 5 only)

**Run:** 1 call, 38,592 tokens in (38,400 cached: the stopped attempts had reached Mistral, which confirms they were billed), 62,379 out (51,215 reasoning), 457 s. Above the old 300 s timeout, as suspected.

**Audit:** 105 claims in 105 turns (every turn, not only the 82 with fact IDs): 100 correct, 4 misleading, 1 unsupported. The evidence column is specific (section, table, page, and the arithmetic worked out).

**Findings (5), all applied:**
- S3.21, the mini example: computed with the paper's fitted loss (A 3.151, B 2.991, all-on-data 2.885, constrained optimum about 0.34 billion parameters on 11.8 billion tokens, 2.823). Exactly the straw-man problem v1 missed. The correction is true but weakens the story ("from this under-trained start, putting all four times into data wins even more"): the example itself needs a better start, which is the editor's job (v1.1 rule).
- S4.13 and S4.19, "at every budget": misleading against the curvature caveat (Section 3.4, Appendix E). Both corrected with the caveat.
- S4.17: "once you exhaust fresh text, more tokens stop helping; that is why the authors only claim this below one epoch" is unsupported (the paper only states the scope). Valid, and new to me. The correction removes the analogy's break, a planned moment.
- S6.14: "every new giant" on 300 billion tokens; the paper says "most" (LaMDA used 168 billion). Correct, if pedantic.

**Not flagged:** S4.11 ("all three methods agree because each one matches the learning-rate cycle"). The audit cites each link in the paper (schedule matched in Approaches 1 and 2, Kaplan's fixed schedule a contributing cause). "Agree because" is a stretch, but defensible; a judgment call, not a clear miss.

**Lessons:** the structured audit turned a clean bill (v1: 0 findings) into a precise check (3 of the 4 problems I had flagged plus 2 valid ones I had not). A correction can only patch a turn: where a planned moment is wrong at its root (the example's start, the analogy's break), the fact is corrected but the moment suffers. Those must be right in the editor.

## 2026-12-15: timeouts were retried and paid again

The first run of fact check v2 hung for 12 minutes and was stopped by hand. Cause: the client's timeout was 300 s and every transport error, read timeouts included, was retried up to six times. Fact check v1 already took 279 s; v2 writes a full audit, so each attempt ran into the timeout and was sent again. Mistral most likely bills each attempt (the request arrived and was being generated). Nothing was logged, because the call log is written only when an answer arrives, so the exact cost is unknown: probably two or three attempts of about 34,000 tokens in, plus whatever was generated. **Fix:** a read or write timeout and a dropped connection are no longer retried (only failures before the request reaches Mistral are), and `llm.timeout_s` is 1,200 s. Run long steps with `python -u` so the log shows progress.

## 2026-12-14: editor v1 and fact check v1 on Chinchilla (steps 4 and 5)

**Run:** 10 calls, no validation error. Notes 42,664 in / 15,519 out (151 s); 7 rewrites plus 1 length retry (S5: 21,451 out, then 14,179) 382,066 in / 95,566 out; fact check 37,297 in / 31,787 out (279 s). Total 462,027 in (281,088 cached), 142,872 out (132,349 reasoning), about 21 minutes. Input was above the estimate: the notes call and the first two rewrites got **no cache hits** although they share a 40,000-token prefix (the same in step 3: S1 and S2 uncached, cached from S3 on). Mistral's cache seems to need a warm-up of a call or two.

**Notes (pass 1):** good. The diagnosis matched the critical reading almost point for point: repetition with places (rule in four segments, Kaplan twice, 300 billion tokens four times), the quiz runs in S5/S6, the filler lines, the missing "why" in S3, the defused prediction, five segments under budget. All seven segments marked "rewrite". One error: it called the all-size option "the best alternative" for the mini example (it is the worst of the three).

**Rewrite (pass 2), better than the draft:**
- Length 2,193 words for 2,253 (97 %, 14.6 minutes; draft 82 %). Every segment within 90 to 115 % (S5 after one retry).
- The "why" is there: at the optimum an extra parameter and an extra token buy the same loss reduction; with similar fitted exponents both optimal exponents come out near one half (S3.9, S4.5, S4.9).
- The prediction lands: Theo commits ("I would go all in on the bigger model. Parameters always win.") before the arithmetic.
- Kaplan's schedule is explained once (S2) and referred back to in S4.1 ("that fixed-schedule flaw we covered"). The 300-billion habit no longer repeated.
- The disagreement in S5 is argued over several turns on both sides, with the paper's own limitation; the "old mistake" logic error is gone; S6 adds useful ratios (seven and seventeen times Gopher's compute, both correct).
- Code checks: 1 long turn, 1 turn with three numbers, 4 segments with dense numbers (S3: 23 in 381 words), 1 talk-share finding (S7, Nora 72 %).

**Rewrite, still wrong or weak:**
- **New errors made by the editor:** S4.11 "all three of their methods agree because each one matches the learning-rate cycle to the actual token count" (an invented cause); S4.13 and S4.19 "the equal split is the optimum at every budget" (an overclaim against the curvature caveat said in S5; the editor prompt forbids exactly this).
- **The mini example still ignores the all-data option** (1B on 4B tokens wins by more than B), and "doubling data beats doubling size" does not describe A against B.
- **The rule is still said too often:** S3.9, S4.10, S4.13, S4.19 to S4.20, S6.15, S7.9; "double the brain, double the books" twice. The repeated_fact check still lists 12 facts.
- **S6 is still half a quiz:** Nora asks seven questions in a row, Theo answers each.
- Smaller: a formula read in words (S4.9, "the data exponent over their sum"); "Monday" three times (S2.14, S5.17, S6.1); S3.6 Theo's halving question is left unanswered; BIG-bench called "closed-book tasks" (S5.4); little humour for banter `playful`.

**Fact check v1 failed:** 0 findings after 31,524 reasoning tokens, although three of its explicit targets occur (the invented cause in S4.11, "at every budget", the example without the best alternative). Its method check even praises the explanation. Likely causes: "An empty list of findings is a good result" invites a clean bill; a free-form list lets the model stop after a general impression instead of going through the claims.

**Lessons:**
1. The two-pass editor works: notes are specific and right, and the rewrite follows them (length, why, prediction, reference back). It is the biggest quality step so far.
2. A rewrite introduces new errors, as expected; the fact check must catch them, and v1 does not. It needs a structured audit: list every claim about the method, every generalisation and every example with a verdict, then the findings.
3. Repetition of the core rule needs a sharper rule in the editor: say it in the planned places only (hint, worked out, interim summary, wrap-up), nowhere else.

## 2026-12-14: Chinchilla from step 1, brief 2.1, plan 2.1, dialogue v2

**Run:** 9 calls, none rejected, no retry. Input 317,886 tokens (191,488 cached), output 97,788 (81,432 reasoning). Brief 32,100 / 12,145 (116 s); plan 11,953 / 13,308 (126 s); dialogue 7 calls 273,833 / 72,335 (616 s in total). The previous outputs are in `compare_v2/` in the episode folder.

**Brief 2.1:** 40 facts, 9 key results. The exceptions are now facts: F19 "51 of 57 MMLU tasks, same on 2, worse on 4" (with their names), F21 "worse on only 4 of 62 BIG-bench tasks". Table 3 numbers right (175B: 3.7 trillion tokens, 3.85 × 10^24 FLOPs; dialogue v1 had said 4.2 trillion).

**Plan 2.1:** 7 segments (was 8), budgets exact (2,253 for 2,250). No "won on everything": the cold open says "nearly every benchmark", S5 says "fifty-one of the fifty-seven". The mini example now compares like with like (1B/1B, then 4× compute as 4B/1B or 2B/2B). Checked with the paper's fit (F11): A 3.151, B 2.991, so B wins as claimed. **But** putting all the extra compute into data (1B/4B) gives 2.885 and wins by more, because the start is 1 token per parameter, far below the optimum of about 20. A listener who asks "why not all on data?" is right. The example must start near the optimum, or compare against the best split. Still ignored: about three numbers per segment (S5 has 20 in its key points, S6 has 11). The plan places the same material twice: Kaplan's fixed schedule (F4, F9, F29) in S2 and S4, the curvature (F36) in S5 and S7. The plan check counts a fact only from three segments on, so neither was flagged.

**Dialogue v2, what improved** (code-check findings 7 instead of 55):

| Check | v1 | v2 |
|---|---|---|
| numbers_per_turn | 22 | 3 |
| same_speaker | 8 | 0 |
| digits | 5 | 0 |
| turn_length | 4 | 1 |
| one_word_start | 4 | 2 ("Exactly.") |
| pet_phrase, greeting | 3, 1 | 0, 0 |

No formulas read aloud, no plan labels spoken, no "our prediction". The greeting is right (show, hosts, paper by ear with first author, year and lab). The sign-off is worked into the last sentence.

**Dialogue v2, what is worse or still wrong:**
- **Short:** 1,858 words for 2,253 (82 %, about 12.4 minutes). Every segment is under budget (S4 72 %, S6 74 %, S3 80 %) but above the 70 % retry threshold. v1 was on length. The "say each thing once" and "notes, not text" rules seem to make the writer stop early.
- **Repetition across segments is worse, not better:** Kaplan's fixed schedule is explained in S2 and again almost word for word in S4. The equal-scaling rule ("double the parameters, double the tokens") is said eight times (S3 twice, S4 twice, S5, S6 twice, S7). The curvature comes three times (S5 twice, S7), "only two runs at scale" three times in S5, toxicity in S5 and S7. "Say each thing once" works within a segment; each call sees the dialogue so far but does not hold back.
- **Quiz pattern:** S5 and S6 are interviews: "And Gopher's average?", "How many individual tasks did it win?", "What about BIG-bench?"; "What total compute budget does that optimal setup require for the full training run?". The other host feeds questions again, now as short prompts for numbers.
- **The "why" got weaker:** v1 said why equal scaling comes out (two error terms with similar exponents, compute is their product). v2 says "exponents near zero point five emerge" and Theo's follow-up (S3.16) is muddled ("the model error shrinks slower because you only spent half the budget on size").
- **A logic error:** S3.4 Theo: "If you double the model, you must halve the tokens to stay on budget?" S3.5 Nora: "That is the old mistake." The halving is correct arithmetic at fixed compute, not a mistake.
- **Overclaim:** S6.7 "The scaling is strictly proportional ... at every budget level", two turns after the curvature caveat.
- **The prediction is defused:** Nora asks, Theo answers with the other option as a question, and there is no gut answer and no reveal. In v1 Theo said "Bigger wins" and was wrong, which worked.
- **Analogy:** the fuel analogy (engine size, distance) is good, and it could carry the instructive point (a bigger engine burns more fuel per mile, so compute is a product), but the script does not say it. The break ("the road runs out": repeated data, less than one epoch) is a real limit of the paper, not of the mechanism.
- **Stilted filler:** "very clear indeed", "a small relief indeed", "does it not?", "Still sounds wild every time you say it out loud"; Theo's "who would actually use this on Monday?" in the problem segment, answered by himself. Little humour for banter `playful`: three light moments, none funny.

**Lessons:**
1. Prompt v2 fixed what the code checks see (per-turn numbers, speakers, digits, greeting, labels). The rest now is about the episode as a whole (repetition across segments, quiz pattern, length), which one segment call cannot see. That is the editor's job, and the editor must see the whole script.
2. Repetition starts in the plan: the plan check should flag a fact used in **two** body segments, not three, and a dialogue check can flag the same fact ID in two non-adjacent body segments.
3. The length shortfall is systematic. Either raise the writer's target (ask for 100 to 110 % of the budget) or let the editor add. The editor's deletions will make it shorter still.
4. The fact check (step 5) has concrete cases again: the "old mistake" logic error, "strictly proportional", and the mini example's missing third option.

## 2026-12-13: first dialogue (step 3) on Chinchilla, prompt v1, plan v2

**Run:** 8 calls, one per segment, none rejected, no length retry. 2,234 words for a plan of 2,273; every segment within 70 to 130 %. Input 324,493 tokens, of which 276,368 cached (prompt caching works from the second call on: 38,400 to 40,448 cached tokens per call). Output 87,190 tokens, of which 81,249 reasoning. Reasoning is the cost driver: 17,185 and 18,683 reasoning tokens for the two hardest segments (about 400 words of dialogue each), 4,000 to 10,000 for the others. 30 to 157 s per call, about 11 minutes in total.

**Right:** structure and length follow the plan exactly; sign-off correct; the detailed numbers are correct (4.2 and 6.8 trillion tokens, 10^26 FLOPs, C4 0.50/0.50, GitHub 0.53/0.47); MMLU correctly "fifty-seven tasks"; the practical segment (S7) and the limitations (S6) are clear. **The mini example was repaired:** the plan's budget error (two splits with different budgets) is gone; both splits now cost 3,600 and the error values are right.

**Wrong:** it is a recital, not a conversation.
- **Numbers:** S4 has 28 numbers in 321 words, S5 31 in 285 (all exponents of all three approaches and of C4 and GitHub, benchmark after benchmark). The writer treated the plan's key points as text to say.
- **Formulas read aloud:** "E plus A over N to the alpha plus B over D to the beta", "a is beta over alpha plus beta".
- **Plan labels spoken:** "walk me through the mini example", "so the rule, worked out".
- **Roles:** the other host mostly feeds questions ("Where does that analogy break down? In what specific way?"); Nora uses Theo's "Heh". The same host speaks twice in a row eight times (long thoughts split into two turns instead of an exchange).
- **Facts:** "wins uniformly", "on everything", "wins everywhere" (from plan v2, made before the 2.1 rule); "because GPT-3 did" (not in the paper); "it is the schedule, that is why Kaplan got 0.73" (the paper gives two reasons); "confirmed our prediction" (the hosts claim the paper's work).
- **Repetition:** "four times smaller, four times the data" six times; the prediction is set up three times before it is asked.
- **Greeting** broken ("Nora and me, Theo."): the prompt forbade the catchphrase anywhere but the end, and the show's name is the same words. Fixed in the prompt and the checks.

**Checks:** the code checks found the number overload, the same-speaker turns, the broken greeting, four "So."-type starts ("Heh.", "Fair.", "Exactly.") and four over-long turns. False positives fixed: "compared to what they could have been" is not the pet phrase "Compared to what?"; "GPT-3" and "C4" are names, not digits.

**Prompt v2 for the dialogue** targets the causes: key points are notes, not text; never say the plan's labels; at most two numbers per turn and about one per fifty words; no formulas aloud; the other host is a second expert, at most half questions; never the same host twice in a row; say each thing once; "they found", never "our"; causes only as the paper gives them; habits belong to their owner.

## 2026-12-13: brief and plan on Chinchilla, prompts v2 (after a critical review of v1)

**v1 problems found by reading the outputs against the paper** (not by any check): the abstract's practical consequence (cheaper fine-tuning and inference) was missing; MMLU explained as "57 questions" (it is 57 tasks); a 7.6-point difference called "7.6 %"; the kitchen analogy broke at a superficial point ("data can be reused") instead of the instructive one (compute is 6·N·D, so a bigger model makes every token dearer); a "compound interest" analogy with the wrong mathematics; the plan walked the paper's three approaches one segment each, had a segment with about twelve numbers and one with architecture details, gave toxicity its own segment, repeated the limitations twice, and planned a joke that is false (the model saw Wikipedia 3.4 times, not "each token once").

**What changed:** prompts v2 (see their headers), two hard plan rules in code (at most arc parts + 3 segments, at least 150 words per segment outside the cold open), and `review.md` v2 with computed checks. Rendering v2 of `review.md` on the v1 outputs flagged the number overload (S9: 13 numbers) and an unused key result without any LLM.

**v2 run** (brief 32,042 in / 14,536 out of which 6,633 reasoning, 115 s; plan 11,608 / 17,547 (12,646 reasoning), rejected for 5 light moments instead of 2 to 4, retry 16,570 / 5,601, valid):

| | v1 | v2 |
|---|---|---|
| Facts / key results | 73 / 7 | 47 / 10 |
| Segments | 13 (several about a minute) | 8 |
| Key results unused in the plan | 1 | 0 |
| Practical consequence | missing | a fact (F25) and in the one thing to remember |
| "Why it works" | restates the result | the mechanism: two error terms with similar exponents, compute is their product, so the optimum balances them; plus the schedule detail behind Kaplan's different answer |
| Prediction | "guess the exponents" | "same compute, a model four times smaller on four times the data: win or lose?" |
| Limitations | in two segments | in one (S6), toxicity is one sentence |
| Percentage points | "7.6 %" | "7.6 percentage points" |

**Still wrong or weak in v2:**
- **Mini example arithmetic is wrong:** "6ND = 600" with N=100, D=1 (N·D = 100) against N=25, D=24 (N·D = 600, six times the budget). Balance still wins with a fair split (N = D = 10: about 393 against 483), but the example as planned does not show it, and exponents like 0.34 cannot be followed by ear. Prompt v2.1: compare like with like, head arithmetic, work it out in the description.
- **"Won on everything"** (light moment) and "wins uniformly" (S5) take over the abstract's "uniformly"; the paper's own results show losses on 4 of 57 MMLU tasks, 4 BIG-bench tasks and 2 Pile subsets. Prompt v2.1: the brief records the detailed result beside summary words; the plan uses it.
- **Numbers:** the "about three per segment" rule was ignored in the key idea (S3: 14 numerals, S4: 15, including all six exponents of the three approaches again). S4 still walks approach 1, 2, 3, though now after the mechanism instead of instead of it. Prompt wording alone does not hold this; candidates: a hard rule, or a separate field for the numbers the listener hears.
- **MMLU is again "57 multiple-choice questions"** despite the new rule. Terms carry no location, so nothing checks them; step 5 must check term explanations against the paper.
- **Analogies:** better choice (brain size vs years of schooling), but the break is still partly superficial ("biological size limits"). The instructive break (a bigger brain does not make a school year more expensive, but a bigger model makes every token more expensive) was not found.
- **S6 is tight:** limitations, the disagreement and a side result in 170 words.
- **Facts in three body segments:** the equal-scaling rule (S3, S4, S7) and 6ND (S2, S3, S4). The check now ignores cold open and wrap-up, which repeat on purpose.

**Lessons:** a prompt rule fixes what the model can see as structure (segment count, where limitations go, what the prediction is) but not precision (arithmetic, exceptions to summary claims, term definitions). Those need checks: in code where possible, otherwise in the fact check (step 5) with explicit instructions for invented arithmetic and term explanations.

## 2026-12-13: brief and plan on Chinchilla (first try, prompts v1)

- **Brief** (31,732 tokens in, 24,025 out of which 14,208 reasoning, 203 s, valid at the first attempt): 73 facts (asked for "typically twenty to forty"), 7 key results, locations with section and page. Method in four parts is thorough. Weaknesses fair and concrete. It kept the paper's own inconsistency: 67.5 % MMLU in the abstract (F7) and 67.6 % in Table 6 (F47, F48); the fact check must settle on one.
- **Plan** (13,032 in, 12,150 out of which 7,454 reasoning, 90 s, valid at the first attempt): budgets per arc part match the profile almost exactly (total 2,253 for 2,250). The disagreement is strong and evidence-based.
- **Plan weaknesses:** 13 segments for 15 minutes (several of about one minute, one of 100 words): too many chapters and dialogue calls. The prediction moment ("guess the exponents") is too technical to grab a listener. The "mini example" is a head-to-head comparison, not a worked example with small numbers.
- **Duration:** a single big call takes minutes; step 3 with one call per segment will take longer.

## 2026-12-13: step 0 on Chinchilla (OCR 36 pages, 2 metadata calls)

- **OCR** (`mistral-ocr-latest`, 6.0 MB PDF, 36 pages billed): clean Markdown. Headings numbered ("3.2. Approach 2: IsoFLOP profiles"), 286 table rows as Markdown tables, formulas as LaTeX (inline `\( … \)`, display formulas on their own lines, no `$`), figures as `![img-0.jpeg](img-0.jpeg)` placeholders followed by their caption. Small noise on page 1 (the logo letter "D"). No "Abstract" heading.
- **Split:** all 20 main-text headings in main, `References` correct, `Appendix` and A to J in the appendix. Main 48,651 characters, appendix 34,489, references 17,241.
- **Bug found and fixed:** the regex fallback took a DOI from the reference list as the paper's DOI. Now only the arXiv stamp on page 1 is filled in by regex; any other identifier must appear on the first pages.
- **Reasoning tokens confirmed:** Mistral Large returns a `thinking` content chunk and reports `completion_tokens_details.reasoning_tokens` (1,563 and 2,515 of 1,794 and 2,746 completion tokens). They are billed as output. Same prompt, temperature 0, very different reasoning length.
- **Prompt caching** happens automatically: the second identical call had `cached_tokens: 2048`.

## 2026-12-13: schema probe (one call)

- **Strict `json_schema` accepts Pydantic's schema** including `$defs`/`$ref`, `Literal`, optional fields, defaults, `pattern`, `ge`/`le` and list length limits. Valid on the first attempt.
- **Model name:** the API answers with `mistral-large-latest`, not a dated version. The log therefore cannot tell which Large version wrote an episode; if that matters, pin a dated model ID in `config/pipeline.yaml`.
- **Token count looks too high:** 488 prompt tokens, 1,697 completion tokens for a 953-character answer (about 250 tokens). Probably hidden reasoning tokens counted as completion. The log now keeps Mistral's full `usage` (`usage_raw`) and any non-text content chunks (`other_content`); check them on the first real run, since completion tokens drive the cost.
- **Duration:** 14 s for this small call. Long steps (dialogue per segment) will take minutes.
- **Style:** the model wrote an em dash ("Right—equal scaling"). Not covered by the current code checks; step 6 must handle dashes for Voxtral.
