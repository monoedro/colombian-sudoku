# Puzzle File Format

A puzzle file is plain text. Lines beginning with `#` (after optional whitespace) are comments. Sections are introduced by a keyword followed by `:`. Section order is not significant. N (grid size) is inferred from the number of rows in the `givens` section.

---

## Required sections

### `givens:`

An N×N grid of the pre-filled cells. Use `.` for empty cells and integers 1–N for fixed values.

```
givens:
. . . . . . . . .
. . . 9 3 1 . . .
. . . . . . . . .
. 1 . . . . . 5 .
. 9 . . . . . 6 .
. 3 . . . . . 4 .
. . . . . . . . .
. . . 1 4 5 . . .
. . . . . . . . .
```

### `reference:`

An N×N reference grid of integers 1–N. The solver counts how many cells in the solution match the corresponding reference cell, and uses those counts to enforce `row_matches:` and `col_matches:` targets.

```
reference:
8 2 3 6 4 3 5 2 5
7 5 3 9 3 1 6 8 4
...
```

### `row_matches:`

N integers, one per row, indicating how many cells in that row of the solution must match the reference. Values may appear on one line or spread across multiple lines.

```
row_matches: 3 5 2 3 1 3 1 3 3
```

### `col_matches:`

N integers, one per column, with the same meaning as `row_matches:` but applied column-wise.

```
col_matches: 2 3 4 4 3 1 3 1 3
```

---

## Optional sections

### `boxes:`

`boxes: yes` (or `boxes: true`) adds the standard √N × √N box constraints. Requires N to be a perfect square (4, 9, 16, …).

```
boxes: yes
```

Any other content is treated as a label grid (same format as `groups:`).

### `diagonals:`

`diagonals: yes` (or `diagonals: true`) adds two groups: the main diagonal and the anti-diagonal. For odd N the center cell belongs to both simultaneously.

```
diagonals: yes
```

### `groups:`

An N×N grid of single-token labels. Each distinct label defines a group: the solver requires those cells to contain all values 1–N (AllDifferent). Use `.` for cells that do not belong to any group in this section.

`groups:` may appear more than once. Each occurrence is parsed independently and the resulting groups are accumulated. This allows layering different sets of constraints in the same file.

**Irregular regions** (covering all N² cells):

```
groups:
A A B B B B C D D
A A A B B B C C D
A A B B C C C C D
E A A F F F C C D
E E E F F F D D D
E G G F F F H H D
E G G G G I I H H
E G G I I I H H H
E E G I I I I H H
```

**Colored sub-groups** (partial coverage, second `groups:` block):

```
groups:
. . . . . . . . B
. A A A . . . B .
. A A A . . B . .
. A A A . B . . .
. . . . B . . . .
. . . B . C C C .
. . B . . C C C .
. B . . . C C C .
B . . . . . . . .
```

---

## Combining constraints

All optional sections accumulate: a puzzle may use `boxes:`, `diagonals:`, and any number of `groups:` blocks simultaneously.

```
boxes: yes
diagonals: yes

groups:
J J . . . . . K K   ← colored groups on top of boxes and diagonals
...
```

---

## Validation rules

- Every labeled group must contain exactly N cells.
- `boxes: yes` requires N to be a perfect square.
- `diagonals:` only accepts `yes` or `true`.
- All sections must agree on N (number of rows/columns).

---

## Examples

| File                                     | N   | Extra constraints                                  |
| ---------------------------------------- | --- | -------------------------------------------------- |
| `puzzles/classic.txt`                    | 6   | none                                               |
| `puzzles/jigsaw.txt`                     | 9   | irregular regions (`groups:`)                      |
| `puzzles/colourful.txt`                  | 9   | `boxes: yes` + colored groups (`groups:`)          |
| `puzzles/jigsaw-and-colored-regions.txt` | 9   | irregular regions + colored groups (two `groups:`) |
| `puzzles/mini-spiral.txt`                | 9   | irregular regions + colored groups (two `groups:`) |
| `puzzles/expert.txt`                     | 9   | jigsaw groups                                      |
