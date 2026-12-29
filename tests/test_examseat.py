from pathlib import Path

import pytest

from examseat.data import COLUMNS, build, read_table
from examseat.models import ExamRoom, Seat, Student
from examseat.solver import SeatingPlanner, validate


def room(rows, cols, cap=None):
    seats = [Seat("A", r, c) for r in range(1, rows + 1) for c in range(1, cols + 1)]
    return ExamRoom("A", "A", rows * cols if cap is None else cap, seats)


def people(*subjects):
    return [Student(f"S{i}", "n", s) for i, s in enumerate(subjects)]


def test_sample_data_is_valid():
    data = Path(__file__).parents[1] / "data"
    students, rooms = build(**{k: read_table(data / f"{k}.csv", k) for k in COLUMNS})
    plan = SeatingPlanner(students, rooms).solve()
    assert validate(list(plan.items()), students, rooms) == []


def test_capacity_exceeded():
    planner = SeatingPlanner(people("a", "b", "c"), [room(2, 2, cap=2)])
    assert planner.solve() is None and "Capacity" in planner.message


def test_same_subject_impossible():
    assert SeatingPlanner(people("a", "a"), [room(1, 2)]).solve() is None


def test_empty_seat_used_as_gap():
    plan = SeatingPlanner(people("a", "a"), [room(1, 3)]).solve()
    assert {s.col for s in plan.values()} == {1, 3}


def test_conflicts_are_explained():
    found = validate([("S0", Seat("A", 1, 1)), ("S1", Seat("A", 1, 1))], people("a", "b"), [room(1, 2)])
    assert any("both" in p for p in found)


def test_missing_column(tmp_path):
    path = tmp_path / "rooms.csv"
    path.write_text("room_id\nA\n")
    with pytest.raises(ValueError):
        read_table(path, "rooms")
