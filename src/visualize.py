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


def visualize_constraint_subspace(s: str, shots: int = 2048,
                                   filename: str = "constraint_subspace.png") -> str:
    """Show, for every one of the 2^n possible n-bit measurement outcomes
    y, (a) whether it is theoretically allowed (y . s = 0 mod 2) and (b)
    its actual measured frequency from running the real circuit - so the
    plot makes visible not just the outcomes that do get measured (as
    visualize_measurements already shows) but also the outcomes that are
    theoretically forbidden and therefore never measured at all.

    Reuses build_simon_circuit (the same oracle + circuit as everywhere
    else in this project) and reverses Qiskit's native bitstring ordering
    to this project's index-i-means-qubit-i convention (see the comment
    in src/simon.py), so the measured y's can be compared directly
    against s using the same bit convention y . s uses elsewhere.
    """
    n = len(s)
    s_bits = [int(c) for c in s]

    all_y = [format(i, f"0{n}b") for i in range(2 ** n)]

    def dot_mod2(y: str) -> int:
        return sum(int(y[i]) & s_bits[i] for i in range(n)) % 2

    allowed = {y: dot_mod2(y) == 0 for y in all_y}

    qc = build_simon_circuit(s)
    simulator = AerSimulator()
    result = simulator.run(transpile(qc, simulator), shots=shots).result()
    counts = result.get_counts()
    counts_proj = {k[::-1]: v for k, v in counts.items()}
    total = sum(counts_proj.values())

    freqs = [counts_proj.get(y, 0) / total for y in all_y]
    colors = ["#2ca02c" if allowed[y] else "#d62728" for y in all_y]

    out_dir = _output_dir()
    path = os.path.join(out_dir, filename)
    fig, ax = plt.subplots(figsize=(12, 6))
    bars = ax.bar(all_y, freqs, color=colors, edgecolor="black")
    for bar, freq in zip(bars, freqs):
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.005,
                 f"{freq:.3f}", ha="center", va="bottom", fontsize=9)

    n_allowed = sum(1 for y in all_y if allowed[y])
    expected = 1.0 / n_allowed
    expected_line = ax.axhline(expected, color="gray", linestyle="--", linewidth=1)

    ax.set_xlabel("Measured bitstring y (all $2^n$ possibilities)")
    ax.set_ylabel("Measured frequency")
    ax.set_title(f"Constraint subspace for s={s}: theory vs. {total} actual measurements")

    allowed_patch = plt.Rectangle((0, 0), 1, 1, color="#2ca02c",
                                   label="y . s = 0 (mod 2) - theoretically allowed")
    forbidden_patch = plt.Rectangle((0, 0), 1, 1, color="#d62728",
                                     label="y . s = 1 (mod 2) - theoretically forbidden")
    expected_line.set_label(f"theoretical frequency if allowed = {expected:.3f}")
    ax.legend(handles=[allowed_patch, forbidden_patch, expected_line], loc="upper right")

    plt.tight_layout()
    plt.savefig(path, dpi=200, bbox_inches="tight")
    plt.close()
    print(f"Constraint subspace plot saved to: {path}")
    return path


if __name__ == "__main__":
    s = "101"
    visualize_circuit(s)
    visualize_measurements(s)
    visualize_constraint_subspace(s)
