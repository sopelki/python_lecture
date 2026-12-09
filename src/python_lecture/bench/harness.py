"""Общая обвязка для замеров: прогрев, медиана, сохранение результатов."""

# from __future__ import annotations

import json
import os
import platform
import statistics
import time
from datetime import datetime
from pathlib import Path

from python_lecture.env_check import cpu_model

ROOT = Path(__file__).resolve().parents[3]
RESULTS = ROOT / "results"


def machine_info() -> dict:
    return {
        "python": platform.python_version(),
        "implementation": platform.python_implementation(),
        "os": platform.platform(),
        "cpu": cpu_model(),
        "cpus": os.cpu_count(),
    }


def measure(fn, *args, repeat: int = 5, warmup: int = 1):
    """
    Прогрев, затем `repeat` замеров. Возвращает (статистика, результат последнего
    вызова).

    Для тяжёлых функций поставить warmup=0 и repeat=1-3.
    """
    for _ in range(warmup):
        fn(*args)

    times = []
    result = None
    for _ in range(repeat):
        t0 = time.perf_counter()
        result = fn(*args)
        times.append(time.perf_counter() - t0)

    stats = {
        "median": statistics.median(times),
        "min": min(times),
        "stdev": statistics.stdev(times) if len(times) > 1 else 0.0,
        "runs": times,
    }
    return stats, result


def measure_first_call(fn, *args):
    """Время первого вызова. Для Numba и Cython показывает стоимость компиляции."""
    t0 = time.perf_counter()
    result = fn(*args)
    return time.perf_counter() - t0, result


def save(name: str, payload: dict) -> Path:
    """Сохраняет результат в results/<name>_<дата>.json вместе с описанием машины."""
    RESULTS.mkdir(exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    path = RESULTS / f"{name}_{stamp}.json"
    data = {"timestamp": stamp, "machine": machine_info(), **payload}
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2, default=_json_default),
        encoding="utf-8",
    )
    return path


def load_latest(name: str) -> dict:
    """
    Последний сохранённый результат с префиксом name.

    В имени файла стоит дата в формате YYYYMMDD_HHMMSS, поэтому сортировка по имени
    совпадает с сортировкой по времени.
    """
    files = sorted(RESULTS.glob(f"{name}_*.json"))
    if not files:
        raise FileNotFoundError(
            f"нет {name}_*.json в {RESULTS}, сначала запустите бенчмарк",
        )
    return json.loads(files[-1].read_text(encoding="utf-8"))


def _json_default(obj):
    """NumPy-скаляры и массивы превращаем в встроенные типы Python."""
    if hasattr(obj, "item"):  # numpy.generic, numpy.bool_, numpy.float64 и т.п.
        return obj.item()
    if hasattr(obj, "tolist"):  # numpy.ndarray
        return obj.tolist()
    raise TypeError(f"Object of type {type(obj).__name__} is not JSON serializable")
