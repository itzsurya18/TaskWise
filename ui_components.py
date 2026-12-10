"""Shared UI styling, badges, and reusable SaaS components for TaskWise."""

from __future__ import annotations

import html
from typing import Any

import streamlit as st

from database import get_all_tasks, load_sample_tasks
from heatwave_bg import render_heatwave_background
from ml_model import load_model_bundle, predict_priority

APP_NAME = "TaskWise"
APP_TAGLINE = "Work smarter. Prioritize better. Meet every deadline."


def render_raw_html(markup: str) -> None:
    """Render HTML cleanly without CommonMark treating indented lines as code blocks."""
    compact = "\n".join(line.strip() for line in markup.splitlines() if line.strip())
    st.markdown(compact, unsafe_allow_html=True)


def inject_custom_css() -> None:
    """Apply clean, modern SaaS light-theme CSS and mount the Heatwave WebGL2 background."""
    render_heatwave_background()
    render_raw_html(
        """
        <style>
            @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Plus+Jakarta+Sans:wght@500;600;700&display=swap');

            /* Base typography & transparent Streamlit layers over untouched Heatwave */
            html, body, .stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"] {
                font-family: 'Inter', 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif !important;
                color: #172554;
            }
            html, body {
                background-color: #F8FAFC;
            }
            .stApp,
            [data-testid="stAppViewContainer"],
            [data-testid="stMain"] {
                background: transparent !important;
                position: relative;
                z-index: 1;
            }
            [data-testid="stHeader"] {
                background: rgba(255, 255, 255, 0.25) !important;
                backdrop-filter: blur(8px);
            }
            .block-container {
                padding-top: 1.5rem;
                padding-bottom: 2.75rem;
                padding-left: 2rem;
                padding-right: 2rem;
                max-width: 1220px;
                position: relative;
                z-index: 1;
            }
            @media (max-width: 768px) {
                .block-container {
                    padding-left: 1rem;
                    padding-right: 1rem;
                    padding-top: 1rem;
                }
            }

            h1, h2, h3, h4 {
                font-family: 'Inter', 'Plus Jakarta Sans', sans-serif !important;
                color: #172554 !important;
                letter-spacing: -0.02em;
            }
            [data-testid="stMarkdownContainer"] p,
            [data-testid="stMarkdownContainer"] li {
                color: #334155;
            }
            [data-testid="stWidgetLabel"] p,
            [data-testid="stWidgetLabel"] label,
            [data-testid="stExpander"] summary p,
            [data-testid="stMetricLabel"] p,
            [data-testid="stMetricValue"],
            [data-testid="stSlider"] [data-testid="stTickBarMin"],
            [data-testid="stSlider"] [data-testid="stTickBarMax"],
            [data-testid="stSliderThumbValue"] {
                color: #172554 !important;
            }
            [data-testid="stAlert"] p,
            [data-testid="stAlert"] li {
                color: #172554 !important;
            }
            [data-testid="stCaptionContainer"] {
                background: rgba(255, 255, 255, 0.92);
                backdrop-filter: blur(10px);
                border: 1px solid rgba(226, 232, 240, 0.92);
                border-radius: 10px;
                padding: 0.45rem 0.8rem;
                margin-bottom: 0.5rem;
            }
            [data-testid="stCaptionContainer"] p {
                color: #475569 !important;
                margin: 0 !important;
            }
            [data-testid="stVerticalBlockBorderWrapper"],
            [class*="st-key-tw_card"] {
                background-color: rgba(255, 255, 255, 0.94) !important;
                backdrop-filter: blur(12px);
                border: 1px solid rgba(226, 232, 240, 0.95) !important;
                border-radius: 14px !important;
                box-shadow: 0 2px 10px rgba(15, 23, 42, 0.05) !important;
            }
            [class*="st-key-tw_card"] {
                padding: 1rem 1.15rem !important;
            }

            /* Sidebar navigation & layout */
            section[data-testid="stSidebar"] {
                background-color: rgba(255, 255, 255, 0.92) !important;
                backdrop-filter: blur(16px);
                border-right: 1px solid rgba(226, 232, 240, 0.95);
                z-index: 2;
            }
            section[data-testid="stSidebar"] [data-testid="stSidebarNav"] {
                padding-top: 0.75rem;
                padding-bottom: 0.5rem;
            }
            section[data-testid="stSidebar"] [data-testid="stSidebarNavItems"] {
                display: flex;
                flex-direction: column;
                gap: 0.25rem;
                padding: 0 0.65rem;
            }
            section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"] {
                border-radius: 10px;
                padding: 0.55rem 0.75rem;
                font-size: 0.9rem;
                font-weight: 500;
                color: #475569;
                transition: background-color 0.15s ease, color 0.15s ease;
                display: flex;
                align-items: center;
                gap: 0.5rem;
            }
            section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"]:hover {
                background-color: rgba(37, 99, 235, 0.06);
                color: #172554;
            }
            section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"][aria-current="page"] {
                background-color: rgba(37, 99, 235, 0.11) !important;
                color: #172554 !important;
                font-weight: 600 !important;
                border: 1px solid rgba(37, 99, 235, 0.20);
            }
            section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"] span {
                font-size: 0.9rem;
                line-height: 1.25;
            }

            /* Sidebar brand & snapshot */
            .tw-brand-box {
                padding: 0.95rem 1rem;
                border-radius: 14px;
                background: rgba(255, 255, 255, 0.95);
                border: 1px solid #E2E8F0;
                box-shadow: 0 1px 4px rgba(15, 23, 42, 0.04);
                margin-bottom: 1rem;
            }
            .tw-brand-row {
                display: flex;
                align-items: center;
                gap: 0.55rem;
            }
            .tw-brand-mark {
                width: 28px;
                height: 28px;
                border-radius: 8px;
                background: #2563EB;
                color: #FFFFFF;
                display: inline-flex;
                align-items: center;
                justify-content: center;
                font-size: 0.9rem;
                font-weight: 700;
                flex-shrink: 0;
            }
            .tw-brand-title {
                font-size: 1.2rem;
                font-weight: 700;
                color: #172554;
                letter-spacing: -0.025em;
                line-height: 1.1;
            }
            .tw-brand-tagline {
                font-size: 0.77rem;
                font-weight: 500;
                color: #64748B;
                margin-top: 0.45rem;
                line-height: 1.4;
            }
            .tw-side-label {
                font-size: 0.7rem;
                font-weight: 600;
                text-transform: uppercase;
                letter-spacing: 0.07em;
                color: #64748B;
                margin-bottom: 0.5rem;
            }
            .tw-snap-grid {
                display: grid;
                grid-template-columns: repeat(2, minmax(0, 1fr));
                gap: 0.6rem;
                margin-bottom: 0.25rem;
            }
            .tw-snap-card {
                background: #F8FAFC;
                border: 1px solid #E2E8F0;
                border-radius: 12px;
                padding: 0.7rem 0.8rem;
                display: flex;
                flex-direction: column;
                justify-content: center;
            }
            .tw-snap-label {
                font-size: 0.7rem;
                font-weight: 600;
                text-transform: uppercase;
                letter-spacing: 0.05em;
                color: #64748B;
                margin-bottom: 0.2rem;
            }
            .tw-snap-value {
                font-size: 1.35rem;
                font-weight: 700;
                color: #172554;
                font-variant-numeric: tabular-nums;
                line-height: 1.1;
            }
            .tw-side-foot {
                font-size: 0.76rem;
                color: #64748B;
                line-height: 1.45;
                background: #F8FAFC;
                border: 1px solid #E2E8F0;
                border-radius: 10px;
                padding: 0.65rem 0.75rem;
            }

            /* Clean professional button styling */
            div[data-testid="stButton"] > button,
            div[data-testid="stFormSubmitButton"] > button {
                border-radius: 10px !important;
                font-weight: 600 !important;
                font-size: 0.86rem !important;
                border: 1px solid #CBD5E1 !important;
                background-color: rgba(255, 255, 255, 0.96) !important;
                color: #172554 !important;
                box-shadow: 0 1px 2px rgba(15, 23, 42, 0.05) !important;
                transition: border-color 0.15s ease, background-color 0.15s ease !important;
            }
            div[data-testid="stButton"] > button p,
            div[data-testid="stButton"] > button span,
            div[data-testid="stFormSubmitButton"] > button p,
            div[data-testid="stFormSubmitButton"] > button span {
                color: #172554 !important;
            }
            div[data-testid="stButton"] > button:hover,
            div[data-testid="stFormSubmitButton"] > button:hover {
                border-color: #2563EB !important;
                background-color: #EFF6FF !important;
                color: #172554 !important;
            }
            div[data-testid="stButton"] > button[kind="primary"],
            div[data-testid="stButton"] > button[data-testid="stBaseButton-primary"],
            div[data-testid="stFormSubmitButton"] > button[kind="primary"],
            div[data-testid="stFormSubmitButton"] > button[data-testid="stBaseButton-primaryFormSubmit"] {
                background-color: #2563EB !important;
                border-color: #2563EB !important;
                color: #FFFFFF !important;
            }
            div[data-testid="stButton"] > button[kind="primary"] p,
            div[data-testid="stButton"] > button[kind="primary"] span,
            div[data-testid="stButton"] > button[kind="primary"] div,
            div[data-testid="stButton"] > button[data-testid="stBaseButton-primary"] p,
            div[data-testid="stButton"] > button[data-testid="stBaseButton-primary"] span,
            div[data-testid="stButton"] > button[data-testid="stBaseButton-primary"] div,
            div[data-testid="stFormSubmitButton"] > button[kind="primary"] p,
            div[data-testid="stFormSubmitButton"] > button[kind="primary"] span,
            div[data-testid="stFormSubmitButton"] > button[data-testid="stBaseButton-primaryFormSubmit"] p,
            div[data-testid="stFormSubmitButton"] > button[data-testid="stBaseButton-primaryFormSubmit"] span {
                color: #FFFFFF !important;
            }
            div[data-testid="stButton"] > button[kind="primary"]:hover,
            div[data-testid="stButton"] > button[data-testid="stBaseButton-primary"]:hover,
            div[data-testid="stFormSubmitButton"] > button[kind="primary"]:hover,
            div[data-testid="stFormSubmitButton"] > button[data-testid="stBaseButton-primaryFormSubmit"]:hover {
                background-color: #1D4ED8 !important;
                border-color: #1D4ED8 !important;
                color: #FFFFFF !important;
            }

            /* Welcome & Subpage Hero Card */
            .tw-hero {
                background: rgba(255, 255, 255, 0.93);
                backdrop-filter: blur(14px);
                border: 1px solid rgba(226, 232, 240, 0.95);
                border-radius: 16px;
                padding: 1.5rem 1.75rem;
                box-shadow: 0 4px 20px rgba(15, 23, 42, 0.06);
                margin-bottom: 1.25rem;
            }
            .tw-hero-date {
                display: inline-flex;
                align-items: center;
                gap: 0.4rem;
                font-size: 0.76rem;
                font-weight: 600;
                color: #2563EB;
                background: rgba(37, 99, 235, 0.08);
                border: 1px solid rgba(37, 99, 235, 0.18);
                border-radius: 9999px;
                padding: 0.24rem 0.72rem;
                text-transform: uppercase;
                letter-spacing: 0.05em;
                margin-bottom: 0.7rem;
            }
            .tw-hero-title {
                font-size: 1.85rem;
                font-weight: 700;
                color: #172554;
                margin: 0 0 0.4rem 0;
                line-height: 1.2;
                letter-spacing: -0.025em;
            }
            .tw-hero-sub {
                font-size: 0.96rem;
                font-weight: 500;
                color: #475569;
                margin: 0;
                line-height: 1.5;
            }

            /* 5-Card Equal-Height KPI Grid */
            .tw-kpi-grid {
                display: grid;
                grid-template-columns: repeat(5, minmax(0, 1fr));
                gap: 0.9rem;
                margin-bottom: 1.25rem;
                align-items: stretch;
            }
            @media (max-width: 1100px) {
                .tw-kpi-grid {
                    grid-template-columns: repeat(3, minmax(0, 1fr));
                }
            }
            @media (max-width: 640px) {
                .tw-kpi-grid {
                    grid-template-columns: repeat(2, minmax(0, 1fr));
                }
            }
            .tw-kpi-card {
                background-color: rgba(255, 255, 255, 0.94);
                backdrop-filter: blur(12px);
                border: 1px solid rgba(226, 232, 240, 0.95);
                border-radius: 14px;
                padding: 1.05rem 1.15rem;
                box-shadow: 0 2px 10px rgba(15, 23, 42, 0.05);
                display: flex;
                flex-direction: column;
                justify-content: space-between;
                min-height: 122px;
                height: 100%;
                box-sizing: border-box;
            }
            .tw-kpi-label {
                font-size: 0.72rem;
                font-weight: 600;
                color: #64748B;
                text-transform: uppercase;
                letter-spacing: 0.06em;
                margin-bottom: 0.45rem;
                line-height: 1.25;
            }
            .tw-kpi-value {
                font-size: 1.95rem;
                font-weight: 700;
                color: #172554;
                line-height: 1.1;
                font-variant-numeric: tabular-nums;
                margin-bottom: 0.4rem;
            }
            .tw-kpi-sub {
                font-size: 0.76rem;
                font-weight: 500;
                color: #64748B;
                line-height: 1.3;
            }

            /* AI Smart Recommendation Card */
            .tw-ai-card {
                background: rgba(255, 255, 255, 0.95);
                backdrop-filter: blur(14px);
                border: 1px solid rgba(37, 99, 235, 0.24);
                border-left: 4px solid #2563EB;
                border-radius: 14px;
                padding: 1.25rem 1.45rem;
                box-shadow: 0 4px 16px rgba(15, 23, 42, 0.05);
                margin-bottom: 1.5rem;
            }
            .tw-ai-top {
                display: flex;
                justify-content: space-between;
                align-items: center;
                flex-wrap: wrap;
                gap: 0.6rem;
                margin-bottom: 0.55rem;
            }
            .tw-ai-eyebrow {
                font-size: 0.72rem;
                font-weight: 700;
                text-transform: uppercase;
                letter-spacing: 0.07em;
                color: #2563EB;
            }
            .tw-ai-pills {
                display: flex;
                flex-wrap: wrap;
                gap: 0.4rem;
                align-items: center;
            }
            .tw-ai-headline {
                font-size: 1.12rem;
                font-weight: 700;
                color: #172554;
                margin-bottom: 0.35rem;
                line-height: 1.3;
            }
            .tw-ai-body {
                font-size: 0.92rem;
                font-weight: 500;
                color: #475569;
                line-height: 1.55;
            }

            /* Consistent Section Headers */
            .tw-section-bar {
                display: flex;
                align-items: center;
                justify-content: space-between;
                background: rgba(255, 255, 255, 0.92);
                backdrop-filter: blur(10px);
                border: 1px solid rgba(226, 232, 240, 0.95);
                border-radius: 12px;
                padding: 0.6rem 0.95rem;
                margin: 0.15rem 0 0.85rem 0;
                box-shadow: 0 1px 4px rgba(15, 23, 42, 0.04);
            }
            .tw-section-title {
                display: inline-flex;
                align-items: center;
                gap: 0.5rem;
                font-size: 1rem;
                font-weight: 600;
                color: #172554;
                margin: 0;
                line-height: 1.3;
            }
            .tw-section-icon {
                width: 24px;
                height: 24px;
                border-radius: 7px;
                background: rgba(37, 99, 235, 0.09);
                color: #2563EB;
                display: inline-flex;
                align-items: center;
                justify-content: center;
                font-size: 0.82rem;
                flex-shrink: 0;
            }
            .tw-section-meta {
                font-size: 0.76rem;
                font-weight: 600;
                color: #64748B;
            }

            /* Task cards */
            .tw-task-card {
                background-color: rgba(255, 255, 255, 0.94);
                backdrop-filter: blur(12px);
                border: 1px solid rgba(226, 232, 240, 0.95);
                border-radius: 14px;
                padding: 1rem 1.15rem;
                box-shadow: 0 2px 8px rgba(15, 23, 42, 0.04);
                margin-bottom: 0.75rem;
            }
            .tw-task-header {
                display: flex;
                justify-content: space-between;
                align-items: flex-start;
                flex-wrap: wrap;
                gap: 0.5rem;
                margin-bottom: 0.35rem;
            }
            .tw-task-title {
                font-size: 0.98rem;
                font-weight: 600;
                color: #172554;
                line-height: 1.35;
            }
            .tw-task-desc {
                font-size: 0.86rem;
                font-weight: 400;
                color: #475569;
                margin-bottom: 0.7rem;
                line-height: 1.45;
            }
            .tw-meta-row {
                display: flex;
                flex-wrap: wrap;
                gap: 0.4rem;
                align-items: center;
                font-size: 0.78rem;
                color: #475569;
            }
            .tw-reason-box {
                margin-top: 0.65rem;
                font-size: 0.81rem;
                font-weight: 500;
                color: #1E3A8A;
                background: rgba(37, 99, 235, 0.06);
                border: 1px solid rgba(37, 99, 235, 0.14);
                padding: 0.5rem 0.7rem;
                border-radius: 9px;
                line-height: 1.45;
            }

            /* Chart & Container cards */
            .tw-chart-label {
                font-size: 0.84rem;
                font-weight: 600;
                color: #172554;
                background: rgba(255, 255, 255, 0.92);
                border: 1px solid #E2E8F0;
                border-bottom: none;
                border-radius: 12px 12px 0 0;
                padding: 0.65rem 0.95rem 0.35rem 0.95rem;
                margin-bottom: 0;
            }
            div[data-testid="stExpander"],
            div[data-testid="stForm"],
            div[data-testid="stDataFrame"] {
                background-color: rgba(255, 255, 255, 0.93);
                backdrop-filter: blur(12px);
                border-radius: 14px;
                border: 1px solid rgba(226, 232, 240, 0.95);
            }
            div[data-testid="stPlotlyChart"] {
                background-color: rgba(255, 255, 255, 0.94);
                backdrop-filter: blur(12px);
                border-radius: 14px;
                padding: 0.6rem;
                border: 1px solid rgba(226, 232, 240, 0.95);
                box-shadow: 0 2px 8px rgba(15, 23, 42, 0.04);
            }
            div[data-testid="stAlert"] {
                background-color: rgba(255, 255, 255, 0.94) !important;
                backdrop-filter: blur(10px);
                border-radius: 12px !important;
            }

            /* Pills / Badges */
            .tw-badge {
                display: inline-flex;
                align-items: center;
                gap: 0.25rem;
                padding: 0.16rem 0.58rem;
                border-radius: 9999px;
                font-size: 0.72rem;
                font-weight: 600;
                line-height: 1.35;
                border: 1px solid transparent;
                white-space: nowrap;
            }
            .tw-prio-high { background: #FEF2F2; color: #DC2626; border-color: #FECACA; }
            .tw-prio-medium { background: #FFFBEB; color: #D97706; border-color: #FDE68A; }
            .tw-prio-low { background: #ECFDF5; color: #059669; border-color: #A7F3D0; }

            .tw-status-completed { background: #ECFDF5; color: #059669; border-color: #A7F3D0; }
            .tw-status-inprogress { background: #EFF6FF; color: #2563EB; border-color: #BFDBFE; }
            .tw-status-pending { background: #F8FAFC; color: #475569; border-color: #CBD5E1; }

            .tw-urg-overdue { background: #FEF2F2; color: #DC2626; border-color: #FCA5A5; }
            .tw-urg-today { background: #FFFBEB; color: #D97706; border-color: #FDE68A; }
            .tw-urg-24h { background: #FFFBEB; color: #D97706; border-color: #FDE68A; }
            .tw-urg-3d { background: #EFF6FF; color: #2563EB; border-color: #BFDBFE; }
            .tw-urg-upcoming { background: #F8FAFC; color: #64748B; border-color: #E2E8F0; }

            .tw-chip {
                display: inline-flex;
                align-items: center;
                gap: 0.25rem;
                padding: 0.18rem 0.55rem;
                border-radius: 8px;
                font-size: 0.75rem;
                font-weight: 500;
                background: #F8FAFC;
                border: 1px solid #E2E8F0;
                color: #475569;
            }
        </style>
        """
    )


def render_page_header(title: str, subtitle: str, eyebrow: str = "TASKWISE WORKSPACE") -> None:
    """Render a frosted glass header card for subpages."""
    render_raw_html(
        f"""
        <div class="tw-hero" style="padding: 1.25rem 1.5rem; margin-bottom: 1.25rem;">
            <div class="tw-hero-date">{html.escape(eyebrow)}</div>
            <h1 class="tw-hero-title" style="font-size: 1.6rem;">{html.escape(title)}</h1>
            <p class="tw-hero-sub">{html.escape(subtitle)}</p>
        </div>
        """
    )


def render_section_header(title: str, icon: str = "✦", meta: str = "") -> None:
    """Render a consistent section header bar across dashboard columns."""
    meta_html = f'<span class="tw-section-meta">{html.escape(meta)}</span>' if meta else ""
    render_raw_html(
        f"""
        <div class="tw-section-bar">
            <div class="tw-section-title">
                <span class="tw-section-icon">{html.escape(icon)}</span>
                <span>{html.escape(title)}</span>
            </div>
            {meta_html}
        </div>
        """
    )


def priority_badge(priority: str) -> str:
    css = {
        "High": "tw-prio-high",
        "Medium": "tw-prio-medium",
        "Low": "tw-prio-low",
    }.get(priority, "tw-prio-medium")
    dot = {"High": "●", "Medium": "●", "Low": "●"}.get(priority, "●")
    return f'<span class="tw-badge {css}">{dot} {html.escape(priority)} Priority</span>'


def status_badge(status: str) -> str:
    css = {
        "Completed": "tw-status-completed",
        "In Progress": "tw-status-inprogress",
        "Pending": "tw-status-pending",
    }.get(status, "tw-status-pending")
    icon = {"Completed": "✓", "In Progress": "◐", "Pending": "○"}.get(status, "○")
    return f'<span class="tw-badge {css}">{icon} {html.escape(status)}</span>'


def urgency_badge(urgency_bucket: str, time_label: str) -> str:
    css = {
        "Overdue": "tw-urg-overdue",
        "Due Today": "tw-urg-today",
        "Due Within 24h": "tw-urg-24h",
        "Due Within 3 Days": "tw-urg-3d",
        "Completed": "tw-status-completed",
    }.get(urgency_bucket, "tw-urg-upcoming")
    return f'<span class="tw-badge {css}">{html.escape(time_label)}</span>'


def render_kpi_card(label: str, value: str | int, subtitle: str, accent: str = "#172554") -> None:
    """Render a standalone styled KPI metric card."""
    render_raw_html(
        f"""
        <div class="tw-kpi-card">
            <div class="tw-kpi-label">{html.escape(str(label))}</div>
            <div class="tw-kpi-value" style="color: {accent};">{html.escape(str(value))}</div>
            <div class="tw-kpi-sub">{html.escape(str(subtitle))}</div>
        </div>
        """
    )


def render_kpi_grid(cards: list[dict[str, Any]]) -> None:
    """Render equal-height KPI cards inside a responsive CSS grid."""
    items_html = []
    for card in cards:
        accent = card.get("accent", "#172554")
        items_html.append(
            f'<div class="tw-kpi-card">'
            f'<div class="tw-kpi-label">{html.escape(str(card["label"]))}</div>'
            f'<div class="tw-kpi-value" style="color: {accent};">{html.escape(str(card["value"]))}</div>'
            f'<div class="tw-kpi-sub">{html.escape(str(card["subtitle"]))}</div>'
            f'</div>'
        )
    render_raw_html(f'<div class="tw-kpi-grid">{"".join(items_html)}</div>')


def render_ai_recommendation_card(rec: dict[str, Any]) -> None:
    """Render the premium AI Smart Recommendation card with clear hierarchy."""
    top_task = rec.get("top_task")
    pills_html = ""
    if top_task:
        prio = str(top_task.get("predicted_priority", "Medium"))
        est = float(top_task.get("estimated_hours", 0.0))
        time_lbl = str(top_task.get("time_label", ""))
        pills_html = (
            f'<div class="tw-ai-pills">'
            f'{priority_badge(prio)}'
            f'<span class="tw-chip">⏱ {est:.1f}h workload</span>'
            f'<span class="tw-chip">📅 {html.escape(time_lbl)}</span>'
            f'</div>'
        )

    clean_message = html.escape(str(rec["message"]).replace("**", ""))
    render_raw_html(
        f"""
        <div class="tw-ai-card">
            <div class="tw-ai-top">
                <div class="tw-ai-eyebrow">✦ AI Smart Recommendation</div>
                {pills_html}
            </div>
            <div class="tw-ai-headline">{html.escape(str(rec['headline']))}</div>
            <div class="tw-ai-body">{clean_message}</div>
        </div>
        """
    )


def render_task_card(task: dict[str, Any], rank_prefix: str = "", reason: str = "") -> None:
    """Render a clean SaaS task card with badges and scannable metadata."""
    title_text = html.escape(f"{rank_prefix}{task['title']}")
    desc_text = html.escape(task.get("description") or "No description provided.")
    deadline_str = html.escape(str(task["deadline"])[:16])
    category = html.escape(str(task["category"]))
    difficulty = html.escape(str(task["difficulty"]))
    est_hours = f"{float(task['estimated_hours']):.1f}h"

    badges_html = " ".join(
        [
            priority_badge(str(task["predicted_priority"])),
            status_badge(str(task["status"])),
            urgency_badge(
                str(task.get("urgency_bucket", "Upcoming")),
                str(task.get("time_label", deadline_str)),
            ),
        ]
    )

    reason_html = ""
    if reason:
        reason_html = f'<div class="tw-reason-box">{html.escape(reason)}</div>'

    render_raw_html(
        f"""
        <div class="tw-task-card">
            <div class="tw-task-header">
                <div class="tw-task-title">{title_text}</div>
                <div style="display:flex; flex-wrap:wrap; gap:0.35rem;">{badges_html}</div>
            </div>
            <div class="tw-task-desc">{desc_text}</div>
            <div class="tw-meta-row">
                <span class="tw-chip">{category}</span>
                <span class="tw-chip">Due {deadline_str}</span>
                <span class="tw-chip">{difficulty}</span>
                <span class="tw-chip">{est_hours}</span>
            </div>
            {reason_html}
        </div>
        """
    )


def render_sidebar() -> None:
    """Render the consistent TaskWise branding and quick demo controls in the sidebar."""
    with st.sidebar:
        render_raw_html(
            f"""
            <div class="tw-brand-box">
                <div class="tw-brand-row">
                    <span class="tw-brand-mark">T</span>
                    <div class="tw-brand-title">{APP_NAME}</div>
                </div>
                <div class="tw-brand-tagline">{APP_TAGLINE}</div>
            </div>
            """
        )

        tasks = get_all_tasks()
        total = len(tasks)
        completed = sum(1 for t in tasks if t["status"] == "Completed")
        active = total - completed

        render_raw_html('<div class="tw-side-label">Workspace Snapshot</div>')
        render_raw_html(
            f"""
            <div class="tw-snap-grid">
                <div class="tw-snap-card">
                    <div class="tw-snap-label">Active</div>
                    <div class="tw-snap-value" style="color: #2563EB;">{active}</div>
                </div>
                <div class="tw-snap-card">
                    <div class="tw-snap-label">Done</div>
                    <div class="tw-snap-value" style="color: #059669;">{completed}</div>
                </div>
            </div>
            """
        )

        st.divider()
        render_raw_html('<div class="tw-side-label">Quick Demo Data</div>')
        if st.button("Load Sample Tasks", use_container_width=True, key="sidebar_load_samples"):
            bundle = load_model_bundle()
            inserted = load_sample_tasks(
                lambda **kwargs: predict_priority(bundle=bundle, **kwargs)
            )
            if inserted > 0:
                st.success(f"Loaded {inserted} sample task(s).")
                st.rerun()
            else:
                st.info("All 4 sample tasks are already loaded.")

        st.divider()
        render_raw_html(
            '<div class="tw-side-foot"><strong>ML Engine:</strong> Random Forest Classifier '
            "trained on synthetic demonstration data.</div>"
        )
