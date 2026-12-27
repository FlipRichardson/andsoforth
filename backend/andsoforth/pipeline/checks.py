"""Code checks on a script (SPEC 5), without an LLM.

Run on the dialogue (step 3), the edited script (step 4) and the final
script (step 5). They never block: the findings go to the editor as input
and the remaining ones into review.md.

Turns are addressed as "S3.4": segment S3, fourth turn.
"""
import re
from collections.abc import Sequence

from pydantic import BaseModel

from ..config import Config
from .dialogue import SegmentText, ends_with_catchphrase

# Talk share: the lead carries about 55 to 65 % of a segment (checked with a
# margin, short segments are noisy); over the episode each host 50 +- 10 %.
EPISODE_SHARE = (0.4, 0.6)
# Numbers by ear (from the plan review): at most two per turn, and about two
# per hundred words in a segment.
MAX_NUMBERS_PER_TURN = 2
# One step of a worked example needs its own numbers: "one hundred by one hundred,
# each square root is ten, so the two errors add to twenty" is five and is one step.
MAX_NUMBERS_PER_WORKED_TURN = 5
MAX_NUMBERS_PER_100_WORDS = 2.0
MAX_QUESTION_RUN = 2         # a host's own turns in a segment that are questions, one after another
MAX_FLOOR_TURNS = 3          # consecutive turns by one host: holding the floor while explaining is fine

VOXTRAL_TAG = re.compile(r"\[(?:emotion|pace)=[a-z_]+\]|\[(?:uh|um|sigh|breath|laugh)\]")
BRACKETS = re.compile(r"[()\[\]{}]")
MARKDOWN = re.compile(r"\*\*|__|`|^#|^\s*[-*] |\*[^*\s][^*]*\*")
EMOJI = re.compile("[\U0001F000-\U0001FAFF☀-➿️]")
STAGE = re.compile(
    r"\b(?:she|he|they|nora|theo)\s+(?:says?|said|laughs?|laughed|sighs?|sighed|smiles?|smiled|pauses?|paused|"
    r"whispers?|whispered|chuckles?|chuckled|grins?|grinned)\b"
    r"|\*[a-z ]+\*",
    re.IGNORECASE,
)
ELLIPSIS = re.compile(r"\.\.\.|…")
DASH = re.compile(r"[—–]")
ONE_WORD_START = re.compile(r"^\W*[A-Za-z'-]+\.(?:\s|$)")
DIGITS = re.compile(r"(?<![A-Za-z-])\d")  # "GPT-3", "C4" are names, not numbers to spell out

_UNITS = ("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen "
          "sixteen seventeen eighteen nineteen twenty thirty forty fifty sixty seventy eighty ninety").split()
_SCALES = ["hundred", "thousand", "million", "billion", "trillion", "point", "percent", "half", "quarter"]
_NUMBER_WORD = "|".join(sorted(_UNITS + _SCALES, key=len, reverse=True))
# a run of number words ("two hundred eighty billion", "sixty-seven point six percent") or digits
NUMBER = re.compile(
    rf"\b(?:(?:{_NUMBER_WORD})(?:[\s-]+(?:and\s+)?(?:{_NUMBER_WORD}))*)\b|(?<![A-Za-z-])\d+(?:[.,]\d+)*%?",
    re.IGNORECASE,
)
_NOT_A_NUMBER = {"one", "half", "quarter", "point", "zero"}  # "the one thing", "point out", ...
# A bare small integer is a count ("three terms", "two numbers") unless one of
# these follows it, which makes it a quantity ("three times", "seventy billion").
_COUNTS = {str(n) for n in range(1, 13)} | set(_UNITS[:13])
_QUANTIFIES = {"times", "hundred", "thousand", "million", "billion", "trillion",
               "percent", "point", "of", "trillion-token", "x"}


class Finding(BaseModel):
    rule: str
    where: str          # "S3.4", "S3" or "episode"
    message: str


def numbers_in(text: str) -> list[str]:
    """Spoken numbers in a text, one entry per number ("two hundred eighty billion" is one)."""
    found = [m.group().strip() for m in NUMBER.finditer(text)]
    return [n for n in found if n.lower() not in _NOT_A_NUMBER]


_WORD_VALUE = {w: i for i, w in enumerate(_UNITS[:20])}
_WORD_VALUE.update({w: v for w, v in zip(_UNITS[20:], range(20, 100, 10), strict=True)})
_SCALE_VALUE = {"hundred": 100, "thousand": 10 ** 3, "million": 10 ** 6,
                "billion": 10 ** 9, "trillion": 10 ** 12}


def as_number(token: str) -> float | None:
    """A spoken or written number as a value, so "twenty-eight point four" and "28.4"
    compare equal. None where it cannot be read (a plan writes digits and a
    spoken_numbers list writes words, and three checks compared the two as strings)."""
    s = token.lower().strip().rstrip("%").replace(",", "")
    try:
        return float(s)
    except ValueError:
        pass
    words = [w for w in re.split(r"[\s-]+", s) if w and w not in ("and", "a", "about", "percent")]
    if not words or any(w not in _WORD_VALUE and w not in _SCALE_VALUE and w != "point" for w in words):
        return None
    if "point" in words:                      # "twenty-eight point four"
        whole, _, frac = words[0:words.index("point")], None, words[words.index("point") + 1:]
        if not frac or any(w not in _WORD_VALUE for w in frac):
            return None
        head = as_number(" ".join(whole)) if whole else 0.0
        return None if head is None else head + float("0." + "".join(str(_WORD_VALUE[w]) for w in frac))
    total, current = 0.0, 0.0
    for w in words:
        if w in _SCALE_VALUE:
            current = (current or 1) * _SCALE_VALUE[w]
            if _SCALE_VALUE[w] >= 1000:
                total, current = total + current, 0.0
        else:
            current += _WORD_VALUE[w]
    return total + current


def quantities_in(text: str) -> list[str]:
    """numbers_in without the bare counts: what the listener hears as a figure."""
    out = []
    for m in NUMBER.finditer(text):
        n = m.group().strip()
        if n.lower() in _NOT_A_NUMBER:
            continue
        after = text[m.end():].lstrip().split(" ", 1)[0].strip(".,;:!?").lower()
        if n.lower() in _COUNTS and after not in _QUANTIFIES:
            continue
        out.append(n)
    return out


def _other(hosts, speaker: str) -> str:
    return next((h for h in hosts if h != speaker), speaker)


def _phrase_re(phrase: str) -> re.Pattern:
    """Words in order, any punctuation between them. A phrase that is a question must be asked
    ("Compared to what?" is not in "compared to what they could have been")."""
    words = [re.escape(w) for w in re.findall(r"[a-z0-9']+", phrase.lower())]
    tail = r"\s*\?" if phrase.rstrip().endswith("?") else r"\b"
    return re.compile(r"\b" + r"\W+".join(words) + tail, re.IGNORECASE)


def _snippet(text: str, n: int = 60) -> str:
    return text if len(text) <= n else text[: n - 3] + "..."


def check_script(segments: Sequence[SegmentText], config: Config, signoff: str,
                 spoken: dict[str, list[str]] | None = None,
                 worked: set[str] | None = None,
                 argues_in: str | None = None) -> list[Finding]:
    """`spoken`: the numbers the plan means each segment to say out loud, by segment id.
    `argues_in`: the segment the plan gives the disagreement to. A host's disagreement
    marker said anywhere else is usually decoration (six rounds running).
    `worked`: segments carrying a mini_example. Arithmetic the listener follows by ear
    produces intermediate results nobody can list in advance, and it is number-dense on
    purpose, so those two rules do not apply there (round 3 of the iteration loop)."""
    show = config.show
    hosts = set(show.hosts)
    names = {k: config.cast.characters[k].name for k in show.hosts}
    banned = [(p, _phrase_re(p)) for p in show.banned_phrases]
    pet = [(k, p, _phrase_re(p)) for k in show.hosts for p in config.cast.characters[k].pet_phrases]
    catch = _phrase_re(show.catchphrase)
    out: list[Finding] = []

    def add(rule: str, where: str, message: str) -> None:
        out.append(Finding(rule=rule, where=where, message=message))

    all_turns = [(f"{s.id}.{i}", s, t) for s in segments for i, t in enumerate(s.turns, 1)]
    for where, seg, t in all_turns:
        text = t.text
        if t.speaker not in hosts:
            add("speaker", where, f"unknown speaker {t.speaker!r}")
        words = len(text.split())
        if words > show.max_turn_words:
            add("turn_length", where, f"{words} words (at most about {show.max_turn_words})")
        plain = VOXTRAL_TAG.sub("", text)
        if STAGE.search(plain):
            add("stage_direction", where, f"looks like a stage direction: {_snippet(STAGE.search(plain).group())!r}")
        if BRACKETS.search(plain):
            add("brackets", where, "brackets (only Voxtral tags are allowed)")
        if MARKDOWN.search(plain):
            add("markdown", where, "Markdown formatting")
        if EMOJI.search(text):
            add("emoji", where, "emoji")
        if ELLIPSIS.search(text):
            add("ellipsis", where, "ellipsis (use a comma to hesitate)")
        if DASH.search(text):
            add("dash", where, "em or en dash (spoken text: use a comma or a full stop)")
        if ONE_WORD_START.match(plain):
            add("one_word_start", where, f"starts with a one-word sentence: {ONE_WORD_START.match(plain).group().strip()!r}"
                                         " (Voxtral pauses about two seconds; use a comma)")
        if DIGITS.search(text):
            add("digits", where, "digits (spell numbers out)")
        for phrase, rx in banned:
            if rx.search(text):
                add("banned_phrase", where, f"banned phrase {phrase!r}")
        nums = numbers_in(text)
        cap = MAX_NUMBERS_PER_WORKED_TURN if seg.id in (worked or set()) else MAX_NUMBERS_PER_TURN
        if len(nums) > cap:
            add("numbers_per_turn", where, f"{len(nums)} numbers in one turn ({'; '.join(nums)}): "
                                           f"let each one land")

    # A host may hold the floor while explaining something (SPEC, owner's review 2026-12-27): this
    # check used to flag every pair of consecutive turns, which is why no explanation in the first
    # episode was ever carried by one person. Only a long monologue is a problem now.
    run = [all_turns[0][0]] if all_turns else []
    for (_w1, _s1, a), (w2, _s2, b) in zip(all_turns, all_turns[1:]):
        run = run + [w2] if a.speaker == b.speaker else [w2]
        if len(run) == MAX_FLOOR_TURNS + 1:
            add("same_speaker", run[0], f"{names.get(b.speaker, b.speaker)} speaks {len(run)} turns in a row "
                                        f"({run[0]} onwards): holding the floor is fine, a monologue is not")

    # the greeting after the jingle names the show (first segment after the cold open)
    body = [s for s in segments if s.part != "cold_open"]
    if body and not _phrase_re(show.name).search(" ".join(t.text for t in body[0].turns[:3])):
        add("greeting", f"{body[0].id}.1", f"the greeting does not name the show ({show.name!r})")

    # pet phrases: at most once per episode, and only by their owner
    before = {w: all_turns[i - 1][2] for i, (w, _s, _t) in enumerate(all_turns) if i}
    for owner, phrase, rx in pet:
        uses = [(w, t) for w, _s, t in all_turns if rx.search(t.text)]
        if len(uses) > 1:
            add("pet_phrase", "episode", f"{phrase!r} {len(uses)} times ({', '.join(w for w, _ in uses)}); at most once")
        for w, t in uses:
            if t.speaker != owner:
                add("pet_phrase", w, f"{phrase!r} is {names[owner]}'s phrase, said by {names.get(t.speaker, t.speaker)}")
            # A habit like this is addressed to the other host. Said after one's own
            # turn it has no target; answered in the same breath it has no force.
            # (Round 3: Nora asked a question and answered it "No, no, but listen.",
            # and Theo asked "Compared to what?" and answered it himself.)
            prev = before.get(w)
            if prev is not None and prev.speaker == t.speaker:
                add("pet_phrase", w, f"{phrase!r} answers {names.get(t.speaker, t.speaker)}'s own previous "
                                     f"turn, so it challenges nobody")
            tail = t.text[rx.search(t.text).end():].strip()
            if phrase.rstrip().endswith("?") and tail:
                add("pet_phrase", w, f"{phrase!r} is answered in the same turn ({_snippet(tail)!r}): "
                                     f"it is a question for {names.get(_other(show.hosts, t.speaker), 'the other host')}")

    # sign-off: exactly once, in the last turn, by the sign-off host. The show's name is the same
    # words; saying it in the greeting (first turns after the jingle) is not the catchphrase.
    greeting = {f"{body[0].id}.{i}" for i in (1, 2, 3)} if body else set()
    uses = [w for w, _s, t in all_turns if catch.search(t.text) and w not in greeting]
    if all_turns:
        last_where, _s, last = all_turns[-1]
        if last.speaker != signoff or not ends_with_catchphrase(last.text, show.catchphrase):
            add("sign_off", last_where, f"the last turn must be {names.get(signoff, signoff)}'s and end with "
                                        f"{show.catchphrase!r}")
        extra = [w for w in uses if w != last_where]
        if extra:
            add("sign_off", "episode", f"the catchphrase also appears in {', '.join(extra)}; only in the last turn")

    # an interview instead of a conversation: one host's turns in a segment are questions, one after
    # another (editor v1 on Chinchilla, S6: Nora asked eight questions in a row, Theo answered each)
    for s in segments:
        runs: dict[str, list[str]] = {}
        for i, t in enumerate(s.turns, 1):
            run = runs.setdefault(t.speaker, [])
            if t.text.rstrip().endswith("?"):
                run.append(f"{s.id}.{i}")
                if len(run) == MAX_QUESTION_RUN + 1:
                    add("question_run", run[0], f"{names.get(t.speaker, t.speaker)} asks question after question "
                                                f"({run[0]} onwards): an interview, not a conversation")
            else:
                run.clear()

    # the same fact in two or more body segments: said again, or only referred back to? (dialogue v2:
    # the equal-scaling rule in five segments, Kaplan's schedule twice). Cold open and wrap-up repeat on
    # purpose; so do the interim summary and the one thing to remember, which the editor knows.
    fact_turns: dict[str, dict[str, list[str]]] = {}
    for s in segments:
        if s.part in ("cold_open", "wrap_up"):
            continue
        for i, t in enumerate(s.turns, 1):
            for fid in dict.fromkeys(t.fact_ids):
                fact_turns.setdefault(fid, {}).setdefault(s.id, []).append(f"{s.id}.{i}")
    for fid, by_seg in fact_turns.items():
        if len(by_seg) > 1:
            places = "; ".join(", ".join(w) for w in by_seg.values())
            add("repeated_fact", "episode", f"{fid} in {len(by_seg)} segments ({places}): say it once and "
                                            f"refer back elsewhere, unless this is the same idea taught "
                                            f"in another register (image, then arithmetic, then rule)")

    # A disagreement marker where nothing is being disagreed with. Code cannot see
    # whether a turn contradicts the one before it, but it can see whether the episode
    # means to argue here at all: on Attention, "No, no, but listen." was the second
    # turn of the episode, answering a plain factual setup. The cold open is not
    # exempt: that is where this went wrong.
    if argues_in:
        for owner, phrase, rx in pet:
            if not phrase.rstrip().endswith(("?", "!")) and "listen" not in phrase.lower():
                continue
            for w, seg, tn in all_turns:
                if rx.search(tn.text) and seg.id != argues_in:
                    add("pet_phrase", w, f"{phrase!r} is how {names.get(owner, owner)} disagrees, but "
                                         f"the disagreement is planned for {argues_in}: is anything "
                                         f"being contradicted here?")

    # Two stock phrases in consecutive turns: round 5 opened the key-idea segment
    # with "Compared to what?" answered by "No, no, but listen.", which is two
    # habits talking to each other instead of two people.
    marked = {w: phrase for _o, phrase, rx in pet for w, _s, tn in all_turns if rx.search(tn.text)}
    for (w1, _s1, _t1), (w2, _s2, _t2) in zip(all_turns, all_turns[1:]):
        if w1 in marked and w2 in marked and marked[w1] != marked[w2]:
            add("pet_phrase", w2, f"{marked[w1]!r} in {w1} and then {marked[w2]!r} here: two stock "
                                  f"phrases in a row are two habits talking, not two people")

    # A host arguing with himself, in either direction: explaining and then asking
    # about it (editor v1, S4.3/S4.4), or asking and then answering (round 3, S2.6
    # into S2.7). A question in a segment's last turn is the handover that earns the
    # next segment, so it is left alone.
    for s in segments:
        for i, (a, b) in enumerate(zip(s.turns, s.turns[1:]), 1):
            if a.speaker != b.speaker:
                continue
            who = names.get(b.speaker, b.speaker)
            if b.text.rstrip().endswith("?") and i + 1 < len(s.turns):
                add("self_setup", f"{s.id}.{i + 1}",
                    f"{who} explains in {s.id}.{i} and then asks about it in {s.id}.{i + 1}: "
                    f"the question belongs to the other host")
            elif a.text.rstrip().endswith("?"):
                add("self_setup", f"{s.id}.{i + 1}",
                    f"{who} asks in {s.id}.{i} and answers it in {s.id}.{i + 1}: "
                    f"the answer belongs to the other host")

    # Numbers the plan did not mean to be spoken (SPEC 4, spoken_numbers).
    for s in segments:
        planned = {n.lower() for e in (spoken or {}).get(s.id, []) for n in numbers_in(e)}
        said = {n.lower() for t in s.turns for n in quantities_in(t.text)}
        extra = sorted(n for n in said - planned
                       if not all(part in planned for part in n.split(" and ") if part))
        if spoken is not None and extra and s.id not in (worked or set()):
            add("unplanned_number", s.id,
                f"{len(extra)} spoken as figures but not in the plan's spoken_numbers "
                f"({'; '.join(extra)}): say them in words or add them to the plan")

    # talk share and number density per segment, talk share per episode
    totals = dict.fromkeys(hosts, 0)
    for s in segments:
        words = {h: 0 for h in hosts}
        for t in s.turns:
            if t.speaker in words:
                words[t.speaker] += len(t.text.split())
        seg_total = sum(words.values())
        for h in hosts:
            totals[h] += words[h]
        nums = [n for t in s.turns for n in numbers_in(t.text)]
        if (s.id not in (worked or set())
                and len(nums) > max(MAX_NUMBERS_PER_TURN, MAX_NUMBERS_PER_100_WORDS * seg_total / 100)):
            add("numbers", s.id, f"{len(nums)} numbers in {seg_total} words; by ear, about "
                                 f"{MAX_NUMBERS_PER_100_WORDS:g} per hundred words")
    grand = sum(totals.values())
    if grand:
        for h in sorted(hosts):
            share = totals[h] / grand
            if not EPISODE_SHARE[0] <= share <= EPISODE_SHARE[1]:
                add("talk_share", "episode", f"{names[h]} speaks {share:.0%} of the episode (50 % +- 10)")
    return out


__all__ = ["Finding", "as_number", "check_script", "numbers_in", "quantities_in"]
