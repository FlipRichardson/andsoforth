"""Valid example outputs of the LLM steps, for tests with the fake client."""
import copy


def brief_dict() -> dict:
    facts = [
        ("F1", "For a fixed compute budget, model size and training tokens should be scaled equally.", "Section 3, page 4", "result"),
        ("F2", "Chinchilla has 70 billion parameters and was trained on 1.4 trillion tokens.", "Section 4.1, page 9", "setup"),
        ("F3", "Gopher has 280 billion parameters and was trained on 300 billion tokens.", "Table 1, page 2", "setup"),
        ("F4", "Chinchilla reaches 67.5% average accuracy on MMLU.", "Section 4.2.2, page 11", "result"),
        ("F5", "Three approaches give similar predictions for the optimal allocation.", "Table 2, page 8", "result"),
        ("F6", "Only one training run per configuration was affordable at the largest scale.", "Section 5, page 15", "limitation"),
    ]
    return {
        "research_question": "How should a fixed compute budget be split between model size and data?",
        "why_it_matters": "Training runs cost millions; the wrong split wastes most of it.",
        "method": {
            "intuition": {"text": "Train many models and look for the cheapest loss.", "fact_ids": ["F5"]},
            "how_it_works": {"text": "Three approaches: fixed sizes, isoFLOP profiles, a fitted loss.", "fact_ids": ["F5"]},
            "why_it_works": {"text": "Three independent estimates agree.", "fact_ids": ["F5"]},
            "whats_new": {"text": "Equal scaling instead of mostly growing the model.", "fact_ids": ["F1"]},
        },
        "facts": [{"id": i, "statement": s, "location": loc, "part": "main", "kind": k} for i, s, loc, k in facts],
        "key_result_ids": ["F1", "F4"],
        "one_thing_to_remember": "Most large models were too big for their data; grow both together.",
        "weaknesses": [{"text": "Few runs at the largest scale.", "fact_ids": ["F6"]}],
        "surprises": [{"text": "A model four times smaller wins.", "fact_ids": ["F2", "F3", "F4"]}],
        "terms": [{"term": "isoFLOP profile", "explanation": "Models that all cost the same compute."}],
        "analogies": [{"analogy": "Cooking for a fixed budget", "maps": "pot size vs ingredients",
                       "breaks_where": "food does not get better with more passes"}],
        "open_questions": ["Does this hold beyond language models?"],
        "appendix_highlights": [{"text": "Results hold on other datasets.", "fact_ids": []}],
        "prior_work": [{"work": "Kaplan et al. 2020, Scaling laws", "relation": "argued for growing the model faster"}],
    }


def plan_dict() -> dict:
    """A plan that passes all hard rules for the standard profile (cold open, playful)."""
    def seg(i, part, lead, words, moments, facts=("F1",), layer=None):
        return {
            "id": f"S{i}", "part": part, "title": f"Part {i}", "goal": f"Goal {i}", "lead": lead,
            "key_points": [{"text": f"Point {i}", "fact_ids": list(facts)}], "word_budget": words,
            "source_refs": ["Section 3"], "moments": [{"kind": k, "description": f"{k} here"} for k in moments],
            "layer": layer or ("build" if part == "key_idea" else None),
            # A segment with a worked example says that example's numbers too.
            "spoken_numbers": (["about one half", "a budget of one hundred", "ten over the root",
                                "eleven", "six point three"]
                               if any(m == "mini_example" for m in moments)
                               else ["about one half"] if part == "key_idea" else []),
        }
    return {
        "episode_title": "Smaller Model, More Data",
        "one_thing_to_remember": "Grow the model and the data together.",
        "cold_open_type": "surprising result",
        "disagreement": "Is one run per size enough? Theo says no, Nora says the three approaches agree.",
        "segments": [
            seg(1, "cold_open", "nora", 80, ["hook"]),
            seg(2, "problem", "theo", 330, ["one_thing_hint", "prediction"], ("F3",)),
            seg(3, "key_idea", "nora", 790, ["one_thing_worked_out", "analogy", "analogy_breaks",
                                              "mini_example", "interim_summary", "light_moment"], ("F1", "F5")),
            seg(4, "does_it_work", "theo", 450, ["disagreement", "light_moment"], ("F4", "F6")),
            seg(5, "so_what", "nora", 380, ["light_moment"], ("F2",)),
            seg(6, "wrap_up", "theo", 220, ["one_thing_repeated", "cold_open_callback"]),
        ],
    }


def plan_context(**overrides) -> dict:
    ctx = {
        "arc": ["cold_open", "problem", "key_idea", "does_it_work", "so_what", "wrap_up"],
        "cold_open": True, "banter": "playful",
        "cold_open_types": ["surprising result", "everyday situation", "Theo's skepticism",
                            "a question to the other host"],
        "fact_ids": {f"F{i}" for i in range(1, 7)}, "target_words": 2250, "tolerance": 0.3,
    }
    ctx.update(overrides)
    return ctx


def deep(d: dict) -> dict:
    return copy.deepcopy(d)
