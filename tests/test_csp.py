"""Tests for the CSP engine (AllDifferent, ExactCount, solve)."""

import math

from colombian_sudoku.csp import AllDifferent, ExactCount, Problem
from colombian_sudoku.csp import solve


# ---------------------------------------------------------------------------
# Problem
# ---------------------------------------------------------------------------


def test_add_variable_overwrite() -> None:
    # spec: "Calling twice with the same var replaces the previous domain."
    p: Problem[str, int] = Problem()
    p.add_variable("a", {1, 2, 3})
    p.add_variable("a", {7, 8})
    solutions = list(solve(p))
    assert len(solutions) == 2
    assert all(s["a"] in {7, 8} for s in solutions)


# ---------------------------------------------------------------------------
# AllDifferent
# ---------------------------------------------------------------------------


def test_alldifferent_two_vars() -> None:
    p: Problem[str, int] = Problem()
    p.add_variable("a", {1, 2})
    p.add_variable("b", {1, 2})
    p.add_constraint(AllDifferent(["a", "b"]))
    solutions = sorted(tuple(sorted(s.items())) for s in solve(p))
    assert solutions == [(("a", 1), ("b", 2)), (("a", 2), ("b", 1))]


def test_alldifferent_n_vars() -> None:
    n = 4
    p: Problem[int, int] = Problem()
    for v in range(n):
        p.add_variable(v, set(range(1, n + 1)))
    p.add_constraint(AllDifferent(list(range(n))))
    solutions = list(solve(p))
    assert len(solutions) == math.factorial(n)
    for sol in solutions:
        assert set(sol.values()) == set(range(1, n + 1))


def test_alldifferent_propagates_on_assignment() -> None:
    # a is fixed to 1; AllDifferent must eliminate 1 from b's domain → only b=2 remains.
    p: Problem[str, int] = Problem()
    p.add_variable("a", {1})
    p.add_variable("b", {1, 2})
    p.add_constraint(AllDifferent(["a", "b"]))
    assert list(solve(p)) == [{"a": 1, "b": 2}]


def test_alldifferent_empty() -> None:
    # spec: "Empty list: always satisfied (vacuously)."
    p: Problem[str, int] = Problem()
    p.add_variable("a", {1, 2})
    p.add_constraint(AllDifferent([]))
    assert len(list(solve(p))) == 2


def test_alldifferent_single_element() -> None:
    # A group of one variable imposes no distinctness — any value is valid.
    p: Problem[str, int] = Problem()
    p.add_variable("a", {1, 2, 3})
    p.add_constraint(AllDifferent(["a"]))
    assert len(list(solve(p))) == 3


def test_alldifferent_domain_too_small() -> None:
    p: Problem[str, int] = Problem()
    p.add_variable("a", {1})
    p.add_variable("b", {1})
    p.add_constraint(AllDifferent(["a", "b"]))
    assert list(solve(p)) == []


# ---------------------------------------------------------------------------
# ExactCount
# ---------------------------------------------------------------------------


def test_exactcount_target_zero() -> None:
    # 3 vars in {1,2,3}, each with a distinct match value, target=0.
    # Each var has 2 valid (non-matching) choices → 2³ = 8 solutions.
    p: Problem[str, int] = Problem()
    for v in "abc":
        p.add_variable(v, {1, 2, 3})
    matches = {"a": {1}, "b": {2}, "c": {3}}
    p.add_constraint(ExactCount(list("abc"), matches, target=0))
    solutions = list(solve(p))
    assert len(solutions) == 8
    assert all(s["a"] != 1 and s["b"] != 2 and s["c"] != 3 for s in solutions)


def test_exactcount_target_one_out_of_three() -> None:
    # 3 vars in {1,2,3}, all share the same match value (2), target=1.
    # Choose which var equals 2 (3 ways) × 2 valid choices for each other var → 3 × 2² = 12.
    p: Problem[str, int] = Problem()
    for v in "abc":
        p.add_variable(v, {1, 2, 3})
    p.add_constraint(ExactCount(list("abc"), {"a": {2}, "b": {2}, "c": {2}}, target=1))
    solutions = list(solve(p))
    assert len(solutions) == 12
    assert all(list(s.values()).count(2) == 1 for s in solutions)


def test_exactcount_target_two_out_of_three() -> None:
    # 3 vars in {1,2,3}, each with a distinct match value, target=2.
    # Choose which 2 match (C(3,2)=3) × 2 valid choices for the non-matching var → 3 × 2 = 6.
    p: Problem[str, int] = Problem()
    for v in "abc":
        p.add_variable(v, {1, 2, 3})
    matches = {"a": {1}, "b": {2}, "c": {3}}
    p.add_constraint(ExactCount(list("abc"), matches, target=2))
    solutions = list(solve(p))
    assert len(solutions) == 6
    for sol in solutions:
        matched = (sol["a"] == 1) + (sol["b"] == 2) + (sol["c"] == 3)
        assert matched == 2


def test_exactcount_target_all() -> None:
    # target=N: every variable is forced to its match value → exactly 1 solution.
    p: Problem[int, int] = Problem()
    for i in range(3):
        p.add_variable(i, {1, 2, 3})
    p.add_constraint(
        ExactCount(list(range(3)), {i: {i + 1} for i in range(3)}, target=3)
    )
    assert list(solve(p)) == [{0: 1, 1: 2, 2: 3}]


def test_exactcount_target_exceeds_possible() -> None:
    # Neither var's domain contains its match value → 0 possible matches, target=1 → no solutions.
    p: Problem[str, int] = Problem()
    p.add_variable("a", {2, 3})
    p.add_variable("b", {2, 3})
    p.add_constraint(ExactCount(["a", "b"], {"a": {1}, "b": {1}}, target=1))
    assert list(solve(p)) == []


# ---------------------------------------------------------------------------
# solve — edge cases
# ---------------------------------------------------------------------------


def test_exactcount_absent_variable() -> None:
    # "b" is not in matches → cannot contribute to the count regardless of its value.
    # target=1, only "a" can match → exactly the solutions where a==1.
    # b has domain {1,2}, unconstrained beyond the count → 2 solutions (b=1 or b=2).
    p: Problem[str, int] = Problem()
    p.add_variable("a", {1, 2})
    p.add_variable("b", {1, 2})
    p.add_constraint(ExactCount(["a", "b"], {"a": {1}}, target=1))
    solutions = list(solve(p))
    assert len(solutions) == 2
    assert all(s["a"] == 1 for s in solutions)


def test_exactcount_empty_match_set() -> None:
    # matches[b] = set() → b can never match, equivalent to absent.
    # Same setup as above but using explicit empty set instead of omission.
    p: Problem[str, int] = Problem()
    p.add_variable("a", {1, 2})
    p.add_variable("b", {1, 2})
    p.add_constraint(ExactCount(["a", "b"], {"a": {1}, "b": set()}, target=1))
    solutions = list(solve(p))
    assert len(solutions) == 2
    assert all(s["a"] == 1 for s in solutions)


def test_solve_empty_domain() -> None:
    p: Problem[str, int] = Problem()
    p.add_variable("a", set())
    assert list(solve(p)) == []


def test_solve_no_variables() -> None:
    # Zero variables → exactly one assignment (the empty one) satisfying zero constraints.
    assert list(solve(Problem[str, int]())) == [{}]


def test_solve_singleton_domain_fixes_variable() -> None:
    # spec: "Singleton domain {v}: variable fixed to v; no branching."
    p: Problem[str, int] = Problem()
    p.add_variable("a", {5})
    p.add_variable("b", {1, 2, 3})
    solutions = list(solve(p))
    assert len(solutions) == 3
    assert all(s["a"] == 5 for s in solutions)


def test_solve_complete_assignment() -> None:
    # spec: "Each yielded dict assigns exactly the variables of the Problem."
    p: Problem[str, int] = Problem()
    p.add_variable("a", {1, 2})
    p.add_variable("b", {3, 4})
    for sol in solve(p):
        assert set(sol.keys()) == {"a", "b"}


def test_solve_unique() -> None:
    # spec: "No duplicates are produced."
    p: Problem[str, int] = Problem()
    p.add_variable("a", {1, 2})
    p.add_variable("b", {1, 2})
    solutions = list(solve(p))
    as_tuples = [tuple(sorted(s.items())) for s in solutions]
    assert len(as_tuples) == len(set(as_tuples))
