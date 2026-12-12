from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


def main():

    previous = pd.read_csv(
        "results/full/benchmark_summary.csv"
    )

    hybrid = pd.read_csv(
        "results/t14_hybrid_summary.csv"
    )

    convergence = pd.read_csv(
        "results/t14_hybrid_convergence.csv"
    )

    output = Path("results/plots")

    output.mkdir(
        parents=True,
        exist_ok=True
    )

    datasets = list(hybrid["instance"])

    labels = [
        "Real (41)"
        if "SEECS" in name
        else "Impossible (30)"
        if "impossible" in name
        else f"Synthetic ({name.split('-')[1]})"
        for name in datasets
    ]

    methods = {
        "baseline": "Baseline CSP",
        "mrv+degree+lcv+fc": "Improved CSP",
        "ga": "Genetic Algorithm"
    }

    x = np.arange(len(datasets))

    width = 0.19

    metrics = [
        (
            "success_rate",
            "Hybrid Feasibility Comparison",
            "Success rate (%)",
            "11_hybrid_success_rate.png"
        ),
        (
            "mean_valid_soft_penalty",
            "Hybrid Timetable Quality Comparison",
            "Mean valid soft penalty",
            "12_hybrid_soft_penalty.png"
        ),
        (
            "mean_time_s",
            "Hybrid Execution Time Comparison",
            "Mean execution time (seconds)",
            "13_hybrid_execution_time.png"
        )
    ]

    for metric, title, ylabel, filename in metrics:

        fig, ax = plt.subplots(
            figsize=(13, 6.5)
        )

        for index, (method, label) in enumerate(
            methods.items()
        ):

            values = previous[
                previous["method"] == method
            ].set_index("instance")[metric].reindex(
                datasets
            )

            positions = x + (
                index - 1.5
            ) * width

            ax.bar(
                positions,
                values,
                width,
                label=label
            )

            for position, value in zip(
                positions, values
            ):

                if pd.isna(value):

                    ax.annotate(
                        "N/A",
                        (position, 0),
                        xytext=(0, 4),
                        textcoords="offset points",
                        ha="center",
                        fontsize=8
                    )

        values = hybrid.set_index(
            "instance"
        )[metric].reindex(datasets)

        positions = x + 1.5 * width

        ax.bar(
            positions,
            values,
            width,
            label="Hybrid Optimization"
        )

        for position, value in zip(
            positions, values
        ):

            if pd.isna(value):

                ax.annotate(
                    "N/A",
                    (position, 0),
                    xytext=(0, 4),
                    textcoords="offset points",
                    ha="center",
                    fontsize=8
                )

        ax.set_title(title)

        ax.set_ylabel(ylabel)

        ax.set_xticks(x)

        ax.set_xticklabels(labels)

        if metric == "success_rate":

            ax.set_ylim(0, 110)

        ax.legend()

        ax.grid(axis="y", alpha=0.25)

        ax.set_axisbelow(True)

        fig.tight_layout()

        path = output / filename

        fig.savefig(
            path,
            dpi=300,
            bbox_inches="tight"
        )

        plt.close(fig)

        print("Generated:", path)

    # Hybrid convergence on the real dataset.

    real = convergence[
        convergence["instance"].str.contains(
            "SEECS",
            regex=False
        )
    ]

    if not real.empty:

        fig, ax = plt.subplots(
            figsize=(10, 6)
        )

        for seed, group in real.groupby("seed"):

            ax.plot(
                group["checkpoint"],
                group["soft_penalty"],
                label=f"Seed {seed}"
            )

        ax.axhline(
            27,
            linestyle="--",
            label="Original SEECS reference"
        )

        ax.set_title(
            "Hybrid Optimization Convergence — Real Dataset"
        )

        ax.set_xlabel("Optimization checkpoint")

        ax.set_ylabel("Best feasible soft penalty")

        ax.grid(alpha=0.25)

        ax.legend()

        fig.tight_layout()

        path = output / "14_hybrid_convergence.png"

        fig.savefig(
            path,
            dpi=300,
            bbox_inches="tight"
        )

        plt.close(fig)

        print("Generated:", path)


if __name__ == "__main__":
    main()