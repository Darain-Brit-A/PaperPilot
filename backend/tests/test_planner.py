from datetime import date, timedelta

import pytest

from paperpilot.planner import plan

TODAY = date(2026, 1, 1)
TOPICS = [{"name": n, "weight": w, "frequency": 1} for n, w in (("A", .1), ("B", .5), ("C", .4))]


def test_heaviest_first_nothing_on_or_after_exam_day_last_days_revise():
    p = plan(TOPICS, TODAY, TODAY + timedelta(days=5), hours_per_day=2)
    assert [d["date"] for d in p["days"]] == [TODAY + timedelta(days=i) for i in range(5)]
    assert [d["type"] for d in p["days"]] == ["study"] * 4 + ["revision"]
    assert [t for d in p["days"] if d["type"] == "study" for t in d["topics"]] == ["B", "C", "A"]
    assert p["days"][-1]["topics"] == ["B", "C", "A"]
    assert p["left_out"] == []


def test_exam_tomorrow_is_one_revision_day_and_lists_what_does_not_fit():
    p = plan(TOPICS, TODAY, TODAY + timedelta(days=1), hours_per_day=4)
    assert p["days"] == [{"date": TODAY, "type": "revision", "topics": ["B", "C"]}]
    assert p["left_out"] == ["A"]


@pytest.mark.parametrize("offset", [0, -3])
def test_exam_today_or_past_is_refused(offset):
    with pytest.raises(ValueError):
        plan(TOPICS, TODAY, TODAY + timedelta(days=offset), hours_per_day=2)
