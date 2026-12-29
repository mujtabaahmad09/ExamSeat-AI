"""OOP domain model."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Student:
    roll_no: str
    name: str
    subject: str


@dataclass(frozen=True)
class Seat:
    room_id: str
    row: int
    col: int

    @property
    def label(self):
        return f"R{self.row}-C{self.col}"

    def is_adjacent(self, other):
        """Left, right, front or back neighbour in the same room."""
        return self.room_id == other.room_id and abs(self.row - other.row) + abs(self.col - other.col) == 1


@dataclass
class ExamRoom:
    room_id: str
    name: str
    capacity: int
    seats: list

    @property
    def usable_seats(self):
        return sorted(self.seats, key=lambda s: (s.row, s.col))[: self.capacity]
