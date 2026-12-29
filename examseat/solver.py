"""Backtracking constraint-satisfaction planner."""
from collections import Counter


class SeatingPlanner:
    def __init__(self, students, rooms, step_limit=200_000):
        self.students, self.rooms, self.step_limit = students, rooms, step_limit
        self.seats = [s for r in rooms for s in r.usable_seats]
        self.steps = self.backtracks = 0
        self.message = ""

    def precheck(self):
        if not self.students:
            return "There are no students to seat."
        if len(self.students) > len(self.seats):
            return f"Capacity exceeded: {len(self.students)} students, {len(self.seats)} usable seats."
        # Most same-subject students a room can hold = larger checkerboard colour.
        limit = 0
        for room in self.rooms:
            colours = Counter((s.row + s.col) % 2 for s in room.usable_seats)
            limit += max(colours.values(), default=0)
        subject, count = Counter(s.subject for s in self.students).most_common(1)[0]
        if count > limit:
            return f"{subject} has {count} students but at most {limit} can sit without being adjacent."
        return ""

    def solve(self):
        """Return {roll_no: Seat}, or None with the reason in self.message.

        Seats are variables; values are a subject or 'empty'. Searching over subjects
        (not individual students) removes equivalent branches. An explicit stack
        avoids Python's recursion limit.
        """
        self.message = self.precheck()
        if self.message:
            return None
        remaining = Counter(s.subject for s in self.students)
        left, n = len(self.students), len(self.seats)
        earlier = [[j for j in range(i) if s.is_adjacent(self.seats[j])] for i, s in enumerate(self.seats)]
        chosen = []

        def options(i):
            blocked = {chosen[j] for j in earlier[i]}
            values = sorted((k for k, v in remaining.items() if v and k not in blocked),
                            key=lambda k: (-remaining[k], k))
            if n - i > left:  # spare seats exist, so this one may stay empty
                values.append(None)
            return iter(values)

        stack = [options(0)]
        while stack:
            if len(chosen) == len(stack):  # undo this level's previous choice
                old = chosen.pop()
                if old:
                    remaining[old] += 1
                    left += 1
                self.backtracks += 1
            value = next(stack[-1], False)
            if value is False:
                stack.pop()
                continue
            self.steps += 1
            if self.steps > self.step_limit:
                self.message = "Search limit reached. Add seats or rooms and try again."
                return None
            chosen.append(value)
            if value:
                remaining[value] -= 1
                left -= 1
            if left == 0:
                return self._assign(chosen)
            stack.append(options(len(chosen)))
        self.message = "No arrangement satisfies all constraints with these seats."
        return None

    def _assign(self, chosen):
        queues = {}
        for student in sorted(self.students, key=lambda s: s.roll_no, reverse=True):
            queues.setdefault(student.subject, []).append(student)
        return {queues[v].pop().roll_no: seat for seat, v in zip(self.seats, chosen) if v}


def validate(assignments, students, rooms):
    """Check any list of (roll_no, Seat) pairs and explain every violation."""
    by_roll = {s.roll_no: s for s in students}
    room_map = {r.room_id: r for r in rooms}
    problems, taken, seen, per_room = [], {}, set(), Counter()
    for roll, seat in assignments:
        if roll not in by_roll:
            problems.append(f"Unknown student {roll}")
            continue
        if roll in seen:
            problems.append(f"{roll} is seated more than once")
        seen.add(roll)
        room = room_map.get(seat.room_id)
        if room is None or seat not in room.seats:
            problems.append(f"{roll}: seat {seat.room_id} {seat.label} does not exist")
        if seat in taken:
            problems.append(f"{seat.room_id} {seat.label} given to both {taken[seat]} and {roll}")
        taken[seat] = roll
        per_room[seat.room_id] += 1
    for rid, count in per_room.items():
        if rid in room_map and count > room_map[rid].capacity:
            problems.append(f"{rid} holds {count}, capacity is {room_map[rid].capacity}")
    for seat, roll in taken.items():
        for nb in (type(seat)(seat.room_id, seat.row + 1, seat.col), type(seat)(seat.room_id, seat.row, seat.col + 1)):
            if nb in taken and by_roll[roll].subject == by_roll[taken[nb]].subject:
                problems.append(f"Same subject adjacent in {seat.room_id}: {roll} and {taken[nb]}")
    problems += [f"{r} has no seat" for r in by_roll if r not in seen]
    return problems
