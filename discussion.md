# Discussion: Simon's Algorithm Project

## Overview

Simon's algorithm (Simon, 1994) was the first algorithm to demonstrate a provable exponential speedup of a quantum computer over any classical (even randomized) algorithm for a well-defined problem, and it is the direct historical and technical precursor to Shor's algorithm: both rely on preparing a superposition, applying an oracle that hides periodic structure, using the quantum Fourier transform (over $\mathbb{Z}_2^n$ for Simon, over $\mathbb{Z}_{2^m}$ for Shor) to extract linear/phase information about that structure, and finishing with classical post-processing (linear algebra over $GF(2)$ for Simon, continued fractions for Shor) to recover the hidden value.

## The problem

Given oracle access to a function $f: \{0,1\}^n \to \{0,1\}^n$ with the promise that there exists a string $s$ such that $f(x) = f(y)$ if and only if $x = y$ or $x = y \oplus s$, find $s$.

- If $s = 0^n$, $f$ is injective (one-to-one).
- If $s \neq 0^n$, $f$ is exactly two-to-one, and $s$ is unique.

## Why this is hard classically

Classically, the only general strategy is to query $f$ at different inputs and look for a collision $f(x) = f(y)$ with $x \neq y$. By the birthday paradox, finding such a collision among a function with $2^n$ possible inputs requires on the order of $\sqrt{2^n} = 2^{n/2}$ queries in expectation, even with randomization. This is exponential in $n$.

## Why the quantum algorithm is fast

Preparing a uniform superposition over the input register and querying the oracle once produces an entangled state over both registers. Measuring the second register collapses the first register onto an equal superposition of the two values $\{x, x \oplus s\}$ consistent with whatever value was measured in the second register. Applying Hadamards to the first register again and measuring produces a bitstring $y$ that is guaranteed to satisfy $y \cdot s \equiv 0 \pmod{2}$ - because the interference between the $|x\rangle$ and $|x \oplus s\rangle$ branches destructively cancels every $y$ for which $y \cdot s = 1$, leaving only the $y \cdot s = 0$ outcomes with nonzero amplitude. Collecting $n-1$ linearly independent such $y$ (which happens after $O(n)$ repetitions with high probability, not exponentially many) pins down $s$ as the one remaining nontrivial solution to a system of $n-1$ independent homogeneous linear equations in $n$ unknowns over $GF(2)$.

## Implementation notes

**Oracle construction.** Rather than using a black-box or randomly-obfuscated oracle, this implementation builds an explicit, auditable linear oracle (see the docstring in `src/oracle.py` for the derivation): pick the least-significant set bit of $s$ as a "pivot," copy every non-pivot input bit directly to the matching output bit, leave the pivot's own output bit at a constant $0$, and XOR the pivot input bit into every other output bit position where $s$ has a $1$. This is a genuine 2-to-1 (or 1-to-1, for $s=0$) linear map, not a lookup table or a lucky-looking permutation, and its correctness is derived algebraically in the docstring and then independently re-verified computationally (not just trusted) in `test_oracle.py` by comparing the actual quantum circuit's statevector output, exhaustively, against an independent plain-Python reference for every input.

**Classical post-processing.** `src/linalg_gf2.py` implements Gaussian elimination and nullspace extraction over $GF(2)$ from scratch (no external linear-algebra-over-a-finite-field library), so that the recovery step is not a black box either. It is exercised by hand-computed test cases as well as an exhaustive check, for $n=4$, that every one of the 15 possible nonzero secrets is correctly recovered from its own full orthogonal complement.

**The $s=0$ edge case.** When $s = 0^n$, every bitstring $y$ trivially satisfies $y \cdot 0 = 0$, so the measurements carry no real constraint - solving the linear system from $n-1$ "independent" measurements in this case just recovers an arbitrary vector that happens to complete a basis, not a genuine second period. `run_simon_algorithm` in `src/simon.py` handles this correctly by never trusting the raw candidate from the linear solver: it always performs one final classical verification, querying $f(0)$ and $f(\text{candidate})$, and only accepts the candidate as the true secret if those two queries agree. This mirrors what a real black-box implementation would have to do, since there is no way to distinguish "candidate is the real hidden period" from "candidate is solver noise" without an oracle query.

## A bug the verification process actually caught

During development, `run_simon_algorithm` initially read Qiskit's raw measurement bitstrings and passed them straight to the $GF(2)$ solver. This is wrong: Qiskit reports a classical register's bitstring with the highest-indexed classical bit as the leftmost character (the opposite of the index-$i$-means-qubit-$i$ convention used consistently elsewhere in this project, including in the oracle's own docstring). The result was that roughly half of all measured $y$'s, interpreted under the wrong convention, appeared to violate $y \cdot s \equiv 0 \pmod{2}$ - a violation that should never happen if the circuit is correctly wired. The `test_every_measurement_orthogonal_to_secret` test in `test_simon.py` exists specifically to catch this class of bug (it checks the orthogonality property directly against raw measurements, independent of whether the $GF(2)$ solver happens to still produce the right final answer), and it caught this one immediately. The fix was a single bitstring reversal at the point where Qiskit's counts are read; see the comment in `src/simon.py`.

## Results

All 21 unit tests pass from a clean install (`pip install -r requirements.txt` then `python -m pytest tests/`). A manual stress test beyond the committed test suite - 32 trials with randomly chosen secrets spanning $n=3$ through $n=7$, including several $s=0$ cases - succeeded in every trial, each within a single round of 512 shots (no retries needed).

## Connection to Shor's algorithm

This project sits alongside `shors-algorithm-project` in this portfolio deliberately. Simon's algorithm solves the "hidden subgroup problem" for the group $\mathbb{Z}_2^n$; Shor's algorithm solves the analogous problem for the group $\mathbb{Z}_{2^m}$ (period-finding for modular exponentiation). The high-level template is identical - superpose, query the oracle, apply a Fourier transform, measure, and use classical number theory or linear algebra to finish the job - and Simon's original 1994 paper is what led Shor to look for a version of the same idea that worked over the integers instead of $GF(2)^n$, ultimately producing the factoring algorithm that threatens RSA.

## References

1. D. Simon (1994). "On the power of quantum computation." Proceedings of the 35th Annual Symposium on Foundations of Computer Science.
2. Nielsen & Chuang. *Quantum Computation and Quantum Information*, Section 3.4.1.
3. Qiskit Documentation - Simon's Algorithm.
