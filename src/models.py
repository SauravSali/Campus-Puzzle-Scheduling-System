"""Data models and loading helpers for the Campus Puzzle timetabling project."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Set, Tuple, Any
import json


@dataclass(frozen=True)
class ClassItem:
    id: str
    students: int
    professor: str


@dataclass(frozen=True)
class Room:
    id: str
    capacity: int


@dataclass(frozen=True)
class Assignment:
    class_id: str
    time_slot: str
    room_id: str
    students: int
    room_capacity: int

    @property
    def wasted_seats(self) -> int:
        return self.room_capacity - self.students


@dataclass
class ProblemData:
    classes: Dict[str, ClassItem]
    rooms: Dict[str, Room]
    time_slots: List[str]
    student_groups: Dict[str, List[str]]


def load_problem(path: str | Path) -> ProblemData:
    """Load and validate a constraints.json file."""
    path = Path(path)
    with path.open("r", encoding="utf-8") as f:
        raw: Dict[str, Any] = json.load(f)

    classes = {
        item["id"]: ClassItem(
            id=item["id"],
            students=int(item["students"]),
            professor=item["professor"],
        )
        for item in raw.get("classes", [])
    }
    rooms = {
        item["id"]: Room(id=item["id"], capacity=int(item["capacity"]))
        for item in raw.get("rooms", [])
    }
    time_slots = list(raw.get("time_slots", []))
    student_groups = {k: list(v) for k, v in raw.get("student_groups", {}).items()}

    if not classes:
        raise ValueError("constraints.json must contain at least one class.")
    if not rooms:
        raise ValueError("constraints.json must contain at least one room.")
    if not time_slots:
        raise ValueError("constraints.json must contain at least one time slot.")

    unknown_group_classes = sorted(
        {cid for group in student_groups.values() for cid in group if cid not in classes}
    )
    if unknown_group_classes:
        raise ValueError(f"student_groups references unknown classes: {unknown_group_classes}")

    impossible = [c.id for c in classes.values() if c.students > max(r.capacity for r in rooms.values())]
    if impossible:
        raise ValueError(
            "The following classes exceed every room capacity and cannot be scheduled: "
            + ", ".join(impossible)
        )

    return ProblemData(
        classes=classes,
        rooms=rooms,
        time_slots=time_slots,
        student_groups=student_groups,
    )


def build_conflict_pairs(data: ProblemData) -> Set[Tuple[str, str]]:
    """Return class pairs that cannot occur at the same time."""
    conflicts: Set[Tuple[str, str]] = set()

    # Same professor conflicts.
    by_professor: Dict[str, List[str]] = {}
    for c in data.classes.values():
        by_professor.setdefault(c.professor, []).append(c.id)
    for class_ids in by_professor.values():
        _add_all_pairs(class_ids, conflicts)

    # Shared student group conflicts.
    for class_ids in data.student_groups.values():
        _add_all_pairs(class_ids, conflicts)

    return conflicts


def _add_all_pairs(class_ids: List[str], conflicts: Set[Tuple[str, str]]) -> None:
    unique = sorted(set(class_ids))
    for i in range(len(unique)):
        for j in range(i + 1, len(unique)):
            conflicts.add((unique[i], unique[j]))


def conflicts_with(class_id: str, other_id: str, conflict_pairs: Set[Tuple[str, str]]) -> bool:
    a, b = sorted((class_id, other_id))
    return (a, b) in conflict_pairs
