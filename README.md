# TaskWise — AI-Based Smart Task Priority & Deadline Predictor

> **"Work smarter. Prioritize better. Meet every deadline."**

TaskWise is a modern, AI-powered productivity and task management web application built with **Python**, **Streamlit**, **Scikit-learn**, **SQLite**, and **Plotly**. Unlike conventional to-do lists that only store checklists, TaskWise uses a trained **Random Forest Classifier** to predict task priorities (`High`, `Medium`, `Low`) and a transparent **Smart Scheduling Engine** to recommend what you should work on next.

---

## 1. Problem Statement

Students, engineers, and working professionals frequently juggle overlapping assignments, projects, meetings, and personal deadlines. Traditional task lists sort items chronologically or require manual priority tagging, which often leads to:
- Underestimating tasks with heavy workloads until it is too late.
- Context-switching between low-impact chores and urgent deliverables.
- Missed deadlines due to lack of proactive urgency monitoring.

## 2. Proposed Solution

**TaskWise** automates prioritization and daily planning by combining:
1. **Persistent SQLite Storage:** Reliable local CRUD task management across sessions.
2. **Machine Learning Priority Prediction:** A Scikit-learn `RandomForestClassifier` trained on engineered urgency, difficulty, workload, and category features.
3. **Smart Scheduling & Daily AI Planner:** Ranks pending tasks transparently, explains why each task was selected, fits work into your available daily hours, and separates overdue tasks for immediate recovery.
4. **Interactive Analytics & ML Insights:** Real-time Plotly productivity charts plus live model evaluation metrics (accuracy, precision, recall, F1-score, confusion matrix, and feature importance).

---

## 3. Key Features

- **Main SaaS Dashboard (`app.py`):**
  - Dynamic welcome header with live date/time and productivity greeting.
  - 5 KPI summary cards: Total Tasks, Completed Tasks, Pending Tasks, Overdue Tasks, and High Priority Tasks.
  - Deadline monitoring alerts for overdue, due-today, 24-hour, and 3-day windows.
  - Dynamic AI Recommendation explaining what to tackle first and why.
  - Today's Priority Tasks list with one-click completion and Smart Order Top 3.
  - Interactive Plotly charts: Completed vs Pending, Priority Distribution, and Weekly Productivity & Workload.
- **Task Management (`pages/1_Task_Management.py`):**
  - Create, edit, delete, complete/reopen tasks with full input validation.
  - Search by title and filter by priority, status, and category.
  - Automatic ML priority prediction on every create and update.
  - One-click **Load Sample Tasks** button for instant demonstration.
- **Daily AI Planner (`pages/2_Daily_Planner.py`):**
  - Configurable available focus hours slider and **"Generate Today's Plan"** button.
  - Ranked execution order with transparent scoring explanations.
  - Upcoming deadlines tracker and dedicated Overdue Tasks section.
- **ML Insights (`pages/3_ML_Insights.py`):**
  - Displays algorithm details, train/test split sizes, accuracy, precision, recall, F1-score, confusion matrix heatmap, feature importance chart, and per-class report.
  - Live **"Retrain Model"** button and interactive **"What-If" Priority Predictor Playground**.

---

## 4. Technology Stack

| Layer | Technology |
| :--- | :--- |
| Language | Python 3.10+ |
| Frontend UI | Streamlit |
| Machine Learning | Scikit-learn (`RandomForestClassifier`), Joblib |
| Data Processing | Pandas, NumPy |
| Database | SQLite (`sqlite3`) |
| Visualization | Plotly |
| Date & Time | Python `datetime` |

---

## 5. System Architecture

```mermaid
flowchart LR
    UI["Streamlit Multipage UI<br/>(app.py + pages/)"] --> DB["SQLite Layer<br/>(database.py -> data/taskwise.db)"]
    UI --> ML["ML Priority Predictor<br/>(ml_model.py -> models/priority_model.pkl)"]
    UI --> SCH["Smart Scheduler & Monitor<br/>(scheduler.py)"]
    DB --> SCH
    ML --> DB
```

### Project Structure

```text
TaskWise/
├── .streamlit/
│   └── config.toml
├── app.py
├── database.py
├── ml_model.py
├── scheduler.py
├── ui_components.py
├── requirements.txt
├── README.md
├── models/
│   └── priority_model.pkl
├── data/
│   └── taskwise.db
├── pages/
│   ├── 1_Task_Management.py
│   ├── 2_Daily_Planner.py
│   └── 3_ML_Insights.py
└── tests/
    └── test_taskwise.py
```

---

## 6. Machine Learning Methodology & Synthetic Dataset

### Feature Engineering
For every task, `ml_model.py` computes 6 numerical features:
1. `remaining_hours` — Hours remaining until the deadline (clamped to `[-48, 720]`).
2. `difficulty_num` — Numerical difficulty (`Easy = 1`, `Medium = 2`, `Hard = 3`).
3. `estimated_hours` — Estimated completion duration in hours.
4. `category_encoded` — Encoded task category (`Academic`, `Work`, `Project`, `Personal`, `Other`).
5. `workload_indicator` — Required daily pace: $\min\left(\frac{\text{estimated\_hours}}{\max(\text{remaining\_hours}, 1)} \times 24, 100\right)$.
6. `description_length` — Character length of the task description.

### Dataset Generation & Training
- Generates **1,500 synthetic task scenarios** (`random_state=42`) covering overdue/critical, short-term, medium-term, and long-term deadlines across all categories and difficulties, with realistic boundary noise.
- Performs an **80% / 20% stratified train-test split** (1,200 train / 300 test).
- Trains a `RandomForestClassifier` (`n_estimators=180`, `max_depth=10`, `random_state=42`).
- Evaluates using **Accuracy, Weighted Precision, Weighted Recall, Weighted F1-Score**, and a **3x3 Confusion Matrix**.
- Persists the trained model and evaluation bundle to `models/priority_model.pkl` via `joblib`. On startup, the saved model is loaded automatically without unnecessary retraining.

> **Disclaimer:** The Random Forest model is trained on a locally generated **synthetic demonstration dataset**. Its priority predictions are designed to demonstrate applied machine learning workflows and productivity heuristics, and are not guaranteed to reflect real-world outcomes.

---

## 7. Installation & Running Locally

### 1. Navigate to the project folder
```bash
cd "c:\Users\ADMIN\Downloads\taskwise ai"
```

### 2. Install dependencies
```bash
pip install -r requirements.txt
```

### 3. Run the application
```bash
streamlit run app.py
```

Streamlit will start a local server and display the URL (typically `http://localhost:8501`).

### 4. Run automated tests (optional)
```bash
pytest -v
```

---

## 8. Sample Screenshots

> Add screenshots from your local session here for project reports or presentations:
- **Main Dashboard:** Summary KPI cards, AI Smart Recommendation banner, Today's Priority Tasks, and Plotly analytics charts.
- **Task Management:** Task creation form with ML priority prediction, search/filter bar, and inline task editor.
- **Daily AI Planner:** Ranked execution schedule with transparent scoring explanations and overdue task separation.
- **ML Insights:** Evaluation metrics, confusion matrix heatmap, and feature importance visualization.

---

## 9. Future Enhancements

- **Real User Feedback Loop:** Learn from user priority overrides to personalize the classifier over time.
- **Calendar Sync:** Import and export deadlines with Google Calendar or `.ics` feeds.
- **Pomodoro & Time-Blocking Timer:** Track actual vs. estimated hours to calibrate future predictions.
- **Multi-User Authentication:** User accounts and team workspace sharing.
