# Sliding 15-Puzzle Blitz: Fastest Solver

[![make.fun competition](https://make.fun/badge/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012.svg)](https://make.fun/competitions/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012)
[![rank](https://make.fun/badge/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012/vedreal/sliding-15-dec27-01/rank.svg)](https://make.fun/competitions/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012)
[![reward](https://make.fun/badge/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012/vedreal/sliding-15-dec27-01/reward.svg)](https://make.fun/competitions/u-bryanphan-sliding-15-puzzle-blitz-fastest-solver-15911012)

Exact optimal solver for files of 4x4 sliding puzzles: for each board it
prints the fewest number of moves that solves it, proven optimal by its own
search.

## Method

Additive (disjoint) pattern databases. For a group of five tiles, a table
gives, for every placement of those tiles, the fewest moves of those tiles
needed to bring them home when sliding other tiles is free (blank minimised
over). Summing three disjoint groups that partition the 15 tiles is an
admissible lower bound, because every real move slides one tile and is
charged to exactly one group. Three different partitions are used and the
maximum of their sums guides an exact A* search (bucketed by `f = g + h`,
largest `g` first inside a bucket, with re-opening because the bound is
admissible but not consistent).

Tables are stored as table value minus the group's Manhattan distance, so
the heuristic is Manhattan distance plus the best partition's summed
deltas. `tables.txt` holds the nine tables deflated and base64-encoded;
`build_tables.py` recomputes them from scratch with 0-1 BFS on each
abstract problem.

## Files

- `main.py` — the entry; reads `/input/<id>.in`, writes `/output/<id>.out`
  (directories overridable via `MAKEFUN_INPUT_DIR` / `MAKEFUN_OUTPUT_DIR`).
- `tables.txt` — precomputed pattern-database tables (text, base64).
- `build_tables.py` — offline table builder, not run by the grader.
- `NOTES.md` — benchmark record and design notes.
