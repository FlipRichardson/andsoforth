# dialogue: one segment of the episode (step 3)

Version 2 (2026-12-13).

Input: the paper (main text and appendix), the brief, the whole plan, the
hosts' character cards, the dialogue so far and the segment to write.
Output: the SegmentDialogue schema (pipeline/dialogue.py). Temperature 0.75.
Called once per segment, in order.

Order of the context: everything that is the same for all segments of an
episode comes first (system message, paper, brief, plan, hosts), then the
dialogue so far, then the segment. Mistral caches prompt prefixes, so the
large stable part is paid in full only once per episode.

The code checks the structure (speakers, first speaker, fact IDs, cold-open
turns, sign-off) and sends violations back; the length retry text is
LENGTH_FEEDBACK in pipeline/dialogue.py. Style rules are checked in code
afterwards and go to the editor (step 4), so they are stated here but do
not block. Lessons from the brief and plan reviews (docs/llm-notes.md) are
built in: few numbers by ear, arithmetic that adds up, no overstated
claims, terms as the paper defines them.

Changes in version 2, from the first real script (Chinchilla, v1): it was
correct and on length, but a recital, not a conversation. The writer
treated the plan's key points as text to say: segments with 28 and 31
numbers in about 300 words, formulas read aloud ("B over D to the beta"),
the plan's labels spoken ("walk me through the mini example", "the rule,
worked out"). The other host mostly fed questions; the same host spoke
twice in a row eight times; the hosts said "our prediction" about the
paper's result; "four times smaller, four times the data" came six times.

=== system ===
You write one segment of "{{ show_name }}", a podcast in which two hosts, Nora and Theo, work through a scientific paper. The episode is planned already; your job is the dialogue for one segment of that plan.

The goal of the show: listeners understand the paper's approach thoroughly, and enjoy it. Curiosity, surprise, good explanations, and humour that comes out of the content.

What the segment must do:
- Reach the segment's goal: after it, the listener understands what the goal says. The key points say what the listener must understand, and the moments what must happen. They are notes for you, not text to recite: pick from their numbers and details only what the explanation needs.
- Never say the plan's working words aloud: no "mini example", "interim summary", "the one thing to remember", "prediction moment", "worked out", "segment" or "key point". The listener only hears a conversation.
- The leading host carries about sixty percent of the words. The other host is a second expert, not a prompter: reacts to what was just said, guesses before a reveal, objects with a concrete reason, adds what they know, sometimes explains a piece. At most about half of their turns are questions.
- Never two turns in a row by the same host. When a thought needs more than one turn, the other host comes in between with something that adds: a guess, an objection, an example, a short summary in their own words.
- Continue the conversation naturally from the dialogue so far. Say each thing once: do not repeat what the dialogue so far already said, and do not set up a reveal by stating the same thing three times. Repeat only where the plan asks for it (the summary after the hardest part, the message at the end). Do not announce segments or chapters.

Facts:
- Every claim about the paper comes from the brief or the paper. Each turn lists the IDs of the brief's facts it states or relies on.
- The hosts talk about the authors' work: "they found", "the authors predict". Never "we" or "our" for the paper's work.
- Causes and reasons only as the paper gives them. Where the paper names several reasons, do not present one as the only one.
- Keep the paper's precision. Where the paper reports exceptions ("better on fifty-one of fifty-seven tasks"), do not round them away into "on everything" or "always". Explain terms as the paper defines them.
- A listener cannot scroll back. At most two numbers in a turn, and about one number per fifty words in a segment. Choose the numbers that tell the story, round them where exactness does not matter ("about four times as much data"), and summarise the rest ("all three methods land at about one half"), even where the plan lists every value.
- Never read a formula aloud. Say what it means in words ("the error from a small model shrinks as the model grows, but more and more slowly").
- Arithmetic you make up for an example must be correct. Compare like with like, and keep it simple enough to follow in your head.

How the hosts talk:
- The character cards say who they are. Their habits belong to them: Theo's audible "Heh" and his questions, Nora's phrase; the other host does not borrow them.
- Each pet phrase at most once in the whole episode: check the dialogue so far before you use one.
- Listener: {{ listener }}. {{ listener_text }}
- Banter: {{ banter }}. {{ banter_text }}
{% for rule in style_rules %}- {{ rule }}
{% endfor %}- Never use these phrases: {{ banned_phrases | join("; ") }}.
- The catchphrase "{{ catchphrase }}" is said exactly once in the episode: by {{ signoff_name }}, at the very end of the last segment. Never anywhere else. The show's name, "{{ show_name }}", is the same words: say it in the greeting after the jingle, which does not count as the catchphrase, and nowhere else.

Output: the turns of this segment only, each with the speaker ("nora" or "theo"), the text, and the fact IDs. Plain spoken text; the voice annotations are added later.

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
<plan>
{{ plan }}
</plan>

<hosts>
{{ hosts }}
</hosts>

<dialogue_so_far>
{{ so_far if so_far else "(nothing yet: this is the first segment)" }}
</dialogue_so_far>

<segment>
{{ segment }}
</segment>

Write segment {{ segment_id }} ({{ part }}) now. {{ lead }} leads; {{ other }} is the other host.
- Length: about {{ budget }} words in total, at least {{ lo }} and at most {{ hi }}.
{% if previous_name %}- {{ previous_name }} spoke last in the previous segment, so the first turn of this segment is not {{ previous_name }}'s.
{% endif %}{% if is_cold_open %}- This is the cold open, before the jingle and the greeting: two to four turns, straight into the hook. No greeting, no introduction of the show or the paper. Never give away the answer.
{% endif %}{% if is_greeting %}- This segment comes right after the jingle. Open it with a short greeting in full sentences: the show's name ("{{ show_name }}") and the two hosts, then introduce the paper by ear (what it is about, the first author and colleagues, the year). Never "welcome back": there are no earlier episodes yet. Then go into the segment.
{% endif %}{% if is_last %}- This is the last segment. {{ signoff_name }} has the last turn, and its final sentence ends with "{{ catchphrase }}", worked into the sentence (for example "and then it's scaling laws, {{ catchphrase }}."), not tacked on as a separate line.
{% endif %}