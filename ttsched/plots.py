import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


METHOD_LABELS = {
    "baseline": "Baseline",
    "mrv": "MRV",
    "mrv+degree": "MRV + Degree",
    "mrv+degree+lcv": "MRV + Degree + LCV",
    "mrv+degree+lcv+fc": "Forward Checking",
    "mrv+degree+lcv+fc+pre": "AC-3 Pre",
    "mrv+degree+lcv+fc+mac": "MAC",
    "ga": "Genetic Algorithm"
}


CORE_METHODS = [
    "baseline",
    "mrv+degree+lcv+fc",
    "mrv+degree+lcv+fc+pre",
    "mrv+degree+lcv+fc+mac",
    "ga"
]


def dataset_label(name):

    if "SEECS" in name:
        return "Real (41)"

    if "impossible" in name:
        return "Impossible (30)"

    if name.startswith("Synthetic-"):

        size = name.split("-")[1]

        return f"Synthetic ({size})"

    return name


def save_figure(fig, output, filename):

    fig.tight_layout()

    path = output / filename

    fig.savefig(
        path,
        dpi=300,
        bbox_inches="tight"
    )

    plt.close(fig)

    print("Generated:", path)

    return path


def grouped_plot(
    summary,
    metric,
    title,
    ylabel,
    output,
    filename,
    methods=None,
    log_scale=False,
    error_metric=None,
    reference=None
):

    if methods is None:
        methods = CORE_METHODS

    data = summary[
        summary["method"].isin(methods)
    ].copy()

    datasets = list(
        dict.fromkeys(data["instance"])
    )

    methods = [
        method
        for method in methods
        if method in set(data["method"])
    ]

    x = np.arange(len(datasets))

    width = 0.8 / max(1, len(methods))

    fig, ax = plt.subplots(
        figsize=(13, 6.5)
    )

    colors = plt.get_cmap("tab10")

    for index, method in enumerate(methods):

        subset = data[
            data["method"] == method
        ].set_index("instance")

        values = subset[metric].reindex(
            datasets
        ).astype(float).to_numpy()

        offset = (
            index
            - (len(methods) - 1) / 2
        ) * width

        positions = x + offset

        errors = None

        if (
            error_metric is not None
            and error_metric in subset.columns
        ):

            errors = subset[
                error_metric
            ].reindex(
                datasets
            ).fillna(0).to_numpy()

        ax.bar(
            positions,
            values,
            width=width,
            label=METHOD_LABELS.get(
                method, method
            ),
            color=colors(index),
            yerr=errors,
            capsize=2 if errors is not None else 0
        )

        # Explicitly mark unavailable metrics.
        for position, value in zip(
            positions, values
        ):

            if np.isnan(value):

                ax.annotate(
                    "N/A",
                    xy=(position, 0.02),
                    xycoords=(
                        "data",
                        "axes fraction"
                    ),
                    ha="center",
                    va="bottom",
                    fontsize=7,
                    rotation=90
                )

            elif value == 0 and not log_scale:

                ax.annotate(
                    "0",
                    (position, 0),
                    xytext=(0, 3),
                    textcoords="offset points",
                    ha="center",
                    fontsize=7
                )

    if reference is not None:

        for index, dataset in enumerate(datasets):

            if "SEECS" in dataset:

                ax.hlines(
                    reference,
                    index - 0.4,
                    index + 0.4,
                    colors="black",
                    linestyles="dashed",
                    linewidth=2,
                    label="Original SEECS score"
                )

    if log_scale:

        ax.set_yscale("log")

    ax.set_title(
        title,
        fontsize=15,
        fontweight="bold"
    )

    ax.set_ylabel(ylabel)

    ax.set_xticks(x)

    ax.set_xticklabels([
        dataset_label(name)
        for name in datasets
    ])

    ax.grid(
        axis="y",
        alpha=0.25
    )

    ax.set_axisbelow(True)

    ax.legend(
        loc="upper center",
        bbox_to_anchor=(0.5, -0.13),
        ncol=3,
        fontsize=9
    )

    if metric in {
        "success_rate",
        "timeout_rate"
    }:

        ax.set_ylim(0, 110)

    return save_figure(
        fig,
        output,
        filename
    )


def plot_convergence(convergence, output):

    if convergence.empty:
        return None

    preferred = "Synthetic-30-seed-42"

    instances = set(
        convergence["instance"]
    )

    selected = (
        preferred
        if preferred in instances
        else convergence.iloc[0]["instance"]
    )

    data = convergence[
        convergence["instance"] == selected
    ]

    fig, ax = plt.subplots(
        figsize=(10, 6)
    )

    for seed, group in data.groupby("seed"):

        group = group.sort_values(
            "generation"
        )

        ax.plot(
            group["generation"],
            group["fitness"] + 1,
            linewidth=1.8,
            label=f"Seed {seed}"
        )

    ax.set_yscale("log")

    ax.set_xlabel("Generation")

    ax.set_ylabel("Best fitness + 1 (log scale)")

    ax.set_title(
        f"GA Fitness Convergence — "
        f"{dataset_label(selected)}",
        fontsize=14,
        fontweight="bold"
    )

    ax.legend()

    ax.grid(alpha=0.25)

    return save_figure(
        fig,
        output,
        "07_ga_fitness_convergence.png"
    )


def plot_ga_soft_convergence(
    convergence,
    output
):

    if convergence.empty:
        return None

    preferred = "Synthetic-30-seed-42"

    instances = set(
        convergence["instance"]
    )

    selected = (
        preferred
        if preferred in instances
        else convergence.iloc[0]["instance"]
    )

    data = convergence[
        (
            convergence["instance"]
            == selected
        )
        & (
            convergence["hard_violations"]
            == 0
        )
    ]

    if data.empty:

        print(
            "No valid GA convergence data "
            "available for soft penalty plot."
        )

        return None

    fig, ax = plt.subplots(
        figsize=(10, 6)
    )

    for seed, group in data.groupby("seed"):

        group = group.sort_values(
            "generation"
        )

        ax.plot(
            group["generation"],
            group["soft_penalty"],
            linewidth=1.8,
            label=f"Seed {seed}"
        )

    ax.set_xlabel("Generation")

    ax.set_ylabel("Soft penalty")

    ax.set_title(
        f"GA Valid-Solution Quality — "
        f"{dataset_label(selected)}",
        fontsize=14,
        fontweight="bold"
    )

    ax.legend()

    ax.grid(alpha=0.25)

    return save_figure(
        fig,
        output,
        "08_ga_soft_convergence.png"
    )


def generate_all_plots(
    input_dir="results/full",
    output_dir="results/plots"
):

    source = Path(input_dir)

    output = Path(output_dir)

    output.mkdir(
        parents=True,
        exist_ok=True
    )

    summary = pd.read_csv(
        source / "benchmark_summary.csv"
    )

    convergence = pd.read_csv(
        source / "ga_convergence.csv"
    )

    with (
        source / "reference_score.json"
    ).open(encoding="utf-8") as file:

        reference = json.load(file)

    grouped_plot(
        summary,
        "mean_time_s",
        "Mean Solver Execution Time",
        "Execution time (seconds, log scale)",
        output,
        "01_execution_time.png",
        methods=list(METHOD_LABELS),
        log_scale=True
    )

    grouped_plot(
        summary,
        "success_rate",
        "Valid Timetable Success Rate",
        "Success rate (%)",
        output,
        "02_success_rate.png",
        methods=list(METHOD_LABELS)
    )

    grouped_plot(
        summary,
        "mean_nodes",
        "CSP Search Effort",
        "Mean candidate assignments attempted",
        output,
        "03_csp_nodes.png",
        methods=[
            method
            for method in METHOD_LABELS
            if method != "ga"
        ]
    )

    grouped_plot(
        summary,
        "mean_peak_domain_entries",
        "CSP Domain Storage Requirements",
        "Mean peak domain entries",
        output,
        "04_domain_storage.png",
        methods=[
            method
            for method in METHOD_LABELS
            if method != "ga"
        ]
    )

    grouped_plot(
        summary,
        "mean_valid_soft_penalty",
        "Quality of Valid Timetables",
        "Mean weighted soft penalty",
        output,
        "05_soft_penalty.png",
        error_metric="sd_valid_soft_penalty",
        reference=reference["soft_penalty"]
    )

    grouped_plot(
        summary,
        "mean_backtracks",
        "CSP Backtracking Comparison",
        "Mean backtracks",
        output,
        "06_backtracks.png",
        methods=[
            method
            for method in METHOD_LABELS
            if method != "ga"
        ]
    )

    plot_convergence(
        convergence,
        output
    )

    plot_ga_soft_convergence(
        convergence,
        output
    )

    grouped_plot(
        summary,
        "timeout_rate",
        "Solver Timeout Rate",
        "Timeout rate (%)",
        output,
        "09_timeout_rate.png",
        methods=list(METHOD_LABELS)
    )

    grouped_plot(
        summary,
        "mean_evaluations",
        "Genetic Algorithm Computational Effort",
        "Mean fitness evaluations",
        output,
        "10_ga_evaluations.png",
        methods=["ga"]
    )

    print("\nPlot generation completed.")


def main():

    parser = argparse.ArgumentParser(
        description="Generate benchmark plots"
    )

    parser.add_argument(
        "--input",
        default="results/full"
    )

    parser.add_argument(
        "--output",
        default="results/plots"
    )

    args = parser.parse_args()

    generate_all_plots(
        args.input,
        args.output
    )


if __name__ == "__main__":
    main()