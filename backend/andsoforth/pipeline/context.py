"""Building blocks for prompts that several steps share."""
import yaml

from ..config import Config


def host_cards(config: Config) -> str:
    """The hosts' character cards and their relationship, as YAML for a prompt."""
    cards = {}
    for char in config.hosts():
        card = char.model_dump(exclude={"voice", "pan", "appears"})
        cards[char.speaker_id] = card
    text = yaml.safe_dump(cards, sort_keys=False, allow_unicode=True, width=100)
    return f"{text}\nrelationship: {config.cast.relationship}"


def source_outline(meta_source: dict) -> str:
    """The paper's headings with their part, so plans can point to sections."""
    lines = [f"[{h['part']}] {h['text']}" for h in meta_source.get("headings", [])]
    return "\n".join(lines) or "(no headings found)"
