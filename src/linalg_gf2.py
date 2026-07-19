"""Linear algebra over GF(2), used to recover Simon's hidden string s from
a set of measured bitstrings y_1, ..., y_(n-1), each satisfying y_i . s = 0
(mod 2). s is the (up to scalar - but GF(2) only has scalars {0,1}, so
"up to scalar" just means s itself) generator of the 1-dimensional
nullspace of the matrix whose rows are the y_i, provided the y_i are
linearly independent (n-1 of them, spanning an (n-1)-dimensional subspace
of F_2^n).

Implemented from scratch (no external linear-algebra-over-GF(2) library)
and covered by its own unit tests in tests/test_linalg_gf2.py using
hand-checkable small examples, independent of anything in simon.py.
"""

from typing import List, Optional


def bits_to_vec(bitstring: str) -> List[int]:
    return [int(c) for c in bitstring]


def is_independent_gf2(rows: List[List[int]]) -> bool:
    """True iff the given GF(2) row vectors are linearly independent."""
    if not rows:
        return True
    m = [row[:] for row in rows]
    n_cols = len(m[0])
    rank = 0
    for col in range(n_cols):
        pivot_row = None
        for r in range(rank, len(m)):
            if m[r][col] == 1:
                pivot_row = r
                break
        if pivot_row is None:
            continue
        m[rank], m[pivot_row] = m[pivot_row], m[rank]
        for r in range(len(m)):
            if r != rank and m[r][col] == 1:
                m[r] = [(a ^ b) for a, b in zip(m[r], m[rank])]
        rank += 1
        if rank == len(m):
            break
    return rank == len(rows)


def nullspace_basis_gf2(rows: List[List[int]], n: int) -> List[List[int]]:
    """Return a basis (list of GF(2) vectors) for the nullspace of the
    matrix with the given rows (each of length n), i.e. all v with
    row . v = 0 (mod 2) for every row.

    Standard approach: Gaussian-eliminate to row-echelon form, identify
    pivot columns vs free columns, then for each free column construct a
    nullspace basis vector by back-substitution.
    """
    m = [row[:] for row in rows if any(row)]  # drop all-zero rows, they carry no constraint
    pivots = []  # pivot column for each row of m, in order
    rank = 0
    for col in range(n):
        pivot_row = None
        for r in range(rank, len(m)):
            if m[r][col] == 1:
                pivot_row = r
                break
        if pivot_row is None:
            continue
        m[rank], m[pivot_row] = m[pivot_row], m[rank]
        for r in range(len(m)):
            if r != rank and m[r][col] == 1:
                m[r] = [(a ^ b) for a, b in zip(m[r], m[rank])]
        pivots.append(col)
        rank += 1
        if rank == len(m):
            break

    pivot_cols = set(pivots)
    free_cols = [c for c in range(n) if c not in pivot_cols]

    basis = []
    for free_col in free_cols:
        v = [0] * n
        v[free_col] = 1
        for row_idx, pcol in enumerate(pivots):
            if m[row_idx][free_col] == 1:
                v[pcol] = 1
        basis.append(v)
    return basis


def recover_secret_gf2(measurements: List[str], n: int) -> Optional[str]:
    """Given a list of measured bitstrings (each length n, each known to
    satisfy y . s = 0 mod 2 for the true secret s), return the unique
    non-zero vector in the 1-dimensional nullspace of the span of the
    (deduplicated, non-zero) measurements, or None if the measurements
    don't pin down a 1-dimensional nullspace (need more/better samples).
    """
    rows = []
    seen = set()
    for m in measurements:
        v = bits_to_vec(m)
        if not any(v):
            continue  # y=0 is satisfied by every s, uninformative
        key = tuple(v)
        if key in seen:
            continue
        # only keep it if it's independent of what we already have
        if is_independent_gf2(rows + [v]):
            rows.append(v)
            seen.add(key)
        if len(rows) == n - 1:
            break

    if len(rows) < n - 1:
        return None  # not enough independent equations yet

    basis = nullspace_basis_gf2(rows, n)
    if len(basis) != 1:
        return None  # degenerate case; caller should collect more samples

    return "".join(str(b) for b in basis[0])
