import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from src.linalg_gf2 import is_independent_gf2, nullspace_basis_gf2, recover_secret_gf2


class TestIsIndependent(unittest.TestCase):
    def test_identity_rows_independent(self):
        self.assertTrue(is_independent_gf2([[1, 0], [0, 1]]))

    def test_duplicate_rows_dependent(self):
        self.assertFalse(is_independent_gf2([[1, 1], [1, 1]]))

    def test_xor_dependent_rows(self):
        # [1,1,0] and [0,1,1] and [1,0,1] - the third is the XOR of the
        # first two, so this set of 3 is dependent even though any 2 of
        # them are independent.
        self.assertFalse(is_independent_gf2([[1, 1, 0], [0, 1, 1], [1, 0, 1]]))

    def test_empty_is_independent(self):
        self.assertTrue(is_independent_gf2([]))


class TestNullspace(unittest.TestCase):
    def test_hand_computed_example_n3(self):
        # rows orthogonal-complement constraints for s = "101":
        # row [0,1,0] . v = 0  => v2 = 0
        # row [1,0,1] . v = 0  => v1 XOR v3 = 0  => v1 = v3
        # nullspace = {000, 101}; nonzero basis vector must be "101"
        basis = nullspace_basis_gf2([[0, 1, 0], [1, 0, 1]], n=3)
        self.assertEqual(len(basis), 1)
        self.assertEqual(basis[0], [1, 0, 1])

    def test_full_rank_matrix_has_trivial_nullspace(self):
        # identity matrix (full rank n) has ONLY the zero vector in its
        # nullspace, so nullspace_basis_gf2 should return no basis vectors.
        basis = nullspace_basis_gf2([[1, 0, 0], [0, 1, 0], [0, 0, 1]], n=3)
        self.assertEqual(basis, [])

    def test_zero_rows_give_full_space_nullspace(self):
        # no constraints at all -> nullspace is the whole space, dimension n
        basis = nullspace_basis_gf2([], n=3)
        self.assertEqual(len(basis), 3)


class TestRecoverSecret(unittest.TestCase):
    def test_recovers_known_secret_from_hand_picked_measurements(self):
        # Same example as above: measurements orthogonal to s="101"
        s = recover_secret_gf2(["010", "101"], n=3)
        self.assertEqual(s, "101")

    def test_ignores_zero_measurements(self):
        s = recover_secret_gf2(["000", "010", "000", "101"], n=3)
        self.assertEqual(s, "101")

    def test_ignores_duplicate_and_dependent_measurements(self):
        # "111" = "010" XOR "101", so adding it contributes nothing new
        s = recover_secret_gf2(["010", "010", "101", "111"], n=3)
        self.assertEqual(s, "101")

    def test_returns_none_if_not_enough_independent_measurements(self):
        s = recover_secret_gf2(["010", "000"], n=3)  # only 1 independent row, need 2
        self.assertIsNone(s)

    def test_all_possible_secrets_n4_recoverable_from_their_orthogonal_complement(self):
        # For every nonzero s in {0,1}^4, construct all vectors orthogonal
        # to s, and confirm recover_secret_gf2 reconstructs s from n-1=3
        # independent ones among them.
        n = 4
        for s_int in range(1, 2 ** n):
            s_true = format(s_int, f"0{n}b")
            s_bits = [int(c) for c in s_true]
            orthogonal = []
            for v_int in range(1, 2 ** n):
                v_bits = [int(c) for c in format(v_int, f"0{n}b")]
                dot = sum(a * b for a, b in zip(v_bits, s_bits)) % 2
                if dot == 0:
                    orthogonal.append(format(v_int, f"0{n}b"))
            recovered = recover_secret_gf2(orthogonal, n)
            self.assertEqual(recovered, s_true, f"failed for s={s_true}")


if __name__ == "__main__":
    unittest.main()
