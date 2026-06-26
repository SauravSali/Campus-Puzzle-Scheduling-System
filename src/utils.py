"""Utility functions for validation, metrics, and readable reporting."""

from __future__ import annotations

from typing import Dict, List, Tuple, Set
from .models import Assignment, ProblemData, conflicts_with


def validate_schedule(
    assignments: Dict[str, Assignment],
    data: ProblemData,
    conflict_pairs: Set[Tuple[str, str]],
) -> List[str]:
    """Return a list of hard-constraint violations. Empty list means valid."""
    errors: List[str] = []

    by_time_room = {}
    by_time_prof = {}
    by_time_classes = {}

    for cid, a in assignments.items():
        if a.students > a.room_capacity:
            errors.append(f"{cid}: room {a.room_id} capacity is too small")

        room_key = (a.time_slot, a.room_id)
        if room_key in by_time_room:
            errors.append(
                f"Room double-booked: {a.room_id} at {a.time_slot} for {by_time_room[room_key]} and {cid}"
            )
        by_time_room[room_key] = cid

        prof = data.classes[cid].professor
        prof_key = (a.time_slot, prof)
        if prof_key in by_time_prof:
            errors.append(
                f"Professor conflict: {prof} at {a.time_slot} for {by_time_prof[prof_key]} and {cid}"
            )
        by_time_prof[prof_key] = cid
        by_time_classes.setdefault(a.time_slot, []).append(cid)

    for slot, class_ids in by_time_classes.items():
        for i in range(len(class_ids)):
            for j in range(i + 1, len(class_ids)):
                if conflicts_with(class_ids[i], class_ids[j], conflict_pairs):
                    errors.append(
                        f"Student-group/professor graph conflict at {slot}: {class_ids[i]} and {class_ids[j]}"
                    )
    return errors


def schedule_metrics(assignments: Dict[str, Assignment], data: ProblemData) -> Dict[str, float]:
    scheduled = len(assignments)
    total = len(data.classes)
    wasted = sum(a.wasted_seats for a in assignments.values())
    return {
        "total_classes": total,
        "scheduled_classes": scheduled,
        "unscheduled_classes": total - scheduled,
        "scheduled_percent": round((scheduled / total) * 100, 2) if total else 0,
        "total_wasted_seats": wasted,
        "average_wasted_seats": round(wasted / scheduled, 2) if scheduled else 0,
    }


def print_conflict_report(assignments: Dict[str, Assignment], unscheduled: List[str], data: ProblemData) -> None:
    print("\n===== CONFLICT REPORT =====")
    for cid in sorted(assignments):
        a = assignments[cid]
        fit = "Perfect Fit" if a.wasted_seats == 0 else f"Wasted {a.wasted_seats} seats"
        print(f"Scheduled {cid:10s} {a.time_slot:10s} {a.room_id:10s} {fit}")

    for cid in sorted(unscheduled):
        professor = data.classes[cid].professor
        students = data.classes[cid].students
        print(f"Unscheduled {cid:8s} N/A        N/A        students={students}, professor={professor}")


def print_metrics(title: str, assignments: Dict[str, Assignment], data: ProblemData) -> None:
    metrics = schedule_metrics(assignments, data)
    print(f"\n===== {title} METRICS =====")
    for k, v in metrics.items():
        print(f"{k}: {v}")
