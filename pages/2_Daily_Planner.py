"""Daily AI Planner page — Smart task execution order and deadline monitoring."""

from __future__ import annotations

from datetime import datetime

import streamlit as st

from database import get_all_tasks, init_db, update_task_status
from scheduler import (
    generate_ai_recommendation,
    get_deadline_monitoring_summary,
    schedule_tasks,
)
from ui_components import (
    inject_custom_css,
    render_ai_recommendation_card,
    render_kpi_grid,
    render_page_header,
    render_section_header,
    render_sidebar,
    render_task_card,
)

st.set_page_config(
    page_title="Daily AI Planner — TaskWise",
    page_icon="🗓️",
    layout="wide",
)

init_db()
inject_custom_css()
render_sidebar()

render_page_header(
    "🗓️ Daily AI Planner",
    "Automatically generates an optimal execution order from your pending tasks based on ML priority, deadline proximity, difficulty, and available daily hours.",
)

# Controls bar
with st.container(border=True, key="tw_card_planner_controls"):
    ctrl1, ctrl2 = st.columns([2.2, 1.0], vertical_alignment="bottom")
    with ctrl1:
        available_hours = st.slider(
            "Available Focus Time Today (hours)",
            min_value=1.0,
            max_value=14.0,
            value=float(st.session_state.get("planner_hours", 6.0)),
            step=0.5,
        )
        st.session_state["planner_hours"] = available_hours
    with ctrl2:
        generate_clicked = st.button("⚡ Generate Today's Plan", type="primary", use_container_width=True)

now = datetime.now()
if generate_clicked:
    st.session_state["last_plan_generated_at"] = now.strftime("%I:%M:%S %p")
    st.toast("Today's AI schedule refreshed using latest tasks!", icon="⚡")

if st.session_state.get("last_plan_generated_at"):
    st.caption(f"Plan generated at **{st.session_state['last_plan_generated_at']}** on {now.strftime('%B %d, %Y')}.")

tasks = get_all_tasks()
plan = schedule_tasks(tasks, available_hours=available_hours, reference_time=now)
monitoring = get_deadline_monitoring_summary(tasks, reference_time=now)
rec = generate_ai_recommendation(tasks, available_hours=available_hours, reference_time=now)

# KPI summary row
od_count = len(plan["overdue_tasks"])
render_kpi_grid(
    [
        {
            "label": "Today's Recommended",
            "value": len(plan["today_recommended"]),
            "subtitle": f"Of {len(plan['ranked_upcoming'])} upcoming",
            "accent": "#2563EB",
        },
        {
            "label": "Today's Workload",
            "value": f"{plan['allocated_hours']:.1f}h",
            "subtitle": f"Target: {plan['available_hours']:.1f}h",
            "accent": "#172554",
        },
        {
            "label": "Pending Backlog",
            "value": f"{plan['total_pending_hours']:.1f}h",
            "subtitle": "All upcoming tasks",
            "accent": "#172554",
        },
        {
            "label": "Overdue Tasks",
            "value": od_count,
            "subtitle": "Separated from schedule" if od_count else "Zero overdue tasks",
            "accent": "#DC2626" if od_count else "#059669",
        },
        {
            "label": "Completed Tasks",
            "value": len(plan["completed_tasks"]),
            "subtitle": "Already finished",
            "accent": "#059669",
        },
    ]
)

# AI Recommendation banner
render_ai_recommendation_card(rec)

# --- Main Columns: Today's Recommended Execution Order + Deadlines ---
col_plan, col_deadlines = st.columns([1.5, 1.0], gap="large")

with col_plan:
    render_section_header("Suggested Execution Order", icon="✦", meta=f"{len(plan['ranked_upcoming'])} tasks")
    ranked_upcoming = plan["ranked_upcoming"]

    if not ranked_upcoming:
        st.info("No upcoming pending tasks found. Add tasks or check the Overdue section below.")
    else:
        st.caption(
            "Tasks are scored transparently using ML Priority (45 pts), Deadline Proximity (up to 45 pts), "
            "Difficulty (up to 12 pts), In-Progress momentum (4 pts), and Daily Window Fit (5 pts)."
        )
        for item in ranked_upcoming:
            badge_note = (
                "Recommended for Today's Window"
                if item["fits_today"]
                else "Queued for Next Available Session"
            )
            c_card, c_btn = st.columns([5.0, 1.2])
            with c_card:
                render_task_card(
                    item,
                    rank_prefix=f"#{item['rank']} · ",
                    reason=f"[{badge_note} · Score {item['schedule_score']}] {item['selection_reason']}",
                )
            with c_btn:
                st.markdown("<div style='height:0.65rem;'></div>", unsafe_allow_html=True)
                if st.button("✅ Done", key=f"plan_done_{item['id']}", use_container_width=True):
                    update_task_status(item["id"], "Completed")
                    st.rerun()

with col_deadlines:
    render_section_header("Upcoming Deadlines", icon="◷")
    due_today = monitoring["due_today"]
    due_24h = monitoring["due_24h"]
    due_3d = monitoring["due_3d"]

    if not (due_today or due_24h or due_3d):
        st.success("No urgent deadlines in the next 3 days.")
    else:
        with st.container(border=True, key="tw_card_deadlines"):
            if due_today:
                st.markdown("**Due Today**")
                for t in due_today:
                    st.warning(f"**{t['title']}** — {t['time_label']} ({t['predicted_priority']} Priority)")
            if due_24h:
                st.markdown("**Due Within 24 Hours**")
                for t in due_24h:
                    if not t["is_due_today"]:
                        st.warning(f"**{t['title']}** — {t['time_label']} ({t['predicted_priority']} Priority)")
            if due_3d:
                st.markdown("**Due Within 3 Days**")
                for t in due_3d:
                    if not t["is_due_24h"] and not t["is_due_today"]:
                        st.info(f"**{t['title']}** — {t['time_label']} ({t['predicted_priority']} Priority)")

    st.markdown("<div style='height: 0.75rem;'></div>", unsafe_allow_html=True)
    render_section_header("Overdue Tasks", icon="!")
    overdue_tasks = plan["overdue_tasks"]
    if not overdue_tasks:
        st.success("No overdue tasks! All deadlines are currently on track.")
    else:
        st.caption(
            "Overdue tasks are intentionally separated from normal upcoming work. "
            "Complete them immediately or update their deadlines in Task Management."
        )
        for od in overdue_tasks:
            render_task_card(od)
            if st.button(f"✅ Mark '{od['title']}' Completed", key=f"od_done_{od['id']}"):
                update_task_status(od["id"], "Completed")
                st.rerun()
