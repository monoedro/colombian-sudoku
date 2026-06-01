"""Puzzle-file parser.

API mirrors the stdlib ``json`` / ``toml`` modules::

    loads(text: str) -> Puzzle
    load(fp: IO[str]) -> Puzzle

Both raise ``ValueError`` on invalid input.
"""

from __future__ import annotations

import math
import re
from typing import IO

from .puzzle import Puzzle

__all__ = ["load", "loads"]

_KNOWN = {
    "givens",
    "reference",
    "row_matches",
    "col_matches",
    "boxes",
    "diagonals",
    "groups",
}


def loads(text: str) -> Puzzle:
    """Parse puzzle-format text and return a :class:`Puzzle`.

    Raises :class:`ValueError` on any malformed input.
    """

    cleaned = "\n".join(line.split("#", 1)[0] for line in text.split("\n"))

    sections: dict[str, list[str]] = {}
    groups_sections: list[list[str]] = []
    current: str | None = None
    buffer: list[str] = []
    for line in cleaned.split("\n"):
        stripped = line.strip()
        m = re.match(r"^([a-zA-Z_]+)\s*:\s*(.*)", stripped)
        if m:
            if current is not None:
                if current == "groups":
                    groups_sections.append(buffer)
                else:
                    sections[current] = buffer
            current = m.group(1).lower()
            if current not in _KNOWN:
                raise ValueError(f"unknown section: {current!r}")
            rest = m.group(2).strip()
            buffer = [rest] if rest else []
        elif stripped:
            if re.match(r"^[a-zA-Z_]+$", stripped) and stripped.lower() in _KNOWN:
                raise ValueError(
                    f"section header missing ':' — did you mean '{stripped.lower()}:'?"
                )
            if current is not None:
                buffer.append(stripped)
    if current is not None:
        if current == "groups":
            groups_sections.append(buffer)
        else:
            sections[current] = buffer

    for key in ("givens", "reference", "row_matches", "col_matches"):
        if key not in sections:
            raise ValueError(f"missing section: {key!r}")

    givens = _parse_grid(sections["givens"], "givens")
    n = len(givens)

    reference = _parse_grid(sections["reference"], "reference")
    if len(reference) != n:
        raise ValueError(f"reference has {len(reference)} rows, expected {n}")
    for r, row in enumerate(reference):
        if len(row) != n:
            raise ValueError(f"reference row {r} has {len(row)} values, expected {n}")

    row_target = _parse_counts(sections["row_matches"], n, "row_matches")
    col_target = _parse_counts(sections["col_matches"], n, "col_matches")

    groups: list[set[tuple[int, int]]] = []
    if "boxes" in sections:
        groups += _parse_boxes(sections["boxes"], n)
    if "diagonals" in sections:
        groups += _parse_diagonals(sections["diagonals"], n)
    for gs in groups_sections:
        groups += _parse_groups(gs, n)

    return Puzzle(
        n=n,
        givens=givens,
        reference=reference,
        row_target=row_target,
        col_target=col_target,
        groups=groups,
    )


def load(fp: IO[str]) -> Puzzle:
    """Read *fp* and parse it as a puzzle file."""
    return loads(fp.read())


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------


def _parse_grid(lines: list[str], section: str) -> list[list[int]]:
    grid: list[list[int]] = []
    for line in lines:
        tokens = [t for t in re.split(r"\s+", line.strip()) if t]
        if not tokens:
            continue
        row: list[int] = []
        for t in tokens:
            if t == ".":
                row.append(0)
            else:
                try:
                    row.append(int(t))
                except ValueError as exc:
                    raise ValueError(f"invalid token in {section!r}: {t!r}") from exc
        grid.append(row)
    if not grid:
        raise ValueError(f"empty grid in {section!r}")
    n = len(grid)
    for r, row in enumerate(grid):
        if len(row) != n:
            raise ValueError(f"{section!r} row {r} has {len(row)} values, expected {n}")
    return grid


def _parse_counts(lines: list[str], expected: int, section: str = "") -> list[int]:
    tokens: list[int] = []
    for line in lines:
        for t in re.split(r"\s+", line.strip()):
            if t:
                try:
                    tokens.append(int(t))
                except ValueError as exc:
                    where = f" in {section!r}" if section else ""
                    raise ValueError(f"non-integer value{where}: {t!r}") from exc
    if len(tokens) != expected:
        where = f" in {section!r}" if section else ""
        raise ValueError(f"expected {expected} values{where}, got {len(tokens)}")
    return tokens


def _parse_diagonals(lines: list[str], n: int) -> list[set[tuple[int, int]]]:
    content = " ".join(lines).strip().lower()
    if content not in ("yes", "true"):
        raise ValueError(f"diagonals: expected 'yes' or 'true', got {content!r}")
    return [
        {(i, i) for i in range(n)},
        {(i, n - 1 - i) for i in range(n)},
    ]


def _parse_boxes(lines: list[str], n: int) -> list[set[tuple[int, int]]]:
    content = " ".join(lines).strip().lower()
    if content in ("yes", "true"):
        return _generate_standard_boxes(n)
    return _parse_groups(lines, n)


def _generate_standard_boxes(n: int) -> list[set[tuple[int, int]]]:
    """Return the b² standard √N×√N box groups for an N×N grid (N must be a perfect square)."""
    b = math.isqrt(n)
    if b * b != n:
        raise ValueError(f"boxes: yes requires a perfect-square N, got {n}")
    return [
        {(br * b + r, bc * b + c) for r in range(b) for c in range(b)}
        for br in range(b)
        for bc in range(b)
    ]


def _parse_groups(lines: list[str], n: int) -> list[set[tuple[int, int]]]:
    label_grid: list[list[str]] = []
    for line in lines:
        tokens = [t for t in re.split(r"\s+", line.strip()) if t]
        if not tokens:
            continue
        label_grid.append(tokens)
    if len(label_grid) != n:
        raise ValueError(f"'groups' has {len(label_grid)} rows, expected {n}")
    for r, row in enumerate(label_grid):
        if len(row) != n:
            raise ValueError(f"'groups' row {r} has {len(row)} values, expected {n}")

    by_label: dict[str, set[tuple[int, int]]] = {}
    for r in range(n):
        for c in range(n):
            label = label_grid[r][c]
            if label == ".":
                continue
            by_label.setdefault(label, set()).add((r, c))
    for label, cells in by_label.items():
        if len(cells) != n:
            raise ValueError(f"group {label!r} has {len(cells)} cells, expected {n}")
    return list(by_label.values())
