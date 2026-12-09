"""
Подсчёт простых чисел до N: π(N).

Два алгоритма, у каждого чистая Python-версия и Numba-версия:
- пробное деление: count_trial / count_trial_nb (код совпадает, добавлен декоратор);
- решето Эратосфена: count_sieve / count_sieve_nb (переписано, см. комментарий ниже).
"""
from __future__ import annotations

from math import isqrt

import numba
import numpy as np

# Эталон π(N). Значения известны из литературы и совпадают с OEIS A006880.
PI_REFERENCE = {
    10: 4,
    100: 25,
    1_000: 168,
    10 ** 5: 9_592,
    10 ** 6: 78_498,
    10 ** 7: 664_579,
    10 ** 8: 5_761_455,
}


def count_trial(n: int) -> int:
    """Пробное деление: для каждого k перебираем делители до √k."""
    count = 0
    for k in range(2, n + 1):
        is_prime = True
        d = 2
        while d * d <= k:
            if k % d == 0:
                is_prime = False
                break
            d += 1
        if is_prime:
            count += 1
    return count


# Тот же код, скомпилированный Numba. Тип n выводится из аргумента (int64).
count_trial_nb = numba.njit(cache=True)(count_trial)


def count_sieve(n: int) -> int:
    """Решето Эратосфена на bytearray: вычёркиваем составные срезами."""
    if n < 2:
        return 0
    sieve = bytearray([1]) * (n + 1)
    sieve[0] = sieve[1] = 0
    for i in range(2, isqrt(n) + 1):
        if sieve[i]:
            sieve[i * i:: i] = bytes(len(range(i * i, n + 1, i)))
    return sieve.count(1)


# Numba не поддерживает bytearray и срезы байтов в nopython-режиме,
# поэтому решето переписано на np.ndarray. Логика та же.
@numba.njit(cache=True)
def count_sieve_nb(n):
    if n < 2:
        return 0
    is_prime = np.ones(n + 1, dtype=np.bool_)
    is_prime[0] = False
    is_prime[1] = False
    i = 2
    while i * i <= n:
        if is_prime[i]:
            for j in range(i * i, n + 1, i):
                is_prime[j] = False
        i += 1
    count = 0
    for k in range(n + 1):
        if is_prime[k]:
            count += 1
    return count
