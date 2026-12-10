"""Task Management page — CRUD operations, filtering, and ML priority prediction."""

from __future__ import annotations

from datetime import datetime, time, timedelta

import streamlit as st

from database import (
    CATEGORIES,
    DIFFICULTIES,
    PRIORITIES,
    STATUSES,
    create_task,
    delete_task,
    get_all_tasks,
    init_db,
    load_sample_tasks,
    update_task,
    update_task_status,
)
from ml_model import load_model_bundle, parse_deadline_str, predict_priority
from scheduler import analyze_deadline
from ui_components import inject_custom_css, render_page_header, render_section_header, render_sidebar, render_task_card

st.set_page_config(
    page_title="Task Management — TaskWise",
    page_icon="📝",
    layout="wide",
)

init_db()
model_bundle = load_model_bundle()
inject_custom_css()
render_sidebar()

render_page_header(
    "📝 Task Management",
    "Create, edit, search, filter, and complete tasks with real-time Random Forest priority prediction.",
)

# --- Add New Task Form ---
with st.expander("➕ Add a New Task", expanded=True):
    with st.form("add_task_form", clear_on_submit=True):
        col1, col2 = st.columns([2, 1])
        with col1:
            new_title = st.text_input(
                "Task Title *",
                placeholder="e.g., Complete AIML Assignment",
                max_chars=150,
            )
            new_desc = st.text_area(
                "Task Description",
                placeholder="Add scope, deliverables, or key notes...",
                height=95,
            )
        with col2:
            new_category = st.selectbox("Category *", CATEGORIES, index=0)
            new_difficulty = st.selectbox("Difficulty *", DIFFICULTIES, index=1)
            new_hours = st.number_input(
                "Estimated Completion Time (hours) *",
                min_value=0.25,
                max_value=200.0,
                value=2.0,
                step=0.25,
            )

        d_col, t_col, s_col = st.columns(3)
        default_dt = datetime.now() + timedelta(days=1)
        with d_col:
            new_date = st.date_input("Deadline Date *", value=default_dt.date())
        with t_col:
            new_time = st.time_input("Deadline Time *", value=time(18, 0))
        with s_col:
            new_status = st.selectbox("Task Status *", STATUSES, index=0)

        submitted = st.form_submit_button("✨ Predict Priority & Save Task", type="primary")

        if submitted:
            if not new_title.strip():
                st.error("Please enter a valid Task Title.")
            else:
                try:
                    deadline_dt = datetime.combine(new_date, new_time)
                    predicted_prio, probs = predict_priority(
                        deadline=deadline_dt,
                        difficulty=new_difficulty,
                        estimated_hours=float(new_hours),
                        category=new_category,
                        description=new_desc,
                        bundle=model_bundle,
                    )
                    task_id = create_task(
                        title=new_title,
                        description=new_desc,
                        category=new_category,
                        deadline=deadline_dt,
                        difficulty=new_difficulty,
                        estimated_hours=float(new_hours),
                        predicted_priority=predicted_prio,
                        status=new_status,
                    )
                    conf = probs.get(predicted_prio, 0.0) * 100
                    st.success(
                        f"Task #{task_id} saved! ML Predicted Priority: **{predicted_prio}** "
                        f"({conf:.1f}% confidence)."
                    )
                    st.rerun()
                except ValueError as err:
                    st.error(f"Validation Error: {err}")

st.divider()

# --- Search & Filter Controls ---
render_section_header("All Tasks", icon="≡")
with st.container(border=True, key="tw_card_filters"):
    f_col1, f_col2, f_col3, f_col4 = st.columns([2, 1, 1, 1])

    with f_col1:
        search_query = st.text_input("🔍 Search by title", placeholder="Type task name...")
    with f_col2:
        filter_priority = st.selectbox("Filter by Priority", ["All"] + PRIORITIES)
    with f_col3:
        filter_status = st.selectbox("Filter by Status", ["All"] + STATUSES)
    with f_col4:
        filter_category = st.selectbox("Filter by Category", ["All"] + CATEGORIES)

all_tasks = get_all_tasks()

if not all_tasks:
    st.info("No tasks in the database yet. Add one above or load sample demonstration tasks.")
    if st.button("📥 Load Sample Tasks", key="tm_load_samples"):
        inserted = load_sample_tasks(
            lambda **kwargs: predict_priority(bundle=model_bundle, **kwargs)
        )
        st.success(f"Inserted {inserted} sample tasks.")
        st.rerun()
else:
    analyzed_tasks = [analyze_deadline(t) for t in all_tasks]

    filtered = []
    q = search_query.strip().lower()
    for task in analyzed_tasks:
        if q and q not in task["title"].lower():
            continue
        if filter_priority != "All" and task["predicted_priority"] != filter_priority:
            continue
        if filter_status != "All" and task["status"] != filter_status:
            continue
        if filter_category != "All" and task["category"] != filter_category:
            continue
        filtered.append(task)

    st.caption(f"Showing **{len(filtered)}** of **{len(all_tasks)}** total tasks.")

    if not filtered:
        st.warning("No tasks match your current search or filter criteria.")
    else:
        for task in filtered:
            tid = task["id"]
            render_task_card(task)

            act1, act2, act3, _ = st.columns([1.2, 1.2, 1.2, 3.4])
            with act1:
                if task["status"] != "Completed":
                    if st.button("✅ Mark Completed", key=f"complete_{tid}", use_container_width=True):
                        update_task_status(tid, "Completed")
                        st.rerun()
                else:
                    if st.button("↩️ Reopen Task", key=f"reopen_{tid}", use_container_width=True):
                        update_task_status(tid, "Pending")
                        st.rerun()

            with act2:
                edit_toggle_key = f"show_edit_{tid}"
                if st.button("✏️ Edit Task", key=f"edit_btn_{tid}", use_container_width=True):
                    st.session_state[edit_toggle_key] = not st.session_state.get(edit_toggle_key, False)

            with act3:
                if st.button("🗑️ Delete", key=f"del_{tid}", use_container_width=True):
                    delete_task(tid)
                    st.session_state.pop(f"show_edit_{tid}", None)
                    st.success(f"Deleted '{task['title']}'.")
                    st.rerun()

            if st.session_state.get(f"show_edit_{tid}", False):
                existing_dt = parse_deadline_str(task["deadline"])
                with st.form(f"edit_form_{tid}"):
                    st.markdown(f"**Editing Task #{tid}**")
                    ec1, ec2 = st.columns([2, 1])
                    with ec1:
                        e_title = st.text_input("Task Title *", value=task["title"], max_chars=150)
                        e_desc = st.text_area("Task Description", value=task.get("description", ""), height=85)
                    with ec2:
                        e_cat = st.selectbox(
                            "Category *",
                            CATEGORIES,
                            index=CATEGORIES.index(task["category"]) if task["category"] in CATEGORIES else 0,
                        )
                        e_diff = st.selectbox(
                            "Difficulty *",
                            DIFFICULTIES,
                            index=DIFFICULTIES.index(task["difficulty"]) if task["difficulty"] in DIFFICULTIES else 1,
                        )
                        e_hours = st.number_input(
                            "Estimated Hours *",
                            min_value=0.25,
                            max_value=200.0,
                            value=float(task["estimated_hours"]),
                            step=0.25,
                        )

                    ed1, ed2, ed3 = st.columns(3)
                    with ed1:
                        e_date = st.date_input("Deadline Date *", value=existing_dt.date())
                    with ed2:
                        e_time = st.time_input("Deadline Time *", value=existing_dt.time().replace(second=0, microsecond=0))
                    with ed3:
                        e_status = st.selectbox(
                            "Task Status *",
                            STATUSES,
                            index=STATUSES.index(task["status"]) if task["status"] in STATUSES else 0,
                        )

                    save_col, cancel_col = st.columns([1, 4])
                    save_clicked = save_col.form_submit_button("💾 Save Changes", type="primary")
                    cancel_clicked = cancel_col.form_submit_button("Cancel")

                    if cancel_clicked:
                        st.session_state[f"show_edit_{tid}"] = False
                        st.rerun()

                    if save_clicked:
                        if not e_title.strip():
                            st.error("Task title cannot be empty.")
                        else:
                            try:
                                new_dl = datetime.combine(e_date, e_time)
                                new_prio, _ = predict_priority(
                                    deadline=new_dl,
                                    difficulty=e_diff,
                                    estimated_hours=float(e_hours),
                                    category=e_cat,
                                    description=e_desc,
                                    bundle=model_bundle,
                                )
                                update_task(
                                    task_id=tid,
                                    title=e_title,
                                    description=e_desc,
                                    category=e_cat,
                                    deadline=new_dl,
                                    difficulty=e_diff,
                                    estimated_hours=float(e_hours),
                                    predicted_priority=new_prio,
                                    status=e_status,
                                )
                                st.session_state[f"show_edit_{tid}"] = False
                                st.success(f"Updated '{e_title}' (Predicted Priority: {new_prio}).")
                                st.rerun()
                            except ValueError as err:
                                st.error(f"Validation Error: {err}")

            st.markdown("<div style='height:0.35rem;'></div>", unsafe_allow_html=True)
