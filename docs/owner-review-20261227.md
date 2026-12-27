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
