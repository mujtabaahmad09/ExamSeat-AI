"""CSV loading and cleaning with Pandas."""
import pandas as pd

from .models import ExamRoom, Seat, Student

COLUMNS = {
    "students": ["roll_no", "name", "subject_code"],
    "subjects": ["subject_code", "subject_name"],
    "rooms": ["room_id", "room_name", "capacity"],
    "seats": ["room_id", "row", "col"],
}


def read_table(source, kind):
    df = pd.read_csv(source, dtype=str)
    df.columns = df.columns.str.strip().str.lower()
    missing = set(COLUMNS[kind]) - set(df.columns)
    if missing:
        raise ValueError(f"{kind}.csv is missing columns: {', '.join(sorted(missing))}")
    df = df[COLUMNS[kind]].apply(lambda c: c.str.strip())
    if df.isna().any().any() or (df == "").any().any():
        raise ValueError(f"{kind}.csv has empty values")
    return df


def build(students, subjects, rooms, seats):
    """Turn cleaned tables into objects, rejecting inconsistent data."""
    for df, keys, label in ((students, ["roll_no"], "roll numbers"), (subjects, ["subject_code"], "subject codes"),
                            (rooms, ["room_id"], "room IDs"), (seats, ["room_id", "row", "col"], "seats")):
        if df.duplicated(keys).any():
            raise ValueError(f"Duplicate {label} found")
    unknown = set(students.subject_code) - set(subjects.subject_code)
    if unknown:
        raise ValueError(f"Unknown subject codes: {', '.join(sorted(unknown))}")
    unknown = set(seats.room_id) - set(rooms.room_id)
    if unknown:
        raise ValueError(f"Seats refer to unknown rooms: {', '.join(sorted(unknown))}")
    seats = seats.astype({"row": int, "col": int})
    exam_rooms = []
    for r in rooms.itertuples():
        own = [Seat(r.room_id, s.row, s.col) for s in seats[seats.room_id == r.room_id].itertuples()]
        if int(r.capacity) < 0:
            raise ValueError("Room capacity cannot be negative")
        exam_rooms.append(ExamRoom(r.room_id, r.room_name, int(r.capacity), own))
    return [Student(s.roll_no, s.name, s.subject_code) for s in students.itertuples()], exam_rooms
