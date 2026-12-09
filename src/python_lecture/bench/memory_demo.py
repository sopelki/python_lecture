"""
Демонстрация MemoryError: вариант запускается с ограничением памяти.

Ограничение RLIMIT_AS делает падение воспроизводимым. Без него Linux может
выделить память «в кредит», и тогда процесс убьёт OOM-killer, а не MemoryError.

uv run python -m python_lecture.bench.memory_demo --variant numpy --n 10000000
uv run python -m python_lecture.bench.memory_demo --variant numpy --n 100000000
uv run python -m python_lecture.bench.memory_demo --variant chunked --n 1000000000
"""

# from __future__ import annotations

import argparse
import resource
import time
from pathlib import Path

from python_lecture.bench.harness import save
from python_lecture.kernels.montecarlo import pi_numpy, pi_numpy_chunked

VARIANTS = {"numpy": pi_numpy, "chunked": pi_numpy_chunked}


def vm_size() -> int:
    """Текущий размер виртуального адресного пространства в байтах."""
    for line in Path("/proc/self/status").read_text().splitlines():
        if line.startswith("VmSize:"):
            return int(line.split()[1]) * 1024
    raise RuntimeError("нет VmSize в /proc/self/status")


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--variant", choices=sorted(VARIANTS), required=True)
    parser.add_argument("--n", type=int, required=True)
    parser.add_argument("--limit-gb", type=float, default=4.0)
    args = parser.parse_args()

    # Лимит считаем от уже занятой памяти, чтобы импорт numpy не съедал бюджет
    limit = vm_size() + int(args.limit_gb * 1024 ** 3)
    resource.setrlimit(resource.RLIMIT_AS, (limit, limit))

    fn = VARIANTS[args.variant]
    t0 = time.perf_counter()
    try:
        pi_value = fn(args.n)
        status = "ok"
    except MemoryError:
        pi_value = None
        status = "MemoryError"
    elapsed = time.perf_counter() - t0

    print(
        f"{args.variant}, N={args.n:,}, лимит {args.limit_gb} ГБ: {status} за "
        f"{elapsed:.2f} с",
    )
    save(
        f"memory_{args.variant}",
        {
            "variant": args.variant,
            "n": args.n,
            "limit_gb": args.limit_gb,
            "status": status,
            "pi": pi_value,
            "elapsed": elapsed,
        },
    )


if __name__ == "__main__":
    main()
