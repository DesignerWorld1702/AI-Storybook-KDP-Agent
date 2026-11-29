import importlib.util
from pathlib import Path

SPEC = importlib.util.spec_from_file_location("storybook_engine", Path(__file__).parents[1] / "storybook_engine.py")
engine = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(engine)


def test_outline_review_findings_become_scene_specific_repair_instructions():
    report = {
        "critical_issues": [
            {"number": 20, "reason": "kidnapping motive is unexplained", "evidence_quote": "Her sister is taken."},
            {"number": 34, "reason": "injury has no plot consequence", "evidence_quote": "Jim is wounded."},
            {"number": 46, "reason": "return is not a distinct event", "evidence_quote": "She returns home."},
        ]
    }
    instructions = engine.outline_issue_repair_instructions(report)
    assert "SCENE 20" in instructions and "kidnapping motive is unexplained" in instructions
    assert "Original beat (quote): Her sister is taken." in instructions
    assert "SCENE 34" in instructions and "injury has no plot consequence" in instructions
    assert "SCENE 46" in instructions and "return is not a distinct event" in instructions


def test_outline_repair_instructions_empty_when_no_issues():
    assert engine.outline_issue_repair_instructions({"critical_issues": []}) == "No reviewer issue-specific instructions were supplied."


def test_focused_duplicate_repair_changes_only_later_beat(monkeypatch):
    rows = [
        {"number": i, "beat": f"the team takes a unique action in scene {i} and finds a useful new clue"}
        for i in range(1, 51)
    ]
    rows[18]["beat"] = "the detective examines the broken lock and finds a hidden clue"
    rows[27]["beat"] = rows[18]["beat"]
    expected = "28 | the witness delivers the sealed evidence to the local police station for safe review"
    monkeypatch.setattr(engine, "cf_text", lambda prompt, max_tokens=180: expected)
    repaired = engine.repair_near_duplicate_outline_beats(
        rows, "Outline beats 19 and 28 are near-identical (similarity 0.97).", [], max_attempts=1
    )
    assert repaired is not None
    assert repaired[27]["beat"] == expected.split("|", 1)[1].strip()
    assert repaired[18]["beat"] == rows[18]["beat"]
    assert all(repaired[i] == rows[i] for i in range(50) if i != 27)


def test_focused_duplicate_repair_fails_closed_when_no_pair_is_named():
    rows = [{"number": i, "beat": f"unique beat {i} with a concrete action"} for i in range(1, 51)]
    assert engine.repair_near_duplicate_outline_beats(rows, "some unrelated validation error", [], 1) is None
