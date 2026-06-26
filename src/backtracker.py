"""Stage 4: Recursive backtracking with pruning and best-effort output."""

from __future__ import annotations

import time
from typing import Dict, List, Set, Tuple
from .models import Assignment, ProblemData, conflicts_with


class BacktrackingScheduler:
    def __init__(
        self,
        data: ProblemData,
        conflict_pairs: Set[Tuple[str, str]],
        max_nodes: int = 200000,
        max_seconds: float = 10.0,
    ):
        self.data = data
        self.conflict_pairs = conflict_pairs
        self.max_nodes = max_nodes
        self.max_seconds = max_seconds
        self.nodes_visited = 0
        self.start_time = 0.0
        self.best_assignments: Dict[str, Assignment] = {}
        self.best_waste = float("inf")

    def solve(self) -> Tuple[Dict[str, Assignment], List[str]]:
        """Return the best schedule found within the node/time budget."""
        self.start_time = time.time()
        self.nodes_visited = 0
        self.best_assignments = {}
        self.best_waste = float("inf")

        degree = {cid: 0 for cid in self.data.classes}
        for a, b in self.conflict_pairs:
            degree[a] += 1
            degree[b] += 1

        class_order = sorted(
            self.data.classes,
            key=lambda cid: (degree[cid], self.data.classes[cid].students),
            reverse=True,
        )

        # Domains are sorted to prefer tight room fits, reducing wasted capacity early.
        domains = {
            cid: self._domain_for_class(cid)
            for cid in class_order
        }
        class_order = sorted(
            class_order,
            key=lambda cid: (len(domains[cid]), -degree[cid], -self.data.classes[cid].students),
        )

        self._search(class_order, domains, {}, 0)
        unscheduled = sorted(set(self.data.classes) - set(self.best_assignments))
        return dict(self.best_assignments), unscheduled

    def _domain_for_class(self, cid: str) -> List[Tuple[str, str]]:
        c = self.data.classes[cid]
        values: List[Tuple[str, str]] = []
        rooms = sorted(self.data.rooms.values(), key=lambda r: (r.capacity - c.students if r.capacity >= c.students else 10**9, r.capacity))
        for slot in self.data.time_slots:
            for room in rooms:
                if room.capacity >= c.students:
                    values.append((slot, room.id))
        return values

    def _search(
        self,
        class_order: List[str],
        domains: Dict[str, List[Tuple[str, str]]],
        current: Dict[str, Assignment],
        index: int,
    ) -> None:
        if self.nodes_visited >= self.max_nodes or (time.time() - self.start_time) > self.max_seconds:
            return
        self.nodes_visited += 1

        # Save best effort: maximise scheduled, then minimise wasted seats.
        current_waste = sum(a.wasted_seats for a in current.values())
        if len(current) > len(self.best_assignments) or (
            len(current) == len(self.best_assignments) and current_waste < self.best_waste
        ):
            self.best_assignments = dict(current)
            self.best_waste = current_waste

        if index >= len(class_order):
            return

        remaining = len(class_order) - index
        if len(current) + remaining < len(self.best_assignments):
            return

        cid = class_order[index]
        c = self.data.classes[cid]

        for slot, room_id in domains[cid]:
            if self._is_feasible(cid, slot, room_id, current):
                room = self.data.rooms[room_id]
                current[cid] = Assignment(
                    class_id=cid,
                    time_slot=slot,
                    room_id=room_id,
                    students=c.students,
                    room_capacity=room.capacity,
                )
                self._search(class_order, domains, current, index + 1)
                current.pop(cid, None)

        # Best-effort branch: explicitly allow this class to remain unscheduled.
        self._search(class_order, domains, current, index + 1)

    def _is_feasible(
        self,
        cid: str,
        slot: str,
        room_id: str,
        current: Dict[str, Assignment],
    ) -> bool:
        professor = self.data.classes[cid].professor
        for other_id, a in current.items():
            if a.time_slot != slot:
                continue
            if a.room_id == room_id:
                return False
            if self.data.classes[other_id].professor == professor:
                return False
            if conflicts_with(cid, other_id, self.conflict_pairs):
                return False
        return True
