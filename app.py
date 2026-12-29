"""Streamlit dashboard for ExamSeat AI."""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st

from examseat.data import COLUMNS, build, read_table
from examseat.models import Seat
from examseat.solver import SeatingPlanner, validate

DATA = Path(__file__).parent / "data"
PALETTE = ["#4C6EF5", "#12B886", "#F59F00", "#E64980", "#7950F2", "#15AABF", "#FA5252", "#82C91E"]

st.set_page_config(page_title="ExamSeat AI", page_icon="🎓", layout="wide")
st.markdown("""<style>
.hero{background:linear-gradient(120deg,#14213d,#3b5bdb);color:#fff;padding:1.6rem 2rem;border-radius:16px;margin-bottom:1rem}
.hero h1{color:#fff;margin:0;padding:0}
[data-testid="stMetric"]{background:#fff;border:1px solid #e3e8f4;border-radius:12px;padding:.8rem 1rem}
</style><div class="hero"><h1>🎓 ExamSeat AI</h1>Intelligent examination seating planner</div>""", unsafe_allow_html=True)

st.sidebar.header("Data")
st.sidebar.caption("Upload CSV files, or leave empty to use the sample data.")
try:
    tables = {k: read_table(st.sidebar.file_uploader(f"{k}.csv", type="csv", help=", ".join(COLUMNS[k]))
                            or DATA / f"{k}.csv", k) for k in COLUMNS}
    students, rooms = build(**tables)
except Exception as err:
    st.error(f"Could not load data: {err}")
    st.stop()

planner = SeatingPlanner(students, rooms)
plan = planner.solve()
if plan is None:
    st.error(f"Arrangement rejected. {planner.message}")
    st.stop()

codes = sorted({s.subject for s in students})
colour = {c: PALETTE[i % len(PALETTE)] for i, c in enumerate(codes)}
names = dict(tables["subjects"].values)
table = pd.DataFrame([{"roll_no": s.roll_no, "name": s.name, "subject": s.subject, "room": plan[s.roll_no].room_id,
                       "row": plan[s.roll_no].row, "col": plan[s.roll_no].col} for s in students]
                     ).sort_values(["room", "row", "col"])
problems = validate(list(plan.items()), students, rooms)

for box, (label, value) in zip(st.columns(4), [("Students", len(students)), ("Usable seats", len(planner.seats)),
                                               ("Rooms", len(rooms)), ("Conflicts", len(problems))]):
    box.metric(label, value)

t_rooms, t_search, t_check, t_stats, t_why = st.tabs(
    ["🏫 Room plans", "🔎 Find student", "⚠️ Conflict report", "📊 Analytics", "💡 Explanation"])

with t_rooms:
    room = st.selectbox("Room", rooms, format_func=lambda r: f"{r.room_id} - {r.name}")
    here = table[table.room == room.room_id]
    shape = (max((s.row for s in room.seats), default=1), max((s.col for s in room.seats), default=1))
    grid = np.full(shape, None, dtype=object)
    for r in here.itertuples():
        grid[r.row - 1, r.col - 1] = r
    fig, ax = plt.subplots(figsize=(shape[1] * 1.7, shape[0] * .9 + .6))
    for (i, j), r in np.ndenumerate(grid):
        ax.add_patch(plt.Rectangle((j + .04, i + .06), .92, .88, color=colour[r.subject] if r else "#e9ecef"))
        ax.text(j + .5, i + .5, f"{r.roll_no}\n{r.subject}" if r else "empty", ha="center", va="center",
                color="white" if r else "#868e96", fontsize=9, fontweight="bold")
    ax.set_xlim(0, shape[1])
    ax.set_ylim(shape[0], -.4)
    ax.text(shape[1] / 2, -.15, "FRONT OF ROOM", ha="center", color="#495057")
    ax.axis("off")
    st.pyplot(fig)
    plt.close(fig)
    st.dataframe(here, hide_index=True, width="stretch")
    st.download_button("Download full seating plan (CSV)", table.to_csv(index=False), "seating_plan.csv")

with t_search:
    query = st.text_input("Roll number or name").strip()
    if query:
        hit = table[table.roll_no.str.contains(query, case=False, regex=False)
                    | table["name"].str.contains(query, case=False, regex=False)]
        if hit.empty:
            st.warning("No matching student.")
        else:
            st.dataframe(hit, hide_index=True, width="stretch")

with t_check:
    if problems:
        st.error("\n".join(f"- {p}" for p in problems))
    else:
        st.success("Generated plan accepted: no conflicts.")
    st.subheader("Check an edited plan")
    st.caption("Edit the downloaded CSV and upload it to see why it is accepted or rejected.")
    edited = st.file_uploader("seating_plan.csv", type="csv", key="edited")
    if edited:
        try:
            df = pd.read_csv(edited, dtype={"roll_no": str, "room": str})
            found = validate([(r.roll_no, Seat(r.room, int(r.row), int(r.col))) for r in df.itertuples()],
                             students, rooms)
            if found:
                st.error("Rejected:\n" + "\n".join(f"- {p}" for p in found))
            else:
                st.success("Accepted: all rules are satisfied.")
        except Exception as err:
            st.error(f"Could not read the plan: {err}")

with t_stats:
    st.subheader("Students per room and subject")
    st.bar_chart(pd.crosstab(table.room, table.subject), color=[colour[c] for c in sorted(table.subject.unique())])

with t_why:
    st.markdown(f"""**Rules satisfied**
1. Every student has exactly one seat.
2. No seat is used twice.
3. No room exceeds its capacity.
4. Students with the same subject are never left/right or front/back neighbours (diagonals are allowed).

**Method:** backtracking search over seats, trying the subject with most students left first.
This run used **{planner.steps} steps** and **{planner.backtracks} backtracks**.""")
    st.table(pd.DataFrame({"code": codes, "subject": [names[c] for c in codes]}))
