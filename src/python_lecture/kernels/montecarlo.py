"""
Четыре варианта оценки π методом Монте-Карло.

Точки равномерно бросаются в квадрат [0, 1]². Доля попаданий в четверть круга
радиуса 1 приближает π/4, поэтому π ≈ 4 · попаданий / N.
"""

# from __future__ import annotations

import math
import random

import numpy as np

PI = math.pi


def tolerance(n: int, sigmas: float = 5.0) -> float:
    """Допустимое отклонение оценки от π: sigmas стандартных ошибок."""
    p = PI / 4
    std = 4 * math.sqrt(p * (1 - p) / n)
    return sigmas * std


def pi_naive(n: int, seed: int = 42) -> float:
    """Явный цикл: на каждой итерации Python-level операции."""
    random_ = random.Random(seed).random
    inside = 0
    for _ in range(n):
        x = random_()
        y = random_()
        if x * x + y * y <= 1.0:
            inside += 1
    return 4.0 * inside / n


def pi_sum(n: int, seed: int = 42) -> float:
    """Генератор и встроенный sum: без явного счётчика и ветвления."""
    random_ = random.Random(seed).random
    inside = sum(random_() ** 2 + random_() ** 2 <= 1.0 for _ in range(n))
    return 4.0 * inside / n


def pi_numpy(n: int, seed: int = 42) -> float:
    """Всё в одном массиве: быстро, но память растёт линейно от N."""
    rng = np.random.default_rng(seed)
    x = rng.random(n)
    y = rng.random(n)
    inside = int(np.count_nonzero(x * x + y * y <= 1.0))
    return float(4.0 * inside / n)


def pi_numpy_chunked(n: int, seed: int = 42, chunk: int = 1_000_000) -> float:
    """Те же вычисления по кускам фиксированного размера: память ограничена chunk."""
    rng = np.random.default_rng(seed)
    inside = 0
    done = 0
    while done < n:
        m = min(chunk, n - done)
        x = rng.random(m)
        y = rng.random(m)
        inside += int(np.count_nonzero(x * x + y * y <= 1.0))
        done += m
    return float(4.0 * inside / n)
