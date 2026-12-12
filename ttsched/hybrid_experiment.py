import argparse
import csv
import statistics

from pathlib import Path

from ttsched.full_benchmark import build_datasets
from ttsched.constraints import hard_violations
from ttsched.hybrid import run_hybrid


SEEDS = [42, 43, 44, 45, 46]


def write_csv(rows, path):

    with path.open(
        "w",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=list(rows[0])
        )

        writer.writeheader()

        writer.writerows(rows)


def main():

    parser = argparse.ArgumentParser(
        description="Hybrid optimization experiment"
    )

    parser.add_argument(
        "--time-limit",
        type=float,
        default=3.0
    )

    parser.add_argument(
        "--csp-fraction",
        type=float,
        default=0.7
    )

    args = parser.parse_args()

    if args.time_limit <= 0:

        parser.error(
            "Time limit must be positive."
        )

    if not 0 < args.csp_fraction <= 1:

        parser.error(
            "Invalid CSP budget fraction."
        )

    datasets = build_datasets()

    output = Path("results")

    output.mkdir(
        parents=True,
        exist_ok=True
    )

    rows = []
    convergence = []
    summaries = []

    total = len(datasets) * len(SEEDS)

    completed = 0

    for inst in datasets:

        group = []

        for seed in SEEDS:

            assignment, stats = run_hybrid(
                inst,
                pop_size=40,
                generations=200,
                crossover_rate=0.9,
                mutation_rate=0.05,
                csp_fraction=args.csp_fraction,
                seed=seed,
                time_limit=args.time_limit
            )

            success = (
                assignment is not None
                and set(assignment) == {
                    session.id
                    for session in inst.sessions
                }
                and not hard_violations(
                    inst, assignment
                )
            )

            row = {
                "instance": inst.name,
                "n_sessions": len(inst.sessions),
                "seed": seed,
                "time_limit": args.time_limit,
                "csp_fraction": args.csp_fraction,
                "status": stats["status"],
                "success": success,
                "timed_out": stats["timed_out"],
                "time_s": stats["time_s"],
                "csp_time_s": stats["csp_time_s"],
                "optimization_time_s": stats[
                    "optimization_time_s"
                ],
                "hard_violations": stats[
                    "hard_violations"
                ],
                "initial_soft_penalty": stats[
                    "initial_soft_penalty"
                ],
                "soft_penalty": stats[
                    "soft_penalty"
                ],
                "improvement_percent": stats[
                    "improvement_percent"
                ],
                "generations_run": stats[
                    "generations_run"
                ],
                "evaluations": stats["evaluations"]
            }

            rows.append(row)
            group.append(row)

            for checkpoint, penalty in enumerate(
                stats["soft_history"]
            ):

                convergence.append({
                    "instance": inst.name,
                    "seed": seed,
                    "checkpoint": checkpoint,
                    "soft_penalty": penalty,
                    "hard_violations": 0
                })

            completed += 1

            print(
                f"[{completed}/{total}] "
                f"{inst.name} | "
                f"Seed={seed} | "
                f"Success={success} | "
                f"Initial={row['initial_soft_penalty']} | "
                f"Final={row['soft_penalty']} | "
                f"Improvement={row['improvement_percent']} | "
                f"Time={row['time_s']:.3f}s",
                flush=True
            )

        valid = [
            row for row in group
            if row["success"]
        ]

        final_scores = [
            row["soft_penalty"]
            for row in valid
        ]

        summaries.append({
            "instance": inst.name,
            "n_sessions": len(inst.sessions),
            "runs": len(group),
            "successful_runs": len(valid),
            "success_rate": (
                len(valid) / len(group)
            ) * 100,
            "timeout_rate": (
                sum(
                    row["timed_out"]
                    for row in group
                ) / len(group)
            ) * 100,
            "mean_time_s": statistics.mean([
                row["time_s"]
                for row in group
            ]),
            "mean_initial_soft_penalty": (
                statistics.mean([
                    row["initial_soft_penalty"]
                    for row in valid
                ])
                if valid else None
            ),
            "mean_valid_soft_penalty": (
                statistics.mean(final_scores)
                if valid else None
            ),
            "sd_valid_soft_penalty": (
                statistics.pstdev(final_scores)
                if valid else None
            ),
            "best_valid_soft_penalty": (
                min(final_scores)
                if valid else None
            ),
            "mean_improvement_percent": (
                statistics.mean([
                    row["improvement_percent"]
                    for row in valid
                ])
                if valid else None
            )
        })

    write_csv(
        rows,
        output / "t14_hybrid_runs.csv"
    )

    write_csv(
        summaries,
        output / "t14_hybrid_summary.csv"
    )

    if convergence:

        write_csv(
            convergence,
            output / "t14_hybrid_convergence.csv"
        )

    print("\nHYBRID OPTIMIZATION SUMMARY")
    print("=" * 90)

    for row in summaries:

        print(
            f"{row['instance']} | "
            f"Success={row['success_rate']:.0f}% | "
            f"Initial={row['mean_initial_soft_penalty']} | "
            f"Final={row['mean_valid_soft_penalty']} | "
            f"Improvement={row['mean_improvement_percent']}%"
        )

    print("\nTotal benchmark runs:", len(rows))

    print("Results saved in:", output)


if __name__ == "__main__":
    main()