# 64-grid-sudoku-sprint

[![make.fun · u-ziyang-jin-the-64-grid-sudoku-sprint-3dd6ea5a](https://make.fun/badge/u-ziyang-jin-the-64-grid-sudoku-sprint-3dd6ea5a.svg)](https://make.fun/bounty/u-ziyang-jin-the-64-grid-sudoku-sprint-3dd6ea5a?utm_source=github&utm_medium=readme&utm_campaign=u-ziyang-jin-the-64-grid-sudoku-sprint-3dd6ea5a)
[![rank](https://make.fun/badge/u-ziyang-jin-the-64-grid-sudoku-sprint-3dd6ea5a/tuongquochieu/64-grid-sudoku-sprint/rank.svg)](https://make.fun/bounty/u-ziyang-jin-the-64-grid-sudoku-sprint-3dd6ea5a/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-ziyang-jin-the-64-grid-sudoku-sprint-3dd6ea5a)
[![reward](https://make.fun/badge/u-ziyang-jin-the-64-grid-sudoku-sprint-3dd6ea5a/tuongquochieu/64-grid-sudoku-sprint/reward.svg)](https://make.fun/bounty/u-ziyang-jin-the-64-grid-sudoku-sprint-3dd6ea5a?utm_source=github&utm_medium=readme&utm_campaign=u-ziyang-jin-the-64-grid-sudoku-sprint-3dd6ea5a)

A batch Sudoku solver in one Python file, built for speed: it reads a batch
of up to 64 grids from `/input/<id>.in`, solves every grid, and writes the
solutions to `/output/<id>.out`.

How a grid gets solved:

- **Candidate bitmasks** — each cell carries a 9-bit mask of its remaining
  digits; assigning a digit eliminates it from all 20 peers.
- **Forced-move fixpoint** — naked singles cascade through the peer graph,
  and per-unit digit counts spot hidden singles the moment a digit has one
  home left in a row, column, or box. Grids solvable by forced moves alone
  never branch.
- **MRV search with degree tie-break** — when guessing is unavoidable, the
  search branches on the cell with the fewest candidates, preferring the
  most constraining cell among ties, and tries digits least-constraining
  first. Propagation inside the search uses scan-based hidden singles and a
  packed-integer undo trail, so backtracking restores candidate masks
  without copying state.

Everything is deterministic: fixed cell and digit order, no clocks, no
randomness — two runs write byte-identical output.
