import argparse
import csv
import statistics
from pathlib import Path

from ttsched.model import load_instance
from ttsched.generator import make_instance
from ttsched.csp_solver import solve
from ttsched.constraints import hard_violations


RESULT_COLUMNS = [
    "method",
    "instance",
    "n_sessions",
    "synthetic",
    "seed",
    "status",
    "time_s",
    "nodes",
    "backtracks",
    "max_depth",
    "peak_domain_entries",
    "hard_violations",
    "soft_penalty",
    "success"
]


METHODS = {
    "baseline": {}
}


ABLATION_METHODS = {

    "baseline": {},

    "mrv": {
        "mrv": True
    },

    "mrv+degree": {
        "mrv": True,
        "degree": True
    },

    "mrv+degree+lcv": {
        "mrv": True,
        "degree": True,
        "lcv": True
    },

    "mrv+degree+lcv+fc": {
        "mrv": True,
        "degree": True,
        "lcv": True,
        "fc": True
    }
}



ABLATION_METHODS.update({
    "mrv+degree+lcv+fc+pre": {
        "mrv": True,
        "degree": True,
        "lcv": True,
        "fc": True,
        "ac3": "pre"
    },
    "mrv+degree+lcv+fc+mac": {
        "mrv": True,
        "degree": True,
        "lcv": True,
        "fc": True,
        "ac3": "mac"
    }
})


def run_benchmark(
    instances,
    methods=None,
    seeds=(42,),
    time_limit=5.0
):

    if methods is None:
        methods = METHODS

    rows = []

    for inst in instances:

        for method_name, options in methods.items():

            for seed in seeds:

                assignment, stats = solve(
                    inst,
                    time_limit=time_limit,
                    seed=seed,
                    **options
                )

                violations = None
                success = False

                if assignment is not None:

                    violations = len(
                        hard_violations(inst, assignment)
                    )

                    success = (
                        violations == 0
                        and len(assignment) == len(inst.sessions)
                        and stats["status"] == "solved"
                    )

                row = {
                    "method": method_name,
                    "instance": inst.name,
                    "n_sessions": len(inst.sessions),
                    "synthetic": inst.synthetic,
                    "seed": seed,
                    "status": stats["status"],
                    "time_s": stats["time_s"],
                    "nodes": stats["nodes"],
                    "backtracks": stats["backtracks"],
                    "max_depth": stats["max_depth"],
                    "peak_domain_entries": stats[
                        "peak_domain_entries"
                    ],
                    "hard_violations": violations,
                    "soft_penalty": None,
                    "success": success
                }

                rows.append(row)

                if options.get("ac3", "off") != "off":
                    print(
                        f"AC-3 | {inst.name} | "
                        f"{options['ac3']} | "
                        f"Arcs checked: {stats['arcs_checked']} | "
                        f"Arcs revised: {stats['arcs_revised']} | "
                        f"Values pruned: {stats['values_pruned_ac3']} | "
                        f"Preprocessing failed: {stats['preprocessing_failed']}"
                    )


    return rows


def save_results(
    rows,
    path="results/results.csv"
):

    path = Path(path)

    path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with path.open(
        "w",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=RESULT_COLUMNS
        )

        writer.writeheader()
        writer.writerows(rows)

    return path


def print_results(rows):

    print("\nBENCHMARK RESULTS")
    print("=" * 115)

    print(
        f"{'Method':<28}"
        f"{'Instance':<39}"
        f"{'Status':<15}"
        f"{'Time (s)':>12}"
        f"{'Nodes':>12}"
        f"{'Backtracks':>12}"
    )

    print("-" * 115)

    for row in rows:

        print(
            f"{row['method']:<28}"
            f"{row['instance']:<39}"
            f"{row['status']:<15}"
            f"{row['time_s']:>12.6f}"
            f"{row['nodes']:>12}"
            f"{row['backtracks']:>12}"
        )

    print("=" * 115)


def print_summary(rows):

    grouped = {}

    for row in rows:

        key = (
            row["method"],
            row["instance"]
        )

        grouped.setdefault(key, []).append(row)

    print("\nSTATISTICAL SUMMARY")
    print("-" * 80)

    for (method, instance), group in grouped.items():

        times = [
            r["time_s"] for r in group
        ]

        nodes = [
            r["nodes"] for r in group
        ]

        success_rate = (
            sum(r["success"] for r in group)
            / len(group)
        ) * 100

        mean_time = statistics.mean(times)

        std_time = statistics.pstdev(times)

        mean_nodes = statistics.mean(nodes)

        std_nodes = statistics.pstdev(nodes)

        print(f"\n{method} | {instance}")
        print(f"Runs: {len(group)}")
        print(f"Mean time: {mean_time:.6f} s")
        print(f"Time spread (SD): {std_time:.6f} s")
        print(f"Mean nodes: {mean_nodes:.2f}")
        print(f"Nodes spread (SD): {std_nodes:.2f}")
        print(f"Success rate: {success_rate:.1f}%")


def build_instances(
    quick=False,
    include_impossible=False
):

    instances = [
        load_instance("data/real_instance.json")
    ]

    sizes = (
        [30]
        if quick
        else [30, 60, 100]
    )

    for size in sizes:

        instances.append(
            make_instance(
                size,
                seed=42,
                tightness=0.6
            )
        )

    if include_impossible:

        instances.append(
            make_instance(
                30,
                seed=42,
                solvable=False
            )
        )

    return instances


def main():

    parser = argparse.ArgumentParser(
        description="Timetable solver benchmark"
    )

    parser.add_argument(
        "--quick",
        action="store_true",
        help="Run a smaller benchmark"
    )

    parser.add_argument(
        "--time-limit",
        type=float,
        default=None,
        help="Maximum seconds per solver run"
    )

    parser.add_argument(
        "--include-impossible",
        action="store_true",
        help="Include an impossible synthetic instance"
    )

    parser.add_argument(
        "--ablation",
        action="store_true",
        help="Compare all implemented CSP configurations"
    )

    parser.add_argument(
        "--output",
        default=None,
        help="Output CSV file"
    )

    args = parser.parse_args()

    time_limit = args.time_limit

    if time_limit is None:

        time_limit = (
            2.0 if args.quick else 5.0
        )

    if time_limit < 0:
        parser.error(
            "Time limit cannot be negative."
        )

    instances = build_instances(
        quick=args.quick,
        include_impossible=args.include_impossible
    )

    if args.ablation:

        methods = ABLATION_METHODS
        seeds = (42,)

    else:

        methods = METHODS

        seeds = (
            (42,)
            if args.quick
            else (42, 43, 44)
        )

    rows = run_benchmark(
        instances,
        methods=methods,
        seeds=seeds,
        time_limit=time_limit
    )

    print_results(rows)
    print_summary(rows)

    output = args.output

    if output is None:

        output = (
            "results/t09_ablation.csv"
            if args.ablation
            else "results/quick_results.csv"
            if args.quick
            else "results/results.csv"
        )

    path = save_results(
        rows,
        output
    )

    print(f"\nTotal benchmark runs: {len(rows)}")
    print(f"Results saved to: {path}")


if __name__ == "__main__":
    main()