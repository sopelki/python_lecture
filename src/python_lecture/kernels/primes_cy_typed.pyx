# cython: language_level=3
# cython: cdivision=True
"""Пробное деление с C-типами: счётчики и индексы 64-битные, без объектов Python."""


def count_trial(long long n):
    cdef long long count = 0
    cdef long long k, d
    cdef bint is_prime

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