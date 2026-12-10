"""Smart scheduling engine, deadline monitoring, and AI recommendation logic."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from ml_model import parse_deadline_str

PRIORITY_WEIGHTS = {
    "High": 45.0,
    "Medium": 25.0,
    "Low": 10.0,
}

DIFFICULTY_WEIGHTS = {
    "Hard": 12.0,
    "Medium": 7.0,
    "Easy": 3.0,
}


def format_duration_delta(hours_delta: float) -> str:
    """Format a delta in hours into a concise human-readable string."""
    abs_hours = abs(hours_delta)
    if abs_hours < 1.0:
        minutes = max(1, int(round(abs_hours * 60)))
        return f"{minutes}m"
    if abs_hours < 24.0:
        hrs = int(abs_hours)
        mins = int(round((abs_hours - hrs) * 60))
        if mins == 60:
            hrs += 1
            mins = 0
        return f"{hrs}h {mins}m" if mins > 0 else f"{hrs}h"
    days = int(abs_hours // 24)
    rem_hrs = int(round(abs_hours % 24))
    if rem_hrs == 24:
        days += 1
        rem_hrs = 0
    return f"{days}d {rem_hrs}h" if rem_hrs > 0 else f"{days}d"


def analyze_deadline(
    task: dict[str, Any],
    reference_time: datetime | None = None,
) -> dict[str, Any]:
    """Enrich a task dictionary with deadline monitoring indicators."""
    now = reference_time or datetime.now()
    deadline_dt = parse_deadline_str(str(task["deadline"]))
    remaining_hours = (deadline_dt - now).total_seconds() / 3600.0
    status = task.get("status", "Pending")

    if status == "Completed":
        urgency_bucket = "Completed"
        time_label = "Completed"
        is_overdue = False
        is_due_today = deadline_dt.date() == now.date()
        is_due_24h = False
        is_due_3d = False
    elif remaining_hours < 0:
        urgency_bucket = "Overdue"
        time_label = f"Overdue by {format_duration_delta(remaining_hours)}"
        is_overdue = True
        is_due_today = False
        is_due_24h = False
        is_due_3d = False
    elif deadline_dt.date() == now.date():
        urgency_bucket = "Due Today"
        time_label = f"Due in {format_duration_delta(remaining_hours)}"
        is_overdue = False
        is_due_today = True
        is_due_24h = remaining_hours <= 24.0
        is_due_3d = True
    elif remaining_hours <= 24.0:
        urgency_bucket = "Due Within 24h"
        time_label = f"Due in {format_duration_delta(remaining_hours)}"
        is_overdue = False
        is_due_today = False
        is_due_24h = True
        is_due_3d = True
    elif remaining_hours <= 72.0:
        urgency_bucket = "Due Within 3 Days"
        time_label = f"Due in {format_duration_delta(remaining_hours)}"
        is_overdue = False
        is_due_today = False
        is_due_24h = False
        is_due_3d = True
    else:
        urgency_bucket = "Upcoming"
        time_label = f"Due in {format_duration_delta(remaining_hours)}"
        is_overdue = False
        is_due_today = False
        is_due_24h = False
        is_due_3d = False

    enriched = dict(task)
    enriched.update(
        {
            "deadline_dt": deadline_dt,
            "remaining_hours": round(remaining_hours, 2),
            "urgency_bucket": urgency_bucket,
            "time_label": time_label,
            "is_overdue": is_overdue,
            "is_due_today": is_due_today,
            "is_due_24h": is_due_24h,
            "is_due_3d": is_due_3d,
        }
    )
    return enriched


def get_deadline_monitoring_summary(
    tasks: list[dict[str, Any]],
    reference_time: datetime | None = None,
) -> dict[str, list[dict[str, Any]]]:
    """Group active tasks into deadline monitoring buckets."""
    analyzed = [analyze_deadline(t, reference_time=reference_time) for t in tasks]
    return {
        "overdue": [t for t in analyzed if t["urgency_bucket"] == "Overdue"],
        "due_today": [t for t in analyzed if t["urgency_bucket"] == "Due Today"],
        "due_24h": [
            t for t in analyzed if t["status"] != "Completed" and not t["is_overdue"] and t["is_due_24h"]
        ],
        "due_3d": [
            t for t in analyzed if t["status"] != "Completed" and not t["is_overdue"] and t["is_due_3d"]
        ],
        "completed": [t for t in analyzed if t["status"] == "Completed"],
        "all_analyzed": analyzed,
    }


def _build_selection_reason(
    task: dict[str, Any],
    rank: int,
    available_hours: float,
    fits_in_window: bool,
) -> str:
    """Create a transparent, plain-language explanation for why a task was ranked here."""
    reasons: list[str] = []

    priority = task.get("predicted_priority", "Medium")
    reasons.append(f"{priority} ML-predicted priority")

    rem_hrs = float(task["remaining_hours"])
    if task["is_due_today"]:
        reasons.append(f"due today ({task['time_label'].lower()})")
    elif rem_hrs <= 24:
        reasons.append(f"urgent deadline ({task['time_label'].lower()})")
    elif rem_hrs <= 72:
        reasons.append(f"upcoming deadline ({task['time_label'].lower()})")
    else:
        reasons.append(f"deadline {task['time_label'].lower()}")

    reasons.append(f"{task['difficulty']} difficulty")
    est = float(task["estimated_hours"])

    if fits_in_window:
        reasons.append(f"{est:.1f}h workload fits within your {available_hours:.1f}h daily window")
    elif est > available_hours:
        reasons.append(
            f"{est:.1f}h workload exceeds a single {available_hours:.1f}h session (start early)"
        )
    else:
        reasons.append(f"{est:.1f}h estimated duration")

    return f"Ranked #{rank} because it has " + ", ".join(reasons[:-1]) + f", and {reasons[-1]}."


def schedule_tasks(
    tasks: list[dict[str, Any]],
    available_hours: float = 6.0,
    reference_time: datetime | None = None,
) -> dict[str, Any]:
    """Rank pending upcoming tasks and separate overdue and completed tasks.

    Overdue tasks are intentionally separated from normal upcoming work so users
    address missed deadlines explicitly instead of silently mixing them into the
    normal schedule.
    """
    now = reference_time or datetime.now()
    analyzed = [analyze_deadline(t, reference_time=now) for t in tasks]

    completed = [t for t in analyzed if t["status"] == "Completed"]
    overdue = [t for t in analyzed if t["status"] != "Completed" and t["is_overdue"]]
    upcoming = [t for t in analyzed if t["status"] != "Completed" and not t["is_overdue"]]

    # Sort overdue tasks by priority weight first, then most recently overdue
    overdue.sort(
        key=lambda t: (
            -PRIORITY_WEIGHTS.get(t["predicted_priority"], 20.0),
            -t["remaining_hours"],
        )
    )

    scored_upcoming: list[dict[str, Any]] = []
    for task in upcoming:
        priority_pts = PRIORITY_WEIGHTS.get(task["predicted_priority"], 20.0)
        rem_hrs = max(0.0, float(task["remaining_hours"]))
        # Closer deadlines receive up to 35 points; decay smoothly over 140 hours
        proximity_pts = max(0.0, 35.0 - (rem_hrs * 0.25))
        if task["is_due_today"] or rem_hrs <= 24.0:
            proximity_pts += 10.0

        difficulty_pts = DIFFICULTY_WEIGHTS.get(task["difficulty"], 7.0)
        est_hours = float(task["estimated_hours"])
        in_progress_pts = 4.0 if task["status"] == "In Progress" else 0.0
        fit_pts = 5.0 if est_hours <= available_hours else 0.0

        # Slight tie-breaker favoring manageable workload completion momentum
        duration_pts = min(est_hours * 1.2, 8.0)

        total_score = round(
            priority_pts + proximity_pts + difficulty_pts + in_progress_pts + fit_pts + duration_pts,
            2,
        )
        scored_item = dict(task)
        scored_item["schedule_score"] = total_score
        scored_upcoming.append(scored_item)

    scored_upcoming.sort(
        key=lambda t: (-t["schedule_score"], t["remaining_hours"], -t["estimated_hours"])
    )

    remaining_capacity = max(float(available_hours), 0.5)
    ranked_tasks: list[dict[str, Any]] = []
    today_plan: list[dict[str, Any]] = []
    allocated_hours = 0.0

    for idx, item in enumerate(scored_upcoming, start=1):
        est = float(item["estimated_hours"])
        fits_window = (allocated_hours + est) <= remaining_capacity or (idx == 1 and est <= remaining_capacity * 1.25)
        item["rank"] = idx
        item["fits_today"] = fits_window
        item["selection_reason"] = _build_selection_reason(
            item, rank=idx, available_hours=remaining_capacity, fits_in_window=fits_window
        )
        ranked_tasks.append(item)

        if fits_window:
            today_plan.append(item)
            allocated_hours += est

    # Ensure at least the #1 task appears in today's recommended focus if upcoming tasks exist
    if not today_plan and ranked_tasks:
        first = dict(ranked_tasks[0])
        first["fits_today"] = False
        today_plan.append(first)
        allocated_hours = float(first["estimated_hours"])

    return {
        "ranked_upcoming": ranked_tasks,
        "today_recommended": today_plan,
        "overdue_tasks": overdue,
        "completed_tasks": completed,
        "allocated_hours": round(allocated_hours, 2),
        "total_pending_hours": round(sum(float(t["estimated_hours"]) for t in ranked_tasks), 2),
        "available_hours": round(remaining_capacity, 2),
    }


def generate_ai_recommendation(
    tasks: list[dict[str, Any]],
    available_hours: float = 6.0,
    reference_time: datetime | None = None,
) -> dict[str, Any]:
    """Generate a dynamic natural-language recommendation from live task data."""
    plan = schedule_tasks(tasks, available_hours=available_hours, reference_time=reference_time)
    ranked = plan["ranked_upcoming"]
    overdue = plan["overdue_tasks"]
    completed = plan["completed_tasks"]

    if not tasks:
        return {
            "headline": "No tasks scheduled yet",
            "message": (
                "Add your first task or load the sample demonstration tasks to receive "
                "ML-powered priority predictions and smart daily recommendations."
            ),
            "top_task": None,
            "overdue_count": 0,
        }

    if not ranked and not overdue and completed:
        return {
            "headline": "All tasks completed!",
            "message": (
                f"Great work — you have completed all {len(completed)} tracked tasks. "
                "Add new tasks whenever you're ready to plan your next milestone."
            ),
            "top_task": None,
            "overdue_count": 0,
        }

    if ranked:
        top = ranked[0]
        rem_hrs = float(top["remaining_hours"])
        if top["is_due_today"]:
            deadline_phrase = f"a deadline today ({top['time_label'].lower()})"
        elif rem_hrs <= 36:
            deadline_phrase = f"a close deadline ({top['time_label'].lower()})"
        elif rem_hrs <= 72:
            deadline_phrase = f"an upcoming deadline ({top['time_label'].lower()})"
        else:
            deadline_phrase = f"a deadline {top['time_label'].lower()}"

        difficulty_phrase = f"{top['difficulty'].lower()} difficulty"
        est = float(top["estimated_hours"])
        if est >= 3.0:
            workload_phrase = f"a considerable estimated workload ({est:.1f} hours)"
        elif est >= 1.5:
            workload_phrase = f"a moderate estimated workload ({est:.1f} hours)"
        else:
            workload_phrase = f"a quick estimated workload ({est:.1f} hours)"

        message = (
            f"Your **{top['title']}** should be your first priority because it has "
            f"{deadline_phrase}, {difficulty_phrase}, and {workload_phrase} "
            f"(ML Predicted Priority: **{top['predicted_priority']}**)."
        )
        if overdue:
            message += (
                f" Note: you also have **{len(overdue)} overdue task(s)** that need "
                "immediate rescheduling or completion."
            )

        return {
            "headline": f"Recommended First Priority: {top['title']}",
            "message": message,
            "top_task": top,
            "overdue_count": len(overdue),
        }

    # Only overdue tasks remain
    top_overdue = overdue[0]
    return {
        "headline": f"Immediate Attention Needed: {top_overdue['title']}",
        "message": (
            f"You have **{len(overdue)} overdue task(s)** and no upcoming pending tasks. "
            f"Start by resolving **{top_overdue['title']}** ({top_overdue['time_label'].lower()}, "
            f"{top_overdue['difficulty'].lower()} difficulty, {top_overdue['estimated_hours']:.1f}h workload) "
            "or update its deadline in Task Management."
        ),
        "top_task": top_overdue,
        "overdue_count": len(overdue),
    }


def get_todays_priority_tasks(
    tasks: list[dict[str, Any]],
    limit: int = 5,
    reference_time: datetime | None = None,
) -> list[dict[str, Any]]:
    """Select tasks that should be completed today for the main dashboard.

    Includes tasks due today (pending or completed today) plus the highest-ranked
    upcoming tasks so the dashboard always provides actionable daily focus.
    """
    now = reference_time or datetime.now()
    plan = schedule_tasks(tasks, available_hours=8.0, reference_time=now)
    analyzed_all = [analyze_deadline(t, reference_time=now) for t in tasks]

    selected_ids: set[int] = set()
    result: list[dict[str, Any]] = []

    # 1. Include tasks explicitly due today (pending first, then completed today)
    due_today_active = [
        t for t in plan["ranked_upcoming"] if t["is_due_today"]
    ]
    for task in due_today_active:
        if task["id"] not in selected_ids:
            selected_ids.add(task["id"])
            result.append(task)

    # 2. Fill up to `limit` with top smart-scheduled tasks for today's focus
    for task in plan["ranked_upcoming"]:
        if len(result) >= limit:
            break
        if task["id"] not in selected_ids:
            selected_ids.add(task["id"])
            result.append(task)

    # 3. Also show tasks due today that were already completed today (if space remains)
    due_today_done = [
        t for t in analyzed_all if t["status"] == "Completed" and t["deadline_dt"].date() == now.date()
    ]
    for task in due_today_done:
        if len(result) >= limit:
            break
        if task["id"] not in selected_ids:
            selected_ids.add(task["id"])
            result.append(task)

    return result


def build_weekly_workload_series(
    tasks: list[dict[str, Any]],
    reference_time: datetime | None = None,
) -> list[dict[str, Any]]:
    """Build a 7-day productivity and deadline workload breakdown starting today."""
    now = (reference_time or datetime.now()).replace(hour=0, minute=0, second=0, microsecond=0)
    analyzed = [analyze_deadline(t, reference_time=reference_time) for t in tasks]

    rows: list[dict[str, Any]] = []
    for offset in range(7):
        day = now + timedelta(days=offset)
        day_label = "Today" if offset == 0 else ("Tomorrow" if offset == 1 else day.strftime("%a %d"))
        day_tasks = [t for t in analyzed if t["deadline_dt"].date() == day.date()]
        completed_count = sum(1 for t in day_tasks if t["status"] == "Completed")
        pending_count = sum(1 for t in day_tasks if t["status"] != "Completed")
        planned_hours = round(sum(float(t["estimated_hours"]) for t in day_tasks), 2)

        rows.append(
            {
                "Day": day_label,
                "Date": day.strftime("%Y-%m-%d"),
                "Completed": completed_count,
                "Pending / Active": pending_count,
                "Planned Hours": planned_hours,
            }
        )

    return rows
