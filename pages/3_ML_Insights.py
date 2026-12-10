"""Machine Learning Insights page — Model metrics, confusion matrix, and feature importance."""

from __future__ import annotations

from datetime import datetime, timedelta

import pandas as pd
import plotly.express as px
import streamlit as st

from database import CATEGORIES, DIFFICULTIES, init_db, refresh_all_task_predictions
from ml_model import (
    FEATURE_LABELS,
    PRIORITY_CLASSES,
    extract_features,
    load_model_bundle,
    predict_priority,
    train_and_save_model,
)
from ui_components import inject_custom_css, render_kpi_grid, render_page_header, render_raw_html, render_section_header, render_sidebar

st.set_page_config(
    page_title="ML Insights — TaskWise",
    page_icon="🤖",
    layout="wide",
)

init_db()
inject_custom_css()
render_sidebar()

render_page_header(
    "🤖 Machine Learning Insights",
    "Model evaluation metrics, feature importances, and transparent explanation of how TaskWise predicts task priority.",
)

bundle = load_model_bundle()
metrics = bundle["metrics"]

# Header controls & disclaimer
top_left, top_right = st.columns([3.2, 1.0], vertical_alignment="center")
with top_left:
    st.info(
        "**Demonstration Dataset Notice:** This Random Forest Classifier is trained on a locally "
        "generated synthetic dataset of realistic student and professional tasks (`random_state=42`). "
        "Predictions demonstrate ML classification behavior and are not guaranteed to reflect real-world outcomes."
    )
with top_right:
    if st.button("🔄 Retrain Model", type="primary", use_container_width=True):
        bundle = train_and_save_model()
        updated_count = refresh_all_task_predictions(
            lambda **kwargs: predict_priority(bundle=bundle, **kwargs)
        )
        st.success(f"Model retrained & saved via Joblib! Updated {updated_count} task(s).")
        st.rerun()

# --- Model Overview & Evaluation KPIs ---
render_section_header("Model Performance Overview", icon="◫", meta="Random Forest Classifier")
render_kpi_grid(
    [
        {
            "label": "Accuracy",
            "value": f"{metrics['accuracy'] * 100:.1f}%",
            "subtitle": f"Test set ({bundle['test_size']} rows)",
            "accent": "#2563EB",
        },
        {
            "label": "Precision",
            "value": f"{metrics['precision'] * 100:.1f}%",
            "subtitle": "Weighted reliability",
            "accent": "#172554",
        },
        {
            "label": "Recall",
            "value": f"{metrics['recall'] * 100:.1f}%",
            "subtitle": "Weighted capture rate",
            "accent": "#172554",
        },
        {
            "label": "F1-Score",
            "value": f"{metrics['f1_score'] * 100:.1f}%",
            "subtitle": "Balanced harmonic mean",
            "accent": "#059669",
        },
        {
            "label": "Dataset Size",
            "value": bundle["total_samples"],
            "subtitle": f"{bundle['train_size']} train · {bundle['test_size']} test",
            "accent": "#172554",
        },
    ]
)

render_raw_html(
    f"""
    <div class="tw-section-bar" style="margin-bottom: 1rem;">
        <span class="tw-section-meta"><strong>Algorithm:</strong> {bundle.get('algorithm', 'Random Forest Classifier')}</span>
        <span class="tw-section-meta"><strong>Training Set:</strong> {bundle['train_size']} samples</span>
        <span class="tw-section-meta"><strong>Testing Set:</strong> {bundle['test_size']} samples</span>
        <span class="tw-section-meta"><strong>Last Trained:</strong> {bundle.get('trained_at', 'N/A')}</span>
    </div>
    """
)

st.divider()

# --- Confusion Matrix & Feature Importance ---
viz_col1, viz_col2 = st.columns(2, gap="large")

with viz_col1:
    render_section_header("Confusion Matrix", icon="⊞")
    cm = metrics["confusion_matrix"]
    fig_cm = px.imshow(
        cm,
        x=PRIORITY_CLASSES,
        y=PRIORITY_CLASSES,
        text_auto=True,
        color_continuous_scale="Blues",
        labels=dict(x="Predicted Priority", y="Actual Priority", color="Count"),
    )
    fig_cm.update_layout(
        height=370,
        margin=dict(t=25, b=20, l=20, r=20),
        paper_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, Plus Jakarta Sans, sans-serif", color="#172554"),
    )
    st.plotly_chart(fig_cm, use_container_width=True, key="ml_chart_cm")

with viz_col2:
    render_section_header("Feature Importance", icon="◫")
    fi_items = sorted(
        bundle["feature_importances"].items(),
        key=lambda kv: kv[1],
    )
    fi_df = pd.DataFrame(fi_items, columns=["Feature", "Importance"])
    fig_fi = px.bar(
        fi_df,
        x="Importance",
        y="Feature",
        orientation="h",
        text=fi_df["Importance"].map(lambda v: f"{v * 100:.1f}%"),
        color="Importance",
        color_continuous_scale=[[0.0, "#93C5FD"], [1.0, "#2563EB"]],
    )
    fig_fi.update_traces(textposition="outside")
    fig_fi.update_layout(
        height=370,
        showlegend=False,
        coloraxis_showscale=False,
        margin=dict(t=25, b=20, l=20, r=40),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, Plus Jakarta Sans, sans-serif", color="#172554"),
        xaxis=dict(range=[0, max(fi_df["Importance"]) * 1.22], gridcolor="#E2E8F0"),
    )
    st.plotly_chart(fig_fi, use_container_width=True, key="ml_chart_fi")

# --- Per-Class Classification Report ---
render_section_header("Per-Class Evaluation Metrics", icon="≡")
report = metrics.get("classification_report", {})
report_rows = []
for cls in PRIORITY_CLASSES:
    cls_metrics = report.get(cls, {})
    report_rows.append(
        {
            "Priority Class": cls,
            "Precision": round(float(cls_metrics.get("precision", 0.0)), 4),
            "Recall": round(float(cls_metrics.get("recall", 0.0)), 4),
            "F1-Score": round(float(cls_metrics.get("f1-score", 0.0)), 4),
            "Support (Test Samples)": int(cls_metrics.get("support", 0)),
        }
    )
st.dataframe(pd.DataFrame(report_rows), use_container_width=True, hide_index=True)

st.divider()

# --- Plain-Language Explanation ---
render_section_header("How TaskWise Determines Task Priority", icon="✦")
with st.container(border=True, key="tw_card_ml_explain"):
    exp_c1, exp_c2 = st.columns(2, gap="large")
    with exp_c1:
        st.markdown(
            """
            **1. Feature Engineering**
            Whenever you create or edit a task, TaskWise transforms your inputs into 6 numerical signals:
            - **Deadline Urgency:** Hours remaining from the current time until the deadline.
            - **Task Difficulty:** Converted numerically (`Easy = 1`, `Medium = 2`, `Hard = 3`).
            - **Estimated Duration:** How many hours the task requires.
            - **Task Category:** Encoded across Academic, Work, Project, Personal, and Other.
            - **Workload Pressure Index:** Estimated hours divided by remaining hours (scaled to daily pace).
            - **Description Length:** Character length of the task notes as a scope indicator.
            """
        )
    with exp_c2:
        st.markdown(
            """
            **2. Random Forest Classification**
            - Instead of relying on rigid hand-written `if-else` rules, TaskWise uses an ensemble of **180 decision trees** (`RandomForestClassifier`).
            - Each decision tree examines combinations of deadline urgency, workload pressure, difficulty, and category, then votes for **High**, **Medium**, or **Low** priority.
            - The majority vote becomes the final predicted priority, and the fraction of trees voting for each class gives the prediction confidence.
            - The trained model is persisted locally to `models/priority_model.pkl` with **Joblib** so it loads instantly on startup.
            """
        )

st.markdown("<div style='height: 0.5rem;'></div>", unsafe_allow_html=True)

# --- Interactive What-If Predictor ---
render_section_header("Interactive Priority Predictor Playground", icon="◈")
with st.container(border=True, key="tw_card_ml_playground"):
    st.caption("Test how the Random Forest model classifies different task scenarios without saving to the database.")

    p1, p2, p3, p4 = st.columns(4)
    with p1:
        test_hours_until = st.number_input("Hours Until Deadline", min_value=-24.0, max_value=360.0, value=24.0, step=6.0)
    with p2:
        test_difficulty = st.selectbox("Difficulty", DIFFICULTIES, index=2, key="ml_test_diff")
    with p3:
        test_est_hours = st.number_input("Estimated Duration (hrs)", min_value=0.5, max_value=40.0, value=4.0, step=0.5, key="ml_test_est")
    with p4:
        test_category = st.selectbox("Category", CATEGORIES, index=0, key="ml_test_cat")

    test_desc = st.text_input(
        "Sample Description",
        value="Implement model training, metrics, and evaluation report.",
        key="ml_test_desc",
    )

    test_deadline = datetime.now() + timedelta(hours=float(test_hours_until))
    pred_label, pred_probs = predict_priority(
        deadline=test_deadline,
        difficulty=test_difficulty,
        estimated_hours=float(test_est_hours),
        category=test_category,
        description=test_desc,
        bundle=bundle,
    )
    engineered = extract_features(
        deadline=test_deadline,
        difficulty=test_difficulty,
        estimated_hours=float(test_est_hours),
        category=test_category,
        description=test_desc,
    )

    res_c1, res_c2 = st.columns([1.2, 2.0])
    with res_c1:
        st.metric("Predicted Priority", pred_label)
        prob_df = pd.DataFrame(
            [{"Class": k, "Probability": f"{v * 100:.1f}%"} for k, v in sorted(pred_probs.items(), key=lambda x: -x[1])]
        )
        st.dataframe(prob_df, use_container_width=True, hide_index=True)
    with res_c2:
        st.caption("Engineered Input Feature Vector")
        feat_df = pd.DataFrame(
            [{"Feature": FEATURE_LABELS[k], "Value": v} for k, v in engineered.items()]
        )
        st.dataframe(feat_df, use_container_width=True, hide_index=True)
