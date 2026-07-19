"""Simon's algorithm: end-to-end quantum period finding + classical
post-processing to recover the hidden string s of an oracle satisfying
f(x) = f(x XOR s).
"""

from qiskit import QuantumCircuit, transpile
from qiskit_aer import AerSimulator

from src.oracle import simon_oracle, classical_f
from src.linalg_gf2 import recover_secret_gf2


def build_simon_circuit(s: str) -> QuantumCircuit:
    """Full Simon's algorithm circuit for a given (secret, only used to
    build the oracle - the classical post-processing never looks at s
    directly) hidden string.

    H^n on the input register -> oracle -> H^n on the input register ->
    measure the input register. Standard construction (Nielsen & Chuang
    Sec. 3.4.1): each measurement outcome y is guaranteed to satisfy
    y . s = 0 (mod 2), and is otherwise uniformly distributed over that
    (n-1)-dimensional subspace, which is exactly what recover_secret_gf2
    needs.
    """
    n = len(s)
    qc = QuantumCircuit(2 * n, n)
    qc.h(range(n))
    qc.append(simon_oracle(s).to_gate(label="Oracle"), range(2 * n))
    qc.h(range(n))
    qc.measure(range(n), range(n))
    return qc


def run_simon_algorithm(s_true: str, shots_per_round: int = 256, max_rounds: int = 20,
                         verbose: bool = False) -> dict:
    """Run Simon's algorithm against an oracle built for secret s_true, and
    attempt to recover it using ONLY the quantum measurement outcomes plus
    two classical oracle queries for the final verification step (f(0)
    and f(candidate)) - never by reading s_true directly, matching how a
    real black-box implementation would have to work.

    Returns a dict with the recovered secret, whether it matched s_true,
    how many circuit executions were used, and the raw measurements
    collected (for inspection/plotting).
    """
    n = len(s_true)
    qc = build_simon_circuit(s_true)
    simulator = AerSimulator()
    transpiled = transpile(qc, simulator)

    all_measurements = []
    candidate = None
    rounds_used = 0

    for round_idx in range(max_rounds):
        rounds_used += 1
        result = simulator.run(transpiled, shots=shots_per_round).result()
        counts = result.get_counts()
        # Qiskit reports classical-register bitstrings with clbit (n-1) as
        # the LEFTMOST character and clbit 0 as the RIGHTMOST - the
        # opposite of this module's convention (see oracle.py docstring)
        # where string index i always means qubit/clbit i. Reverse here so
        # every downstream consumer (recover_secret_gf2, the y.s=0 check
        # in tests, classical_f) can consistently treat index i as bit i.
        all_measurements.extend(bitstring[::-1] for bitstring in counts.keys())

        candidate = recover_secret_gf2(all_measurements, n)
        if candidate is not None:
            break

    if candidate is None:
        return {
            "recovered": None,
            "correct": False,
            "rounds_used": rounds_used,
            "total_shots": rounds_used * shots_per_round,
            "measurements": all_measurements,
            "reason": "failed to collect n-1 linearly independent nonzero "
                      "measurements within max_rounds",
        }

    # Classical verification step, exactly as a real black-box run would
    # need to do: query f(0) and f(candidate). If they're equal, candidate
    # is confirmed as the true nonzero secret. If not, the measurements
    # were (as expected for a genuinely s=0 oracle) just noise spanning
    # the full space, and the correct conclusion is s = 0^n.
    f0 = classical_f(s_true, "0" * n)
    f_candidate = classical_f(s_true, candidate)
    if f0 == f_candidate and candidate != "0" * n:
        recovered = candidate
    else:
        recovered = "0" * n

    return {
        "recovered": recovered,
        "correct": recovered == s_true,
        "rounds_used": rounds_used,
        "total_shots": rounds_used * shots_per_round,
        "measurements": all_measurements,
        "candidate_before_verification": candidate,
    }
