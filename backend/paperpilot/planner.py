"""Revision plan working back from the exam date. Pure: no clock, no database."""
from datetime import date, timedelta

HOURS_PER_TOPIC = 2


def plan(topics: list[dict], today: date, exam: date, hours_per_day: float) -> dict:
    total = (exam - today).days
    if total < 1:
        raise ValueError("The exam date must be after today")
    ranked = [t["name"] for t in sorted(topics, key=lambda t: (-t["weight"], -t["frequency"], t["name"]))]
    per_day = max(1, int(hours_per_day // HOURS_PER_TOPIC))
    revision = max(1, total // 5)
    study = total - revision
    # With only the eve of the exam left, that day is a revision day of the heaviest topics.
    fit, left_out = ranked[:per_day * max(study, 1)], ranked[per_day * max(study, 1):]

    days = []
    base, extra = divmod(len(fit), study) if study else (0, 0)
    start = 0
    for i in range(study):
        size = base + (i < extra)
        days.append({"date": today + timedelta(i), "type": "study", "topics": fit[start:start + size]})
        start += size
    days += [{"date": today + timedelta(study + i), "type": "revision", "topics": fit} for i in range(revision)]
    return {"days": days, "left_out": left_out}
