"""CSP encoding and solver for Sudoku Colombiano."""

from __future__ import annotations

from collections.abc import Iterator

from .csp import AllDifferent, ExactCount, Problem
from .csp import solve as csp_solve
from .puzzle import Puzzle

__all__ = ["build_problem", "solve", "render"]


def build_problem(puzzle: Puzzle) -> Problem[tuple[int, int], int]:
    """Encode a Sudoku Colombiano puzzle as a CSP `Problem`.

    Variables are (row, col) tuples; givens become singleton domains.
    AllDifferent constraints are added for each row, each column, and
    each region (if provided). ExactCount constraints enforce the
    per-row and per-col reference match counts.
    """
    n = puzzle.n
    digits = set(range(1, n + 1))
    p: Problem[tuple[int, int], int] = Problem()
    for r in range(n):
        for c in range(n):
            given = puzzle.givens[r][c]
            p.add_variable((r, c), {given} if given else digits.copy())

    for r in range(n):
        p.add_constraint(AllDifferent([(r, c) for c in range(n)]))
    for c in range(n):
        p.add_constraint(AllDifferent([(r, c) for r in range(n)]))
    for group in puzzle.groups:
        p.add_constraint(AllDifferent(list(group)))

    for r in range(n):
        row_vars = [(r, c) for c in range(n)]
        matches = {(r, c): {puzzle.reference[r][c]} for c in range(n)}
        p.add_constraint(ExactCount(row_vars, matches, puzzle.row_target[r]))
    for c in range(n):
        col_vars = [(r, c) for r in range(n)]
        matches = {(r, c): {puzzle.reference[r][c]} for r in range(n)}
        p.add_constraint(ExactCount(col_vars, matches, puzzle.col_target[c]))

    return p


def solve(puzzle: Puzzle) -> Iterator[list[list[int]]]:
    """Yield each N x N grid satisfying the puzzle, lazily."""
    n = puzzle.n
    problem = build_problem(puzzle)
    for assignment in csp_solve(problem):
        yield [[assignment[(r, c)] for c in range(n)] for r in range(n)]


def render(grid: list[list[int]], compact: bool = False) -> str:
    """Render an N x N solution; compact = single concatenated string."""
    if compact:
        return "".join(str(d) for row in grid for d in row)
    return "\n".join(" ".join(str(d) for d in row) for row in grid)
