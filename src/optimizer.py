"""Stage 3: Dynamic Programming room allocation for fixed time slots."""

from __future__ import annotations

from functools import lru_cache
from typing import Dict, List, Tuple
from .models import Assignment, ProblemData


class RoomOptimizerDP:
    def __init__(self, data: ProblemData):
        self.data = data
        self.rooms_sorted = sorted(data.rooms.values(), key=lambda r: r.capacity)

    def allocate_for_fixed_times(
        self, time_assignment: Dict[str, str]
    ) -> Tuple[Dict[str, Assignment], List[str]]:
        """
        Assign rooms to classes after graph colouring has fixed time slots.
        Solves each time slot independently with DP to minimise capacity waste.
        """
        by_slot: Dict[str, List[str]] = {}
        for cid, slot in time_assignment.items():
            by_slot.setdefault(slot, []).append(cid)

        final_assignments: Dict[str, Assignment] = {}
        unscheduled: List[str] = []

        for slot, class_ids in by_slot.items():
            slot_assignments, slot_unscheduled = self._allocate_one_slot(slot, class_ids)
            final_assignments.update(slot_assignments)
            unscheduled.extend(slot_unscheduled)

        return final_assignments, sorted(unscheduled)

    def _allocate_one_slot(self, slot: str, class_ids: List[str]) -> Tuple[Dict[str, Assignment], List[str]]:
        ordered = sorted(
            class_ids,
            key=lambda cid: self.data.classes[cid].students,
            reverse=True,
        )
        rooms = self.rooms_sorted
        n = len(ordered)

        @lru_cache(maxsize=None)
        def dp(i: int, room_mask: int) -> Tuple[int, int, Tuple[Tuple[str, str], ...]]:
            """
            Return best tuple: (unscheduled_count, wasted_seats, assignments).
            Lower unscheduled_count is more important than lower wasted seats.
            """
            if i == n:
                return 0, 0, tuple()

            cid = ordered[i]
            c = self.data.classes[cid]

            # Option 1: skip class as best-effort fallback.
            best_uns, best_waste, best_pairs = dp(i + 1, room_mask)
            best = (best_uns + 1, best_waste, best_pairs)

            # Option 2: assign a feasible unused room.
            for r_idx, room in enumerate(rooms):
                if room_mask & (1 << r_idx):
                    continue
                if room.capacity < c.students:
                    continue
                sub_uns, sub_waste, sub_pairs = dp(i + 1, room_mask | (1 << r_idx))
                candidate = (
                    sub_uns,
                    sub_waste + (room.capacity - c.students),
                    ((cid, room.id),) + sub_pairs,
                )
                if (candidate[0], candidate[1]) < (best[0], best[1]):
                    best = candidate
            return best

        _, _, pairs = dp(0, 0)
        assigned_room = dict(pairs)
        assignments: Dict[str, Assignment] = {}
        unscheduled: List[str] = []

        for cid in ordered:
            if cid not in assigned_room:
                unscheduled.append(cid)
                continue
            room = self.data.rooms[assigned_room[cid]]
            c = self.data.classes[cid]
            assignments[cid] = Assignment(
                class_id=cid,
                time_slot=slot,
                room_id=room.id,
                students=c.students,
                room_capacity=room.capacity,
            )

        return assignments, unscheduled
