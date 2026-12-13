# LLM notes (Mistral, script steps 0 to 5)

Findings from real calls. Newest first.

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
