import os
import sys

import matplotlib
matplotlib.use("Agg")  # non-interactive backend, safe for headless runs
import matplotlib.pyplot as plt
from qiskit.visualization import plot_histogram
from qiskit import transpile
from qiskit_aer import AerSimulator

# Allow running this file directly as `python src/visualize.py`, not just
# as `python -m src.visualize`, by ensuring the project root is on the path.
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.simon import build_simon_circuit


def _output_dir() -> str:
    d = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "examples")
    os.makedirs(d, exist_ok=True)
    return d


def visualize_circuit(s: str, filename: str = "simon_circuit.png") -> str:
    """Save a labeled diagram of the full Simon's algorithm circuit for
    hidden string s (Hadamards, oracle, Hadamards, measurement)."""
    qc = build_simon_circuit(s)
    out_dir = _output_dir()
    path = os.path.join(out_dir, filename)
    qc.draw(
        output="mpl",
        filename=path,
        style={"backgroundcolor": "#FFFFFF", "fontsize": 12},
        plot_barriers=True,
    )
    print(f"Circuit saved to: {path}")
    return path


def visualize_measurements(s: str, shots: int = 2048, filename: str = "simon_histogram.png") -> str:
    """Run the circuit and plot the measurement distribution. For a
    correctly-wired circuit, every bar should sit at a bitstring y with
    y . s = 0 (mod 2); the distribution should be close to uniform over
    that (n-1)-dimensional subspace (2^(n-1) distinct bars, each near
    1/2^(n-1) probability) - or, for s = 0^n, close to uniform over all
    2^n bitstrings.
    """
    qc = build_simon_circuit(s)
    simulator = AerSimulator()
    result = simulator.run(transpile(qc, simulator), shots=shots).result()
    counts = result.get_counts()
    # Note: these bar labels are Qiskit's native bitstring ordering (clbit
    # n-1 leftmost), NOT reversed to this project's index-i-means-qubit-i
    # convention used internally by simon.py/recover_secret_gf2. That's
    # fine for a plot label - it's just a different, equally valid way to
    # write down the same set of measured basis states - but don't compare
    # these labels against `s` directly without accounting for that.

    out_dir = _output_dir()
    path = os.path.join(out_dir, filename)
    plot_histogram(
        counts,
        title=f"Simon's Algorithm Measurement Outcomes (s={s})",
        bar_labels=True,
        figsize=(12, 6),
    )
    plt.tight_layout()
    plt.savefig(path, dpi=200, bbox_inches="tight")
    plt.close()
    print(f"Histogram saved to: {path}")
    return path


if __name__ == "__main__":
    s = "101"
    visualize_circuit(s)
    visualize_measurements(s)
