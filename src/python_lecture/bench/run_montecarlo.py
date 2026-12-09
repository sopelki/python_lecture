"""
Замеры Монте-Карло.

uv run python -m python_lecture.bench.run_montecarlo

Результат: results/montecarlo_<дата>.json
"""
from __future__ import annotations

import math

from python_lecture.bench.harness import measure, save
from python_lecture.kernels.montecarlo import (
    pi_naive,
    pi_numpy,
    pi_numpy_chunked,
    pi_sum,
    tolerance,
)

VARIANTS = {
    "naive": pi_naive,
    "sum": pi_sum,
    "numpy": pi_numpy,
    "numpy_chunked": pi_numpy_chunked,
}
SIZES = [10 ** 6, 10 ** 7, 10 ** 8]


def run_one(name: str, fn, n: int) -> dict:
    repeat = 3 if n <= 10 ** 7 else 1
    warmup = 1 if n <= 10 ** 6 else 0
    try:
        stats, est = measure(fn, n, repeat=repeat, warmup=warmup)
    except MemoryError:
        # Падение по памяти тоже результат, записываем его в JSON, а не прерываем прогон
        return {"variant": name, "n": n, "status": "MemoryError"}

    err = float(abs(est - math.pi))
    tol = float(tolerance(n))
    return {
        "variant": name,
        "n": n,
        "status": "ok",
        "median": float(stats["median"]),
        "min": float(stats["min"]),
        "stdev": float(stats["stdev"]),
        "pi": float(est),
        "abs_error": err,
        "tolerance": tol,
        "correct": bool(err < tol),
    }


def main() -> None:
    rows = []
    for n in SIZES:
        for name, fn in VARIANTS.items():
            print(f"{name:14} N={n:>12,} ...", end=" ", flush=True)
            row = run_one(name, fn, n)
            rows.append(row)
            if row["status"] == "ok":
                print(
                    f"{row['median']:.3f} с, pi={row['pi']:.5f}, correct="
                    f"{row['correct']}",
                )
            else:
                print(row["status"])

    path = save("montecarlo", {"rows": rows})
    print(f"\nСохранено: {path}")


if __name__ == "__main__":
    main()
