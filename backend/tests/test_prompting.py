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
