import argparse
import csv
import json
import statistics
from pathlib import Path
from collections import defaultdict

from ttsched.model import load_instance
from ttsched.generator import make_instance
from ttsched.csp_solver import solve
from ttsched.ga import run_ga
from ttsched.constraints import hard_violations, soft_penalty
from ttsched.bench import ABLATION_METHODS


CSP_METHODS = {
    name: options.copy()
    for name, options in ABLATION_METHODS.items()
}

METHOD_NAMES = list(CSP_METHODS) + ["ga"]

SEEDS = [42, 43, 44, 45, 46]

RESULT_COLUMNS = [
    "method",
    "instance",
    "n_sessions",
    "synthetic",
    "seed",
    "time_limit",
    "status",
    "success",
    "timed_out",
    "time_s",
    "hard_violations",
    "soft_penalty",
    "nodes",
    "backtracks",
    "max_depth",
    "peak_domain_entries",
    "arcs_checked",
    "arcs_revised",
    "values_pruned_ac3",
    "evaluations",
    "generations_run"
]


def build_datasets(quick=False):

    datasets = [
        load_instance("data/real_instance.json")
    ]

    sizes = [30] if quick else [30, 60, 100, 150]

    for size in sizes:

        datasets.append(
            make_instance(
                size,
                seed=42,
                tightness=0.6
            )
        )

    if not quick:

        datasets.append(
            make_instance(
                30,
                seed=42,
                solvable=False
            )
        )

    return datasets


def evaluate_method(inst, method, seed, time_limit):

    row = {
        column: None
        for column in RESULT_COLUMNS
    }

    row.update({
        "method": method,
        "instance": inst.name,
        "n_sessions": len(inst.sessions),
        "synthetic": inst.synthetic,
        "seed": seed,
        "time_limit": time_limit
    })

    history = []

    if method == "ga":

        assignment, stats = run_ga(
            inst,
            pop_size=80,
            generations=300,
            crossover_rate=0.9,
            mutation_rate=0.05,
            seed=seed,
            time_limit=time_limit
        )

        row.update({
            "timed_out": stats["timed_out"],
            "time_s": stats["time_s"],
            "evaluations": stats["evaluations"],
            "generations_run": stats["generations_run"]
        })

        for generation, fitness in enumerate(
            stats["fitness_history"]
        ):

            history.append({
                "instance": inst.name,
                "seed": seed,
                "generation": generation,
                "fitness": fitness,
                "hard_violations": stats[
                    "hard_history"
                ][generation],
                "soft_penalty": stats[
                    "soft_history"
                ][generation]
            })

    else:

        assignment, stats = solve(
            inst,
            seed=seed,
            time_limit=time_limit,
            **CSP_METHODS[method]
        )

        row.update({
            "status": stats["status"],
            "timed_out": stats["status"] == "timeout",
            "time_s": stats["time_s"],
            "nodes": stats["nodes"],
            "backtracks": stats["backtracks"],
            "max_depth": stats["max_depth"],
            "peak_domain_entries": stats[
                "peak_domain_entries"
            ],
            "arcs_checked": stats.get(
                "arcs_checked"
            ),
            "arcs_revised": stats.get(
                "arcs_revised"
            ),
            "values_pruned_ac3": stats.get(
                "values_pruned_ac3"
            )
        })

    row["success"] = False

    if assignment is not None:

        complete = set(assignment) == {
            session.id
            for session in inst.sessions
        }

        hard = len(
            hard_violations(inst, assignment)
        )

        soft, _ = soft_penalty(
            inst, assignment
        )

        row["hard_violations"] = hard
        row["soft_penalty"] = soft

        row["success"] = complete and hard == 0

    if method == "ga":

        if row["success"]:
            row["status"] = "solved"

        elif row["timed_out"]:
            row["status"] = "timeout"

        else:
            row["status"] = "generation_limit"

    return row, history


def run_full_benchmark(
    datasets,
    methods=None,
    seeds=None,
    time_limit=3.0,
    verbose=True
):

    if methods is None:
        methods = METHOD_NAMES

    if seeds is None:
        seeds = SEEDS

    rows = []
    convergence = []

    total_runs = (
        len(datasets)
        * len(methods)
        * len(seeds)
    )

    completed = 0

    for inst in datasets:

        for method in methods:

            for seed in seeds:

                row, history = evaluate_method(
                    inst,
                    method,
                    seed,
                    time_limit
                )

                rows.append(row)
                convergence.extend(history)

                completed += 1

                if verbose:

                    print(
                        f"[{completed}/{total_runs}] "
                        f"{inst.name} | "
                        f"{method} | "
                        f"seed={seed} | "
                        f"{row['status']} | "
                        f"{row['time_s']:.4f}s | "
                        f"Hard={row['hard_violations']} | "
                        f"Soft={row['soft_penalty']}",
                        flush=True
                    )

    return rows, convergence


def mean_or_none(values):

    values = [
        value
        for value in values
        if value is not None
    ]

    if not values:
        return None

    return statistics.mean(values)


def sd_or_none(values):

    values = [
        value
        for value in values
        if value is not None
    ]

    if not values:
        return None

    return statistics.pstdev(values)


def summarize(rows):

    grouped = defaultdict(list)

    for row in rows:

        key = (
            row["instance"],
            row["method"]
        )

        grouped[key].append(row)

    summaries = []

    for (instance, method), group in grouped.items():

        successful = [
            row
            for row in group
            if row["success"]
        ]

        times = [
            row["time_s"]
            for row in group
        ]

        valid_soft = [
            row["soft_penalty"]
            for row in successful
        ]

        summaries.append({
            "instance": instance,
            "method": method,
            "n_sessions": group[0]["n_sessions"],
            "runs": len(group),
            "successful_runs": len(successful),
            "success_rate": (
                len(successful) / len(group)
            ) * 100,
            "timeout_rate": (
                sum(row["timed_out"] for row in group)
                / len(group)
            ) * 100,
            "mean_time_s": mean_or_none(times),
            "sd_time_s": sd_or_none(times),
            "mean_successful_time_s": mean_or_none([
                row["time_s"]
                for row in successful
            ]),
            "mean_hard_violations": mean_or_none([
                row["hard_violations"]
                for row in group
            ]),
            "mean_valid_soft_penalty": mean_or_none(
                valid_soft
            ),
            "sd_valid_soft_penalty": sd_or_none(
                valid_soft
            ),
            "best_valid_soft_penalty": (
                min(valid_soft)
                if valid_soft
                else None
            ),
            "mean_nodes": mean_or_none([
                row["nodes"]
                for row in group
            ]),
            "mean_backtracks": mean_or_none([
                row["backtracks"]
                for row in group
            ]),
            "mean_peak_domain_entries": mean_or_none([
                row["peak_domain_entries"]
                for row in group
            ]),
            "mean_arcs_checked": mean_or_none([
                row["arcs_checked"]
                for row in group
            ]),
            "mean_values_pruned_ac3": mean_or_none([
                row["values_pruned_ac3"]
                for row in group
            ]),
            "mean_evaluations": mean_or_none([
                row["evaluations"]
                for row in group
            ]),
            "mean_generations": mean_or_none([
                row["generations_run"]
                for row in group
            ])
        })

    return summaries


def write_csv(rows, path, columns=None):

    path = Path(path)

    path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    if columns is None:

        if not rows:
            raise ValueError(
                "Cannot infer columns from empty rows."
            )

        columns = list(rows[0])

    with path.open(
        "w",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=columns
        )

        writer.writeheader()
        writer.writerows(rows)

    return path


def save_reference_score(output):

    inst = load_instance(
        "data/real_instance.json"
    )

    with open(
        "data/real_assignment.json",
        encoding="utf-8"
    ) as file:

        assignment = json.load(file)

    score, breakdown = soft_penalty(
        inst, assignment
    )

    reference = {
        "instance": inst.name,
        "n_sessions": len(inst.sessions),
        "hard_violations": len(
            hard_violations(inst, assignment)
        ),
        "soft_penalty": score,
        "breakdown": breakdown
    }

    with (output / "reference_score.json").open(
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(reference, file, indent=4)


def main():

    parser = argparse.ArgumentParser(
        description="Full CSP and GA evaluation"
    )

    parser.add_argument(
        "--quick",
        action="store_true"
    )

    parser.add_argument(
        "--time-limit",
        type=float,
        default=3.0
    )

    parser.add_argument(
        "--output",
        default=None
    )

    args = parser.parse_args()

    if args.time_limit <= 0:
        parser.error(
            "Time limit must be positive."
        )

    output = Path(
        args.output
        or (
            "results/full_quick"
            if args.quick
            else "results/full"
        )
    )

    output.mkdir(
        parents=True,
        exist_ok=True
    )

    datasets = build_datasets(
        quick=args.quick
    )

    seeds = [42] if args.quick else SEEDS

    rows, convergence = run_full_benchmark(
        datasets,
        seeds=seeds,
        time_limit=args.time_limit
    )

    summaries = summarize(rows)

    write_csv(
        rows,
        output / "benchmark_runs.csv",
        RESULT_COLUMNS
    )

    write_csv(
        summaries,
        output / "benchmark_summary.csv"
    )

    write_csv(
        convergence,
        output / "ga_convergence.csv",
        [
            "instance",
            "seed",
            "generation",
            "fitness",
            "hard_violations",
            "soft_penalty"
        ]
    )

    save_reference_score(output)

    print("\nFINAL BENCHMARK SUMMARY")
    print("=" * 80)

    for row in summaries:

        print(
            f"{row['instance']} | "
            f"{row['method']} | "
            f"Success={row['success_rate']:.0f}% | "
            f"Mean time={row['mean_time_s']:.4f}s | "
            f"Mean valid soft="
            f"{row['mean_valid_soft_penalty']}"
        )

    print("\nTotal benchmark runs:", len(rows))

    print("Summary rows:", len(summaries))

    print("Results directory:", output)


if __name__ == "__main__":
    main()