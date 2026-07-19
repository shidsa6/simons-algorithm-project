"""Entry point: run Simon's algorithm end-to-end on a chosen (or random)
hidden string and print the recovered secret, the number of quantum
circuit executions used, and whether it matches the true secret.
"""

import random
import sys

from src.simon import run_simon_algorithm


def main():
    n = 4
    if len(sys.argv) > 1:
        s_true = sys.argv[1]
        n = len(s_true)
        if not all(c in "01" for c in s_true):
            raise ValueError("secret string must be binary, e.g. 1011")
    else:
        s_true = format(random.randint(0, 2 ** n - 1), f"0{n}b")

    print(f"Hidden secret (used only to build the oracle): s = {s_true}")
    result = run_simon_algorithm(s_true, shots_per_round=256, max_rounds=20)

    print(f"\nQuantum circuit executions used: {result['rounds_used']} "
          f"({result['total_shots']} total shots)")
    print(f"Distinct measurement outcomes collected: {len(set(result['measurements']))}")
    print(f"Recovered secret: {result['recovered']}")
    print(f"Correct: {result['correct']}")


if __name__ == "__main__":
    main()
