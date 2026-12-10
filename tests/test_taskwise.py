"""Automated test suite for TaskWise backend, ML pipeline, scheduler, and UI pages."""

from __future__ import annotations

import sys
from datetime import datetime, timedelta
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import pytest

from database import (
    create_task,
    delete_task,
    get_all_tasks,
    get_task_by_id,
    init_db,
    load_sample_tasks,
    update_task,
    update_task_status,
)
from ml_model import (
    FEATURE_NAMES,
    PRIORITY_CLASSES,
    extract_features,
    load_model_bundle,
    parse_deadline_str,
    predict_priority,
    train_and_save_model,
)
from scheduler import (
    analyze_deadline,
    build_weekly_workload_series,
    generate_ai_recommendation,
    get_deadline_monitoring_summary,
    get_todays_priority_tasks,
    schedule_tasks,
)


def test_ml_train_save_load_and_predict(tmp_path: Path) -> None:
    model_path = tmp_path / "priority_model.pkl"
    bundle = train_and_save_model(n_samples=600, random_state=42, model_path=model_path)

    assert model_path.exists()
    assert bundle["train_size"] + bundle["test_size"] == 600
    assert bundle["metrics"]["accuracy"] >= 0.80
    assert set(bundle["feature_names"]) == set(FEATURE_NAMES)

    loaded = load_model_bundle(model_path=model_path)
    assert loaded["metrics"]["accuracy"] == bundle["metrics"]["accuracy"]

    # Urgent, hard, heavy task should predict High priority
    now = datetime(2026, 12, 9, 12, 0, 0)
    urgent_prio, probs = predict_priority(
        deadline=now + timedelta(hours=18),
        difficulty="Hard",
        estimated_hours=5.0,
        category="Academic",
        description="Complete full AIML assignment with evaluation and confusion matrix.",
        bundle=loaded,
        reference_time=now,
    )
    assert urgent_prio == "High"
    assert set(probs.keys()) == set(PRIORITY_CLASSES)
    assert pytest.approx(sum(probs.values()), abs=0.02) == 1.0

    # Far-off, easy, short personal task should predict Low priority
    low_prio, _ = predict_priority(
        deadline=now + timedelta(days=10),
        difficulty="Easy",
        estimated_hours=0.5,
        category="Personal",
        description="Tidy desk.",
        bundle=loaded,
        reference_time=now,
    )
    assert low_prio == "Low"


def test_ml_corrupted_model_recovers(tmp_path: Path) -> None:
    bad_path = tmp_path / "corrupt.pkl"
    bad_path.write_text("not-a-valid-pickle", encoding="utf-8")

    recovered = load_model_bundle(model_path=bad_path)
    assert "model" in recovered
    assert bad_path.exists()


def test_feature_extraction_and_invalid_date() -> None:
    with pytest.raises(ValueError):
        parse_deadline_str("not-a-date")

    feats = extract_features(
        deadline="2026-12-10 18:00:00",
        difficulty="Hard",
        estimated_hours=4.0,
        category="Academic",
        description="Test description",
        reference_time=datetime(2026, 12, 9, 18, 0, 0),
    )
    assert feats["remaining_hours"] == 24.0
    assert feats["difficulty_num"] == 3.0
    assert feats["workload_indicator"] == 4.0


def test_database_crud_and_validation(tmp_path: Path) -> None:
    db_path = tmp_path / "test_taskwise.db"
    init_db(db_path)
    assert get_all_tasks(db_path) == []

    with pytest.raises(ValueError):
        create_task(
            title="   ",
            description="",
            category="Academic",
            deadline=datetime.now() + timedelta(days=1),
            difficulty="Medium",
            estimated_hours=2.0,
            predicted_priority="Medium",
            db_path=db_path,
        )

    with pytest.raises(ValueError):
        create_task(
            title="Invalid Hours",
            description="",
            category="Academic",
            deadline=datetime.now() + timedelta(days=1),
            difficulty="Medium",
            estimated_hours=0,
            predicted_priority="Medium",
            db_path=db_path,
        )

    tid = create_task(
        title="Write Unit Tests",
        description="Verify CRUD and scheduler.",
        category="Work",
        deadline=datetime(2026, 12, 11, 16, 0, 0),
        difficulty="Medium",
        estimated_hours=2.5,
        predicted_priority="Medium",
        status="Pending",
        db_path=db_path,
    )
    fetched = get_task_by_id(tid, db_path)
    assert fetched is not None
    assert fetched["title"] == "Write Unit Tests"

    updated = update_task(
        task_id=tid,
        title="Write Comprehensive Unit Tests",
        description="Updated scope",
        category="Project",
        deadline=datetime(2026, 12, 10, 12, 0, 0),
        difficulty="Hard",
        estimated_hours=3.5,
        predicted_priority="High",
        status="In Progress",
        db_path=db_path,
    )
    assert updated is True
    fetched_after = get_task_by_id(tid, db_path)
    assert fetched_after is not None
    assert fetched_after["predicted_priority"] == "High"
    assert fetched_after["status"] == "In Progress"

    assert update_task_status(tid, "Completed", db_path) is True
    assert get_task_by_id(tid, db_path)["status"] == "Completed"

    assert delete_task(tid, db_path) is True
    assert get_all_tasks(db_path) == []


def test_sample_tasks_and_scheduler_behavior(tmp_path: Path) -> None:
    db_path = tmp_path / "sample.db"
    model_path = tmp_path / "model.pkl"
    bundle = train_and_save_model(n_samples=600, random_state=42, model_path=model_path)
    now = datetime(2026, 12, 9, 10, 0, 0)

    count = load_sample_tasks(
        lambda **kwargs: predict_priority(bundle=bundle, **kwargs),
        db_path=db_path,
        reference_time=now,
    )
    assert count == 4

    # Calling again should not duplicate existing sample tasks
    assert (
        load_sample_tasks(
            lambda **kwargs: predict_priority(bundle=bundle, **kwargs),
            db_path=db_path,
            reference_time=now,
        )
        == 0
    )

    # Add one overdue task and one completed task
    create_task(
        title="Missed Quiz",
        description="Past due",
        category="Academic",
        deadline=now - timedelta(hours=5),
        difficulty="Medium",
        estimated_hours=1.0,
        predicted_priority="High",
        status="Pending",
        db_path=db_path,
    )
    create_task(
        title="Done Task",
        description="Already finished",
        category="Personal",
        deadline=now + timedelta(hours=4),
        difficulty="Easy",
        estimated_hours=1.0,
        predicted_priority="Low",
        status="Completed",
        db_path=db_path,
    )

    tasks = get_all_tasks(db_path)
    plan = schedule_tasks(tasks, available_hours=6.0, reference_time=now)

    # Completed tasks are not scheduled; overdue tasks are separated
    upcoming_titles = [t["title"] for t in plan["ranked_upcoming"]]
    overdue_titles = [t["title"] for t in plan["overdue_tasks"]]
    assert "Done Task" not in upcoming_titles
    assert "Missed Quiz" not in upcoming_titles
    assert overdue_titles == ["Missed Quiz"]
    assert upcoming_titles[0] == "Complete AIML Assignment"

    rec = generate_ai_recommendation(tasks, reference_time=now)
    assert "Complete AIML Assignment" in rec["message"]
    assert rec["overdue_count"] == 1

    monitoring = get_deadline_monitoring_summary(tasks, reference_time=now)
    assert len(monitoring["overdue"]) == 1
    assert len(monitoring["completed"]) == 1

    todays = get_todays_priority_tasks(tasks, reference_time=now)
    assert len(todays) > 0
    weekly = build_weekly_workload_series(tasks, reference_time=now)
    assert len(weekly) == 7


def test_empty_database_edge_cases() -> None:
    now = datetime(2026, 12, 9, 10, 0, 0)
    plan = schedule_tasks([], available_hours=6.0, reference_time=now)
    assert plan["ranked_upcoming"] == []
    assert plan["overdue_tasks"] == []

    rec = generate_ai_recommendation([], reference_time=now)
    assert rec["top_task"] is None

    weekly = build_weekly_workload_series([], reference_time=now)
    assert len(weekly) == 7
    assert all(row["Planned Hours"] == 0 for row in weekly)


def test_streamlit_pages_render_without_error() -> None:
    from streamlit.testing.v1 import AppTest
    from database import DB_PATH

    backup_bytes = DB_PATH.read_bytes() if DB_PATH.exists() else None
    if DB_PATH.exists():
        DB_PATH.unlink()

    try:
        # 1. Render all pages with an empty database
        for page_rel in [
            "app.py",
            "pages/1_Task_Management.py",
            "pages/2_Daily_Planner.py",
            "pages/3_ML_Insights.py",
        ]:
            at = AppTest.from_file(str(ROOT_DIR / page_rel), default_timeout=30)
            at.run()
            assert not at.exception, f"Empty-DB exception in {page_rel}: {at.exception}"

        # 2. Load sample tasks via the dashboard button and render all pages populated
        at_dash = AppTest.from_file(str(ROOT_DIR / "app.py"), default_timeout=30)
        at_dash.run()
        sidebar_btn = next(b for b in at_dash.button if b.key == "sidebar_load_samples")
        sidebar_btn.click().run()
        assert not at_dash.exception

        for page_rel in [
            "app.py",
            "pages/1_Task_Management.py",
            "pages/2_Daily_Planner.py",
            "pages/3_ML_Insights.py",
        ]:
            at = AppTest.from_file(str(ROOT_DIR / page_rel), default_timeout=30)
            at.run()
            assert not at.exception, f"Populated-DB exception in {page_rel}: {at.exception}"
            for md in at.markdown:
                if "<div" in md.value:
                    for line in md.value.splitlines():
                        assert not line.startswith("    "), (
                            f"Indented HTML line in {page_rel} would render as code block: {line!r}"
                        )
    finally:
        if backup_bytes is not None:
            DB_PATH.write_bytes(backup_bytes)
        else:
            if DB_PATH.exists():
                DB_PATH.unlink()
            init_db(DB_PATH)

