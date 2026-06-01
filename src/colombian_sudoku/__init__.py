"""Sudoku Colombiano solver."""

from .parser import load, loads, loads as parse_puzzle
from .puzzle import Puzzle
from .solver import build_problem, render, solve

__all__ = [
    "Puzzle",
    "parse_puzzle",
    "load",
    "loads",
    "build_problem",
    "solve",
    "render",
]
