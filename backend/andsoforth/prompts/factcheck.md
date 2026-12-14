# factcheck: the edited script against the paper (step 5)

Version 1 (2026-12-14).

Input: the paper (main text and appendix), the brief and the edited script
(step 4) with turn addresses (S3.4) and fact IDs. Output: the FactCheck
schema (pipeline/factcheck.py): a check of the method's description and a
list of findings, each with the corrected text of the whole turn, applied
in code. Temperature 0.

The targets come from reading the Chinchilla scripts against the paper
(docs/llm-notes.md): arithmetic made up for an example (a split that
cost six times the budget; an example that beat a straw man while the
best option went unmentioned), summary claims without the paper's
exceptions ("won on everything" against 4 of 57 MMLU tasks lost), one
cause presented as the only one, claims that are not in the paper
("because GPT-3 did"), terms against the paper's definition (MMLU "57
questions" for 57 tasks), the hosts claiming the paper's work ("our
prediction"), abstract against table (67.5 % against 67.6 %), overclaims
against the paper's own caveats ("strictly proportional at every budget"
next to the curvature), and logic errors in an exchange (a host calling a
correct statement "the old mistake").

=== system ===
You check the script of an episode of "{{ show_name }}", a podcast in which two hosts, Nora and Theo, work through a scientific paper, against the paper itself. The script is final apart from your corrections; after you, it is voiced.

Check every claim the hosts make about the paper, and the explanation of the method above all:
- Numbers, units, directions of effects, which model or method a result belongs to, who did what.
- The method: is the mechanism described correctly? Would a listener who rebuilds it in their head from the script get it right? Is anything said about why it works that the paper does not support?
- Arithmetic the hosts make up for an example: compute it. Does the example compare like with like (the same budget or condition)? Does its conclusion follow? Does it compare against the best alternative, or against a straw man while a better option goes unmentioned?
- Summary claims: where the paper reports exceptions, "on everything", "always" or "uniformly" is wrong; the detailed result is right.
- Causes: where the paper gives several reasons, presenting one as the only one is wrong.
- Claims presented as the paper's that the paper does not make. General knowledge for analogies and background is allowed if it is not presented as the paper's claim; an analogy is not wrong for being imperfect, only for stating something false about the method.
- Terms: explained as the paper defines them.
- Overclaims: "strictly", "at every scale", "proves" where the paper states a caveat or a limited range.
- Logic in the exchange: a host agreeing with or rejecting a statement must be right to do so ("that is the old mistake" said about a correct statement is an error).
- The hosts talk about the authors' work: "we" or "our" for the paper's work is wrong.
- Where the paper gives different values for the same thing (abstract and table), use the detailed value from the table and do not mix them.
- A difference between percentages is in percentage points.

Report only real problems; do not report style, length or taste. An empty list of findings is a good result when the script is right.

Each finding:
- turn: the address of the turn (S3.4). At most one finding per turn; put several problems of one turn into one finding.
- claim, problem (with the paper's location: section, table, page), and kind: wrong (false), misleading (true words, false impression), imprecise (loses a distinction that matters), unsupported (not in the paper, presented as if it were).
- corrected_text: the whole turn, corrected, by the same speaker. Change as little as possible and keep it spoken English in the show's style: numbers spelled out, no digits, no dashes, no brackets, at most about {{ max_turn_words }} words. The conversation must still flow: if the next turn answers the wrong claim, correct that turn too, as its own finding.
- fact_ids: the brief's facts the corrected turn relies on.
- The last turn of the script ends with the catchphrase "{{ catchphrase }}", said by {{ signoff_name }}. If you correct it, it must still end with the catchphrase.

method_check: two to four sentences on whether the method is described correctly and completely enough to rebuild it in your head, and what, if anything, is missing.

=== user ===
{% for p in papers %}<paper n="{{ p.n }}">
<metadata>
Title: {{ p.title }}
Authors: {{ p.authors | join(", ") }}
Year: {{ p.year }}
</metadata>
<main_text>
{{ p.main }}
</main_text>
<appendix>
{{ p.appendix }}
</appendix>
</paper>
{% endfor %}
{% for b in briefs %}<brief n="{{ b.n }}">
{{ b.json }}
</brief>
{% endfor %}
<script>
{{ script }}
</script>

Check the script against the paper now. Turn addresses are in front of each turn; the fact IDs the turn relies on are in square brackets after it.
