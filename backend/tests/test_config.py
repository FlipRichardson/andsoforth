"""The real config loads, and typical mistakes fail with a clear message."""
import shutil
from pathlib import Path

import pytest
import yaml

from andsoforth.config import STEPS, ConfigError, _read_yaml, load_config
from andsoforth.settings import REPO_ROOT

REAL_CONFIG = REPO_ROOT / "config"


@pytest.fixture
def config_copy(tmp_path) -> Path:
    dst = tmp_path / "config"
    shutil.copytree(REAL_CONFIG, dst)
    return dst


def _edit(path: Path, change) -> None:
    data = _read_yaml(path)  # the project's loader: `off` stays a string
    change(data)
    path.write_text(yaml.safe_dump(data, allow_unicode=True), encoding="utf-8")


def test_real_config_loads():
    cfg = load_config(REAL_CONFIG)
    assert [h.speaker_id for h in cfg.hosts()] == ["NORA", "THEO"]
    assert cfg.cast.characters["nora"].voice == "voice_1786"
    assert cfg.cast.characters["theo"].voice == "voice_3149"
    assert "ml" in cfg.channels
    for step in STEPS:
        assert cfg.pipeline.model_for(step) == "mistral-large-latest"
    assert cfg.pipeline.temperature_for("factcheck") == 0.0
    assert cfg.profiles.profiles["standard"].minutes == 15
    for word in ["delve", "fascinating", "game-changer", "Welcome back", "Great question"]:
        assert word in cfg.show.banned_phrases


def test_spec_shares_for_standard():
    arc = load_config(REAL_CONFIG).profiles.profiles["standard"].arc
    # key_idea 35 -> 45 on 2026-12-27: see the note in config/profiles.yaml.
    assert arc == {"cold_open": 3, "problem": 13, "key_idea": 45, "does_it_work": 17,
                   "so_what": 12, "wrap_up": 10}
    assert sum(arc.values()) == 100


@pytest.mark.parametrize(
    "file,change,message",
    [
        ("show.yaml", lambda d: d.update(colour="red"), "colour"),
        ("show.yaml", lambda d: d.update(hosts=["nora", "zoe"]), "zoe"),
        ("profiles.yaml", lambda d: d["profiles"]["standard"]["arc"].update(problem=20), "sum to 100"),
        ("profiles.yaml", lambda d: d["profiles"]["standard"]["arc"].update(intro=d["profiles"]["standard"]["arc"].pop("problem")), "intro"),
        ("profiles.yaml", lambda d: d["profiles"]["standard"].update(listener="novice"), "listener"),
        ("cast.yaml", lambda d: d["characters"]["theo"]["pet_phrases"].append("Fine."), "pet_phrases"),
        ("pipeline.yaml", lambda d: d["steps"].pop("editor"), "editor"),
        ("pipeline.yaml", lambda d: d["steps"]["plan"].update(temperature=3), "temperature"),
        ("channels/ml.yaml", lambda d: d.update(default_profile="nope"), "nope"),
        ("channels/ml.yaml", lambda d: d.update(slug="other"), "slug must match"),
    ],
)
def test_broken_config_fails_clearly(config_copy, file, change, message):
    _edit(config_copy / file, change)
    with pytest.raises(ConfigError) as exc:
        load_config(config_copy)
    assert message in str(exc.value)


def test_off_is_a_word_not_a_boolean(config_copy):
    # YAML 1.1 would read `off` as False; banter: off must stay "off".
    path = config_copy / "profiles.yaml"
    text = path.read_text(encoding="utf-8")
    text = text.replace("  standard:\n    minutes: 15\n    listener: expert\n    banter: playful\n    cold_open: true",
                        "  standard:\n    minutes: 15\n    listener: expert\n    banter: off\n    cold_open: off")
    path.write_text(text, encoding="utf-8")
    prof = load_config(config_copy).profiles.profiles["standard"]
    assert prof.banter == "off"
    assert prof.cold_open is False


def test_missing_file(config_copy):
    (config_copy / "cast.yaml").unlink()
    with pytest.raises(ConfigError, match="missing config file"):
        load_config(config_copy)
