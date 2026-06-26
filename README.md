# M603 Advanced Algorithms — Campus Puzzle Project

This repository implements a best-effort university timetabling system for the M603 Advanced Algorithms assessment. The system schedules classes into time slots and rooms while respecting professor, room, room-capacity, and student-group constraints.

## Repository Structure

```text
campus_puzzle_project/
├── data/
│   └── constraints.json
├── src/
│   ├── __init__.py
│   ├── models.py
│   ├── utils.py
│   ├── greedy_solver.py
│   ├── graph_engine.py
│   ├── optimizer.py
│   ├── backtracker.py
│   └── main.py
├── run.py
└── README.md
```

## How to Run

No third-party Python packages are required.

```bash
python run.py
```

To use another input file:

```bash
python run.py --data data/constraints.json
```

## Input Format

The `data/constraints.json` file defines:

- `classes`: class ID, number of enrolled students, and professor ID.
- `rooms`: room ID and seating capacity.
- `student_groups`: mapping of student groups to the classes they must attend.
- `time_slots`: available teaching periods.

## Stage 1: Greedy Baseline

The greedy solver sorts classes by difficulty and places each class into the first feasible time-room pair. Difficulty is based on class size and conflict degree. This is fast and provides a useful baseline, but it may not minimise room waste or find a complete solution under tight constraints.

Approximate complexity: `O(C × T × R × C)`, where `C` is classes, `T` is time slots, and `R` is rooms.

## Stage 2: Conflict Graph and Welsh-Powell Colouring

The graph engine creates a conflict graph where each class is a node. An edge is added when two classes share a professor or a student group. Welsh-Powell colouring assigns colours to classes so adjacent nodes do not share a colour. Each colour is mapped to a time slot.

Approximate complexity: graph construction is `O(C²)` in the worst case, while colouring is approximately `O(C²)`.

## Stage 3: Dynamic Programming Room Optimisation

After time slots are fixed, the DP optimiser assigns rooms one time slot at a time. The objective is to minimise unscheduled classes first and wasted seats second. The DP state is `(class_index, used_room_mask)`, and the recurrence either skips the current class as a fallback or assigns it to one feasible unused room.

Approximate complexity per time slot: `O(K × 2^R × R)`, where `K` is the number of classes in that time slot.

## Stage 4: Backtracking Best-Effort Strategy

The backtracking solver recursively assigns classes to feasible time-room pairs. It uses pruning by class ordering, sorted domains, capacity filtering, and branch-and-bound checks. If a complete solution cannot be found within the time or node budget, it returns the best partial schedule found.

## Conflict Report

The final output prints a conflict report in this form:

```text
Scheduled CS101      Mon 09:00  AUD-1      Wasted 70 seats
Scheduled MATH202    Tue 11:00  R-202      Wasted 10 seats
Unscheduled HIST101  N/A        N/A        students=30, professor=P-004
```

## Manual Fix Log

If any classes remain unscheduled, a university manager should inspect the unscheduled list and resolve them by:

1. Adding an extra room or time slot.
2. Moving low-priority electives to less busy teaching periods.
3. Splitting very large classes into multiple groups.
4. Assigning a larger room where capacity is the limiting factor.
5. Negotiating professor availability where staff conflicts are the limiting factor.

## Reference

Cormen, T.H., Leiserson, C.E., Rivest, R.L. and Stein, C. (2009) *Introduction to Algorithms*. 3rd edn. Cambridge, MA: MIT Press.
