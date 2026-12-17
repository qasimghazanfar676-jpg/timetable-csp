import json
import html
from pathlib import Path

import pandas as pd
import streamlit as st

from ttsched.auth_ui import (
    require_login,
    account_sidebar
)
from ttsched.model import load_instance
from ttsched.preferences import normalize_weights
from ttsched.constraints import DEFAULT_WEIGHTS, soft_penalty
from ttsched.dataset_io import to_instance
from ttsched.dataset_ui import dataset_page
from ttsched.generator import make_instance
from ttsched.csp_solver import solve
from ttsched.ga import run_ga
from ttsched.hybrid import run_hybrid
from ttsched.repair import repair_violations
from ttsched.repair_ui import repair_page
from ttsched.user_storage import (
    init_storage,
    save_timetable,
    load_timetable,
    evaluate_result
)
from ttsched.storage_ui import (
    saved_timetables_page,
    save_active_timetable
)
from ttsched.bench import ABLATION_METHODS

from ttsched.display import (
    get_filter_options,
    assignment_rows,
    build_weekly_grid,
    timetable_summary,
    penalty_rows,
    export_csv,
    export_json,
    export_report
)


st.set_page_config(
    page_title="SchedAI | Timetable Engine",
    page_icon="📅",
    layout="wide",
    initial_sidebar_state="expanded"
)


ROOT = Path(__file__).resolve().parent

DATA = ROOT / "data"

RESULTS = ROOT / "results"

PLOTS = RESULTS / "plots"

init_storage()


METHOD_LABELS = {
    "baseline": "Baseline Backtracking",
    "mrv": "Minimum Remaining Values",
    "mrv+degree": "MRV + Degree Heuristic",
    "mrv+degree+lcv": "MRV + Degree + LCV",
    "mrv+degree+lcv+fc": "Improved CSP + Forward Checking",
    "mrv+degree+lcv+fc+pre": "Improved CSP + AC-3",
    "mrv+degree+lcv+fc+mac": "Improved CSP + MAC",
    "ga": "Genetic Algorithm",
    "hybrid": "Hybrid Optimization (CSP + GA)"
}


PLOT_LABELS = {
    "01_execution_time.png": "Execution Time",
    "02_success_rate.png": "Success Rate",
    "03_csp_nodes.png": "CSP Search Effort",
    "04_domain_storage.png": "Domain Storage",
    "05_soft_penalty.png": "Solution Quality",
    "06_backtracks.png": "Backtracking",
    "07_ga_fitness_convergence.png": "GA Fitness Convergence",
    "08_ga_soft_convergence.png": "GA Soft Penalty",
    "09_timeout_rate.png": "Timeout Rate",
    "10_ga_evaluations.png": "GA Fitness Evaluations"
}


st.markdown(
    """
    <style>

    .stApp {
        background-color: #090f1c;
    }

    [data-testid="stSidebar"] {
        background-color: #101827;
        border-right: 1px solid #243247;
    }

    [data-testid="stMetric"] {
        background: linear-gradient(
            145deg,
            #162337,
            #111b2c
        );
        border: 1px solid #26364c;
        border-radius: 14px;
        padding: 18px;
    }

    .hero {
        background: linear-gradient(
            115deg,
            #132a40,
            #142033,
            #163742
        );
        border: 1px solid #285166;
        border-radius: 18px;
        padding: 30px;
        margin-bottom: 24px;
    }

    .hero h1 {
        color: #f1f5f9;
        font-size: 34px;
        margin: 0 0 12px 0;
    }

    .hero p {
        color: #a5c4d5;
        margin: 0;
        line-height: 1.6;
    }

    .stButton > button {
        border-radius: 9px;
        font-weight: 600;
        min-height: 44px;
    }

    .schedule-wrapper {
        overflow-x: auto;
        border: 1px solid #26364c;
        border-radius: 12px;
        margin-top: 15px;
    }

    .schedule-table {
        width: 100%;
        min-width: 900px;
        border-collapse: collapse;
        table-layout: fixed;
        font-size: 12px;
    }

    .schedule-table th {
        background: #17273d;
        color: #93c5fd;
        padding: 15px 8px;
        text-align: center;
        border: 1px solid #26364c;
    }

    .schedule-table td {
        border: 1px solid #26364c;
        padding: 7px;
        vertical-align: top;
        background: #101827;
        height: 70px;
    }

    .schedule-table .time {
        color: #94a3b8;
        background: #142033;
        text-align: center;
        font-size: 11px;
        vertical-align: middle;
    }

    .schedule-table .break {
        background: #1e293b;
        color: #94a3b8;
        text-align: center;
        vertical-align: middle;
        font-size: 11px;
    }

    .class-card {
        background: #15384a;
        border-left: 3px solid #22d3ee;
        border-radius: 6px;
        padding: 9px;
        margin-bottom: 5px;
        line-height: 1.5;
        color: #e0f2fe;
        overflow-wrap: anywhere;
    }

    .class-card:hover {
        background: #1d4c61;
    }

    .class-detail {
        color: #a5c4d5;
        font-size: 10px;
    }

    </style>
    """,
    unsafe_allow_html=True
)



PLOT_LABELS.update({
    "11_hybrid_success_rate.png": "Hybrid Success Rate",
    "12_hybrid_soft_penalty.png": "Hybrid Solution Quality",
    "13_hybrid_execution_time.png": "Hybrid Execution Time",
    "14_hybrid_convergence.png": "Hybrid Convergence"
})


def hero(title, description):

    st.markdown(
        f"""
        <div class="hero">
            <h1>{html.escape(title)}</h1>
            <p>{html.escape(description)}</p>
        </div>
        """,
        unsafe_allow_html=True
    )


def metric_cards(
    inst,
    assignment,
    stats,
    weights=None
):

    summary = timetable_summary(
        inst, assignment, weights=weights,
        restrictions=stats.get("restrictions", [])
    )

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Assigned sessions",
        (
            f"{summary['assigned_sessions']}"
            f"/{summary['total_sessions']}"
        )
    )

    c2.metric(
        "Hard violations",
        summary["hard_violations"]
    )

    c3.metric(
        "Soft penalty",
        f"{summary['soft_penalty']:.1f}"
    )

    if "time_s" in stats:

        c4.metric(
            "Execution time",
            f"{stats['time_s']:.3f} s"
        )

    else:

        c4.metric(
            "Status",
            "Valid" if summary["valid"] else "Invalid"
        )

    if summary["valid"]:

        st.success(
            "Complete timetable with zero modelled "
            "hard constraint violations."
        )

    else:

        st.warning(
            "This timetable is incomplete or contains "
            "hard constraint violations."
        )

    return summary


def render_grid(grid):

    if not grid:

        st.info("No timetable slots available.")

        return

    headers = list(grid[0])

    parts = [
        '<div class="schedule-wrapper">',
        '<table class="schedule-table">',
        "<thead><tr>"
    ]

    for header in headers:

        parts.append(
            f"<th>{html.escape(header)}</th>"
        )

    parts.append("</tr></thead><tbody>")

    for row in grid:

        parts.append("<tr>")

        for header in headers:

            content = str(row[header])

            if header == "Time":

                parts.append(
                    '<td class="time">'
                    + html.escape(content)
                    + "</td>"
                )

            elif content == "BREAK":

                parts.append(
                    '<td class="break">BREAK</td>'
                )

            elif not content:

                parts.append("<td></td>")

            else:

                parts.append("<td>")

                for event in content.split("\n\n"):

                    lines = event.split("\n", 1)

                    title = html.escape(lines[0])

                    detail = html.escape(
                        lines[1]
                        if len(lines) > 1
                        else ""
                    )

                    parts.append(
                        '<div class="class-card">'
                        f"<strong>{title}</strong>"
                        '<div class="class-detail">'
                        f"{detail}</div></div>"
                    )

                parts.append("</td>")

        parts.append("</tr>")

    parts.append("</tbody></table></div>")

    st.markdown(
        "".join(parts),
        unsafe_allow_html=True
    )


def show_timetable(inst, assignment):

    options = get_filter_options(inst)

    st.subheader("Weekly timetable")

    mode = st.radio(
        "View timetable by",
        [
            "Student group",
            "Instructor",
            "Classroom",
            "All sessions"
        ],
        horizontal=True
    )

    filters = {}

    if mode == "Student group":

        if options["sections"]:

            filters["section"] = st.selectbox(
                "Student group",
                options["sections"]
            )

    elif mode == "Instructor":

        if options["instructors"]:

            filters["instructor"] = st.selectbox(
                "Instructor",
                options["instructors"]
            )

    elif mode == "Classroom":

        if options["rooms"]:

            filters["room"] = st.selectbox(
                "Classroom",
                options["rooms"]
            )

    grid = build_weekly_grid(
        inst,
        assignment,
        **filters
    )

    render_grid(grid)

    rows = assignment_rows(
        inst,
        assignment,
        **filters
    )

    with st.expander(
        f"Session details ({len(rows)} sessions)"
    ):

        st.dataframe(
            pd.DataFrame(rows),
            hide_index=True
        )


def store_result(
    inst,
    assignment,
    method,
    stats,
    weights=None
):

    st.session_state["result"] = {
        "instance": inst,
        "assignment": assignment,
        "method": method,
        "stats": stats,
        "weights": normalize_weights(weights)
    }


def load_original():

    inst = load_instance(
        DATA / "real_instance.json"
    )

    with (
        DATA / "real_assignment.json"
    ).open(encoding="utf-8") as file:

        assignment = json.load(file)

    store_result(
        inst,
        assignment,
        "Original SEECS Timetable",
        {}
    )


def overview_page():

    hero(
        "Intelligent University Scheduling",
        "A constraint-based scheduling and optimization "
        "platform combining classical artificial "
        "intelligence and evolutionary computation."
    )

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Algorithms", 9)
    c2.metric("T12 + T14 benchmark runs", 270)
    c3.metric("Datasets evaluated", 6)
    c4.metric("Performance graphs", 14)

    st.subheader("Real timetable optimization")

    st.caption(
        "Recorded T12 and T14 benchmark results (separate experiments)."
    )

    comparison = pd.DataFrame({
        "Method": [
            "Original SEECS",
            "Baseline CSP",
            "Improved CSP",
            "GA mean",
            "GA best",
            "Hybrid mean"
        ],
        "Soft penalty": [
            27,
            105,
            109,
            10.8,
            10,
            0.4
        ]
    })

    left, right = st.columns([2, 1])

    with left:

        st.bar_chart(
            comparison.set_index("Method")
        )

    with right:

        st.metric(
            "Hybrid mean penalty reduction",
            "98.52%"
        )

        st.metric(
            "GA mean penalty reduction",
            "60%"
        )

        st.caption(
            "Compared with the original SEECS "
            "reference timetable under the "
            "defined scoring function."
        )

    st.subheader("Scheduling engines")

    c1, c2 = st.columns(2)

    with c1:

        st.markdown(
            """
            ### Constraint Satisfaction

            - Backtracking
            - MRV and Degree Heuristic
            - Least Constraining Value
            - Forward Checking
            - AC-3 and MAC
            """
        )

    with c2:

        st.markdown(
            """
            ### Evolutionary Optimization

            - Genetic Algorithm
            - Weighted fitness function
            - Tournament selection
            - Uniform crossover
            - Mutation and elitism
            """
        )

    st.info(
        "Hybrid optimization is available. "
        "Timetable repair is also available."
    )


def generator_page():

    hero(
        "Timetable Generator",
        "Configure your dataset and scheduling "
        "algorithm to generate a weekly timetable."
    )

    st.subheader("Dataset configuration")

    c1, c2 = st.columns(2)

    with c1:

        source = st.selectbox(
            "Dataset source",
            [
                "Real SEECS timetable",
                "Synthetic dataset",
                "Impossible synthetic dataset",
                "Active custom dataset"
            ]
        )

    with c2:

        method = st.selectbox(
            "Scheduling algorithm",
            list(METHOD_LABELS),
            index=4,
            format_func=lambda value:
                METHOD_LABELS[value]
        )

    size = 30
    dataset_seed = 42
    tightness = 0.6

    if source == "Active custom dataset":

        custom = st.session_state.get("custom_dataset")

        if custom is None:

            st.warning(
                "Open Dataset Studio to create or upload a dataset."
            )

        else:

            st.success(f"Active dataset: {custom['name']}")

            st.caption(
                f"{len(custom['sessions'])} sessions | "
                f"{len(custom['rooms'])} rooms | "
                f"{custom['days']} teaching days"
            )

    if source in [
        "Synthetic dataset",
        "Impossible synthetic dataset"
    ]:

        c1, c2, c3 = st.columns(3)

        size = c1.selectbox(
            "Number of sessions",
            [30, 60, 100, 150]
        )

        dataset_seed = c2.number_input(
            "Dataset seed",
            min_value=0,
            value=42,
            step=1
        )

        tightness = c3.slider(
            "Constraint tightness",
            min_value=0.1,
            max_value=1.0,
            value=0.6,
            step=0.1
        )

    c1, c2 = st.columns(2)

    time_limit = c1.slider(
        "Time budget (seconds)",
        min_value=1,
        max_value=30,
        value=5
    )

    solver_seed = c2.number_input(
        "Solver seed",
        min_value=0,
        value=42,
        step=1
    )

    weights = DEFAULT_WEIGHTS.copy()

    with st.expander(
        "Scheduling preferences",
        expanded=False
    ):

        st.caption(
            "Higher weights make a preference more "
            "important. Zero disables its penalty. "
            "Hard constraints remain mandatory."
        )

        labels = {
            "student_gaps": "Student idle gaps",
            "instructor_gaps": "Instructor idle gaps",
            "early_classes": "Early morning classes",
            "late_classes": "Late afternoon classes",
            "course_distribution": "Course distribution"
        }

        if st.button(
            "Restore default weights",
            key="reset_preference_weights"
        ):

            for key, value in DEFAULT_WEIGHTS.items():

                st.session_state[
                    f"preference_{key}"
                ] = int(value)

        columns = st.columns(2)

        for index, (key, label) in enumerate(
            labels.items()
        ):

            weights[key] = columns[index % 2].slider(
                label,
                min_value=0,
                max_value=10,
                value=int(DEFAULT_WEIGHTS[key]),
                step=1,
                key=f"preference_{key}"
            )

        if method not in {"ga", "hybrid"}:

            st.info(
                "CSP uses these weights for evaluation only. "
                "Select GA or Hybrid Optimization to optimize "
                "your timetable using these preferences."
            )

    ga_options = {}

    if method in {"ga", "hybrid"}:

        with st.expander(
            "Evolutionary optimization parameters",
            expanded=True
        ):

            c1, c2 = st.columns(2)

            ga_options["pop_size"] = int(
                c1.number_input(
                    "Population size",
                    min_value=10,
                    max_value=300,
                    value=40 if method == "hybrid" else 80,
                    step=10,
                    key=f"{method}_population"
                )
            )

            ga_options["generations"] = int(
                c2.number_input(
                    "Maximum generations",
                    min_value=10,
                    max_value=1000,
                    value=200 if method == "hybrid" else 300,
                    step=10,
                    key=f"{method}_generations"
                )
            )

            ga_options["crossover_rate"] = c1.slider(
                "Crossover probability",
                0.0, 1.0, 0.9, 0.05
            )

            ga_options["mutation_rate"] = c2.slider(
                "Mutation probability",
                0.0, 0.5, 0.05, 0.01
            )

    hybrid_fraction = 0.4

    if method == "hybrid":

        hybrid_fraction = st.slider(
            "CSP share of total time budget",
            min_value=0.1,
            max_value=1.0,
            value=0.4,
            step=0.1
        )

        st.caption(
            "CSP establishes feasibility first. "
            "The remaining time is available for "
            "evolutionary optimization."
        )

    st.subheader("Timetable identification")

    default_name = "University Timetable"

    if source == "Real SEECS timetable":

        default_name = "SEECS Fall 2026"

    elif source == "Active custom dataset":

        custom = st.session_state.get("custom_dataset")

        if custom:

            default_name = custom["name"]

    else:

        default_name = f"Synthetic Timetable - {size} Sessions"

    timetable_name = st.text_input(
        "Timetable name",
        value=default_name,
        max_chars=150,
        key=f"timetable_name_{source}"
    )

    auto_save = st.checkbox(
        "Automatically save valid generated timetables",
        value=True
    )

    c1, c2 = st.columns(2)

    generate = c1.button(
        "Generate timetable",
        type="primary"
    )

    original = c2.button(
        "Load original SEECS timetable"
    )

    if original:

        load_original()

    if generate:

        try:

            if not timetable_name.strip():

                raise ValueError(
                    "Enter a timetable name."
                )

            if source == "Real SEECS timetable":

                inst = load_instance(
                    DATA / "real_instance.json"
                )

            elif source == "Active custom dataset":

                custom = st.session_state.get("custom_dataset")

                if custom is None:

                    raise ValueError(
                        "Create or upload a dataset in Dataset Studio first."
                    )

                inst = to_instance(custom)

            else:

                inst = make_instance(
                    size,
                    seed=int(dataset_seed),
                    tightness=tightness,
                    solvable=(
                        source
                        != "Impossible synthetic dataset"
                    )
                )

            with st.spinner(
                "Executing scheduling algorithm..."
            ):

                if method == "hybrid":

                    assignment, stats = run_hybrid(
                        inst,
                        seed=int(solver_seed),
                        time_limit=time_limit,
                        weights=weights,
                        csp_fraction=hybrid_fraction,
                        **ga_options
                    )

                elif method == "ga":

                    assignment, stats = run_ga(
                        inst,
                        seed=int(solver_seed),
                        time_limit=time_limit,
                        weights=weights,
                        **ga_options
                    )

                else:

                    assignment, stats = solve(
                        inst,
                        seed=int(solver_seed),
                        time_limit=time_limit,
                        **ABLATION_METHODS[method]
                    )

            if assignment is None:

                st.error(
                    "No timetable returned. "
                    f"Solver status: {stats['status']}"
                )

                st.json(stats)

            else:

                store_result(
                    inst,
                    assignment,
                    METHOD_LABELS[method],
                    stats,
                    weights=weights
                )

                st.session_state["result"]["dataset_source"] = source

                st.session_state["result"]["timetable_name"] = (
                    timetable_name.strip()
                )

                active_result = st.session_state["result"]

                if auto_save and evaluate_result(active_result)["valid"]:

                    try:

                        timetable_id = save_timetable(
                            timetable_name,
                            active_result
                        )

                        st.session_state["result"] = load_timetable(
                            timetable_id
                        )

                        st.success(
                            "Timetable permanently saved."
                        )

                    except Exception as storage_error:

                        st.warning(
                            f"Timetable generated but automatic saving "
                            f"failed: {storage_error}"
                        )

        except Exception as error:

            st.error(
                f"Scheduling failed: {error}"
            )

    result = st.session_state.get("result")

    if result is None:
        return

    inst = result["instance"]
    assignment = result["assignment"]

    st.divider()

    st.subheader(inst.name)

    st.caption(
        f"Generated using: {result['method']}"
    )

    st.markdown(
        f"**Timetable:** {result.get('timetable_name', inst.name)}"
    )

    metric_cards(
        inst,
        assignment,
        result["stats"],
        weights=result.get("weights")
    )

    show_timetable(
        inst,
        assignment
    )

    st.divider()

    save_active_timetable()


def analysis_page():

    hero(
        "Timetable Analysis",
        "Inspect feasibility, timetable quality "
        "and algorithm performance."
    )

    result = st.session_state.get("result")

    if result is None:

        st.info(
            "Generate a timetable or load the original "
            "SEECS schedule from the Generator page."
        )

        return

    inst = result["instance"]
    assignment = result["assignment"]
    stats = result["stats"]

    st.subheader(inst.name)

    st.caption(result["method"])

    summary = metric_cards(
        inst,
        assignment,
        stats,
        weights=result.get("weights")
    )

    st.subheader(
        "Soft constraint breakdown"
    )

    penalties = pd.DataFrame(
        penalty_rows(summary)
    )

    left, right = st.columns(2)

    with left:

        st.dataframe(
            penalties,
            hide_index=True
        )

    with right:

        st.bar_chart(
            penalties.set_index(
                "Constraint"
            )[["Penalty"]]
        )

    st.subheader(
        "Hard constraint validation"
    )

    if summary["valid"]:

        st.success(
            "All modelled hard constraints satisfied."
        )

    else:

        st.warning(
            "Hard constraints or assignment "
            "completeness requirements are not satisfied."
        )

        st.write(
            "Violations:",
            summary["violation_details"]
        )

        st.write(
            "Missing sessions:",
            summary["missing_sessions"]
        )

        st.write(
            "Unknown sessions:",
            summary["unknown_sessions"]
        )

    if (
        not inst.synthetic
        and inst == load_instance(DATA / "real_instance.json")
        and summary["valid"]
    ):

        reference_path = (
            RESULTS / "full" / "reference_score.json"
        )

        if reference_path.exists():

            with reference_path.open(
                encoding="utf-8"
            ) as file:

                reference = json.load(file)

            with (
                DATA / "real_assignment.json"
            ).open(encoding="utf-8") as file:

                original_assignment = json.load(file)

            original, _ = soft_penalty(
                inst,
                original_assignment,
                weights=result.get("weights")
            )

            st.caption(
                "The original timetable is evaluated "
                "using the same preference weights."
            )

            current = summary["soft_penalty"]

            if (
                reference["instance"] == inst.name
                and original > 0
            ):

                improvement = (
                    (original - current)
                    / original
                ) * 100

                st.metric(
                    "Improvement over original timetable",
                    f"{improvement:.1f}%"
                )

    if (
        stats.get("initial_soft_penalty") is not None
        and "csp_time_s" in stats
    ):

        st.subheader("Hybrid optimization performance")

        c1, c2, c3 = st.columns(3)

        c1.metric(
            "Initial CSP penalty",
            f"{stats['initial_soft_penalty']:.1f}"
        )

        c2.metric(
            "Optimized penalty",
            f"{stats['soft_penalty']:.1f}"
        )

        c3.metric(
            "Optimization improvement",
            f"{stats['improvement_percent']:.1f}%"
        )

        c1, c2 = st.columns(2)

        c1.metric(
            "CSP phase",
            f"{stats['csp_time_s']:.3f} s"
        )

        c2.metric(
            "Evolutionary phase",
            f"{stats['optimization_time_s']:.3f} s"
        )

        if stats.get("timed_out"):

            st.info(
                "Optimization budget exhausted. "
                "The best feasible timetable has been retained."
            )

    if "restrictions" in stats:

        st.subheader("Timetable repair performance")

        c1, c2, c3 = st.columns(3)

        c1.metric(
            "Changed sessions",
            stats["changed_count"]
        )

        c2.metric(
            "Unchanged sessions",
            stats["unchanged_count"]
        )

        c3.metric(
            "Active restrictions",
            len(stats["restrictions"])
        )

        violations = repair_violations(
            inst,
            assignment,
            stats["restrictions"]
        )

        if violations:

            st.error(
                "Repair restrictions are not satisfied."
            )

            st.write(violations)

        else:

            st.success(
                "All active repair restrictions satisfied."
            )

        with st.expander("Active repair restrictions"):

            st.json(stats["restrictions"])

    st.subheader("Algorithm statistics")

    simple_stats = {
        key: value
        for key, value in stats.items()
        if not isinstance(value, (list, dict))
    }

    if simple_stats:

        stats_table = pd.DataFrame([
            {
                "Metric": key.replace(
                    "_", " "
                ).title(),
                "Value": str(value)
            }

            for key, value in
            simple_stats.items()
        ])

        st.dataframe(
            stats_table,
            hide_index=True
        )

    if "fitness_history" in stats:

        st.subheader(
            "Evolutionary convergence"
        )

        convergence = pd.DataFrame({
            "Fitness": stats["fitness_history"],
            "Hard violations": stats["hard_history"],
            "Soft penalty": stats["soft_history"]
        })

        convergence.index.name = "Generation"

        st.line_chart(
            convergence[["Fitness"]]
        )

        c1, c2 = st.columns(2)

        c1.line_chart(
            convergence[["Hard violations"]]
        )

        c2.line_chart(
            convergence[["Soft penalty"]]
        )


def benchmark_page():

    hero(
        "Benchmark Laboratory",
        "Explore measured algorithm performance "
        "across six datasets and five repetitions."
    )

    summary_path = (
        RESULTS
        / "full"
        / "benchmark_summary.csv"
    )

    if not summary_path.exists():

        st.warning(
            "Benchmark summary not found. "
            "Run the T12 benchmark first."
        )

        return

    data = pd.read_csv(summary_path)

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Experiments",
        int(data["runs"].sum())
    )

    c2.metric(
        "Successful runs",
        int(data["successful_runs"].sum())
    )

    c3.metric(
        "Configurations",
        data["method"].nunique()
    )

    st.subheader("Experimental results")

    selected = st.selectbox(
        "Dataset",
        ["All datasets"]
        + list(data["instance"].unique())
    )

    filtered = data

    if selected != "All datasets":

        filtered = data[
            data["instance"] == selected
        ]

    columns = [
        "instance",
        "method",
        "success_rate",
        "timeout_rate",
        "mean_time_s",
        "mean_valid_soft_penalty"
    ]

    st.dataframe(
        filtered[columns],
        hide_index=True
    )

    st.download_button(
        "Download full benchmark summary",
        data=summary_path.read_bytes(),
        file_name="benchmark_summary.csv",
        mime="text/csv"
    )

    st.subheader(
        "Performance visualization"
    )

    available = [
        filename
        for filename in PLOT_LABELS
        if (PLOTS / filename).exists()
    ]

    if not available:

        st.warning(
            "No benchmark plots found."
        )

        return

    selected_plot = st.selectbox(
        "Performance graph",
        available,
        format_func=lambda value:
            PLOT_LABELS[value]
    )

    plot_path = PLOTS / selected_plot

    st.image(str(plot_path))

    st.download_button(
        "Download selected graph",
        data=plot_path.read_bytes(),
        file_name=selected_plot,
        mime="image/png"
    )

    st.caption(
        "Timeout rates and successful-solution rates "
        "are separate metrics. GA can return a valid "
        "timetable after its optimization budget expires."
    )


def export_page():

    hero(
        "Export Centre",
        "Download the current timetable and its "
        "associated evaluation report."
    )

    result = st.session_state.get("result")

    if result is None:

        st.info(
            "Generate or load a timetable first."
        )

        return

    inst = result["instance"]
    assignment = result["assignment"]
    stats = result["stats"]

    weights = result.get("weights")

    summary = timetable_summary(
        inst, assignment, weights=weights,
        restrictions=stats.get("restrictions", [])
    )

    if not summary["valid"]:

        st.warning(
            "The current timetable is invalid or incomplete. "
            "Exports are provided for diagnostic use."
        )

    restrictions = stats.get("restrictions", [])

    additional_violations = repair_violations(
        inst,
        assignment,
        restrictions
    )

    export_valid = (
        summary["valid"]
        and not additional_violations
    )

    if additional_violations:

        st.warning(
            "The timetable violates active restrictions. "
            "Export is for diagnostic use only."
        )

    prefix = (
        "timetable"
        if export_valid
        else "invalid_timetable"
    )

    c1, c2, c3 = st.columns(3)

    with c1:

        st.markdown("### CSV schedule")

        st.caption(
            "Spreadsheet-compatible session records."
        )

        st.download_button(
            "Download CSV",
            data=export_csv(
                inst, assignment
            ),
            file_name=f"{prefix}.csv",
            mime="text/csv"
        )

    with c2:

        st.markdown("### JSON assignment")

        st.caption(
            "Machine-readable scheduling assignments."
        )

        st.download_button(
            "Download JSON",
            data=export_json(assignment),
            file_name=f"{prefix}.json",
            mime="application/json"
        )

    with c3:

        st.markdown("### Analysis report")

        st.caption(
            "Assignments, penalties and statistics."
        )

        st.download_button(
            "Download report",
            data=export_report(
                inst,
                assignment,
                result["method"],
                stats,
                weights=weights
            ),
            file_name=f"{prefix}_report.json",
            mime="application/json"
        )

    st.subheader("Export preview")

    st.dataframe(
        pd.DataFrame(
            assignment_rows(
                inst, assignment
            )
        ),
        hide_index=True
    )


authenticated_user = require_login()


with st.sidebar:

    st.title("SchedAI")

    st.caption(
        "INTELLIGENT TIMETABLE ENGINE"
    )

    st.divider()

    page = st.radio(
        "Workspace",
        [
            "Overview",
            "Dataset Studio",
            "Timetable Generator",
            "Timetable Analysis",
            "Timetable Repair",
            "Saved Timetables",
            "Benchmark Laboratory",
            "Export Centre"
        ]
    )

    st.divider()

    st.markdown(
        "**CS272 — Artificial Intelligence**"
    )

    st.caption(
        "University Timetable Scheduling Project"
    )

    if "result" in st.session_state:

        st.success(
            "Timetable available"
        )

        st.caption(
            st.session_state[
                "result"
            ]["instance"].name
        )

    else:

        st.info(
            "No active timetable"
        )


    account_sidebar(authenticated_user)


PAGES = {
    "Overview": overview_page,
    "Dataset Studio": dataset_page,
    "Timetable Generator": generator_page,
    "Timetable Analysis": analysis_page,
    "Timetable Repair": repair_page,
    "Saved Timetables": saved_timetables_page,
    "Benchmark Laboratory": benchmark_page,
    "Export Centre": export_page
}


PAGES[page]()