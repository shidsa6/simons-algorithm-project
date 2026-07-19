# Simon's Algorithm Project

This project implements Simon's algorithm, the quantum algorithm that finds a hidden XOR-mask string s of a black-box function f satisfying f(x) = f(x XOR s), using exponentially fewer oracle queries than any classical algorithm can. Simon's algorithm is historically significant as the direct precursor to Shor's algorithm: the same "measure a random vector orthogonal to the hidden period, then solve a linear system" structure reappears (generalized to the integers) in Shor's period-finding subroutine.

## Overview

Given oracle access to f: {0,1}^n -> {0,1}^n with the promise that either f is one-to-one (the hidden string s = 0^n) or exactly two-to-one with f(x) = f(x XOR s) for a unique nonzero s, Simon's algorithm recovers s using O(n) quantum queries. The best known classical algorithm needs O(2^(n/2)) queries (a birthday-paradox argument), so this is an exponential speedup.

## How it works

1. Prepare two n-qubit registers, apply Hadamards to the first register.
2. Apply the oracle: register 2 becomes f(register 1) (entangling the two registers).
3. Apply Hadamards to the first register again and measure it.
4. Each measurement yields a bitstring y satisfying y . s = 0 (mod 2), and is otherwise uniformly random over that (n-1)-dimensional subspace.
5. Repeat until n-1 linearly independent nonzero y's are collected, then solve the resulting linear system over GF(2) to recover s (up to the one remaining degree of freedom, which is exactly s itself since the system is rank n-1 in an n-dimensional space).
6. Verify the candidate against two classical oracle queries (f(0) and f(candidate)) to correctly distinguish a genuine nonzero s from the s = 0^n edge case, where the measured y's are informationless noise rather than real constraints.

## Project Structure
```
simons-algorithm-project/
├── src/
│   ├── oracle.py        # builds the 2n-qubit oracle circuit for a given secret s
│   ├── linalg_gf2.py     # from-scratch GF(2) Gaussian elimination / nullspace solver
│   ├── simon.py          # full circuit + run loop + classical verification step
│   └── visualize.py      # circuit diagram and measurement histogram
├── tests/
│   ├── test_oracle.py       # exhaustively checks the oracle circuit against an independent classical reference
│   ├── test_linalg_gf2.py   # hand-checked and exhaustive (n=4) tests of the GF(2) solver
│   └── test_simon.py        # end-to-end recovery tests, including the s=0 edge case
├── examples/              # generated circuit diagram and histogram
├── main.py                # CLI entry point
├── requirements.txt
├── LICENSE
└── discussion.md
```

## Installation

```bash
git clone https://github.com/shidsa6/simons-algorithm-project.git
cd simons-algorithm-project
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

## Usage

Run with a random secret:
```bash
python main.py
```

Run with a specific secret (any binary string):
```bash
python main.py 1011
```

Generate the circuit diagram and measurement histogram:
```bash
python src/visualize.py
```

Run the full test suite:
```bash
python -m pytest tests/ -v
```

## Verification

Unlike a demo that just prints "it worked," this implementation is checked at three independent levels, each of which caught a real bug during development before the code was considered done:

- **Oracle correctness**: `test_oracle.py` builds the actual quantum circuit for every s and every input x (n up to 4, so exhaustive, not sampled) and checks the resulting statevector against a plain-Python reference implementation of the same function, confirming f(x) = f(x XOR s) and the correct one-to-one / two-to-one cardinality in every case.
- **Linear algebra correctness**: `test_linalg_gf2.py` checks the from-scratch GF(2) solver against hand-computed examples and, for n=4, against every possible nonzero secret's full orthogonal complement.
- **End-to-end correctness**: `test_simon.py` runs the complete circuit-plus-classical-postprocessing pipeline (not the classical reference) for every nonzero secret at n=3, a sample of secrets at n=5, and the s=0 edge case at n=3-5, and separately checks that every raw measurement satisfies y . s = 0 (mod 2) as an independent sanity check that doesn't rely on the solver being correct.

All 21 tests pass from a clean install. A broader manual stress test (32 random trials, n=3 through n=7, including several s=0 cases) also succeeded in every case, each within a single round of 512 shots.

One real bug this verification caught: an early version of `simon.py` read Qiskit's raw measurement bitstrings directly, without correcting for Qiskit's classical-register bit ordering (register bit n-1 is the leftmost character in the returned string, not bit 0). This silently produced measurements that violated y . s = 0 for roughly half of all cases, which the y . s = 0 sanity check caught immediately. The fix is documented in `simon.py`.

## Circuit resources

For an n-bit secret, the circuit uses 2n qubits (n input + n output) and n classical bits. The oracle itself uses at most n-1 copy CNOTs plus up to n-1 more CNOTs to embed s, so the oracle's gate count scales linearly with n, not exponentially.
