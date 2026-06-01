"""Tests for render() derived from specs/solver.md."""

from colombian_sudoku.solver import render


def test_render_default() -> None:
    grid = [[1, 2], [2, 1]]
    assert render(grid) == "1 2\n2 1"


def test_render_space_separated() -> None:
    grid = [[1, 2, 3], [4, 5, 6], [7, 8, 9]]
    lines = render(grid).split("\n")
    assert lines[0] == "1 2 3"
    assert lines[1] == "4 5 6"
    assert lines[2] == "7 8 9"


def test_render_no_trailing_newline() -> None:
    grid = [[1, 2], [2, 1]]
    assert not render(grid).endswith("\n")


def test_render_compact() -> None:
    grid = [[1, 2], [2, 1]]
    assert render(grid, compact=True) == "1221"


def test_render_compact_multirow() -> None:
    grid = [[1, 2, 3], [4, 5, 6], [7, 8, 9]]
    assert render(grid, compact=True) == "123456789"


def test_render_row_major_order() -> None:
    # Row 0 must appear before row 1; within a row, col 0 before col 1.
    grid = [[1, 2], [3, 4]]
    result = render(grid, compact=True)
    assert result.index("1") < result.index("3")  # row 0 before row 1
    assert result == "1234"


def test_render_n_lines() -> None:
    # spec: "compact=False: N lines total"
    grid = [[1, 2, 3], [4, 5, 6], [7, 8, 9]]
    assert len(render(grid).split("\n")) == 3


def test_render_n_squared_tokens() -> None:
    # spec: "total token count == N²"
    grid = [[1, 2, 3], [4, 5, 6], [7, 8, 9]]
    assert len(render(grid).split()) == 9  # 3² = 9
