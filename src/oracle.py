"""Oracle construction for Simon's algorithm.

Builds a 2n-qubit reversible circuit implementing a function
f: {0,1}^n -> {0,1}^n (register 1 = input x, register 2 initialized to
|0...0>, ends up holding f(x)) such that:

    f(x) = f(x XOR s)   for all x

and f is exactly 2-to-1 if s != 0^n, or a bijection (1-to-1) if s = 0^n.

Bit-string convention: for an n-bit string s (e.g. "101"), s[i] is the
value carried by qubit i (both in the input register, qubits 0..n-1, and
correspondingly in the output register, qubits n..2n-1). This is an
implementation choice, not a "standard" one - what matters is that the
same convention is used consistently everywhere s or a measured bitstring
is interpreted. In particular, Qiskit's raw measurement bitstrings use
the OPPOSITE convention (highest classical bit index is the leftmost
character) and must be reversed before being compared against s anywhere
in this codebase - see the comment in simon.py where that reversal
happens. Correctness of the construction below is not just asserted in
this docstring; it is independently re-verified by an exhaustive
brute-force cross-check in tests/test_oracle.py, which does not assume
the construction is correct and instead verifies the f(x) = f(x XOR s)
property and the 1-to-1 / 2-to-1 cardinality property directly against
the constructed circuit's own state vector for every possible input.
"""

from qiskit import QuantumCircuit


def simon_oracle(s: str) -> QuantumCircuit:
    """Build the oracle circuit for hidden string s.

    Construction: register 2 is initialized to the linear map
        f(x)_pivot = 0                                  (constant)
        f(x)_k     = x_k XOR (x_pivot AND s_k)   for k != pivot
    where `pivot` is the index of the least-significant set bit of s (the
    first '1' encountered scanning left to right in the string). This is a
    linear map of rank n-1 whose kernel is exactly {0, s}: substituting
    x -> x XOR s leaves every f(x)_k unchanged, because the correction
    term x_pivot * s_k flips exactly when x_pivot flips (which happens
    iff s_pivot = 1, true by construction) and s_k is fixed - the algebra
    is:
        f(x XOR s)_k = (x_k XOR s_k) XOR ((x_pivot XOR 1) AND s_k)
                     = x_k XOR s_k XOR s_k XOR (x_pivot AND s_k)
                     = x_k XOR (x_pivot AND s_k) = f(x)_k.
    When s = 0^n there is no pivot; f is just the identity copy (a
    bijection), matching the s=0 case of Simon's problem.
    """
    n = len(s)
    if not all(c in "01" for c in s) or n == 0:
        raise ValueError(f"s must be a non-empty bitstring, got {s!r}")

    qc = QuantumCircuit(2 * n, name=f"Oracle[s={s}]")

    if s == "0" * n:
        # f = identity copy: a bijection, satisfying f(x) = f(x XOR 0) trivially.
        for i in range(n):
            qc.cx(i, n + i)
        return qc

    pivot = s.index("1")

    # Copy every input bit except the pivot bit into the matching output bit.
    # Output bit `pivot` is left at |0> (a constant, carries no information).
    for i in range(n):
        if i != pivot:
            qc.cx(i, n + i)

    # For every other set bit k of s, XOR the pivot input bit into output bit k.
    for k in range(n):
        if k != pivot and s[k] == "1":
            qc.cx(pivot, n + k)

    return qc


def classical_f(s: str, x: str) -> str:
    """Reference (non-quantum) implementation of the same function f,
    used as ground truth to cross-check the circuit construction above.
    Must use the exact same bit convention as simon_oracle.
    """
    n = len(s)
    assert len(x) == n
    if s == "0" * n:
        return x
    pivot = s.index("1")
    x_bits = [int(c) for c in x]
    s_bits = [int(c) for c in s]
    out = [0] * n
    for k in range(n):
        if k == pivot:
            out[k] = 0
        else:
            out[k] = x_bits[k] ^ (x_bits[pivot] & s_bits[k])
    return "".join(str(b) for b in out)
