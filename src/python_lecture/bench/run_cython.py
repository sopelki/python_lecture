"""
Замеры Cython-версий пробного деления. Запускать заранее на ноутбуке:

    make cython
    uv run python -m python_lecture.bench.run_cython

Результат: results/cython_<дата>.json
База для ускорения (CPython, Numba) берётся из results/primes_*.json,
поэтому здесь её не перемеряем.
"""
from __future__ import annotations

import importlib

from python_lecture.bench.harness import measure, save
from python_lecture.kernels.primes import PI_REFERENCE

MODULES = {
    "cy_plain": "python_lecture.kernels.primes_cy_plain",
    "cy_typed": "python_lecture.kernels.primes_cy_typed",
}
SIZES = [10**5, 10**6, 10**7]


def load_kernels() -> dict:
    kernels = {}
    for name, module in MODULES.items():
        try:
            kernels[name] = importlib.import_module(module).count_trial
        except ImportError as exc:
            raise SystemExit(f"{module} не собран ({exc}). Выполните: make cython") from exc
    return kernels


def selfcheck(kernels: dict) -> None:
    for name, fn in kernels.items():
        for n, expected in PI_REFERENCE.items():
            if n > 10**5:
                continue
            got = fn(n)
            if got != expected:
                raise AssertionError(f"{name}: π({n}) = {got}, ожидалось {expected}")
    print("selfcheck: Cython-версии совпадают с эталоном")


def run_one(name: str, fn, n: int) -> dict:
    repeat = 3 if n <= 10**6 else 1
    stats, count = measure(fn, n, repeat=repeat, warmup=1 if n <= 10**5 else 0)
    expected = PI_REFERENCE[n]
    return {
        "variant": name,
        "n": n,
        "status": "ok",
        "median": float(stats["median"]),
        "min": float(stats["min"]),
        "stdev": float(stats["stdev"]),
        "count": int(count),
        "expected": expected,
        "correct": int(count) == expected,
    }


def main() -> None:
    kernels = load_kernels()
    selfcheck(kernels)

    rows = []
    for name, fn in kernels.items():
        for n in SIZES:
            print(f"{name:10} N={n:>11,} ...", end=" ", flush=True)
            row = run_one(name, fn, n)
            rows.append(row)
            print(f"{row['median']:.3f} с, π={row['count']}, correct={row['correct']}")

    path = save("cython", {"rows": rows})
    print(f"\nСохранено: {path}")


if __name__ == "__main__":
    main()