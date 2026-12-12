import random
import time

from ttsched.csp_solver import solve

from ttsched.constraints import (
    unary_violations,
    is_consistent,
    hard_violations,
    soft_penalty
)

from ttsched.preferences import normalize_weights


HYBRID_DEFAULTS = {
    "pop_size": 40,
    "generations": 200,
    "crossover_rate": 0.9,
    "mutation_rate": 0.05,
    "csp_fraction": 0.4
}


class HybridTimeout(Exception):
    pass


def run_hybrid(
    inst,
    pop_size=40,
    generations=200,
    crossover_rate=0.9,
    mutation_rate=0.05,
    csp_fraction=0.4,
    seed=42,
    time_limit=10.0,
    weights=None
):

    if pop_size < 2:
        raise ValueError(
            "Population must contain at least two individuals."
        )

    if generations < 0:
        raise ValueError(
            "Generations cannot be negative."
        )

    if not 0 <= crossover_rate <= 1:
        raise ValueError(
            "Invalid crossover probability."
        )

    if not 0 <= mutation_rate <= 1:
        raise ValueError(
            "Invalid mutation probability."
        )

    if not 0 < csp_fraction <= 1:
        raise ValueError(
            "CSP budget fraction must be between 0 and 1."
        )

    if time_limit is not None and time_limit < 0:
        raise ValueError(
            "Time limit cannot be negative."
        )

    weights = normalize_weights(weights)

    start_time = time.perf_counter()

    rng = random.Random(seed)

    sessions = list(inst.sessions)

    session_ids = [
        session.id for session in sessions
    ]

    session_map = {
        session.id: session
        for session in sessions
    }

    evaluations = 0
    generations_run = 0
    accepted_moves = 0
    rejected_moves = 0
    accepted_crossovers = 0
    timed_out = False

    fitness_history = []
    hard_history = []
    soft_history = []

    def check_timeout():

        if (
            time_limit is not None
            and time.perf_counter() - start_time
            >= time_limit
        ):
            raise HybridTimeout()

    csp_budget = (
        None
        if time_limit is None
        else time_limit * csp_fraction
    )

    # Phase 1: establish feasibility using improved CSP.

    initial_assignment, csp_stats = solve(
        inst,
        mrv=True,
        degree=True,
        lcv=True,
        fc=True,
        seed=seed,
        time_limit=csp_budget
    )

    csp_time = time.perf_counter() - start_time

    if initial_assignment is None:

        return None, {
            "status": csp_stats["status"],
            "success": False,
            "timed_out": (
                csp_stats["status"] == "timeout"
            ),
            "time_s": time.perf_counter() - start_time,
            "csp_time_s": csp_time,
            "optimization_time_s": 0.0,
            "csp_stats": csp_stats,
            "hard_violations": None,
            "initial_soft_penalty": None,
            "soft_penalty": None,
            "improvement_percent": None,
            "generations_run": 0,
            "evaluations": 0,
            "fitness_history": [],
            "hard_history": [],
            "soft_history": [],
            "weights": weights,
            "seed": seed
        }

    if (
        set(initial_assignment) != set(session_ids)
        or hard_violations(inst, initial_assignment)
    ):
        raise RuntimeError(
            "CSP returned an invalid initial timetable."
        )

    initial_soft, _ = soft_penalty(
        inst,
        initial_assignment,
        weights=weights
    )

    best_assignment = dict(initial_assignment)

    best_score = initial_soft

    fitness_history.append(best_score)
    hard_history.append(0)
    soft_history.append(best_score)

    evaluations += 1

    optimization_start = time.perf_counter()

    domains = {}

    def get_domain(session_id):

        if session_id in domains:
            return domains[session_id]

        session = session_map[session_id]

        legal = []

        for day in range(inst.days):

            for slot in sorted(inst.slots):

                for room in sorted(
                    inst.rooms,
                    key=lambda r: r.id
                ):

                    check_timeout()

                    value = (day, slot, room.id)

                    if not unary_violations(
                        inst, session, value
                    ):

                        legal.append(value)

        domains[session_id] = legal

        return legal

    def evaluate(assignment):

        nonlocal evaluations

        check_timeout()

        score, _ = soft_penalty(
            inst,
            assignment,
            weights=weights
        )

        evaluations += 1

        return score

    def consider(assignment, score):

        nonlocal best_assignment
        nonlocal best_score

        if score < best_score:

            best_assignment = dict(assignment)

            best_score = score

    def record_history():

        fitness_history.append(best_score)

        hard_history.append(0)

        soft_history.append(best_score)

    def try_move(assignment, session_id, value):

        nonlocal accepted_moves
        nonlocal rejected_moves

        check_timeout()

        if assignment[session_id] == value:
            return False

        previous = assignment.pop(session_id)

        try:

            if is_consistent(
                inst,
                assignment,
                session_id,
                value
            ):

                assignment[session_id] = value

                accepted_moves += 1

                return True

            rejected_moves += 1

            return False

        finally:

            if session_id not in assignment:

                assignment[session_id] = previous

    def mutate(parent, force=False):

        child = dict(parent)

        selected = [
            sid
            for sid in session_ids
            if rng.random() < mutation_rate
        ]

        if (
            force
            and session_ids
            and not selected
        ):

            selected = [
                rng.choice(session_ids)
            ]

        rng.shuffle(selected)

        for sid in selected:

            check_timeout()

            domain = get_domain(sid)

            if not domain:
                continue

            candidates = rng.sample(
                domain,
                min(12, len(domain))
            )

            for value in candidates:

                if try_move(child, sid, value):
                    break

        return child

    def crossover(first, second):

        nonlocal accepted_crossovers

        child = dict(first)

        if rng.random() >= crossover_rate:

            return child

        ids = list(session_ids)

        rng.shuffle(ids)

        for sid in ids:

            check_timeout()

            if rng.random() >= 0.5:
                continue

            target = second[sid]

            if try_move(child, sid, target):

                accepted_crossovers += 1

        return child

    def tournament(population):

        candidates = rng.sample(
            population,
            min(3, len(population))
        )

        return min(
            candidates,
            key=lambda item: item[1]
        )[0]

    population = [
        (
            dict(initial_assignment),
            initial_soft
        )
    ]

    try:

        # Phase 2: create feasible variations
        # of the initial CSP solution.

        if generations > 0 and best_score > 0:

            while len(population) < pop_size:

                check_timeout()

                parent = rng.choice(population)[0]

                child = mutate(
                    parent, force=True
                )

                score = evaluate(child)

                population.append(
                    (child, score)
                )

                consider(child, score)

                if best_score == 0:
                    break

        # Phase 3: evolutionary optimization.

        for generation in range(
            1, generations + 1
        ):

            if best_score == 0:
                break

            check_timeout()

            population.sort(
                key=lambda item: item[1]
            )

            elite_count = min(
                2, pop_size - 1
            )

            next_population = population[
                :elite_count
            ]

            while len(next_population) < pop_size:

                check_timeout()

                first = tournament(population)
                second = tournament(population)

                child = crossover(first, second)

                child = mutate(child)

                score = evaluate(child)

                next_population.append(
                    (child, score)
                )

                consider(child, score)

                if best_score == 0:
                    break

            generations_run = generation

            record_history()

            population = next_population

    except HybridTimeout:

        timed_out = True

    # Include improvements made during initialization
    # or a partially completed final generation.

    if soft_history[-1] != best_score:

        record_history()

    # Phase 4: independent final validation.

    violations = hard_violations(
        inst, best_assignment
    )

    final_soft, breakdown = soft_penalty(
        inst,
        best_assignment,
        weights=weights
    )

    valid = (
        set(best_assignment) == set(session_ids)
        and not violations
    )

    if not valid:

        raise RuntimeError(
            "Hybrid optimization produced an invalid timetable."
        )

    if final_soft > initial_soft + 1e-9:

        raise RuntimeError(
            "Hybrid optimization worsened the initial solution."
        )

    improvement = (
        ((initial_soft - final_soft) / initial_soft) * 100
        if initial_soft > 0
        else 0.0
    )

    return best_assignment, {
        "status": "solved",
        "success": True,
        "timed_out": timed_out,
        "time_s": time.perf_counter() - start_time,
        "csp_time_s": csp_time,
        "optimization_time_s": (
            time.perf_counter() - optimization_start
        ),
        "csp_stats": csp_stats,
        "hard_violations": 0,
        "initial_soft_penalty": initial_soft,
        "soft_penalty": final_soft,
        "soft_breakdown": breakdown,
        "improvement_percent": improvement,
        "generations_run": generations_run,
        "evaluations": evaluations,
        "accepted_moves": accepted_moves,
        "rejected_moves": rejected_moves,
        "accepted_crossovers": accepted_crossovers,
        "fitness": final_soft,
        "fitness_history": fitness_history,
        "hard_history": hard_history,
        "soft_history": soft_history,
        "weights": weights,
        "seed": seed,
        "pop_size": pop_size,
        "generations": generations,
        "crossover_rate": crossover_rate,
        "mutation_rate": mutation_rate,
        "csp_fraction": csp_fraction
    }