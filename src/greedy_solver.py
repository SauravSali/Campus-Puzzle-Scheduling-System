"""Stage 1: Greedy baseline scheduling algorithm."""

from __future__ import annotations

from typing import Dict, List, Set, Tuple
from .models import Assignment, ProblemData, conflicts_with


class GreedyScheduler:
    def __init__(self, data: ProblemData, conflict_pairs: Set[Tuple[str, str]]):
        self.data = data
        self.conflict_pairs = conflict_pairs

    def solve(self) -> Tuple[Dict[str, Assignment], List[str]]:
        """
        Sort hard-to-place classes first, then assign to the first feasible slot and room.
        Difficulty uses class size and conflict degree because large/conflicted classes are harder.
        """
        degree = {cid: 0 for cid in self.data.classes}
        for a, b in self.conflict_pairs:
            degree[a] += 1
            degree[b] += 1

        class_order = sorted(
            self.data.classes.values(),
            key=lambda c: (c.students, degree[c.id]),
            reverse=True,
        )
        rooms_order = sorted(self.data.rooms.values(), key=lambda r: r.capacity)

        assignments: Dict[str, Assignment] = {}
        unscheduled: List[str] = []

        for c in class_order:
            placed = False
            for slot in self.data.time_slots:
                for room in rooms_order:
                    if room.capacity < c.students:
                        continue
                    if self._is_feasible(c.id, slot, room.id, assignments):
                        assignments[c.id] = Assignment(
                            class_id=c.id,
                            time_slot=slot,
                            room_id=room.id,
                            students=c.students,
                            room_capacity=room.capacity,
                        )
                        placed = True
                        break
                if placed:
                    break
            if not placed:
                unscheduled.append(c.id)

        return assignments, sorted(unscheduled)

    def _is_feasible(
        self,
        class_id: str,
        slot: str,
        room_id: str,
        assignments: Dict[str, Assignment],
    ) -> bool:
        new_professor = self.data.classes[class_id].professor
        for other_id, a in assignments.items():
            if a.time_slot != slot:
                continue
            if a.room_id == room_id:
                return False
            if self.data.classes[other_id].professor == new_professor:
                return False
            if conflicts_with(class_id, other_id, self.conflict_pairs):
                return False
        return True
