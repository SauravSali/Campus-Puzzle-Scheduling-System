"""Main runner for the M603 Campus Puzzle project."""

from __future__ import annotations

from pathlib import Path
import argparse

from .models import load_problem
from .graph_engine import ConflictGraph
from .greedy_solver import GreedyScheduler
from .optimizer import RoomOptimizerDP
from .backtracker import BacktrackingScheduler
from .utils import validate_schedule, print_conflict_report, print_metrics


def run(data_path: str) -> None:
    data = load_problem(data_path)
    graph = ConflictGraph(data)

    print("Campus Puzzle Timetabling Project")
    print(f"Classes: {len(data.classes)} | Rooms: {len(data.rooms)} | Time slots: {len(data.time_slots)}")
    print(f"Conflict edges: {len(graph.conflict_pairs)}")

    # Stage 1: Greedy baseline.
    greedy = GreedyScheduler(data, graph.conflict_pairs)
    greedy_assignments, greedy_unscheduled = greedy.solve()
    print_metrics("STAGE 1 GREEDY", greedy_assignments, data)
    greedy_errors = validate_schedule(greedy_assignments, data, graph.conflict_pairs)
    print(f"Hard-constraint violations: {len(greedy_errors)}")

    # Stage 2: Graph colouring timeslot engine.
    colors = graph.welsh_powell_coloring()
    fixed_times, coloring_unscheduled = graph.assign_time_slots_from_coloring(colors)
    print("\n===== STAGE 2 GRAPH COLOURING =====")
    print(f"Colours used: {max(colors.values()) + 1 if colors else 0}")
    print(f"Classes without colour/time-slot due to limited slots: {len(coloring_unscheduled)}")

    # Stage 3: DP room optimisation.
    optimizer = RoomOptimizerDP(data)
    dp_assignments, dp_room_unscheduled = optimizer.allocate_for_fixed_times(fixed_times)
    dp_unscheduled = sorted(set(coloring_unscheduled + dp_room_unscheduled))
    print_metrics("STAGE 3 GRAPH + DP", dp_assignments, data)
    dp_errors = validate_schedule(dp_assignments, data, graph.conflict_pairs)
    print(f"Hard-constraint violations: {len(dp_errors)}")

    # Stage 4: Backtracking best effort.
    backtracker = BacktrackingScheduler(data, graph.conflict_pairs)
    bt_assignments, bt_unscheduled = backtracker.solve()
    print_metrics("STAGE 4 BACKTRACKING", bt_assignments, data)
    bt_errors = validate_schedule(bt_assignments, data, graph.conflict_pairs)
    print(f"Hard-constraint violations: {len(bt_errors)}")
    print(f"Backtracking nodes visited: {backtracker.nodes_visited}")

    # Choose final schedule: more scheduled classes first, then lower waste.
    candidates = [
        ("Greedy", greedy_assignments, greedy_unscheduled),
        ("Graph + DP", dp_assignments, dp_unscheduled),
        ("Backtracking", bt_assignments, bt_unscheduled),
    ]
    best_name, best_assignments, best_unscheduled = max(
        candidates,
        key=lambda item: (len(item[1]), -sum(a.wasted_seats for a in item[1].values())),
    )

    print(f"\n===== FINAL SELECTED SCHEDULE: {best_name} =====")
    print_conflict_report(best_assignments, best_unscheduled, data)


def main() -> None:
    parser = argparse.ArgumentParser(description="Campus Puzzle scheduling project")
    parser.add_argument(
        "--data",
        default=str(Path(__file__).resolve().parents[1] / "data" / "constraints.json"),
        help="Path to constraints.json",
    )
    args = parser.parse_args()
    run(args.data)


if __name__ == "__main__":
    main()
