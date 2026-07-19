import itertools
import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector

from src.oracle import simon_oracle, classical_f


def circuit_output_for_input(s: str, x: str) -> str:
    """Run the oracle circuit on computational-basis input |x>|0...0> and
    read off the resulting computational-basis value of the output
    register. Uses Statevector directly (not a noisy sampled simulator),
    so this is an exact check of what the circuit computes, not a
    statistical approximation.
    """
    n = len(s)
    qc = QuantumCircuit(2 * n)
    for i, bit in enumerate(x):
        if bit == "1":
            qc.x(i)
    qc.append(simon_oracle(s).to_gate(), range(2 * n))
    sv = Statevector.from_instruction(qc)
    probs = sv.probabilities_dict()
    # Since the input is a computational basis state and the oracle is a
    # reversible (permutation) circuit, the output must be a SINGLE
    # computational basis state with probability 1 - not a superposition.
    assert len(probs) == 1, (
        f"oracle should map a basis state to a single basis state, "
        f"got a superposition over {len(probs)} states for s={s}, x={x}: {probs}"
    )
    (bitstring, prob), = probs.items()
    assert abs(prob - 1.0) < 1e-9
    # Qiskit orders bitstrings with qubit 0 as the rightmost character.
    # Register 1 = qubits [0, n), register 2 = qubits [n, 2n).
    full = bitstring[::-1]  # now index i directly matches qubit i
    x_out = full[:n]
    y_out = full[n:]
    assert x_out == x, "oracle circuit must not disturb the input register"
    return y_out


class TestOracleAgainstClassicalGroundTruth(unittest.TestCase):
    """Exhaustively checks the quantum circuit's actual behavior (via exact
    statevector simulation) against the independent classical_f reference,
    for every possible input x, for a range of n and s. This does not
    trust the docstring's algebra - it re-derives correctness from the
    circuit's own output.
    """

    def test_circuit_matches_classical_reference_exhaustively(self):
        for n in [2, 3, 4]:
            for s_int in range(2 ** n):
                s = format(s_int, f"0{n}b")
                for x_int in range(2 ** n):
                    x = format(x_int, f"0{n}b")
                    expected = classical_f(s, x)
                    actual = circuit_output_for_input(s, x)
                    self.assertEqual(
                        actual, expected,
                        f"n={n}, s={s}, x={x}: circuit gave {actual}, expected {expected}",
                    )

    def test_f_invariant_under_xor_s(self):
        """The defining property of Simon's problem: f(x) = f(x XOR s)."""
        for n in [2, 3, 4, 5]:
            for s_int in range(2 ** n):
                s = format(s_int, f"0{n}b")
                for x_int in range(2 ** n):
                    x = format(x_int, f"0{n}b")
                    x_xor_s = format(x_int ^ s_int, f"0{n}b")
                    self.assertEqual(
                        classical_f(s, x), classical_f(s, x_xor_s),
                        f"n={n}, s={s}: f(x) != f(x XOR s) for x={x}",
                    )

    def test_cardinality_is_1to1_for_zero_s_and_2to1_otherwise(self):
        for n in [2, 3, 4, 5]:
            for s_int in range(2 ** n):
                s = format(s_int, f"0{n}b")
                outputs = [classical_f(s, format(x, f"0{n}b")) for x in range(2 ** n)]
                counts = {}
                for o in outputs:
                    counts[o] = counts.get(o, 0) + 1
                expected_multiplicity = 1 if s_int == 0 else 2
                self.assertTrue(
                    all(c == expected_multiplicity for c in counts.values()),
                    f"n={n}, s={s}: expected every output hit exactly "
                    f"{expected_multiplicity} times, got counts {counts}",
                )
                expected_distinct = 2 ** n if s_int == 0 else 2 ** (n - 1)
                self.assertEqual(len(counts), expected_distinct)

    def test_only_preimages_of_a_given_output_differ_by_s(self):
        """For s != 0, the two x's mapping to the same f(x) must differ by
        exactly s (not by any other value) - this is what makes the
        algorithm's period-finding meaningful."""
        for n in [3, 4, 5]:
            for s_int in range(1, 2 ** n):
                s = format(s_int, f"0{n}b")
                preimages = {}
                for x_int in range(2 ** n):
                    x = format(x_int, f"0{n}b")
                    y = classical_f(s, x)
                    preimages.setdefault(y, []).append(x_int)
                for y, xs in preimages.items():
                    self.assertEqual(len(xs), 2)
                    a, b = xs
                    self.assertEqual(a ^ b, s_int, f"n={n}, s={s}: preimages {xs} of {y} don't differ by s")


if __name__ == "__main__":
    unittest.main()
