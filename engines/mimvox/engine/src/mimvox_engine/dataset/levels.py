from __future__ import annotations

from ..i18n import t

TOO_SHORT_MIN = 0.5
ZERO_SHOT_MIN = 3.0  # below this RVC training overfits and sounds metallic
GREAT_MIN = 10.0
LOW_COVERAGE = 0.80

LEVELS = ["too_short", "zero_shot", "trainable", "great"]
TRAINABLE_LEVELS = ("trainable", "great")


def level_for(minutes: float, coverage: float | None = None, low_coverage: float = LOW_COVERAGE) -> str:
    if minutes < TOO_SHORT_MIN:
        idx = 0
    elif minutes < ZERO_SHOT_MIN:
        idx = 1
    elif minutes < GREAT_MIN:
        idx = 2
    else:
        idx = 3
    if coverage is not None and coverage < low_coverage and idx >= 2:
        idx -= 1
    return LEVELS[idx]


def recommended_epochs(minutes: float) -> int:
    if minutes < ZERO_SHOT_MIN:
        return 0
    from ..training.plan import recommended_epochs as plan_epochs

    return plan_epochs(minutes)


def fmt_minutes(minutes: float) -> str:
    if minutes < 1.0:
        return t("dataset.duration_seconds", seconds=round(minutes * 60))
    return t("dataset.duration_minutes", minutes=f"{minutes:.1f}")


def message_for(minutes: float, level: str, extra: str = "", wpm: float = 145.0, unit: str = "words") -> str:
    took = fmt_minutes(minutes)
    if level == "too_short":
        per_min = int(wpm / 10.0 + 0.5) * 10
        if unit == "characters":
            text = t("dataset.level.too_short_characters", duration=took, per_minute=per_min)
        else:
            text = t("dataset.level.too_short_words", duration=took, per_minute=per_min)
    elif level == "zero_shot":
        text = t("dataset.level.zero_shot", duration=took, minutes=f"{ZERO_SHOT_MIN:.0f}")
    elif level == "trainable":
        text = t("dataset.level.trainable", duration=took, minutes=f"{GREAT_MIN:.0f}")
    else:
        text = t("dataset.level.great", duration=took)
    return f"{text} {extra}".strip()
