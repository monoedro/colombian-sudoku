"""Command-line interface for the Colombian Sudoku solver."""

from __future__ import annotations

import argparse
import itertools
import math
import sys

from .parser import loads as parse_puzzle
from .puzzle import Puzzle
from .solver import render, solve

_HIT = "\033[1m"  # bold
_RST = "\033[0m"

_GROUP_LABELS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"


def _box_info(puzzle: Puzzle) -> tuple[bool, int]:
    """Return (boxes, b) — whether standard boxes are present and their side length."""
    n = puzzle.n
    b = math.isqrt(n)
    if b * b == n:
        expected = {
            frozenset((br * b + r, bc * b + c) for r in range(b) for c in range(b))
            for br in range(b)
            for bc in range(b)
        }
        return expected <= {frozenset(g) for g in puzzle.groups}, b
    return False, b


def _render_comparison(
    puzzle: Puzzle,
    grid: list[list[int]],
    color: bool,
    label: str = "solution",
) -> str:
    n = puzzle.n
    boxes, b = _box_info(puzzle)

    def _border(style: str) -> str:
        L, M, R = {"top": "┌┬┐", "mid": "├┼┤", "bot": "└┴┘"}[style]
        seg = "─" * (2 * b + 1 if boxes else 2 * n + 1)
        return L + M.join([seg] * (b if boxes else 1)) + R

    def _row(r: int, sol: bool) -> str:
        parts: list[str] = []
        for c in range(n):
            sv, tv = grid[r][c], puzzle.reference[r][c]
            if sol:
                raw = "." if sv == 0 else str(sv)
                is_hit = color and sv != 0 and sv == tv
                parts.append(f"{_HIT}{raw}{_RST}" if is_hit else raw)
            else:
                parts.append(str(tv))
        if not boxes:
            return "│ " + " ".join(parts) + " │"
        segs = [" ".join(parts[i : i + b]) for i in range(0, n, b)]
        return "│ " + " │ ".join(segs) + " │"

    PAD = "  "
    bw = len(_border("top"))
    lines: list[str] = []

    lines.append(f"{PAD}{label:^{bw}} {'reference':^{bw}}")

    for r in range(n):
        if r == 0 or (boxes and r % b == 0):
            bl = _border("top" if r == 0 else "mid")
            lines.append(f"{PAD}{bl} {bl}")
        lines.append(f"{PAD}{_row(r, True)} {_row(r, False)}  {puzzle.row_target[r]}")

    bl = _border("bot")
    lines.append(f"{PAD}{bl} {bl}")

    # Column targets aligned under each column digit of the reference grid
    base = len(PAD) + bw + 1 + 2  # indent + sol_bw + gap + "│ "
    footer = [" "] * (base + bw + 5)
    for c in range(n):
        pos = base + c * 2 + ((c // b) * 2 if boxes else 0)
        for i, ch in enumerate(str(puzzle.col_target[c])):
            if pos + i < len(footer):
                footer[pos + i] = ch
    lines.append("".join(footer).rstrip())

    return "\n".join(lines)


def _render_groups(puzzle: Puzzle) -> str:
    """Render group structure maps — one text grid per non-overlapping layer."""
    if not puzzle.groups:
        return ""

    n = puzzle.n
    boxes, b = _box_info(puzzle)

    # Assign groups to non-overlapping layers (greedy)
    layer_maps: list[dict[tuple[int, int], str]] = []
    layer_used: list[set[tuple[int, int]]] = []
    for idx, g in enumerate(puzzle.groups):
        lbl = _GROUP_LABELS[idx % len(_GROUP_LABELS)]
        placed = False
        for li in range(len(layer_maps)):
            if not g & layer_used[li]:
                layer_maps[li].update({rc: lbl for rc in g})
                layer_used[li] |= g
                placed = True
                break
        if not placed:
            layer_maps.append({rc: lbl for rc in g})
            layer_used.append(set(g))

    n_layers = len(layer_maps)

    def _border(style: str) -> str:
        L, M, R = {"top": "┌┬┐", "mid": "├┼┤", "bot": "└┴┘"}[style]
        seg = "─" * (2 * b + 1 if boxes else 2 * n + 1)
        return L + M.join([seg] * (b if boxes else 1)) + R

    bw = len(_border("top"))

    def _layer_lines(li: int, layer: dict[tuple[int, int], str]) -> list[str]:
        title = "groups" if n_layers == 1 else f"groups ({li + 1}/{n_layers})"
        result = [f"{title:^{bw}}"]
        for r in range(n):
            if r == 0 or (boxes and r % b == 0):
                result.append(_border("top" if r == 0 else "mid"))
            row_parts = [layer.get((r, c), ".") for c in range(n)]
            if not boxes:
                result.append("│ " + " ".join(row_parts) + " │")
            else:
                segs = [" ".join(row_parts[i : i + b]) for i in range(0, n, b)]
                result.append("│ " + " │ ".join(segs) + " │")
        result.append(_border("bot"))
        return result

    PAD = "  "
    SEP = "  "
    all_lines = [_layer_lines(li, layer) for li, layer in enumerate(layer_maps)]
    return "\n".join(PAD + SEP.join(row) for row in zip(*all_lines))


def _build_argparser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="colombian-sudoku",
        description="Solve N×N Sudoku Colombiano puzzles via CSP.",
    )
    p.add_argument("--version", action="version", version="%(prog)s 0.1.0")

    sub = p.add_subparsers(dest="command", metavar="COMMAND")
    sub.required = True

    # --- check ---
    check_p = sub.add_parser("check", help="validate a puzzle file without solving it")
    check_p.add_argument(
        "file",
        nargs="?",
        default=None,
        metavar="FILE",
        help="puzzle file (default: stdin)",
    )

    # --- solve ---
    solve_p = sub.add_parser("solve", help="solve a puzzle")
    solve_p.add_argument(
        "file",
        nargs="?",
        default=None,
        metavar="FILE",
        help="puzzle file (default: stdin)",
    )
    output = solve_p.add_mutually_exclusive_group()
    output.add_argument(
        "--count-only",
        action="store_true",
        help="print total number of solutions; 1 means the puzzle is well-defined",
    )
    output.add_argument(
        "--compact",
        action="store_true",
        help="render as a concatenated string; disables side-by-side view",
    )
    solve_p.add_argument(
        "-n",
        "--num-solutions",
        type=int,
        default=1,
        help="number of solutions to print (default: 1)",
    )
    solve_p.add_argument(
        "-v",
        "--verbose",
        action="store_true",
        help="show puzzle conditions (givens + reference) before solutions",
    )

    # --- new ---
    new_p = sub.add_parser("new", help="generate a blank puzzle file")
    new_p.add_argument(
        "n",
        type=int,
        metavar="N",
        help="grid size (e.g. 9 for a 9×9 puzzle)",
    )
    new_p.add_argument(
        "--boxes",
        action="store_true",
        help="include boxes: yes (N must be a perfect square)",
    )
    new_p.add_argument(
        "--diagonals",
        action="store_true",
        help="include diagonals: yes",
    )
    new_p.add_argument(
        "--groups",
        type=int,
        metavar="G",
        help="number of empty groups: sections to include",
    )
    new_p.add_argument(
        "--annotate",
        action="store_true",
        help="include explanatory comments for each section",
    )
    new_p.add_argument(
        "-o",
        "--output",
        metavar="FILE",
        help="write to FILE instead of stdout",
    )

    return p


def _run_check(_p: argparse.ArgumentParser, args: argparse.Namespace) -> None:
    try:
        if args.file:
            with open(args.file) as f:
                text = f.read()
        else:
            text = sys.stdin.read()
        puzzle = parse_puzzle(text)
    except (OSError, ValueError) as exc:
        sys.exit(f"error: {exc}")

    n_given = sum(1 for row in puzzle.givens for v in row if v)
    region_note = f" · {len(puzzle.groups)} groups" if puzzle.groups else ""
    print(f"ok: {puzzle.n}×{puzzle.n} · {n_given} givens{region_note}")


def _run_solve(p: argparse.ArgumentParser, args: argparse.Namespace) -> None:
    file_path: str | None = args.file
    num_solutions: int = args.num_solutions
    count_only: bool = args.count_only
    compact: bool = args.compact
    verbose: bool = args.verbose

    if compact and verbose:
        p.error("--compact and --verbose are mutually exclusive")
    if count_only and num_solutions != 1:
        p.error("--num-solutions has no effect with --count-only")

    try:
        if file_path:
            with open(file_path) as f:
                text = f.read()
        else:
            text = sys.stdin.read()
        puzzle = parse_puzzle(text)
    except (OSError, ValueError) as exc:
        sys.exit(f"error: {exc}")

    n_given = sum(1 for row in puzzle.givens for v in row if v)
    region_note = f" · {len(puzzle.groups)} groups" if puzzle.groups else ""
    print(
        f"puzzle: {puzzle.n}×{puzzle.n} · {n_given} givens{region_note}",
        file=sys.stderr,
    )

    color = sys.stdout.isatty()

    if verbose:
        print(_render_comparison(puzzle, puzzle.givens, color=color, label="givens"))
        groups_section = _render_groups(puzzle)
        if groups_section:
            print()
            print(groups_section)
        print()

    sols = solve(puzzle)
    if count_only:
        print(sum(1 for _ in sols))
        return

    shown = 0
    for sol in itertools.islice(sols, num_solutions):
        if shown:
            print()
        if compact:
            print(render(sol, compact=True))
        else:
            print(_render_comparison(puzzle, sol, color=color))
        shown += 1

    noun = "solution" if shown == 1 else "solutions"
    print(f"{shown} {noun}", file=sys.stderr)


def _run_new(p: argparse.ArgumentParser, args: argparse.Namespace) -> None:
    n = args.n
    if n < 1:
        p.error("N must be a positive integer")
    boxes = args.boxes
    diagonals = args.diagonals
    groups = args.groups
    annotate = args.annotate

    if boxes and math.isqrt(n) ** 2 != n:
        p.error(f"--boxes requires a perfect-square N (e.g. 4, 9, 16); got {n}")
    if groups is not None and groups < 1:
        p.error(f"--groups must be a positive integer; got {groups}")

    blank_row = " ".join(["."] * n)
    zeros = " ".join(["0"] * n)

    # (header, comment, body)
    sections: list[tuple[str, str, list[str]]] = [
        ("givens:", "Known digits: 1-N for given cells, . for empty", [blank_row] * n),
        (
            "reference:",
            "Reference values for match counting: 1-N or . to skip",
            [blank_row] * n,
        ),
        (
            f"row_matches: {zeros}",
            "How many cells in each row must match the reference",
            [],
        ),
        (
            f"col_matches: {zeros}",
            "How many cells in each column must match the reference",
            [],
        ),
    ]
    if boxes:
        sections.append(("boxes: yes", "Standard √N × √N box regions", []))
    if diagonals:
        sections.append(
            (
                "diagonals: yes",
                "Main diagonal and anti-diagonal must also be all-different",
                [],
            )
        )
    if groups is not None:
        group_comment = "Group region: assign a label per cell (same label = same group); each label must appear exactly N times, . skips a cell"
        for g in range(groups):
            sections.append(
                ("groups:", group_comment if g == 0 else "", [blank_row] * n)
            )

    # Blank line before a section when: annotating (before every comment except
    # the first), previous section had a grid body, or section is optional (boxes/diagonals).
    _optional = {"boxes: yes", "diagonals: yes"}
    lines: list[str] = []
    for i, (header, comment, body) in enumerate(sections):
        prev_had_body = i > 0 and bool(sections[i - 1][2])
        if i > 0 and (annotate or prev_had_body or header in _optional):
            lines.append("")
        if annotate and comment:
            lines.append(f"# {comment}")
        lines.append(header)
        lines += body

    text = "\n".join(lines) + "\n"

    if args.output:
        try:
            with open(args.output, "w") as f:
                f.write(text)
        except OSError as exc:
            sys.exit(f"error: {exc}")
    else:
        print(text, end="")


def main(argv: list[str] | None = None) -> None:
    """Entry point for the colombian-sudoku CLI; dispatches to check, solve, or new."""
    p = _build_argparser()
    args = p.parse_args(argv)
    match args.command:
        case "check":
            _run_check(p, args)
        case "solve":
            _run_solve(p, args)
        case _:
            _run_new(p, args)
