"""
csp.py -- a minimal Constraint Satisfaction Problem solver.

A CSP is a set of variables with finite domains, plus constraints that
restrict which combinations of values are admissible. This module solves
small CSPs via constraint propagation (forward checking) and backtracking
search with the MRV heuristic (pick the most-constrained variable first).

Public API:

    Problem            container for variables + constraints
    Constraint         base class for custom constraints
    AllDifferent       built-in: every variable takes a distinct value
    ExactCount         built-in: exactly K of these variables take a
                       "matching" value (each variable has its own set
                       of values that count as matching)
    solve(problem)     generator yielding {var: value} dicts, lazily

Writing your own constraint:

    Subclass Constraint[K, V] and implement propagate(state). The state
    object exposes is_assigned, value, domain, assign, and remove. Return
    False to signal infeasibility; True after (optionally) tightening
    domains. Constraints run to fixpoint automatically.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Hashable, Iterable, Iterator
from dataclasses import dataclass, field
from typing import Generic, Self, TypeVar, override

__all__ = ["AllDifferent", "Constraint", "ExactCount", "Problem", "solve"]

K = TypeVar("K", bound=Hashable)
V = TypeVar("V", bound=Hashable)


@dataclass
class Problem(Generic[K, V]):
    """Container for a CSP. Add variables and constraints, then solve()."""

    variables: dict[K, set[V]] = field(default_factory=dict)
    constraints: list[Constraint[K, V]] = field(default_factory=list)

    def add_variable(self, var: K, domain: Iterable[V]) -> None:
        """Register a variable with its domain (an iterable of candidate values)."""
        self.variables[var] = set(domain)

    def add_constraint(self, constraint: Constraint[K, V]) -> None:
        """Append *constraint* to the problem."""
        self.constraints.append(constraint)


class Constraint(ABC, Generic[K, V]):
    """Base class. Subclasses set `self.variables` and override propagate."""

    variables: list[K]

    @abstractmethod
    def propagate(self, state: _State[K, V]) -> bool: ...


class AllDifferent(Constraint[K, V]):
    """Every variable in the group must take a distinct value.

    Propagator: forward checking -- when a variable is assigned, remove
    its value from the domains of every other variable in the group.
    """

    variables: list[K]

    def __init__(self, variables: Iterable[K]) -> None:
        self.variables = list(variables)

    @override
    def propagate(self, state: _State[K, V]) -> bool:
        for v in self.variables:
            if state.is_assigned(v):
                val = state.value(v)
                for other in self.variables:
                    if other is v:
                        continue
                    if state.is_assigned(other):
                        if state.value(other) == val:
                            return False
                    elif val in state.domain(other):
                        if not state.remove(other, val):
                            return False
        return True


class ExactCount(Constraint[K, V]):
    """Exactly `target` of these variables take a "matching" value.

    `matches` is a dict mapping each variable to the set of values that
    count as a match for that variable. A common case is matching against
    a per-cell reference: `matches = {var: {reference[var]}}`.

    Propagator:
        matched     = assigned vars whose value is in matches[var]
        can_match   = unassigned vars whose domain still contains a match
        needed      = target - matched
        if needed < 0 or needed > can_match: infeasible
        if needed == 0: forbid every matching value in can_match cells
        if needed == can_match > 0: restrict can_match cells to their
                                    matching values
    """

    variables: list[K]
    matches: dict[K, set[V]]
    target: int

    def __init__(
        self,
        variables: Iterable[K],
        matches: dict[K, set[V]],
        target: int,
    ) -> None:
        self.variables = list(variables)
        self.matches = matches
        self.target = target

    @override
    def propagate(self, state: _State[K, V]) -> bool:
        matched = 0
        can_match: list[tuple[K, set[V]]] = []
        unassigned = 0
        for v in self.variables:
            m = self.matches.get(v, set())
            if state.is_assigned(v):
                if state.value(v) in m:
                    matched += 1
            else:
                unassigned += 1
                still_possible = m & state.domain(v)
                if still_possible:
                    can_match.append((v, still_possible))
        needed = self.target - matched
        if needed < 0 or needed > unassigned or needed > len(can_match):
            return False
        if needed == 0:
            for v, m in can_match:
                for val in list(m):
                    if val in state.domain(v):
                        if not state.remove(v, val):
                            return False
        elif needed == len(can_match) and needed > 0:
            for v, m in can_match:
                if state.is_assigned(v):
                    continue
                for val in list(state.domain(v)):
                    if val not in m:
                        if not state.remove(v, val):
                            return False
        return True


class _State(Generic[K, V]):
    """Mutable solver state. Cloned on each branch of the search."""

    __slots__: tuple[str, ...] = ("assigned", "domains", "version")
    assigned: dict[K, V]
    domains: dict[K, set[V]]
    version: int

    def __init__(self) -> None:
        self.assigned = {}
        self.domains = {}
        self.version = 0

    def is_assigned(self, v: K) -> bool:
        return v in self.assigned

    def value(self, v: K) -> V:
        return self.assigned[v]

    def domain(self, v: K) -> set[V]:
        if v in self.assigned:
            return {self.assigned[v]}
        return self.domains[v]

    def assign(self, v: K, val: V) -> bool:
        if v in self.assigned:
            return self.assigned[v] == val
        if val not in self.domains.get(v, set()):
            return False
        self.assigned[v] = val
        del self.domains[v]
        self.version += 1
        return True

    def remove(self, v: K, val: V) -> bool:
        if v in self.assigned:
            return self.assigned[v] != val
        dom = self.domains.get(v)
        if dom is None or val not in dom:
            return True
        dom.discard(val)
        self.version += 1
        if not dom:
            return False
        if len(dom) == 1:
            (w,) = dom
            self.assigned[v] = w
            del self.domains[v]
        return True

    def clone(self) -> Self:
        obj: Self = type(self).__new__(type(self))
        obj.assigned = self.assigned.copy()
        obj.domains = {key: dom.copy() for key, dom in self.domains.items()}
        obj.version = self.version
        return obj


def _propagate(state: _State[K, V], constraints: list[Constraint[K, V]]) -> bool:
    """Run every constraint to fixpoint. False on infeasibility."""
    while True:
        v0 = state.version
        for c in constraints:
            if not c.propagate(state):
                return False
        if state.version == v0:
            return True


def _search(
    state: _State[K, V], constraints: list[Constraint[K, V]]
) -> Iterator[dict[K, V]]:
    """Backtracking search with MRV heuristic and forward-checking propagation."""
    if not _propagate(state, constraints):
        return
    if not state.domains:
        yield dict(state.assigned)
        return
    # MRV: pick the unassigned variable with the smallest domain.
    v, dom = min(state.domains.items(), key=lambda kv: len(kv[1]))
    for val in list(dom):
        child = state.clone()
        if child.assign(v, val):
            yield from _search(child, constraints)


def solve(problem: Problem[K, V]) -> Iterator[dict[K, V]]:
    """Yield each assignment {variable: value} satisfying every constraint.

    Solutions are produced lazily; callers can stop early with `next()`
    or `itertools.islice`.
    """
    state: _State[K, V] = _State()
    for v, d in problem.variables.items():
        if not d:
            return
        state.domains[v] = set(d)
        if len(d) == 1:
            (val,) = d
            state.assigned[v] = val
            del state.domains[v]
    yield from _search(state, problem.constraints)
