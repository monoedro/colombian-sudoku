"""Tests for Colombian Sudoku puzzle parser and solver."""

import pytest

from colombian_sudoku import Puzzle, parse_puzzle, solve
from colombian_sudoku.solver import build_problem

# ---------------------------------------------------------------------------
# Shared fixtures
# ---------------------------------------------------------------------------

SAMPLE_6X6 = """
givens:
. . 5 . . .
. . . . 6 .
. . . . . .
. 1 . . . 2
. . . . . .
. . . . . .
reference:
4 3 6 1 4 1
5 2 5 3 5 2
6 1 4 2 3 4
2 4 1 4 2 5
3 5 2 5 1 3
1 6 3 6 6 6
row_matches: 3 3 1 0 3 0
col_matches: 1 3 0 2 3 1
"""


@pytest.fixture
def puzzle_6x6() -> Puzzle:
    return parse_puzzle(SAMPLE_6X6)


# ---------------------------------------------------------------------------
# 1. Parser — basic attributes
# ---------------------------------------------------------------------------


def test_parse_basic_attributes(puzzle_6x6: Puzzle) -> None:
    assert puzzle_6x6.n == 6
    assert puzzle_6x6.givens[0] == [0, 0, 5, 0, 0, 0]
    assert puzzle_6x6.row_target == [3, 3, 1, 0, 3, 0]
    assert puzzle_6x6.groups == []


# ---------------------------------------------------------------------------
# 1. Parser — required-section validation
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "missing", ["givens", "reference", "row_matches", "col_matches"]
)
def test_parse_missing_required_section(missing: str) -> None:
    sections = {
        "givens": "givens:\n. .\n. .",
        "reference": "reference:\n1 2\n2 1",
        "row_matches": "row_matches: 1 1",
        "col_matches": "col_matches: 1 1",
    }
    text = "\n".join(v for k, v in sections.items() if k != missing)
    with pytest.raises(ValueError, match="missing section"):
        _ = parse_puzzle(text)


def test_parse_reference_wrong_column_count() -> None:
    text = """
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
    with pytest.raises(ValueError):
        _ = parse_puzzle(text)


def test_parse_reference_wrong_row_count() -> None:
    text = """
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
    with pytest.raises(ValueError):
        _ = parse_puzzle(text)


def test_parse_rows_count_mismatch() -> None:
    text = """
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
    with pytest.raises(ValueError):
        _ = parse_puzzle(text)


def test_parse_cols_count_mismatch() -> None:
    text = """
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
    with pytest.raises(ValueError):
        _ = parse_puzzle(text)


# ---------------------------------------------------------------------------
# 1. Parser — groups validation
# ---------------------------------------------------------------------------


def test_parse_groups_wrong_row_count() -> None:
    # groups section has only 1 row for a 2×2 grid → ValueError
    text = """
givens:
. .
. .
reference:
1 2
2 1
row_matches: 0 0
col_matches: 0 0
groups:
A B
"""
    with pytest.raises(ValueError):
        _ = parse_puzzle(text)


def test_parse_groups_wrong_region_count() -> None:
    # 2×2 grid but only one region label → 1 region, expected 2
    text = """
givens:
. .
. .
reference:
1 2
2 1
row_matches: 0 0
col_matches: 0 0
groups:
A A
A A
"""
    with pytest.raises(ValueError):
        _ = parse_puzzle(text)


def test_parse_groups_wrong_region_size() -> None:
    # 4×4 grid, 4 distinct labels but one label has 3 cells instead of 4
    text = """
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
groups:
A A B B
A A B B
C C D D
C C C D
"""
    with pytest.raises(ValueError):
        _ = parse_puzzle(text)


def test_parse_valid_groups() -> None:
    text = (
        SAMPLE_6X6
        + """
groups:
A A B B C C
A A B B C C
A A B B C C
D D E E F F
D D E E F F
D D E E F F
"""
    )
    puzzle = parse_puzzle(text)
    assert puzzle.groups != []
    assert len(puzzle.groups) == 6
    assert all(len(r) == 6 for r in puzzle.groups)


def test_parse_boxes_yes() -> None:
    # 4×4 grid → 4 boxes of 2×2 each.
    puzzle = parse_puzzle("""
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
boxes: yes
""")
    assert len(puzzle.groups) == 4
    assert all(len(g) == 4 for g in puzzle.groups)
    assert {(0, 0), (0, 1), (1, 0), (1, 1)} in puzzle.groups
    assert {(0, 2), (0, 3), (1, 2), (1, 3)} in puzzle.groups


def test_parse_boxes_yes_requires_perfect_square_n() -> None:
    with pytest.raises(ValueError, match="perfect-square"):
        _ = parse_puzzle("""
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
""")


def test_parse_boxes_and_groups_accumulate() -> None:
    # boxes: yes adds 4 groups; groups: adds 4 more → total 8 for a 4×4.
    puzzle = parse_puzzle("""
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
boxes: yes
groups:
P Q R S
P Q R S
P Q R S
P Q R S
""")
    assert len(puzzle.groups) == 8  # 4 boxes + 4 color groups


def test_parse_diagonals_yes() -> None:
    puzzle = parse_puzzle("""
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
diagonals: yes
""")
    assert len(puzzle.groups) == 2
    assert all(len(g) == 4 for g in puzzle.groups)
    assert {(0, 0), (1, 1), (2, 2), (3, 3)} in puzzle.groups
    assert {(0, 3), (1, 2), (2, 1), (3, 0)} in puzzle.groups


def test_parse_diagonals_odd_n() -> None:
    # For odd N the center cell belongs to both diagonals simultaneously.
    puzzle = parse_puzzle("""
givens:
. . .
. . .
. . .
reference:
1 2 3
2 3 1
3 1 2
row_matches: 0 0 0
col_matches: 0 0 0
diagonals: yes
""")
    assert len(puzzle.groups) == 2
    center = (1, 1)
    assert all(center in g for g in puzzle.groups)


def test_parse_diagonals_and_boxes_accumulate() -> None:
    puzzle = parse_puzzle("""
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
boxes: yes
diagonals: yes
""")
    assert len(puzzle.groups) == 6  # 4 boxes + 2 diagonals


def test_parse_diagonals_invalid_value() -> None:
    with pytest.raises(ValueError, match="diagonals"):
        _ = parse_puzzle("""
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
diagonals: maybe
""")


def test_parse_multiple_groups_sections_accumulate() -> None:
    # Two groups: sections → groups are concatenated.
    puzzle = parse_puzzle("""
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
groups:
A A B B
A A B B
C C D D
C C D D
groups:
E . . F
E . . F
E . . F
E . . F
""")
    assert len(puzzle.groups) == 6  # 4 from first groups: + 2 from second


def test_parse_groups_dot_skips_cells() -> None:
    # A groups: section with all dots contributes no groups.
    puzzle = parse_puzzle("""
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
groups:
A A B B
A A B B
C C D D
C C D D
groups:
. . . .
. . . .
. . . .
. . . .
""")
    assert len(puzzle.groups) == 4  # second groups: contributes nothing


# ---------------------------------------------------------------------------
# 1. Parser — givens are preserved
# ---------------------------------------------------------------------------


def test_parse_n1_is_valid() -> None:
    puzzle = parse_puzzle("givens:\n1\nreference:\n1\nrow_matches: 1\ncol_matches: 1\n")
    assert puzzle.n == 1
    assert puzzle.givens == [[1]]


def test_parse_rows_multiline() -> None:
    # rows spread across two lines must produce the same result as one line.
    single = parse_puzzle("""
givens:
. . .
. . .
. . .
reference:
1 2 3
2 3 1
3 1 2
row_matches: 1 2 3
col_matches: 0 0 0
""")
    multi = parse_puzzle("""
givens:
. . .
. . .
. . .
reference:
1 2 3
2 3 1
3 1 2
row_matches:
1 2
3
col_matches: 0 0 0
""")
    assert single.row_target == multi.row_target


def test_parse_comments_ignored() -> None:
    puzzle = parse_puzzle("""
givens:       # these are the known cells
. . 5 . . .  # row 0
. . . . 6 .
. . . . . .
. 1 . . . 2
. . . . . .
. . . . . .
reference:
4 3 6 1 4 1
5 2 5 3 5 2
6 1 4 2 3 4
2 4 1 4 2 5
3 5 2 5 1 3
1 6 3 6 6 6
row_matches: 3 3 1 0 3 0  # six values
col_matches: 1 3 0 2 3 1
""")
    assert puzzle.n == 6
    assert puzzle.givens[0][2] == 5


def test_parse_section_order_independent() -> None:
    # Spec: section order is not specified — any order must produce the same result.
    puzzle = parse_puzzle("""
col_matches: 1 3 0 2 3 1
reference:
4 3 6 1 4 1
5 2 5 3 5 2
6 1 4 2 3 4
2 4 1 4 2 5
3 5 2 5 1 3
1 6 3 6 6 6
row_matches: 3 3 1 0 3 0
givens:
. . 5 . . .
. . . . 6 .
. . . . . .
. 1 . . . 2
. . . . . .
. . . . . .
""")
    assert puzzle.n == 6
    assert puzzle.row_target == [3, 3, 1, 0, 3, 0]
    assert puzzle.col_target == [1, 3, 0, 2, 3, 1]


def test_parse_given_exceeds_n() -> None:
    # Spec: a givens cell value > N is not a parse error;
    # semantic validation is the solver's responsibility.
    puzzle = parse_puzzle("""
givens:
9 . .
. . .
. . .
reference:
1 2 3
2 3 1
3 1 2
row_matches: 0 0 0
col_matches: 0 0 0
""")
    assert puzzle.givens[0][0] == 9


def test_parse_blank_lines_ignored() -> None:
    puzzle = parse_puzzle("""

givens:

. . 5 . . .
. . . . 6 .
. . . . . .
. 1 . . . 2
. . . . . .
. . . . . .

reference:
4 3 6 1 4 1
5 2 5 3 5 2
6 1 4 2 3 4
2 4 1 4 2 5
3 5 2 5 1 3
1 6 3 6 6 6

row_matches: 3 3 1 0 3 0
col_matches: 1 3 0 2 3 1
""")
    assert puzzle.n == 6


def test_parse_givens_preserved(puzzle_6x6: Puzzle) -> None:
    # (0,2) → 5, (1,4) → 6, (3,1) → 1, (3,5) → 2
    assert puzzle_6x6.givens[0][2] == 5
    assert puzzle_6x6.givens[1][4] == 6
    assert puzzle_6x6.givens[3][1] == 1
    assert puzzle_6x6.givens[3][5] == 2


def test_givens_respected(puzzle_6x6: Puzzle) -> None:
    for grid in solve(puzzle_6x6):
        assert grid[0][2] == 5
        assert grid[1][4] == 6
        assert grid[3][1] == 1
        assert grid[3][5] == 2


# ---------------------------------------------------------------------------
# 2. Solver — constraint count from build_problem
# ---------------------------------------------------------------------------


def test_build_problem_given_cell(puzzle_6x6: Puzzle) -> None:
    # (0,2) has given value 5 → domain must be {5}.
    problem = build_problem(puzzle_6x6)
    assert problem.variables[(0, 2)] == {5}


def test_build_problem_empty_cell(puzzle_6x6: Puzzle) -> None:
    # (0,0) is empty → domain must be {1,2,3,4,5,6}.
    problem = build_problem(puzzle_6x6)
    assert problem.variables[(0, 0)] == {1, 2, 3, 4, 5, 6}


def test_build_problem_constraint_count(puzzle_6x6: Puzzle) -> None:
    # 6 rows + 6 cols AllDifferent + 6 rows + 6 cols ExactCount = 24
    assert len(build_problem(puzzle_6x6).constraints) == 24


def test_build_problem_group_constraints(puzzle_6x6: Puzzle) -> None:
    with_groups = parse_puzzle(
        SAMPLE_6X6
        + """
groups:
A A B B C C
A A B B C C
A A B B C C
D D E E F F
D D E E F F
D D E E F F
"""
    )
    diff = len(build_problem(with_groups).constraints) - len(
        build_problem(puzzle_6x6).constraints
    )
    assert diff == 6


# ---------------------------------------------------------------------------
# 2. Solver — latin-square invariant
# ---------------------------------------------------------------------------


def test_solve_latin_square(puzzle_6x6: Puzzle) -> None:
    n = puzzle_6x6.n
    expected = set(range(1, n + 1))
    for grid in solve(puzzle_6x6):
        for r in range(n):
            assert set(grid[r]) == expected, f"row {r} is not a permutation"
        for c in range(n):
            assert {grid[r][c] for r in range(n)} == expected, (
                f"col {c} is not a permutation"
            )


# ---------------------------------------------------------------------------
# 2. Solver — reference match counts are satisfied
# ---------------------------------------------------------------------------


def test_solve_reference_match_counts(puzzle_6x6: Puzzle) -> None:
    reference = puzzle_6x6.reference
    row_target = puzzle_6x6.row_target
    col_target = puzzle_6x6.col_target
    n = puzzle_6x6.n

    for grid in solve(puzzle_6x6):
        for r in range(n):
            matches = sum(1 for c in range(n) if grid[r][c] == reference[r][c])
            assert matches == row_target[r], (
                f"row {r}: expected {row_target[r]} reference matches, got {matches}"
            )
        for c in range(n):
            matches = sum(1 for r in range(n) if grid[r][c] == reference[r][c])
            assert matches == col_target[c], (
                f"col {c}: expected {col_target[c]} reference matches, got {matches}"
            )


# ---------------------------------------------------------------------------
# 2. Solver — contradictory puzzle yields no solutions
# ---------------------------------------------------------------------------


def test_solve_row_target_exceeds_n() -> None:
    # row_target[i] > N is impossible: a row has N cells, so at most N matches.
    puzzle = parse_puzzle("""
givens:
. . .
. . .
. . .
reference:
1 2 3
2 3 1
3 1 2
row_matches: 4 0 0
col_matches: 0 0 0
""")
    assert list(solve(puzzle)) == []


def test_solve_col_target_exceeds_n() -> None:
    # col_target[j] > N is impossible: a column has N cells, so at most N matches.
    puzzle = parse_puzzle("""
givens:
. . .
. . .
. . .
reference:
1 2 3
2 3 1
3 1 2
row_matches: 0 0 0
col_matches: 4 0 0
""")
    assert list(solve(puzzle)) == []


def test_solve_conflicting_givens() -> None:
    # Two givens with the same value in the same row violate AllDifferent.
    puzzle = parse_puzzle("""
givens:
1 1 .
. . .
. . .
reference:
1 2 3
2 3 1
3 1 2
row_matches: 0 0 0
col_matches: 0 0 0
""")
    assert list(solve(puzzle)) == []


def test_solve_underconstrained() -> None:
    # No givens, all row/col targets = 0, no groups → many valid Latin squares.
    puzzle = parse_puzzle("""
givens:
. . .
. . .
. . .
reference:
1 2 3
2 3 1
3 1 2
row_matches: 0 0 0
col_matches: 0 0 0
""")
    assert len(list(solve(puzzle))) > 1


def test_solve_well_defined() -> None:
    # 2×2 Latin square, givens[0][0]=1, all targets=0.
    # Row 0: [1,?] → ?=2 (AllDifferent). Col 0: [1,?] → ?=2. Col 1: [2,?] → ?=1.
    # Unique Latin square: [[1,2],[2,1]].
    # Template [[2,1],[1,2]] produces 0 matches with that solution on every row and column,
    # consistent with targets=0.
    puzzle = parse_puzzle("""
givens:
1 .
. .
reference:
2 1
1 2
row_matches: 0 0
col_matches: 0 0
""")
    assert list(solve(puzzle)) == [[[1, 2], [2, 1]]]


def test_solve_groups_enforced() -> None:
    # A solution that violates groups must not appear.
    puzzle = parse_puzzle("""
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
groups:
A A B B
A A B B
C C D D
C C D D
""")
    n = puzzle.n
    assert puzzle.groups != []
    for grid in solve(puzzle):
        for region in puzzle.groups:
            assert {grid[r][c] for r, c in region} == set(range(1, n + 1))
