# cython: language_level=3
"""Пробное деление: тот же код, что count_trial, без C-типов.

Каждая операция остаётся вызовом Python API, поэтому выигрыш небольшой.
"""


def count_trial(n):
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