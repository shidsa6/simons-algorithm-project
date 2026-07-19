import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from src.simon import build_simon_circuit, run_simon_algorithm


def dot_gf2(a: str, b: str) -> int:
    return sum(int(x) & int(y) for x, y in zip(a, b)) % 2


class TestMeasurementsSatisfyOrthogonality(unittest.TestCase):
    """Independent sanity check of the core theoretical guarantee, without
    going through the GF(2) solver: every measured y must satisfy
    y . s = 0 (mod 2). If this fails, either the oracle or the circuit
    wiring (H - oracle - H - measure) is wrong, regardless of whether the
    solver happens to still recover the right answer.
    """

    def test_every_measurement_orthogonal_to_secret(self):
        for n in [3, 4, 5]:
            for s_int in [1, 2, 3, 2 ** n - 1]:
                if s_int >= 2 ** n:
                    continue
                s = format(s_int, f"0{n}b")
                result = run_simon_algorithm(s, shots_per_round=512, max_rounds=1)
                for y in result["measurements"]:
                    self.assertEqual(
                        dot_gf2(y, s), 0,
                        f"n={n}, s={s}: measured y={y} violates y.s=0 (mod 2)",
                    )


class TestEndToEndRecovery(unittest.TestCase):
    def test_recovers_secret_for_all_nonzero_s_n3(self):
        n = 3
        for s_int in range(1, 2 ** n):
            s = format(s_int, f"0{n}b")
            result = run_simon_algorithm(s, shots_per_round=256, max_rounds=10)
            self.assertTrue(result["correct"], f"failed to recover s={s}: {result}")

    def test_recovers_secret_for_sample_of_s_n5(self):
        n = 5
        for s_int in [1, 3, 7, 9, 17, 21, 31]:
            s = format(s_int, f"0{n}b")
            result = run_simon_algorithm(s, shots_per_round=512, max_rounds=15)
            self.assertTrue(result["correct"], f"failed to recover s={s}: {result}")

    def test_handles_s_equals_zero_correctly(self):
        """s = 0^n means f is a bijection (no hidden period). The algorithm
        must conclude s=0 rather than hallucinating a fake nonzero period
        from what are, in this case, uniformly random measurements."""
        for n in [3, 4, 5]:
            s = "0" * n
            result = run_simon_algorithm(s, shots_per_round=512, max_rounds=15)
            self.assertTrue(result["correct"], f"failed on s=0, n={n}: {result}")
            self.assertEqual(result["recovered"], "0" * n)

    def test_circuit_shape(self):
        qc = build_simon_circuit("101")
        self.assertEqual(qc.num_qubits, 6)
        self.assertEqual(qc.num_clbits, 3)


if __name__ == "__main__":
    unittest.main()
