"""
Замеры подсчёта простых чисел. Запускать заранее на ноутбуке:

    uv run python -m python_lecture.bench.run_primes

Результат: results/primes_<дата>.json
Ориентировочно 3–6 минут: основная часть времени уходит на trial_python при N = 10⁷.
"""
from __future__ import annotations

import numba

from python_lecture.bench.harness import measure, measure_first_call, save
from python_lecture.kernels import primes as P

VARIANTS = {
    "trial_python": P.count_trial,
    "trial_numba": P.count_trial_nb,
    "sieve_python": P.count_sieve,
    "sieve_numba": P.count_sieve_nb,
}
SIZES = {
    "trial_python": [10 ** 5, 10 ** 6, 10 ** 7],
    "trial_numba": [10 ** 5, 10 ** 6, 10 ** 7],
    "sieve_python": [10 ** 6, 10 ** 7, 10 ** 8],
    "sieve_numba": [10 ** 6, 10 ** 7, 10 ** 8],
}
NUMBA_VARIANTS = {"trial_numba", "sieve_numba"}


def selfcheck() -> None:
    """Перед замерами: все реализации совпадают с эталоном на малых N."""
    for name, fn in VARIANTS.items():
        for n, expected in P.PI_REFERENCE.items():
            if n > 10 ** 5:
                continue
            got = fn(n)
            if got != expected:
                raise AssertionError(f"{name}: π({n}) = {got}, ожидалось {expected}")
    print("selfcheck: все реализации совпадают с эталоном")


def compile_time(name: str) -> float:
    """Стоимость компиляции: свежий диспетчер без дискового кеша, первый вызов."""
    base = VARIANTS[name].py_func
    seconds, _ = measure_first_call(numba.njit(base), 1000)
    return seconds


def run_one(name: str, fn, n: int) -> dict:
    repeat = 3 if n <= 10 ** 6 else 1
    if name in NUMBA_VARIANTS:
        fn(100)  # подогрев: загрузка из кеша или компиляция до замера
    stats, count = measure(fn, n, repeat=repeat, warmup=0)
    expected = P.PI_REFERENCE[n]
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
    selfcheck()
    compile_s = {name: compile_time(name) for name in NUMBA_VARIANTS}

    rows = []
    for name, sizes in SIZES.items():
        fn = VARIANTS[name]
        for n in sizes:
            print(f"{name:14} N={n:>11,} ...", end=" ", flush=True)
            row = run_one(name, fn, n)
            rows.append(row)
            print(f"{row['median']:.3f} с, π={row['count']}, correct={row['correct']}")

    path = save("primes", {"rows": rows, "compile_s": compile_s})
    print(f"\nСохранено: {path}")


if __name__ == "__main__":
    main()
