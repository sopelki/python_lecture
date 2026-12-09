import importlib.metadata as md
import os
import platform
import sys
from pathlib import Path


def cpu_model() -> str:
    try:
        for line in Path("/proc/cpuinfo").read_text().splitlines():
            if line.startswith("model name"):
                return line.split(":", 1)[1].strip()
    except OSError:
        pass
    return platform.processor() or "unknown"


def governor() -> str:
    p = Path("/sys/devices/system/cpu/cpu0/cpufreq/scaling_governor")
    return p.read_text().strip() if p.exists() else "unknown"


def pkg_version(name: str) -> str:
    try:
        return md.version(name)
    except md.PackageNotFoundError:
        return "not installed"


def numba_smoke_test() -> str:
    try:
        import numba

        @numba.njit
        def inc(x):
            return x + 1

        return "ok" if inc(1) == 2 else "wrong result"
    except Exception as exc:  # noqa: BLE001
        return f"FAIL: {exc}"


if __name__ == "__main__":
    print(
        f"Python:    {platform.python_version()} ({platform.python_implementation()})",
    )
    print(f"Executable:{sys.executable}")
    print(f"OS:        {platform.platform()}")
    print(f"CPU:       {cpu_model()} (логических ядер: {os.cpu_count()})")
    print(f"Governor:  {governor()}")
    for name in ["numpy", "numba", "llvmlite", "cython"]:
        print(f"{name:10} {pkg_version(name)}")
    print(f"Numba JIT: {numba_smoke_test()}")
