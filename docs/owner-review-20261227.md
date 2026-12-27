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
