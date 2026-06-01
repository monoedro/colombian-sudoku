# Colombian Sudoku Solver

**Sudoku Colombiano** is a Sudoku variant first published at
[puzzling.stackexchange.com/questions/90626](https://puzzling.stackexchange.com/questions/90626/colombian-sudoku).

An N×N Latin square with two extra constraints:

1. A **reference** board of N×N digits.
2. **Match counts**: for each row and column, exactly K cells of the solution must equal the reference at the same position.

Optionally, the grid is divided into **groups** — regions of N cells each (standard boxes, irregular polyominoes, diagonals, etc.) that must also contain digits 1..N exactly once.

## Getting started

Requires [uv](https://docs.astral.sh/uv/getting-started/installation/).

```bash
git clone https://github.com/.../colombian-sudoku
cd colombian-sudoku
uv sync
```

Commands in the next section are run with `uv run colombian-sudoku …`.

## Puzzle format

Plain text, whitespace-tolerant. `#` starts a comment, `.` is an empty cell.

```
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
```

The grid size N is inferred from `givens`. All sections must agree on N.

Optional sections:

| Section | Effect |
|---------|--------|
| `boxes: yes` | Add √N × √N standard box groups (N must be a perfect square) |
| `diagonals: yes` | Add main diagonal and anti-diagonal as groups |
| `groups:` | Label grid (same label = same group); each label must appear exactly N times, `.` skips a cell. May appear more than once. |

## Usage

```bash
# Solve a puzzle
colombian-sudoku solve puzzles/classic.txt

# Solve from stdin
colombian-sudoku solve < puzzles/classic.txt

# Count all solutions (1 = well-defined puzzle)
colombian-sudoku solve --count-only puzzles/classic.txt

# Print up to N solutions
colombian-sudoku solve -n 3 puzzles/classic.txt

# Show puzzle conditions before the solution
colombian-sudoku solve -v puzzles/classic.txt

# Compact output (single concatenated string)
colombian-sudoku solve --compact puzzles/classic.txt

# Validate a puzzle file without solving
colombian-sudoku check puzzles/classic.txt

# Generate a blank 9×9 puzzle file
colombian-sudoku new 9
colombian-sudoku new 9 --boxes --diagonals --groups 2 --annotate -o my-puzzle.txt
```

## Sample puzzles

| File | Description |
|------|-------------|
| `puzzles/classic.txt` | 6×6 — the original published puzzle |
| `puzzles/standard.txt` | 9×9 standard |
| `puzzles/boxes-and-diagonals.txt` | 9×9 with boxes and diagonal constraints |
| `puzzles/jigsaw.txt` | 9×9 with irregular (jigsaw) groups |
| `puzzles/jigsaw-and-colored-regions.txt` | 9×9 jigsaw + colored inner regions |
| `puzzles/colourful.txt` | 9×9 with colored box groups |
| `puzzles/mini-spiral.txt` | 9×9 with spiral-shaped groups |
| `puzzles/expert.txt` | 9×9 with jigsaw groups — from *80 Sudokus Colombianos* |

## Running tests

```bash
uv run pytest
```
