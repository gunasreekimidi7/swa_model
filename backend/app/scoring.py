"""Server-side implementation of the SWA v1 scoring behavior."""
from __future__ import annotations

import json
from pathlib import Path

DIMENSIONS = ["SOC", "EXP", "CRE", "DRV", "REF", "FUN"]
DIMENSION_NAMES = {
    "SOC": "Social Spark", "EXP": "Explorer Energy", "CRE": "Creative Soul",
    "DRV": "Drive", "REF": "Inner Compass", "FUN": "Playful Chaos",
}
QUIZ_VERSION = "v1.0"
MODEL_VERSION = "swa-model-v1"
DATA = json.loads((Path(__file__).parent / "quiz_data.json").read_text(encoding="utf-8"))

# Match SWAPersonalityModel.prepareQuestions: extra choices get equal weight 1.
ADDED_OPTIONS = {
    0: "Plotting a talent of my own. My lore is different.",
    1: "Something else. My phone deserves its own documentary.",
    2: "Something else. Give me the mic and I'll explain.",
    3: "None of these. My personality is a limited edition.",
    4: "My life needs a title that hasn't been invented yet.",
    5: "Somewhere else. I'm claiming a different adventure.",
    6: "Something completely different. My algorithm knows me better.",
    7: "A world of my own. The writers could never.",
    8: "Something else. My ideal day is a different kind of vibe.",
    9: "I'm basically an original character. No comparisons.",
    10: "Something else. My spending habits are a different story.",
    12: "Something else. My ₹1 lakh plan is elite.",
    13: "Something else. My dream skill is underrated.",
    14: "Something else. My friends have their own lore about me.",
    15: "Something else. I feel most myself in my own way.",
    16: "Something else. I'm craving something different.",
    17: "Something else. People don't always get my vibe.",
    18: "Something else. I need a different kind of reset.",
    19: "My story, my rules. The rest is background noise.",
}

def prepared_questions():
    """Return a copy with precisely the options used by the original browser model."""
    questions = json.loads(json.dumps(DATA["questions"]))
    for index, question in enumerate(questions):
        if index in ADDED_OPTIONS:
            question["options"].append(ADDED_OPTIONS[index])
            question["weights"].append([1, 1, 1, 1, 1, 1])
        while len(question["weights"]) < len(question["options"]):
            question["weights"].append([1, 1, 1, 1, 1, 1])
    return questions

QUESTIONS = prepared_questions()

def calculate(answers: dict[int, list[int]]):
    """Same question averaging, positive-dimension count and Euclidean ranking as JS."""
    sums = dict.fromkeys(DIMENSIONS, 0.0)
    counts = dict.fromkeys(DIMENSIONS, 0)
    for qi, question in enumerate(QUESTIONS):
        selected = answers.get(qi, [])
        if not selected:
            continue
        averages = dict.fromkeys(DIMENSIONS, 0.0)
        for option_index in selected:
            weights = question["weights"][option_index]
            for di, dimension in enumerate(DIMENSIONS):
                averages[dimension] += weights[di] or 0
        for dimension in DIMENSIONS:
            averages[dimension] /= len(selected)
            if averages[dimension] > 0:
                sums[dimension] += averages[dimension]
                counts[dimension] += 1
    # JavaScript Math.round is floor(x + .5), unlike Python's bankers rounding.
    scores = {d: int((sums[d] / counts[d]) / 3 * 100 + 0.5) if counts[d] else 0 for d in DIMENSIONS}
    ranked = []
    for archetype in DATA["archetypes"]:
        profile = archetype.get("p") or []
        distance = sum((scores[d] - (profile[i] if i < len(profile) else 0)) ** 2 for i, d in enumerate(DIMENSIONS)) ** 0.5
        ranked.append({**archetype, "dist": distance})
    ranked.sort(key=lambda item: item["dist"])
    return {"scores": scores, "ranked": ranked}

def validate_answers(raw: dict):
    if not isinstance(raw, dict) or len(raw) != len(QUESTIONS):
        raise ValueError("Exactly 20 question answers are required.")
    answers = {}
    for key, selected in raw.items():
        try:
            qi = int(key)
        except (TypeError, ValueError) as exc:
            raise ValueError("Question IDs must be zero-based integers.") from exc
        if str(qi) != str(key) or not 0 <= qi < len(QUESTIONS):
            raise ValueError("Unknown question ID.")
        if not isinstance(selected, list) or len(selected) > 8:
            raise ValueError("Each question can contain at most 8 selected options.")
        if any(type(i) is not int or not 0 <= i < len(QUESTIONS[qi]["options"]) for i in selected):
            raise ValueError(f"Invalid option for question {qi}.")
        if len(set(selected)) != len(selected):
            raise ValueError("Duplicate options are not allowed.")
        answers[qi] = selected
    return answers
