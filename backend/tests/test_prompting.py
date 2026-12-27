import pytest
from jinja2 import UndefinedError

from andsoforth import prompting
from andsoforth.prompting import PROMPTS_DIR, PromptError, render


def test_render_metadata_prompt():
    msgs = render("metadata", text="Some <b>paper</b>")
    assert [m["role"] for m in msgs] == ["system", "user"]
    assert "Do not guess" in msgs[0]["content"]
    assert "<document_start>\nSome <b>paper</b>\n</document_start>" == msgs[1]["content"]
    assert "Reads title" not in msgs[0]["content"]  # description is not sent


def test_missing_variable_is_an_error():
    with pytest.raises(UndefinedError):
        render("metadata")


def test_every_prompt_file_has_both_sections():
    for path in PROMPTS_DIR.glob("*.md"):
        prompting._load(path.stem)  # raises PromptError if malformed


def test_unknown_prompt():
    with pytest.raises(PromptError, match="not found"):
        render("nope")


def test_every_prompt_is_versioned():
    """Prompts are code: the version is the record of which one wrote a script."""
    from andsoforth.prompting import PROMPTS_DIR, version
    names = sorted(p.stem for p in PROMPTS_DIR.glob("*.md"))
    assert names, "no prompt files found"
    for name in names:
        assert version(name)[0].isdigit(), f"{name}.md has no 'Version X.Y' line"


def test_a_prompt_rule_reaches_the_model():
    """Three edits to a prompt's rules silently matched nothing and changed only the
    changelog (dialogue 3.3, 3.4 and plan 2.8). The rules the hosts are bound by are
    in the system section; a rule mentioned only above it is not in force."""
    from andsoforth.prompting import PROMPTS_DIR
    for name, rule in [("plan", "A toy may not assume what it is sent to show"),
                       ("plan", "A memorable rule still has to be true"),
                       ("plan", "Write the reason into the key points"),
                       ("dialogue", "Say what is equal, exactly"),
                       ("dialogue", "A memorable rule still has to be true"),
                       ("dialogue", "character cards and nothing else"),
                       ("plan", "claim is structural rather than numerical"),
                       ("plan", "picture comes before the thing it explains"),
                       ("factcheck", "optimality claim says precisely what is equal")]:
        text = (PROMPTS_DIR / f"{name}.md").read_text(encoding="utf-8")
        body = text.split("=== system ===", 1)[1]
        assert rule in body, f"{name}.md: {rule!r} is not in the system section"
