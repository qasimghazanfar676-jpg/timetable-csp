from ttsched.preferences import normalize_weights
import random
import time
from collections import defaultdict
from itertools import combinations

from ttsched.constraints import (
    unary_violations,
    hard_violations,
    soft_penalty,
    DEFAULT_WEIGHTS
)


GA_DEFAULTS = {
    "pop_size": 80,
    "generations": 300,
    "crossover_rate": 0.9,
    "mutation_rate": 0.05,
    "tournament_size": 3,
    "elite_count": 2
}


def _build_domains(inst):

    values = [
        (day, slot, room.id)
        for day in range(inst.days)
        for slot in sorted(inst.slots)
        for room in sorted(
            inst.rooms, key=lambda r: r.id
        )
    ]

    if inst.sessions and not values:

        raise ValueError(
            "Cannot schedule sessions without a valid grid."
        )

    domains = []
    unary_costs = []

    for session in inst.sessions:

        costs = {
            value: len(
                unary_violations(inst, session, value)
            )
            for value in values
        }

        legal = [
            value for value in values
            if costs[value] == 0
        ]

        # Keep a fallback for impossible unary constraints.
        domains.append(
            legal if legal else values
        )

        unary_costs.append(costs)

    return domains, unary_costs


def _hard_weight(inst, weights=None):

    weights = normalize_weights(weights)

    n = len(inst.sessions)

    slots = len(inst.slots)

    memberships = sum(
        len(session.sections)
        for session in inst.sessions
    )

    upper_bound = (
        memberships * slots * weights["student_gaps"]
        + n * slots * weights["instructor_gaps"]
        + n * weights["early_classes"]
        + n * weights["late_classes"]
        + n * weights["course_distribution"]
    )

    return upper_bound + 1.0


def _count_hard_conflicts(
    sessions,
    chromosome,
    unary_costs
):

    total = 0

    occupied = defaultdict(list)

    for index, (session, value) in enumerate(
        zip(sessions, chromosome)
    ):

        total += unary_costs[index][value]

        day, start, room = value

        for slot in range(
            start,
            start + session.duration
        ):

            occupied[
                ("room", room, day, slot)
            ].append(index)

            occupied[
                (
                    "instructor",
                    session.instructor,
                    day,
                    slot
                )
            ].append(index)

            for section in set(session.sections):

                occupied[
                    ("section", section, day, slot)
                ].append(index)

    conflicts = set()

    # Count each pair once per violation type.
    for key, members in occupied.items():

        violation_type = key[0]

        if len(members) < 2:
            continue

        for first, second in combinations(
            members, 2
        ):

            conflicts.add(
                (
                    violation_type,
                    min(first, second),
                    max(first, second)
                )
            )

    return total + len(conflicts)


def run_ga(
    inst,
    pop_size=80,
    generations=300,
    crossover_rate=0.9,
    mutation_rate=0.05,
    seed=42,
    time_limit=None
, weights=None):

    weights = normalize_weights(weights)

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
            "Invalid crossover rate."
        )

    if not 0 <= mutation_rate <= 1:
        raise ValueError(
            "Invalid mutation rate."
        )

    if time_limit is not None and time_limit < 0:
        raise ValueError(
            "Time limit cannot be negative."
        )

    start_time = time.perf_counter()

    rng = random.Random(seed)

    sessions = inst.sessions

    session_ids = [
        session.id for session in sessions
    ]

    domains, unary_costs = _build_domains(inst)

    hard_weight = _hard_weight(inst, weights=weights)

    tournament_size = min(
        GA_DEFAULTS["tournament_size"],
        pop_size
    )

    elite_count = min(
        GA_DEFAULTS["elite_count"],
        pop_size - 1
    )

    evaluations = 0
    generations_run = 0
    timed_out = False

    fitness_history = []
    hard_history = []
    soft_history = []

    best_chromosome = None
    best_score = None

    def expired():

        return (
            time_limit is not None
            and time.perf_counter() - start_time
            >= time_limit
        )

    def to_assignment(chromosome):

        return dict(
            zip(session_ids, chromosome)
        )

    def random_chromosome():

        return tuple(
            rng.choice(domain)
            for domain in domains
        )

    def evaluate(chromosome):

        nonlocal evaluations

        hard = _count_hard_conflicts(
            sessions,
            chromosome,
            unary_costs
        )

        assignment = to_assignment(chromosome)

        soft, _ = soft_penalty(
            inst, assignment
        , weights=weights)

        fitness = (
            hard * hard_weight + soft
        )

        evaluations += 1

        return fitness, hard, soft

    def consider(chromosome, score):

        nonlocal best_chromosome
        nonlocal best_score

        if (
            best_score is None
            or (score, chromosome)
            < (best_score, best_chromosome)
        ):

            best_chromosome = chromosome
            best_score = score

    def record_history():

        fitness_history.append(best_score[0])
        hard_history.append(best_score[1])
        soft_history.append(best_score[2])

    def tournament(population):

        candidates = rng.sample(
            population,
            min(tournament_size, len(population))
        )

        winner = min(
            candidates,
            key=lambda item: (
                item[1],
                item[0]
            )
        )

        return winner[0]

    def crossover(first, second):

        if rng.random() >= crossover_rate:
            return first

        return tuple(
            first[index]
            if rng.random() < 0.5
            else second[index]

            for index in range(len(sessions))
        )

    def mutate(chromosome):

        genes = list(chromosome)

        for index in range(len(genes)):

            if rng.random() < mutation_rate:

                genes[index] = rng.choice(
                    domains[index]
                )

        return tuple(genes)

    population = []

    # Evaluate at least one complete chromosome.
    first = random_chromosome()
    first_score = evaluate(first)

    population.append(
        (first, first_score)
    )

    consider(first, first_score)

    # Initialize the remaining population.
    for _ in range(pop_size - 1):

        if expired():

            timed_out = True
            break

        chromosome = random_chromosome()
        score = evaluate(chromosome)

        population.append(
            (chromosome, score)
        )

        consider(chromosome, score)

    record_history()

    # Main evolutionary search.
    for generation in range(
        1, generations + 1
    ):

        if expired() or timed_out:

            timed_out = True
            break

        if best_score[0] == 0:
            break

        population.sort(
            key=lambda item: (
                item[1],
                item[0]
            )
        )

        # Preserve the strongest chromosomes.
        next_population = population[
            :elite_count
        ]

        while len(next_population) < pop_size:

            if expired():

                timed_out = True
                break

            parent1 = tournament(population)
            parent2 = tournament(population)

            child = crossover(
                parent1, parent2
            )

            child = mutate(child)

            score = evaluate(child)

            next_population.append(
                (child, score)
            )

            consider(child, score)

        generations_run = generation

        record_history()

        if timed_out:
            break

        population = next_population

    assignment = to_assignment(
        best_chromosome
    )

    # Independently verify the optimized fitness checker.
    hard = len(
        hard_violations(inst, assignment)
    )

    soft, breakdown = soft_penalty(
        inst, assignment
    , weights=weights)

    if hard != best_score[1]:

        raise RuntimeError(
            "GA fitness and constraint checker disagree."
        )

    success = (
        hard == 0
        and len(assignment) == len(sessions)
    )

    stats = {
        "hard_violations": hard,
        "soft_penalty": soft,
        "soft_breakdown": breakdown,
        "generations_run": generations_run,
        "time_s": time.perf_counter() - start_time,
        "success": success,
        "timed_out": timed_out,
        "fitness": hard * hard_weight + soft,
        "hard_weight": hard_weight,
        "evaluations": evaluations,
        "fitness_history": fitness_history,
        "hard_history": hard_history,
        "soft_history": soft_history,
        "seed": seed,
        "pop_size": pop_size,
        "generations": generations,
        "crossover_rate": crossover_rate,
        "mutation_rate": mutation_rate
    }

    return assignment, stats