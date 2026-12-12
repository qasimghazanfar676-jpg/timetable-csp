import csv
import statistics
from pathlib import Path

from ttsched.generator import make_instance

from ttsched.ga import run_ga, GA_DEFAULTS


def main():

    inst = make_instance(
        30,
        seed=42,
        tightness=0.6
    )

    seeds = [42, 43, 44, 45, 46]

    rows = []
    convergence = []

    print("\nGENETIC ALGORITHM EXPERIMENT")
    print("=" * 75)

    print("Instance:", inst.name)

    print("Parameters:", GA_DEFAULTS)

    print("Time limit per run: 10 seconds")

    for seed in seeds:

        assignment, stats = run_ga(
            inst,
            pop_size=GA_DEFAULTS["pop_size"],
            generations=GA_DEFAULTS["generations"],
            crossover_rate=GA_DEFAULTS[
                "crossover_rate"
            ],
            mutation_rate=GA_DEFAULTS[
                "mutation_rate"
            ],
            seed=seed,
            time_limit=10
        )

        row = {
            "instance": inst.name,
            "n_sessions": len(inst.sessions),
            "seed": seed,
            "population": stats["pop_size"],
            "generation_limit": stats["generations"],
            "crossover_rate": stats["crossover_rate"],
            "mutation_rate": stats["mutation_rate"],
            "hard_weight": stats["hard_weight"],
            "hard_violations": stats["hard_violations"],
            "soft_penalty": stats["soft_penalty"],
            "fitness": stats["fitness"],
            "generations_run": stats["generations_run"],
            "evaluations": stats["evaluations"],
            "time_s": stats["time_s"],
            "timed_out": stats["timed_out"],
            "success": stats["success"]
        }

        rows.append(row)

        print(f"\nSeed: {seed}")

        print(
            "Hard violations:",
            stats["hard_violations"]
        )

        print(
            "Soft penalty:",
            stats["soft_penalty"]
        )

        print(
            "Generations:",
            stats["generations_run"]
        )

        print(
            "Time:",
            round(stats["time_s"], 6)
        )

        print("Success:", stats["success"])

        print(
            "Timed out:",
            stats["timed_out"]
        )

        print("\nBest fitness per generation:")

        for generation, fitness in enumerate(
            stats["fitness_history"]
        ):

            hard = stats["hard_history"][
                generation
            ]

            soft = stats["soft_history"][
                generation
            ]

            convergence.append({
                "seed": seed,
                "generation": generation,
                "fitness": fitness,
                "hard_violations": hard,
                "soft_penalty": soft
            })

            if (
                generation % 25 == 0
                or generation
                == len(stats["fitness_history"]) - 1
            ):

                print(
                    f"Generation {generation:>3}: "
                    f"Fitness={fitness:.1f}, "
                    f"Hard={hard}, "
                    f"Soft={soft:.1f}"
                )

    output = Path("results")

    output.mkdir(
        parents=True, exist_ok=True
    )

    with (
        output / "t11_ga_results.csv"
    ).open(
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

    with (
        output / "t11_ga_convergence.csv"
    ).open(
        "w",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=list(convergence[0])
        )

        writer.writeheader()
        writer.writerows(convergence)

    hard_values = [
        row["hard_violations"]
        for row in rows
    ]

    soft_values = [
        row["soft_penalty"]
        for row in rows
    ]

    valid_soft_values = [
        row["soft_penalty"]
        for row in rows
        if row["success"]
    ]

    success_rate = (
        sum(row["success"] for row in rows)
        / len(rows)
    ) * 100

    print("\nFIVE-SEED SUMMARY")
    print("=" * 75)

    print(f"Success rate: {success_rate:.1f}%")

    print(
        f"Mean hard violations: "
        f"{statistics.mean(hard_values):.2f}"
    )

    print(
        f"Hard violations SD: "
        f"{statistics.pstdev(hard_values):.2f}"
    )

    print(
        f"Mean soft penalty (all runs): "
        f"{statistics.mean(soft_values):.2f}"
    )

    print(
        f"Soft penalty SD (all runs): "
        f"{statistics.pstdev(soft_values):.2f}"
    )

    if valid_soft_values:

        print(
            f"Mean valid soft penalty: "
            f"{statistics.mean(valid_soft_values):.2f}"
        )

        print(
            f"Valid soft penalty SD: "
            f"{statistics.pstdev(valid_soft_values):.2f}"
        )

    else:

        print("No valid timetable found.")

    print("\nResults saved:")
    print("results/t11_ga_results.csv")
    print("results/t11_ga_convergence.csv")


if __name__ == "__main__":
    main()