# 0/1 Knapsack Blitz — exact hybrid solver

[![make.fun · u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)
[![rank](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/keyi898/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/rank.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)
[![reward](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/keyi898/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/reward.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)

Entry for the make.fun competition `u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313`.

`main.py` (Python 3, standard library only) reads the single
`/input/<id>.in` file and writes one answer per case to
`/output/<id>.out`.

## Approach

Per case, items heavier than the capacity or with zero value are
dropped; if everything usable fits, the total value is the answer.
Otherwise the cheapest exact method is chosen by estimated cost:

- **Packed DP over capacities** when `n * W` is smallest. The whole
  DP row lives in one big integer, one byte-aligned field per
  capacity, each field wide enough that values stay below its top
  (guard) bit. Adding an item's value to every field, shifting by
  its weight in fields, and taking the per-field maximum (via the
  guard-bit subtraction trick) are a handful of C big-int operations
  per item instead of a Python loop over capacities. When items
  vastly outnumber capacities, items are collapsed by weight first
  (for a fixed weight only the best `W // w` values can ever be
  taken).
- **Packed DP over values** when `n * total value` is smallest:
  field `x` holds the minimum weight achieving value `x`
  (`W + 1` = infeasible), with the same packed per-field minimum;
  the answer is read off the highest field whose weight fits.
  When items vastly outnumber values, items are collapsed by value
  first (only the lightest items of each value that can jointly fit
  are kept).
- **Pareto frontier** for small `n` with huge weights/values:
  nondominated (weight, value) pairs are merged item by item. For
  random data the frontier stays tiny; if it grows past a cap
  (correlated data), the solver falls back to **meet in the middle**
  (subset sums of each half, Pareto-pruned, combined by binary
  search).

Parsing is a single `bytes.split()` plus `map(int, ...)`, with
strided slices separating weights from values. Imports are kept
minimal for fast startup (only `os` at top level).

## License

MIT (see `LICENSE`).
