"""TaskWise — Main SaaS Productivity Dashboard."""

from __future__ import annotations

from datetime import datetime

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from database import get_all_tasks, init_db, load_sample_tasks, update_task_status
from ml_model import load_model_bundle, predict_priority
from scheduler import (
    build_weekly_workload_series,
    generate_ai_recommendation,
    get_deadline_monitoring_summary,
    get_todays_priority_tasks,
    schedule_tasks,
)
from ui_components import (
    inject_custom_css,
    render_ai_recommendation_card,
    render_kpi_grid,
    render_raw_html,
    render_section_header,
    render_sidebar,
    render_task_card,
)

st.set_page_config(
    page_title="TaskWise — Smart Task Priority & Deadline Predictor",
    page_icon="✦",
    layout="wide",
    initial_sidebar_state="expanded",
)

init_db()
model_bundle = load_model_bundle()
inject_custom_css()
render_sidebar()

now = datetime.now()
tasks = get_all_tasks()
monitoring = get_deadline_monitoring_summary(tasks, reference_time=now)
all_analyzed = monitoring["all_analyzed"]

# --- A. Welcome Section ---
hour = now.hour
if hour < 12:
    greeting_msg = "Start strong — focus on your highest-impact tasks before distractions pile up."
elif hour < 17:
    greeting_msg = "Keep your momentum going — tackle urgent priorities one focused block at a time."
else:
    greeting_msg = "Wrap up critical deadlines and set yourself up for a calm, organized tomorrow."

render_raw_html(
    f"""
    <div class="tw-hero">
        <div class="tw-hero-date">{now.strftime("%A, %B %d, %Y")} · {now.strftime("%I:%M %p")}</div>
        <h1 class="tw-hero-title">Welcome to TaskWise</h1>
        <p class="tw-hero-sub">{greeting_msg}</p>
    </div>
    """
)

# Onboarding banner when database is empty
if not tasks:
    st.info(
        "Your workspace is currently empty. Load the 4 sample demonstration tasks or head to "
        "**Task Management** in the sidebar to create your own tasks."
    )
    if st.button("Load 4 Sample Demonstration Tasks", type="primary"):
        inserted = load_sample_tasks(
            lambda **kwargs: predict_priority(bundle=model_bundle, **kwargs)
        )
        st.success(f"Loaded {inserted} sample tasks with ML-predicted priorities.")
        st.rerun()

# --- Deadline Monitoring Warnings ---
overdue_list = monitoring["overdue"]
due_today_list = monitoring["due_today"]
due_24h_list = monitoring["due_24h"]
due_3d_list = monitoring["due_3d"]

if overdue_list:
    overdue_titles = ", ".join(t["title"] for t in overdue_list[:3])
    suffix = f" (+{len(overdue_list) - 3} more)" if len(overdue_list) > 3 else ""
    st.error(
        f"**Overdue Alert:** {len(overdue_list)} task(s) have passed their deadline "
        f"({overdue_titles}{suffix}). Review them in **Daily Planner** or **Task Management**."
    )
if due_today_list:
    today_titles = ", ".join(t["title"] for t in due_today_list[:3])
    st.warning(f"**Due Today:** {len(due_today_list)} task(s) due today — {today_titles}.")
elif due_24h_list:
    soon_titles = ", ".join(t["title"] for t in due_24h_list[:3])
    st.warning(f"**Due Within 24 Hours:** {len(due_24h_list)} task(s) — {soon_titles}.")
elif due_3d_list:
    st.info(f"**Upcoming Deadlines:** {len(due_3d_list)} task(s) due within the next 3 days.")

# --- B. Summary Cards (Equal-height 5-card grid) ---
total_tasks = len(all_analyzed)
completed_tasks = sum(1 for t in all_analyzed if t["status"] == "Completed")
pending_only = sum(1 for t in all_analyzed if t["status"] == "Pending")
in_progress_only = sum(1 for t in all_analyzed if t["status"] == "In Progress")
pending_active_tasks = pending_only + in_progress_only
overdue_count = len(overdue_list)
high_prio_active = sum(
    1 for t in all_analyzed if t["predicted_priority"] == "High" and t["status"] != "Completed"
)
high_prio_total = sum(1 for t in all_analyzed if t["predicted_priority"] == "High")
completion_pct = round((completed_tasks / total_tasks) * 100) if total_tasks else 0

render_kpi_grid(
    [
        {
            "label": "Total Tasks",
            "value": total_tasks,
            "subtitle": "All tracked tasks",
            "accent": "#172554",
        },
        {
            "label": "Completed Tasks",
            "value": completed_tasks,
            "subtitle": f"{completion_pct}% completion rate",
            "accent": "#059669" if completed_tasks else "#172554",
        },
        {
            "label": "Pending Tasks",
            "value": pending_active_tasks,
            "subtitle": f"{pending_only} Pending · {in_progress_only} Active",
            "accent": "#2563EB" if pending_active_tasks else "#172554",
        },
        {
            "label": "Overdue Tasks",
            "value": overdue_count,
            "subtitle": "Needs immediate action" if overdue_count else "All deadlines on track",
            "accent": "#DC2626" if overdue_count else "#172554",
        },
        {
            "label": "High Priority Tasks",
            "value": high_prio_active,
            "subtitle": f"{high_prio_total} total predicted High",
            "accent": "#D97706" if high_prio_active else "#172554",
        },
    ]
)

# --- D. AI Recommendation Section ---
rec = generate_ai_recommendation(tasks, reference_time=now)
render_ai_recommendation_card(rec)

# --- C. Today's Priority Tasks & Smart Top 3 ---
left_col, right_col = st.columns([1.4, 1.0], gap="large")

with left_col:
    todays_tasks = get_todays_priority_tasks(tasks, limit=5, reference_time=now)
    render_section_header(
        "Today's Priority Tasks",
        icon="◎",
        meta=f"{len(todays_tasks)} shown" if todays_tasks else "Empty",
    )

    if not todays_tasks:
        st.info("No upcoming tasks scheduled for today. Add tasks in **Task Management** to get started.")
    else:
        for task in todays_tasks:
            card_col, btn_col = st.columns([5.2, 1.15])
            with card_col:
                render_task_card(task)
            with btn_col:
                st.markdown("<div style='height:0.65rem;'></div>", unsafe_allow_html=True)
                if task["status"] != "Completed":
                    if st.button("Complete", key=f"dash_done_{task['id']}", use_container_width=True):
                        update_task_status(task["id"], "Completed")
                        st.rerun()
                else:
                    st.success("Done")

with right_col:
    schedule = schedule_tasks(tasks, available_hours=6.0, reference_time=now)
    ranked = schedule["ranked_upcoming"][:3]
    render_section_header(
        "Smart Order",
        icon="✦",
        meta=f"Top {len(ranked)} Next" if ranked else "No pending",
    )

    if not ranked:
        st.info("No pending upcoming tasks to rank.")
    else:
        for item in ranked:
            render_task_card(
                item,
                rank_prefix=f"#{item['rank']} · ",
                reason=item["selection_reason"],
            )

    if schedule["overdue_tasks"]:
        with st.expander(f"Overdue Tasks ({len(schedule['overdue_tasks'])})", expanded=True):
            for od in schedule["overdue_tasks"]:
                st.markdown(
                    f"- **{od['title']}** ({od['predicted_priority']} Priority · {od['time_label']} · {od['estimated_hours']:.1f}h)"
                )

st.markdown("<div style='height: 0.75rem;'></div>", unsafe_allow_html=True)

# --- E. Productivity Analytics ---
render_section_header("Productivity Analytics", icon="◫", meta="Live Workspace Metrics")

chart_font = dict(family="Inter, Plus Jakarta Sans, sans-serif", color="#172554", size=12)
chart_c1, chart_c2, chart_c3 = st.columns(3, gap="medium")

with chart_c1:
    st.markdown('<div class="tw-chart-label">Completed vs Pending Tasks</div>', unsafe_allow_html=True)
    if total_tasks == 0:
        fig_status = go.Figure()
        fig_status.add_annotation(text="No task data yet", showarrow=False, font=dict(size=13, color="#64748B"))
        fig_status.update_layout(height=285, margin=dict(t=15, b=15, l=15, r=15), paper_bgcolor="rgba(0,0,0,0)", font=chart_font)
    else:
        status_df = pd.DataFrame(
            {
                "Status": ["Completed", "In Progress", "Pending"],
                "Count": [completed_tasks, in_progress_only, pending_only],
            }
        )
        status_df = status_df[status_df["Count"] > 0]
        fig_status = px.pie(
            status_df,
            names="Status",
            values="Count",
            hole=0.58,
            color="Status",
            color_discrete_map={
                "Completed": "#059669",
                "In Progress": "#2563EB",
                "Pending": "#94A3B8",
            },
        )
        fig_status.update_traces(textposition="inside", textinfo="value+percent")
        fig_status.update_layout(
            height=285,
            margin=dict(t=15, b=15, l=10, r=10),
            paper_bgcolor="rgba(0,0,0,0)",
            font=chart_font,
            legend=dict(orientation="h", y=-0.12),
        )
    st.plotly_chart(fig_status, use_container_width=True, key="dash_chart_status")

with chart_c2:
    st.markdown('<div class="tw-chart-label">ML Priority Distribution</div>', unsafe_allow_html=True)
    if total_tasks == 0:
        fig_prio = go.Figure()
        fig_prio.add_annotation(text="No task data yet", showarrow=False, font=dict(size=13, color="#64748B"))
        fig_prio.update_layout(height=285, margin=dict(t=15, b=15, l=15, r=15), paper_bgcolor="rgba(0,0,0,0)", font=chart_font)
    else:
        prio_counts = {
            p: sum(1 for t in all_analyzed if t["predicted_priority"] == p)
            for p in ["High", "Medium", "Low"]
        }
        prio_df = pd.DataFrame(
            {"Priority": list(prio_counts.keys()), "Tasks": list(prio_counts.values())}
        )
        fig_prio = px.bar(
            prio_df,
            x="Priority",
            y="Tasks",
            color="Priority",
            text="Tasks",
            color_discrete_map={
                "High": "#DC2626",
                "Medium": "#D97706",
                "Low": "#059669",
            },
        )
        fig_prio.update_traces(textposition="outside")
        fig_prio.update_layout(
            height=285,
            showlegend=False,
            margin=dict(t=20, b=15, l=10, r=10),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=chart_font,
            yaxis=dict(dtick=1, gridcolor="#E2E8F0", title=""),
            xaxis=dict(title=""),
        )
    st.plotly_chart(fig_prio, use_container_width=True, key="dash_chart_priority")

with chart_c3:
    st.markdown('<div class="tw-chart-label">Weekly Productivity & Workload</div>', unsafe_allow_html=True)
    weekly_rows = build_weekly_workload_series(tasks, reference_time=now)
    weekly_df = pd.DataFrame(weekly_rows)
    if total_tasks == 0:
        fig_week = go.Figure()
        fig_week.add_annotation(text="No weekly workload yet", showarrow=False, font=dict(size=13, color="#64748B"))
        fig_week.update_layout(height=285, margin=dict(t=15, b=15, l=15, r=15), paper_bgcolor="rgba(0,0,0,0)", font=chart_font)
    else:
        fig_week = go.Figure()
        fig_week.add_bar(
            x=weekly_df["Day"],
            y=weekly_df["Pending / Active"],
            name="Active",
            marker_color="#2563EB",
        )
        fig_week.add_bar(
            x=weekly_df["Day"],
            y=weekly_df["Completed"],
            name="Completed",
            marker_color="#059669",
        )
        fig_week.add_scatter(
            x=weekly_df["Day"],
            y=weekly_df["Planned Hours"],
            name="Est. Hours",
            mode="lines+markers",
            yaxis="y2",
            line=dict(color="#D97706", width=2.2),
        )
        fig_week.update_layout(
            barmode="stack",
            height=285,
            margin=dict(t=20, b=15, l=10, r=10),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=chart_font,
            yaxis=dict(title="Tasks", dtick=1, gridcolor="#E2E8F0"),
            yaxis2=dict(title="Hours", overlaying="y", side="right", showgrid=False),
            legend=dict(orientation="h", y=-0.22),
        )
    st.plotly_chart(fig_week, use_container_width=True, key="dash_chart_weekly")
