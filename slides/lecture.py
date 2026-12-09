# ---
# jupyter:
#   jupytext:
#     text_representation:
#       extension: .py
#       format_name: percent
#   kernelspec:
#     display_name: Python 3.13 (lecture)
#     language: python
#     name: lecture-py313
# ---

# %% slideshow={"slide_type": "skip"} jupyter={"source_hidden": true}
from IPython.display import HTML, display

display(
    HTML(
        """
        <style id="lecture-fonts">
          body {
            --jp-content-font-family: "Noto Sans", sans-serif;
            --jp-ui-font-family: "Noto Sans", sans-serif;
            --jp-code-font-family: "JetBrains Mono", monospace;
          }
          .jp-RenderedMarkdown, .jp-RenderedMarkdown p, .jp-RenderedMarkdown li,
          .jp-RenderedMarkdown h1, .jp-RenderedMarkdown h2, .jp-RenderedMarkdown h3,
          .reveal, .reveal p, .reveal li, .reveal h1, .reveal h2, .reveal h3 {
            font-family: "Noto Sans", sans-serif !important;
          }
          .jp-RenderedMarkdown code, .jp-RenderedMarkdown pre,
          .jp-InputArea .cm-editor, .jp-InputArea .cm-editor *,
          .jp-OutputArea-output pre, .reveal code, .reveal pre {
            font-family: "JetBrains Mono", monospace !important;
          }
        </style>
        """,
    ),
)

# %% [markdown] slideshow={"slide_type": "slide"}
# # Ускоряем Python
# ## От цикла до компиляции

# %% [markdown] slideshow={"slide_type": "slide"}
# ## План лекции
# 1. Почему Python медленный
# 2. Монте-Карло: от цикла до NumPy и чанков
# 3. Простые числа и Numba
# 4. Cython
# 5. Mojo
# 6. Итоги

# %% [markdown] slideshow={"slide_type": "slide"}
# ## Стенд
# - CPython 3.13, AMD Ryzen 7 5800X3D, Linux
# - governor `performance`
# - медиана нескольких прогонов, тяжёлые замеры выполнены заранее

# %% slideshow={"slide_type": "fragment"}
from python_lecture.bench.harness import machine_info

machine_info()

# %% [markdown] slideshow={"slide_type": "slide"}
# ## Почему Python медленный
# Три причины, которые видны в любой операции:
# 1. **Интерпретация**: каждая инструкция проходит через цикл интерпретатора
# 2. **Всё объект**: число — это структура в куче, а не машинное слово
# 3. **Динамическая типизация**: типы проверяются во время выполнения

# %% [markdown] slideshow={"slide_type": "slide"}
# ## Один `+` — это несколько шагов
# Посмотрим байт-код функции из двух аргументов:

# %% slideshow={"slide_type": "fragment"}
import dis


def add(a, b):
    return a + b


dis.dis(add)

# %% [markdown] slideshow={"slide_type": "fragment"}
# Загрузить `a`, загрузить `b`, выполнить сложение, вернуть результат.
# Сложение — не «одна инструкция процессора»: внутри проверяются типы операндов,
# и для `int` вызывается отдельная функция.

# %% [markdown] slideshow={"slide_type": "slide"}
# ## Всё объект
# Число в Python — это объект с заголовком, счётчиком ссылок и значением.
# Сравним список и массив из одного миллиона целых:

# %% slideshow={"slide_type": "fragment"}
import array
import sys

n = 10 ** 6
lst = list(range(n))
arr = array.array("q", range(n))

ptrs_mb = sys.getsizeof(lst) / 1e6
objs_mb = sum(sys.getsizeof(x) for x in lst) / 1e6
arr_mb = sys.getsizeof(arr) / 1e6

print(
    f"list:  указатели {ptrs_mb:.1f} МБ + сами int {objs_mb:.1f} МБ = "
    f"{ptrs_mb + objs_mb:.1f} МБ",
)
print(f"array: {arr_mb:.1f} МБ")

# %% [markdown] slideshow={"slide_type": "fragment"}
# Каждый элемент списка — отдельный объект в куче. Цикл по списку — это
# разыменование указателя и проверка типа на каждой итерации.

# %% [markdown] slideshow={"slide_type": "slide"}
# ## Динамическая типизация
# Тип привязан к значению, а не к имени:

# %% slideshow={"slide_type": "fragment"}
x = 1
print(type(x).__name__)
x = "строка"
print(type(x).__name__)
x = 1.5
print(type(x).__name__)

# %% [markdown] slideshow={"slide_type": "fragment"}
# Компилятору не на что опереться: в `a + b` тип `a` заранее неизвестен.
# Поэтому операция выбирается на каждом шаге, во время выполнения.

# %% [markdown] slideshow={"slide_type": "slide"}
# ## Что уже делают современные версии
# - **Python 3.11+**: адаптивный интерпретатор специализирует часто выполняемый
#   байт-код, если типы стабильны. Это ускорение, но не компиляция в машинный код.
# - **Python 3.13**: экспериментальный JIT, по умолчанию выключен.
#
# Эти изменения сокращают разрыв, но не отменяют перечисленное выше.
# Дальше посмотрим, что дают сторонние инструменты.

# %% [markdown] slideshow={"slide_type": "notes"}
# Честно сказать, что 3.11 уже ускорил цикл, и это не повод отказаться от тезиса.
# Цифры из блока Монте-Карло замерены на 3.13, сравнивать с 3.11 не будем.

# %% [markdown] slideshow={"slide_type": "slide"}
# ## Задача: оценить π
# Бросаем точки в квадрат $[0,1]^2$. Доля попаданий в четверть круга радиуса 1 ≈
# $\pi/4$.
#
# $$\pi \approx \frac{4 \cdot \text{попаданий}}{N}$$

# %% [markdown] slideshow={"slide_type": "slide"}
# ## Точность и количество точек
# Ошибка убывает как $1/\sqrt{N}$.
# Чтобы уменьшить её в 10 раз, нужно в 100 раз больше точек.

# %% [markdown] slideshow={"slide_type": "notes"}
# Отсюда вывод: N приходится брать большим, поэтому скорость цикла важна.

# %% [markdown] slideshow={"slide_type": "slide"}
# ## Результаты замеров
# Замерено заранее.

# %% slideshow={"slide_type": "fragment"}
from python_lecture.bench.harness import load_latest

data = load_latest("montecarlo")
print(f"{'вариант':<15}{'N':>12}{'медиана, с':>12}{'статус':>14}")
for r in data["rows"]:
    t = f"{r['median']:.3f}" if r["status"] == "ok" else "—"
    print(f"{r['variant']:<15}{r['n']:>12,}{t:>12}{r['status']:>14}")

# %% [markdown] slideshow={"slide_type": "slide"}
# ## Что получилось при N = 10⁸
# - наивный цикл: 8.2 с
# - `sum` с генератором: 12.6 с. **Медленнее цикла**: выразительный код не ускоряет
# - NumPy: 1.6 с, ×5 к циклу
# - NumPy по чанкам: 0.45 с, ×18 к циклу

# %% [markdown] slideshow={"slide_type": "fragment"}
# Чанки помогают не только памяти: массивы по 8 МБ помещаются в кеш процессора.

# %% [markdown] slideshow={"slide_type": "slide"}
# ## Почему NumPy падает
# Пик памяти `pi_numpy` ≈ 32 байта на точку: четыре массива `float64` (`x`, `y`,
# `x*x`, `y*y`).
# При $N = 10^8$ это ≈ 3.2 ГБ, при $N = 2 \cdot 10^8$ ≈ 6.4 ГБ.

# %% [markdown] slideshow={"slide_type": "fragment"}
# Вариант `chunked` держит куски по $10^6$ точек, около 32 МБ, и память не зависит от
# $N$.

# %% slideshow={"slide_type": "fragment"}
import json

from python_lecture.bench.harness import RESULTS

runs = [json.loads(p.read_text(encoding="utf-8")) for p in
    sorted(RESULTS.glob("memory_*.json"))]

print(f"{'вариант':<9}{'N':>13}{'лимит, ГБ':>11}{'статус':>14}{'время, с':>10}")
for r in runs:
    t = f"{r['elapsed']:.2f}" if r["status"] == "ok" else "—"
    print(f"{r['variant']:<9}{r['n']:>13,}{r['limit_gb']:>11}{r['status']:>14}{t:>10}")

# %% [markdown] slideshow={"slide_type": "notes"}
# Если в таблице нет строки numpy с N = 2·10⁸, запустите memory_demo заранее.
# Без неё история падения показана не полностью.

# %% [markdown] slideshow={"slide_type": "slide"}
# ## Простые числа и Numba
# Задача: посчитать $\pi(N)$, количество простых чисел не больше $N$.
#
# Решаем её двумя алгоритмами и двумя способами исполнения.
# Сравниваем так, чтобы было видно, что дало ускорение.

# %% [markdown] slideshow={"slide_type": "fragment"}
# Эталон для проверки: $\pi(10^6) = 78\,498$, $\pi(10^7) = 664\,579$, $\pi(10^8) =
# 5\,761\,455$.
# Быстрая неправильная реализация в таблицу не попадает.

# %% [markdown] slideshow={"slide_type": "slide"}
# ## Пробное деление
# Для каждого $k$ перебираем делители до $\sqrt{k}$. Два вложенных цикла.

# %% slideshow={"slide_type": "fragment"}
import inspect

from python_lecture.kernels import primes as P

print(inspect.getsource(P.count_trial))

# %% [markdown] slideshow={"slide_type": "notes"}
# Для простых $k$ перебор идёт до $\sqrt{k}$. В сумме получается порядка $N^{3/2} /
# \ln N$.
# Поэтому при росте N в 10 раз время растёт примерно в 28–30 раз.

# %% [markdown] slideshow={"slide_type": "slide"}
# ## Пробное деление: Python и Numba
# Замерено заранее.

# %% slideshow={"slide_type": "fragment"}
data = load_latest("primes")


def print_table(rows, variants=None):
    base = {r["n"]: r["median"] for r in rows if r["variant"] == "trial_python"}
    print(f"{'вариант':<14}{'N':>12}{'медиана, с':>12}{'ускорение':>12}{'верно':>8}")
    for r in rows:
        if variants and r["variant"] not in variants:
            continue
        speedup = f"×{base[r['n']] / r['median']:.0f}" if r["n"] in base else "—"
        print(
            f"{r['variant']:<14}{r['n']:>12,}{r['median']:>12.3f}{speedup:>12}"
            f"{str(r['correct']):>8}",
        )


print_table(data["rows"], variants={"trial_python", "trial_numba"})

# %% [markdown] slideshow={"slide_type": "slide"}
# ## Как работает Numba
# Numba не интерпретирует функцию, а компилирует её при первом вызове:
#
# ```text
# Python-функция
#   → байт-код (тот же, что видит dis)
#   → Numba IR: граф операций
#   → вывод типов по типам аргументов (n: int64)
#   → LLVM IR (через llvmlite)
#   → машинный код, кешируется под эту сигнатуру
# ```

# %% [markdown] slideshow={"slide_type": "fragment"}
# Первый вызов платит за компиляцию. Дальше функция работает как машинный код.
# `cache=True` сохраняет результат на диск, поэтому повторный запуск быстрее.

# %% slideshow={"slide_type": "fragment"}
for name, seconds in data["compile_s"].items():
    print(f"компиляция {name:<14} {seconds * 1000:7.0f} мс")

# %% [markdown] slideshow={"slide_type": "notes"}
# Numba работает не со всем Python, а с подмножеством в режиме nopython.
# Списки объектов, словари и строки либо не поддерживаются, либо медленные.
# Поэтому Numba хорошо подходит для числовых циклов с массивами и скалярами.
# Если время компиляции в таблице около нуля, кеш сработал: замер стоит повторить
# после удаления `__pycache__`.

# %% [markdown] slideshow={"slide_type": "slide"}
# ## Numba: тот же код с декоратором
# ```python
# count_trial_nb = numba.njit(cache=True)(count_trial)
# ```
# Тело функции не меняется. Поменялось только то, как Python её исполняет.

# %% [markdown] slideshow={"slide_type": "slide"}
# ## Другой алгоритм: решето Эратосфена
# Вычёркиваем составные числа, начиная с каждого простого $p \le \sqrt{N}$.
# Сложность около $N \log\log N$ вместо $N^{3/2}$.

# %% slideshow={"slide_type": "fragment"}
print(inspect.getsource(P.count_sieve))

# %% [markdown] slideshow={"slide_type": "fragment"}
# Numba-версия этого алгоритма переписана на `np.ndarray`: срезы `bytearray`
# в nopython-режиме не поддерживаются.

# %% [markdown] slideshow={"slide_type": "slide"}
# ## Результаты
# Ускорение считаем относительно `trial_python` при том же N.

# %% slideshow={"slide_type": "fragment"}
print_table(data["rows"])

# %% [markdown] slideshow={"slide_type": "slide"}
# ## Язык или алгоритм?
# При $N = 10^7$:
# - тот же алгоритм на Numba: `trial_python` → `trial_numba`, **≈ ×44**
# - другой алгоритм на Python: `trial_python` → `sieve_python`, **≈ ×5500**
# - Numba поверх решета: `sieve_python` → `sieve_numba`, **≈ ×1.6**

# %% [markdown] slideshow={"slide_type": "slide"}
# ## Cython
# Язык, близкий к Python, с возможностью задать C-типы.
# Код транслируется в C, C компилируется в расширение, которое импортируется как модуль.
#
# ```text
# primes_cy_plain.pyx → cython → .c → gcc → .so → import
# ```

# %% [markdown] slideshow={"slide_type": "fragment"}
# В отличие от Numba, компиляция происходит заранее, при сборке.
# При импорте уже готовый машинный код. Цена: нужен C-компилятор и шаг сборки.

# %% [markdown] slideshow={"slide_type": "fragment"}
# Cython используется в экосистеме Python: например, часть внутренних структур pandas
# (хеш-таблицы, группировки) написана на нём.

# %% [markdown] slideshow={"slide_type": "slide"}
# ## Cython без C-типов
# Тот же алгоритм, что `count_trial`. Файл почти совпадает с обычным Python.

# %% slideshow={"slide_type": "fragment"}
from pathlib import Path

from python_lecture import kernels

KERNELS = Path(kernels.__file__).parent
print((KERNELS / "primes_cy_plain.pyx").read_text(encoding="utf-8"))

# %% [markdown] slideshow={"slide_type": "fragment"}
# Компилятор переводит каждую операцию в вызов Python API:
# сложение, остаток, сравнение работают с объектами. Поэтому выигрыш около x2.

# %% [markdown] slideshow={"slide_type": "slide"}
# ## Что видит компилятор
# `cython -a` показывает, какие строки C обращаются к Python API.
# Чем желтее строка, тем больше таких обращений.
#
# ![Cython без типов](img/cython_plain_annotate.png)

# %% [markdown] slideshow={"slide_type": "slide"}
# ## Cython с C-типами
# Добавляем `cdef`: переменные становятся 64-битными целыми C, `bint` хранит
# логическое значение.
# Аргумент `long long n` тоже получает C-тип.

# %% slideshow={"slide_type": "fragment"}
print((KERNELS / "primes_cy_typed.pyx").read_text(encoding="utf-8"))

# %% [markdown] slideshow={"slide_type": "fragment"}
# Алгоритм не изменился. Изменились только типы: цикл теперь работает с числами C,
# а не с объектами.

# %% [markdown] slideshow={"slide_type": "slide"}
# ## Тот же отчёт для версии с типами
# ![Cython с типами](img/cython_typed_annotate.png)
# %% [markdown] slideshow={"slide_type": "fragment"}
# На скриншоте остаются подсвеченными только сигнатура и return: конвертация
# аргумента и результата один раз на вызов.

# %% [markdown] slideshow={"slide_type": "notes"}
# Сравните два скриншота. В версии без типов жёлтым окрашено почти всё тело цикла:
# каждая операция обращается к Python API. В версии с типами остаются две строки:
# сигнатура функции и return. Они выполняются один раз на вызов, а не на каждой
# итерации.
# Поэтому и разница в скорости получилась такой большой.

# %% [markdown] slideshow={"slide_type": "slide"}
# ## Cython: результаты
# Замерено заранее. База для ускорения: `trial_python` из `results/primes_*.json`.

# %% slideshow={"slide_type": "fragment"}
from python_lecture.bench.harness import load_latest

cy_rows = load_latest("cython")["rows"]
base = {
    r["n"]: r["median"]
    for r in load_latest("primes")["rows"]
    if r["variant"] == "trial_python"
}

print(f"{'вариант':<11}{'N':>12}{'медиана, с':>12}{'ускорение':>12}{'верно':>8}")
for r in cy_rows:
    speedup = f"×{base[r['n']] / r['median']:.1f}" if r["n"] in base else "—"
    print(
        f"{r['variant']:<11}{r['n']:>12,}{r['median']:>12.3f}{speedup:>12}"
        f"{str(r['correct']):>8}",
    )

# %% [markdown] slideshow={"slide_type": "slide"}
# ## Numba или Cython?
# | | Numba | Cython |
# |---|---|---|
# | Когда компилируется | при первом вызове (JIT) | заранее, при сборке (AOT) |
# | Что нужно | декоратор | `.pyx`, C-компилятор, шаг сборки |
# | Какой Python поддерживается | подмножество (nopython) | почти весь Python |
# | Типы | выводятся автоматически | задаются вручную через `cdef` |
# | Отладка | ошибки типов видны при компиляции | понятный C-код и `cython -a` |
#
# Для быстрого эксперимента в скрипте удобнее Numba. Для библиотеки и интеграции с C
# удобнее Cython.

# %% [markdown] slideshow={"slide_type": "notes"}
# Не обещайте конкретных коэффициентов до показа: сверьте формулировки с таблицей.
# Если версия без типов ускорилась заметно, объясните, что дало ускорение: вызовы
# Python API
# заменились на более быстрые, но всё равно остались объектами.

# %% [markdown] slideshow={"slide_type": "notes"}
# Решето на Python уже выполняет основную работу в C: срезы bytearray и подсчёт.
# Python-цикл идёт только до √N. Numba ускоряет остальное, поэтому выигрыш скромный.
# Вывод: выбор алгоритма важнее выбора языка, а компилировать стоит горячий цикл.
# Сравнивать одинаковые алгоритмы честнее: иначе ускорение приписываем языку,
# хотя часть его дал алгоритм.
