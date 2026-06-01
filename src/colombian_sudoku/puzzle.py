"""Puzzle dataclass."""

from __future__ import annotations

from dataclasses import dataclass, field

__all__ = ["Puzzle"]


@dataclass
class Puzzle:
    """Immutable puzzle definition."""

    n: int
    givens: list[list[int]]
    reference: list[list[int]]
    row_target: list[int]
    col_target: list[int]
    groups: list[set[tuple[int, int]]] = field(default_factory=list)
