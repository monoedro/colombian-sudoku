"""Tests for parser.loads / parser.load — spec-driven (specs/parser.md)."""

import io
import pytest

from colombian_sudoku.parser import load, loads
from colombian_sudoku.puzzle import Puzzle

# ---------------------------------------------------------------------------
# Base fixtures — smallest valid inputs at two sizes
# ---------------------------------------------------------------------------

VALID_2X2 = """\
givens:
. .
. .
reference:
1 2
2 1
row_matches: 0 0
col_matches: 0 0
"""

VALID_4X4 = """\
givens:
. . . .
. . . .
. . . .
. . . .
reference:
1 2 3 4
2 3 4 1
3 4 1 2
4 1 2 3
row_matches: 0 0 0 0
col_matches: 0 0 0 0
"""


# ---------------------------------------------------------------------------
# API
# ---------------------------------------------------------------------------


def test_loads_returns_puzzle():
    assert isinstance(loads(VALID_2X2), Puzzle)


def test_load_file_object():
    assert isinstance(load(io.StringIO(VALID_2X2)), Puzzle)


def test_load_delegates_to_loads():
    # spec: "load reads fp and delegates to loads"
    assert load(io.StringIO(VALID_4X4)) == loads(VALID_4X4)


def test_loads_invalid_raises():
    with pytest.raises(ValueError):
        _ = loads("givens:\n. .\n. .")  # missing reference, rows, cols


def test_load_invalid_raises():
    with pytest.raises(ValueError):
        _ = load(io.StringIO("givens:\n. .\n. ."))


# ---------------------------------------------------------------------------
# Scanning
# ---------------------------------------------------------------------------


def test_comment_strips_rest_of_line():
    # spec: "Lines are split on #; everything from # onward is ignored."
    text = """\
givens:  # opening section
. .  # row 0
. .
reference:
1 2
2 1
row_matches: 0 0  # two targets
col_matches: 0 0
"""
    puzzle = loads(text)
    assert puzzle.givens == [[0, 0], [0, 0]]
    assert puzzle.row_target == [0, 0]


def test_full_line_comment_ignored():
    text = """\
# this entire line is a comment
givens:
. .
. .
reference:
1 2
2 1
row_matches: 0 0
col_matches: 0 0
"""
    assert loads(text).n == 2


def test_inline_section_content():
    # spec: "Content after : on the same line is included."
    text = """\
givens:
. . .
. . .
. . .
reference:
1 2 3
2 3 1
3 1 2
row_matches: 1 2 0
col_matches: 0 1 2
"""
    puzzle = loads(text)
    assert puzzle.row_target == [1, 2, 0]
    assert puzzle.col_target == [0, 1, 2]


def test_blank_lines_ignored():
    # spec: "Blank lines inside a section are ignored."
    text = """\
givens:

. .

. .

reference:
1 2
2 1
row_matches: 0 0
col_matches: 0 0
"""
    puzzle = loads(text)
    assert puzzle.n == 2
    assert puzzle.givens == [[0, 0], [0, 0]]


# ---------------------------------------------------------------------------
# Unknown sections
# ---------------------------------------------------------------------------


def test_unknown_section():
    with pytest.raises(ValueError, match="unknown section"):
        _ = loads(VALID_2X2.replace("givens:", "diagnonals: yes\ngivens:"))


def test_unknown_section_typo():
    # typical case: typo in an optional section name silently skipped before
    with pytest.raises(ValueError, match="unknown section"):
        _ = loads(VALID_2X2 + "diagonalz: yes\n")


# ---------------------------------------------------------------------------
# Required sections — missing → ValueError("missing section")
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "missing", ["givens", "reference", "row_matches", "col_matches"]
)
def test_missing_required_section(missing: str):
    parts = {
        "givens": "givens:\n. .\n. .",
        "reference": "reference:\n1 2\n2 1",
        "row_matches": "row_matches: 0 0",
        "col_matches": "col_matches: 0 0",
    }
    text = "\n".join(v for k, v in parts.items() if k != missing)
    with pytest.raises(ValueError, match="missing section"):
        _ = loads(text)


# ---------------------------------------------------------------------------
# givens
# ---------------------------------------------------------------------------


def test_givens_dot_becomes_zero():
    # spec: ". → 0"
    puzzle = loads(VALID_2X2)
    assert puzzle.givens[0][0] == 0


def test_givens_integer_stays_as_is():
    # spec: "integers stay as-is"
    text = """\
givens:
3 .
. 1
reference:
1 2
2 1
row_matches: 0 0
col_matches: 0 0
"""
    puzzle = loads(text)
    assert puzzle.givens[0][0] == 3
    assert puzzle.givens[1][1] == 1


@pytest.mark.parametrize("n", [2, 3, 4])
def test_givens_row_count_defines_n(n: int):
    # spec: "Number of rows defines N."
    row = ". " * n
    reference_row = " ".join(str(c % n + 1) for c in range(n))
    counts = " ".join(["0"] * n)
    text = (
        "givens:\n"
        + (row.strip() + "\n") * n
        + "reference:\n"
        + (reference_row + "\n") * n
        + f"row_matches: {counts}\ncol_matches: {counts}\n"
    )
    assert loads(text).n == n


def test_givens_row_wrong_width():
    # spec: "Any row has ≠ N tokens | row index"
    # row at index 1 is short
    text = """\
givens:
. . .
. .
. . .
reference:
1 2 3
2 3 1
3 1 2
row_matches: 0 0 0
col_matches: 0 0 0
"""
    with pytest.raises(ValueError, match="1"):
        _ = loads(text)


# ---------------------------------------------------------------------------
# reference
# ---------------------------------------------------------------------------


def test_reference_dot_becomes_zero():
    # spec: "same token rules as givens"
    text = """\
givens:
. .
. .
reference:
. 2
1 .
row_matches: 0 0
col_matches: 0 0
"""
    puzzle = loads(text)
    assert puzzle.reference[0][0] == 0
    assert puzzle.reference[1][1] == 0


def test_reference_integer_stays_as_is():
    puzzle = loads(VALID_4X4)
    assert puzzle.reference[0][0] == 1
    assert puzzle.reference[0][3] == 4


def test_reference_wrong_row_count():
    # spec: "givens or reference row count ≠ N | section name and expected count"
    # lookahead verifies both "reference" and the expected count "3" appear in the message
    text = """\
givens:
. . .
. . .
. . .
reference:
1 2 3
2 3 1
row_matches: 0 0 0
col_matches: 0 0 0
"""
    with pytest.raises(ValueError, match=r"(?=.*reference)(?=.*3)"):
        _ = loads(text)


def test_reference_row_wrong_width():
    # spec: "Any row has ≠ N tokens | row index"
    # row at index 1 is short
    text = """\
givens:
. . .
. . .
. . .
reference:
1 2 3
2 3
3 1 2
row_matches: 0 0 0
col_matches: 0 0 0
"""
    with pytest.raises(ValueError, match="1"):
        _ = loads(text)


# ---------------------------------------------------------------------------
# rows / cols
# ---------------------------------------------------------------------------


def test_rows_may_span_multiple_lines():
    # spec: "List of N integers (may span multiple lines)."
    text = """\
givens:
. . .
. . .
. . .
reference:
1 2 3
2 3 1
3 1 2
row_matches:
1
2 0
col_matches: 0 0 0
"""
    assert loads(text).row_target == [1, 2, 0]


def test_cols_may_span_multiple_lines():
    text = """\
givens:
. . .
. . .
. . .
reference:
1 2 3
2 3 1
3 1 2
row_matches: 0 0 0
col_matches:
0
1 2
"""
    assert loads(text).col_target == [0, 1, 2]


def test_rows_wrong_count():
    # spec: "rows or cols token count ≠ N | expected count"
    text = """\
givens:
. . .
. . .
. . .
reference:
1 2 3
2 3 1
3 1 2
row_matches: 0 0
col_matches: 0 0 0
"""
    with pytest.raises(ValueError, match="3"):
        _ = loads(text)


def test_cols_wrong_count():
    text = """\
givens:
. . .
. . .
. . .
reference:
1 2 3
2 3 1
3 1 2
row_matches: 0 0 0
col_matches: 0 0
"""
    with pytest.raises(ValueError, match="3"):
        _ = loads(text)


# ---------------------------------------------------------------------------
# Optional: boxes
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("value", ["yes", "true"])
def test_boxes_boolean_values(value: str):
    # spec: "boxes: yes/true | √N × √N standard box groups appended to puzzle.groups"
    # n=4 → 2×2 boxes, 4 groups of 4 cells each
    puzzle = loads(VALID_4X4 + f"boxes: {value}\n")
    assert len(puzzle.groups) == 4
    assert {(0, 0), (0, 1), (1, 0), (1, 1)} in puzzle.groups
    assert {(0, 2), (0, 3), (1, 2), (1, 3)} in puzzle.groups
    assert {(2, 0), (2, 1), (3, 0), (3, 1)} in puzzle.groups
    assert {(2, 2), (2, 3), (3, 2), (3, 3)} in puzzle.groups


def test_boxes_yes_non_perfect_square():
    # spec: "boxes: yes and N is not a perfect square | 'boxes'"
    text = """\
givens:
. . . . . .
. . . . . .
. . . . . .
. . . . . .
. . . . . .
. . . . . .
reference:
1 2 3 4 5 6
2 3 4 5 6 1
3 4 5 6 1 2
4 5 6 1 2 3
5 6 1 2 3 4
6 1 2 3 4 5
row_matches: 0 0 0 0 0 0
col_matches: 0 0 0 0 0 0
boxes: yes
"""
    with pytest.raises(ValueError, match="boxes"):
        _ = loads(text)


def test_boxes_grid():
    # spec: "boxes: <grid> | Label grid parsed as groups"
    puzzle = loads(
        VALID_4X4
        + """\
boxes:
A A B B
A A B B
C C D D
C C D D
"""
    )
    assert len(puzzle.groups) == 4
    assert all(len(g) == 4 for g in puzzle.groups)


# ---------------------------------------------------------------------------
# Optional: diagonals
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("value", ["yes", "true"])
def test_diagonals_boolean_values(value: str):
    # spec: "diagonals: yes/true | Main diagonal and anti-diagonal appended"
    puzzle = loads(VALID_4X4 + f"diagonals: {value}\n")
    assert len(puzzle.groups) == 2
    assert {(0, 0), (1, 1), (2, 2), (3, 3)} in puzzle.groups
    assert {(0, 3), (1, 2), (2, 1), (3, 0)} in puzzle.groups


def test_diagonals_invalid_value():
    # spec: "diagonals: value other than yes/true | 'diagonals'"
    with pytest.raises(ValueError, match="diagonals"):
        _ = loads(VALID_4X4 + "diagonals: maybe\n")


def test_diagonals_empty_value():
    with pytest.raises(ValueError, match="diagonals"):
        _ = loads(VALID_4X4 + "diagonals:\n")


# ---------------------------------------------------------------------------
# Optional: groups
# ---------------------------------------------------------------------------


def test_groups_label_grid():
    # spec: "groups: <grid> | Label grid; . skips a cell; each label N times."
    puzzle = loads(
        VALID_4X4
        + """\
groups:
A A B B
A A B B
C C D D
C C D D
"""
    )
    assert len(puzzle.groups) == 4
    assert {(0, 0), (0, 1), (1, 0), (1, 1)} in puzzle.groups


def test_groups_dot_skips_cell():
    # spec: ". skips a cell"
    # A groups section of all dots contributes no groups
    puzzle = loads(
        VALID_4X4
        + """\
groups:
. . . .
. . . .
. . . .
. . . .
"""
    )
    assert puzzle.groups == []


def test_groups_partial_coverage():
    # Two column groups, rest skipped — should produce 2 groups of 4
    puzzle = loads(
        VALID_4X4
        + """\
groups:
P . . Q
P . . Q
P . . Q
P . . Q
"""
    )
    assert len(puzzle.groups) == 2
    assert {(r, 0) for r in range(4)} in puzzle.groups
    assert {(r, 3) for r in range(4)} in puzzle.groups


def test_groups_label_wrong_count():
    # spec: "A group label appears ≠ N times | label name"
    # Label D appears 3 times (missing one), '.' fills the gap
    text = (
        VALID_4X4
        + """\
groups:
A A B B
A A B B
C C D D
C C D .
"""
    )
    with pytest.raises(ValueError, match="D"):
        _ = loads(text)


def test_groups_wrong_row_count():
    # spec: "groups row count ≠ N | 'groups'"
    text = (
        VALID_4X4
        + """\
groups:
A A B B
A A B B
"""
    )
    with pytest.raises(ValueError, match="groups"):
        _ = loads(text)


def test_groups_row_wrong_width():
    # spec: "Any row has ≠ N tokens | row index"
    # row at index 1 is short
    text = (
        VALID_4X4
        + """\
groups:
A A B B
A A B
C C D D
C C D D
"""
    )
    with pytest.raises(ValueError, match="1"):
        _ = loads(text)


def test_groups_accumulate():
    # spec: "groups: may appear more than once; all occurrences are accumulated."
    puzzle = loads(
        VALID_4X4
        + """\
groups:
A A B B
A A B B
C C D D
C C D D
groups:
P . . Q
P . . Q
P . . Q
P . . Q
"""
    )
    assert len(puzzle.groups) == 6  # 4 from first + 2 from second


# ---------------------------------------------------------------------------
# Postconditions
# ---------------------------------------------------------------------------


def test_givens_row_width():
    # spec: "Every row of givens and reference has exactly N values."
    puzzle = loads(VALID_4X4)
    assert all(len(row) == puzzle.n for row in puzzle.givens)


def test_reference_row_width():
    puzzle = loads(VALID_4X4)
    assert all(len(row) == puzzle.n for row in puzzle.reference)


def test_targets_length():
    # spec: "len(puzzle.row_target) == len(puzzle.col_target) == N"
    puzzle = loads(VALID_4X4)
    assert len(puzzle.row_target) == puzzle.n
    assert len(puzzle.col_target) == puzzle.n


@pytest.mark.parametrize("text", [VALID_2X2, VALID_4X4], ids=["2x2", "4x4"])
def test_groups_empty_by_default(text: str):
    # spec: "puzzle.groups == [] when no boxes, diagonals, or groups section"
    assert loads(text).groups == []


def test_groups_cell_count():
    # spec: "Each group in puzzle.groups has exactly N cells."
    puzzle = loads(
        VALID_4X4
        + """\
groups:
A A B B
A A B B
C C D D
C C D D
"""
    )
    assert all(len(g) == puzzle.n for g in puzzle.groups)


def test_boxes_cell_count():
    puzzle = loads(VALID_4X4 + "boxes: yes\n")
    assert all(len(g) == puzzle.n for g in puzzle.groups)


def test_diagonals_cell_count():
    puzzle = loads(VALID_4X4 + "diagonals: yes\n")
    assert all(len(g) == puzzle.n for g in puzzle.groups)


def test_all_optional_sections_accumulate():
    # boxes (4) + diagonals (2) + groups (4) = 10 total
    puzzle = loads(
        VALID_4X4
        + """\
boxes: yes
diagonals: yes
groups:
A A B B
A A B B
C C D D
C C D D
"""
    )
    assert len(puzzle.groups) == 10
    assert all(len(g) == puzzle.n for g in puzzle.groups)
