"""Show configuration from config/*.yaml, validated with Pydantic.

Unknown keys are errors (a typo must not silently fall back to a default),
and cross-references are checked: hosts exist in the cast, every channel's
default profile exists, every arc uses known parts and sums to 100 %.
"""
import re
from functools import lru_cache
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from .settings import get_settings

STEPS = ("metadata", "brief", "plan", "dialogue", "editor", "rewrite", "factcheck")
ListenerMode = Literal["curious", "practitioner", "expert"]
Banter = Literal["off", "light", "playful"]
Cast = Literal["duo", "trio", "stand-in", "guest"]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


# --- show.yaml -------------------------------------------------------------

class Show(Strict):
    name: str
    short_name: str
    language: Literal["en"]
    catchphrase: str
    hosts: list[str] = Field(min_length=2, max_length=2)
    words_per_minute: int = Field(gt=0)
    max_turn_words: int = Field(gt=0)
    style_rules: list[str]
    banned_phrases: list[str]


# --- cast.yaml -------------------------------------------------------------

class Character(Strict):
    name: str
    voice: str = Field(pattern=r"^voice_\d+$")
    pan: float = Field(ge=-1, le=1)
    appears: Literal["always", "occasional"]
    role: str
    background: str
    expertise: list[str]
    excited_by: list[str]
    annoyed_by: list[str]
    typical_questions: list[str]
    way_of_speaking: str
    pet_phrases: list[str] = Field(max_length=2)
    how_they_disagree: str
    would_never: list[str]
    weakness: str

    @property
    def speaker_id(self) -> str:
        """Speaker name in scripts and in the renderer format: NORA, THEO, IRIS."""
        return self.name.upper()


class CastConfig(Strict):
    relationship: str
    characters: dict[str, Character]
    guest_voice_pool: list[str]

    @field_validator("characters")
    @classmethod
    def keys_match_names(cls, chars: dict[str, Character]) -> dict[str, Character]:
        for key, char in chars.items():
            if key != char.name.lower():
                raise ValueError(f"character key {key!r} must be the lower-case name ({char.name.lower()!r})")
        return chars


# --- profiles.yaml ---------------------------------------------------------

class Part(Strict):
    title: str
    question: str
    notes: str = ""


class Profile(Strict):
    minutes: int = Field(gt=0, le=60)
    listener: ListenerMode
    banter: Banter
    cold_open: bool
    cast: Cast
    arc: dict[str, int]
    notes: str = ""

    @field_validator("arc")
    @classmethod
    def arc_sums_to_100(cls, arc: dict[str, int]) -> dict[str, int]:
        total = sum(arc.values())
        if total != 100:
            raise ValueError(f"arc shares must sum to 100, got {total}")
        if any(v <= 0 for v in arc.values()):
            raise ValueError("arc shares must be positive")
        return arc


class ProfilesConfig(Strict):
    parts: dict[str, Part]
    listener_modes: dict[ListenerMode, str]
    banter_levels: dict[Banter, str]
    cold_open_types: list[str] = Field(min_length=1)
    profiles: dict[str, Profile]

    @model_validator(mode="after")
    def arcs_use_known_parts(self) -> "ProfilesConfig":
        for name, prof in self.profiles.items():
            unknown = set(prof.arc) - set(self.parts)
            if unknown:
                raise ValueError(f"profile {name!r}: unknown arc parts {sorted(unknown)}")
            if "wrap_up" not in prof.arc:
                raise ValueError(f"profile {name!r}: the arc needs a wrap_up (sign-off)")
        missing_modes = {"curious", "practitioner", "expert"} - set(self.listener_modes)
        missing_banter = {"off", "light", "playful"} - set(self.banter_levels)
        if missing_modes or missing_banter:
            raise ValueError(f"missing descriptions: {sorted(missing_modes | missing_banter)}")
        return self


# --- pipeline.yaml ---------------------------------------------------------

class StepConfig(Strict):
    model: str | None = None
    temperature: float = Field(ge=0, le=1.5)


class OcrConfig(Strict):
    model: str


class LlmConfig(Strict):
    max_validation_retries: int = Field(ge=0, le=5)
    timeout_s: float = Field(gt=0)


class LengthConfig(Strict):
    plan_tolerance: float = Field(ge=0, lt=1)
    segment_min_ratio: float = Field(gt=0, lt=1)
    segment_max_ratio: float = Field(gt=1)
    editor_min_ratio: float = Field(gt=0, lt=1)
    editor_max_ratio: float = Field(gt=1)


class PipelineConfig(Strict):
    default_model: str
    steps: dict[str, StepConfig]
    ocr: OcrConfig
    llm: LlmConfig
    length: LengthConfig

    @field_validator("steps")
    @classmethod
    def all_steps_configured(cls, steps: dict[str, StepConfig]) -> dict[str, StepConfig]:
        missing = set(STEPS) - set(steps)
        unknown = set(steps) - set(STEPS)
        if missing or unknown:
            raise ValueError(f"steps: missing {sorted(missing)}, unknown {sorted(unknown)}")
        return steps

    def model_for(self, step: str) -> str:
        return self.steps[step].model or self.default_model

    def temperature_for(self, step: str) -> float:
        return self.steps[step].temperature


# --- channels/*.yaml -------------------------------------------------------

class ChannelConfig(Strict):
    slug: str = Field(pattern=r"^[a-z0-9][a-z0-9-]*$")
    name: str
    color: str = Field(pattern=r"^#[0-9A-Fa-f]{6}$")
    default_profile: str
    feed_title: str
    description: str = ""


# --- all together ----------------------------------------------------------

class Config(Strict):
    show: Show
    cast: CastConfig
    profiles: ProfilesConfig
    pipeline: PipelineConfig
    channels: dict[str, ChannelConfig]

    @model_validator(mode="after")
    def cross_references(self) -> "Config":
        for host in self.show.hosts:
            if host not in self.cast.characters:
                raise ValueError(f"show.hosts: {host!r} has no character card in cast.yaml")
        for slug, ch in self.channels.items():
            if ch.default_profile not in self.profiles.profiles:
                raise ValueError(f"channel {slug!r}: unknown default_profile {ch.default_profile!r}")
        if not self.channels:
            raise ValueError("config/channels/ needs at least one channel")
        return self

    def hosts(self) -> list[Character]:
        return [self.cast.characters[h] for h in self.show.hosts]


class ConfigError(Exception):
    pass


class _Yaml12BoolLoader(yaml.SafeLoader):
    """SafeLoader where only true/false are booleans (YAML 1.2).

    PyYAML follows YAML 1.1, where on/off/yes/no are booleans too, so
    `banter: off` would arrive as False. Pydantic still accepts "on"/"off"
    strings for real bool fields such as `cold_open`.
    """


_Yaml12BoolLoader.yaml_implicit_resolvers = {
    first: [(tag, rx) for tag, rx in resolvers if tag != "tag:yaml.org,2002:bool"]
    for first, resolvers in yaml.SafeLoader.yaml_implicit_resolvers.items()
}
_Yaml12BoolLoader.add_implicit_resolver(
    "tag:yaml.org,2002:bool",
    re.compile(r"^(?:true|True|TRUE|false|False|FALSE)$"),
    list("tTfF"),
)


def _read_yaml(path: Path) -> dict:
    try:
        data = yaml.load(path.read_text(encoding="utf-8"), Loader=_Yaml12BoolLoader)  # noqa: S506 - SafeLoader subclass
    except FileNotFoundError as exc:
        raise ConfigError(f"missing config file: {path}") from exc
    except yaml.YAMLError as exc:
        raise ConfigError(f"invalid YAML in {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise ConfigError(f"{path} must contain a mapping")
    return data


def load_config(config_dir: Path | None = None) -> Config:
    base = config_dir or get_settings().resolved_config_dir()
    channels: dict[str, dict] = {}
    for path in sorted((base / "channels").glob("*.yaml")):
        data = _read_yaml(path)
        if data.get("slug") != path.stem:
            raise ConfigError(f"{path}: slug must match the file name ({path.stem!r})")
        channels[path.stem] = data
    raw = {
        "show": _read_yaml(base / "show.yaml"),
        "cast": _read_yaml(base / "cast.yaml"),
        "profiles": _read_yaml(base / "profiles.yaml"),
        "pipeline": _read_yaml(base / "pipeline.yaml"),
        "channels": channels,
    }
    try:
        return Config.model_validate(raw)
    except ValueError as exc:  # pydantic.ValidationError is a ValueError
        raise ConfigError(f"invalid configuration in {base}:\n{exc}") from exc


@lru_cache
def get_config() -> Config:
    return load_config()
