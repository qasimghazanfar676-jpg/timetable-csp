import csv

import pytest

from ttsched.generator import make_instance

from ttsched.full_benchmark import (
    RESULT_COLUMNS,
    METHOD_NAMES,
    build_datasets,
    evaluate_method,
    run_full_benchmark,
    summarize,
    write_csv
)


def test_method_count():

    assert len(METHOD_NAMES) == 8

    assert "baseline" in METHOD_NAMES

    assert "ga" in METHOD_NAMES


def test_quick_datasets():

    datasets = build_datasets(
        quick=True
    )

    assert len(datasets) == 2

    assert [
        len(inst.sessions)
        for inst in datasets
    ] == [41, 30]


def test_full_datasets():

    datasets = build_datasets()

    assert len(datasets) == 6

    assert [
        len(inst.sessions)
        for inst in datasets
    ] == [41, 30, 60, 100, 150, 30]

    assert "impossible" in datasets[-1].name


def test_baseline_evaluation():

    inst = make_instance(
        5, seed=42
    )

    row, history = evaluate_method(
        inst,
        "baseline",
        seed=42,
        time_limit=5
    )

    assert set(row) == set(RESULT_COLUMNS)

    assert row["success"] is True

    assert row["hard_violations"] == 0

    assert row["soft_penalty"] >= 0

    assert row["nodes"] > 0

    assert row["evaluations"] is None

    assert history == []


def test_ga_evaluation():

    inst = make_instance(
        5, seed=42
    )

    row, history = evaluate_method(
        inst,
        "ga",
        seed=42,
        time_limit=2
    )

    assert set(row) == set(RESULT_COLUMNS)

    assert row["hard_violations"] is not None

    assert row["soft_penalty"] is not None

    assert row["evaluations"] > 0

    assert row["nodes"] is None

    assert len(history) > 0


def test_baseline_timeout():

    inst = make_instance(
        5, seed=42
    )

    row, history = evaluate_method(
        inst,
        "baseline",
        seed=42,
        time_limit=0
    )

    assert row["status"] == "timeout"

    assert row["success"] is False

    assert row["timed_out"] is True

    assert row["hard_violations"] is None

    assert row["soft_penalty"] is None


def test_impossible_ga():

    inst = make_instance(
        2,
        seed=42,
        solvable=False
    )

    row, history = evaluate_method(
        inst,
        "ga",
        seed=42,
        time_limit=0.1
    )

    assert row["success"] is False

    assert row["hard_violations"] > 0


def test_summary_valid_penalties_only():

    template = {
        column: None
        for column in RESULT_COLUMNS
    }

    template.update({
        "instance": "Test",
        "method": "ga",
        "n_sessions": 10,
        "time_s": 1.0,
        "timed_out": False
    })

    valid = {
        **template,
        "success": True,
        "hard_violations": 0,
        "soft_penalty": 20
    }

    invalid = {
        **template,
        "success": False,
        "hard_violations": 1,
        "soft_penalty": 0
    }

    summary = summarize([
        valid,
        invalid
    ])[0]

    assert summary["success_rate"] == 50

    assert summary[
        "mean_valid_soft_penalty"
    ] == 20

    assert summary[
        "mean_hard_violations"
    ] == 0.5


def test_summary_no_valid_solutions():

    inst = make_instance(
        2,
        seed=42,
        solvable=False
    )

    row, _ = evaluate_method(
        inst,
        "baseline",
        seed=42,
        time_limit=1
    )

    summary = summarize([row])[0]

    assert summary["success_rate"] == 0

    assert summary[
        "mean_valid_soft_penalty"
    ] is None


def test_multiple_methods_and_seeds():

    inst = make_instance(
        5,
        seed=42
    )

    rows, history = run_full_benchmark(
        [inst],
        methods=["baseline", "ga"],
        seeds=[42, 43],
        time_limit=1,
        verbose=False
    )

    assert len(rows) == 4

    assert len(summarize(rows)) == 2

    assert len(history) > 0


def test_csv_generation(tmp_path):

    inst = make_instance(
        5,
        seed=42
    )

    row, history = evaluate_method(
        inst,
        "baseline",
        seed=42,
        time_limit=1
    )

    path = write_csv(
        [row],
        tmp_path / "test.csv",
        RESULT_COLUMNS
    )

    assert path.exists()

    with path.open(
        encoding="utf-8"
    ) as file:

        reader = csv.DictReader(file)

        loaded = list(reader)

        assert reader.fieldnames == RESULT_COLUMNS

    assert len(loaded) == 1

    assert loaded[0]["method"] == "baseline"


def test_plot_generation(tmp_path):

    from ttsched.plots import generate_all_plots

    inst = make_instance(
        5,
        seed=42
    )

    rows, convergence = run_full_benchmark(
        [inst],
        methods=["baseline", "ga"],
        seeds=[42],
        time_limit=1,
        verbose=False
    )

    write_csv(
        summarize(rows),
        tmp_path / "benchmark_summary.csv"
    )

    write_csv(
        convergence,
        tmp_path / "ga_convergence.csv"
    )

    (
        tmp_path / "reference_score.json"
    ).write_text(
        '{"soft_penalty": 27}',
        encoding="utf-8"
    )

    output = tmp_path / "plots"

    generate_all_plots(
        tmp_path,
        output
    )

    assert (
        output / "01_execution_time.png"
    ).exists()

    assert (
        output / "02_success_rate.png"
    ).exists()

    assert (
        output / "05_soft_penalty.png"
    ).exists()

    assert (
        output / "07_ga_fitness_convergence.png"
    ).exists()