import csv

from ttsched.bench import (
    RESULT_COLUMNS,
    run_benchmark,
    save_results,
    build_instances
)

from ttsched.generator import make_instance


def test_benchmark_solved():

    inst = make_instance(5, seed=42)

    rows = run_benchmark(
        [inst],
        seeds=(42,),
        time_limit=5
    )

    assert len(rows) == 1

    row = rows[0]

    assert set(row) == set(RESULT_COLUMNS)
    assert row["status"] == "solved"
    assert row["success"] is True
    assert row["hard_violations"] == 0
    assert row["n_sessions"] == 5


def test_benchmark_determinism():

    inst = make_instance(10, seed=42)

    rows = run_benchmark(
        [inst],
        seeds=(42, 43, 44),
        time_limit=5
    )

    assert all(
        row["status"] == "solved"
        for row in rows
    )

    assert len({
        row["nodes"] for row in rows
    }) == 1

    assert len({
        row["backtracks"] for row in rows
    }) == 1


def test_benchmark_timeout():

    inst = make_instance(10, seed=42)

    rows = run_benchmark(
        [inst],
        time_limit=0
    )

    assert rows[0]["status"] == "timeout"
    assert rows[0]["success"] is False
    assert rows[0]["hard_violations"] is None


def test_benchmark_impossible():

    inst = make_instance(
        2, seed=42, solvable=False
    )

    rows = run_benchmark(
        [inst],
        time_limit=5
    )

    assert rows[0]["status"] == "no_solution"
    assert rows[0]["success"] is False


def test_csv_output(tmp_path):

    inst = make_instance(5, seed=42)

    rows = run_benchmark(
        [inst],
        seeds=(42, 43)
    )

    path = save_results(
        rows,
        tmp_path / "results.csv"
    )

    assert path.exists()

    with path.open(
        encoding="utf-8"
    ) as file:

        reader = csv.DictReader(file)
        loaded = list(reader)

        assert reader.fieldnames == RESULT_COLUMNS

    assert len(loaded) == 2
    assert loaded[0]["method"] == "baseline"
    assert loaded[0]["status"] == "solved"


def test_multiple_instances():

    instances = [
        make_instance(5, seed=42),
        make_instance(10, seed=42)
    ]

    rows = run_benchmark(
        instances,
        seeds=(42, 43, 44)
    )

    assert len(rows) == 6


def test_quick_instances():

    instances = build_instances(quick=True)

    assert len(instances) == 2
    assert instances[0].synthetic is False
    assert len(instances[1].sessions) == 30


def test_full_instances():

    instances = build_instances()

    assert len(instances) == 4

    assert [
        len(i.sessions) for i in instances
    ] == [41, 30, 60, 100]