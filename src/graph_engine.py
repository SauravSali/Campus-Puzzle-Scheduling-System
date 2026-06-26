"""Conflict graph construction and Welsh-Powell graph colouring."""

from __future__ import annotations

from typing import Dict, List, Set, Tuple
from .models import ProblemData, build_conflict_pairs


class ConflictGraph:
    def __init__(self, data: ProblemData):
        self.data = data
        self.conflict_pairs = build_conflict_pairs(data)
        self.adjacency: Dict[str, Set[str]] = {cid: set() for cid in data.classes}
        for a, b in self.conflict_pairs:
            self.adjacency[a].add(b)
            self.adjacency[b].add(a)

    def degree(self, class_id: str) -> int:
        return len(self.adjacency[class_id])

    def welsh_powell_coloring(self) -> Dict[str, int]:
        """
        Colour graph so adjacent classes receive different colours.
        Each colour can later be mapped to a time slot.
        """
        order = sorted(
            self.adjacency,
            key=lambda cid: (self.degree(cid), self.data.classes[cid].students),
            reverse=True,
        )
        color_of: Dict[str, int] = {}
        current_color = 0

        while len(color_of) < len(order):
            for cid in order:
                if cid in color_of:
                    continue
                if all(
                    neighbor not in color_of or color_of[neighbor] != current_color
                    for neighbor in self.adjacency[cid]
                ):
                    color_of[cid] = current_color
            current_color += 1

        return color_of

    def assign_time_slots_from_coloring(self, colors: Dict[str, int]) -> Tuple[Dict[str, str], List[str]]:
        """Map colour numbers to available time slots. Excess colours become unscheduled."""
        time_assignment: Dict[str, str] = {}
        unscheduled: List[str] = []
        for cid, color in colors.items():
            if color < len(self.data.time_slots):
                time_assignment[cid] = self.data.time_slots[color]
            else:
                unscheduled.append(cid)
        return time_assignment, sorted(unscheduled)
