# %% [markdown] slideshow={"slide_type": "slide"}
# # Почему Python медленный
# ## Ускоряем Python: от цикла до компиляции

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
# ## Задача: оценить π
# Бросаем точки в квадрат $[0,1]^2$. Доля попаданий в четверть круга радиуса 1 ≈ $\pi/4$.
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
# Замерено заранее на ноутбуке, данные из `results/`.

# %% [markdown] slideshow={"slide_type": "slide"}
# ## Что получилось при N = 10⁸
# - наивный цикл: 8.2 с
# - `sum` с генератором: 12.6 с. **Медленнее цикла**: синтаксический сахар не ускоряет
# - NumPy: 1.6 с, ×5 к циклу
# - NumPy по чанкам: 0.45 с, ×18 к циклу

# %% [markdown] slideshow={"slide_type": "fragment"}
# Чанки помогают не только памяти: массивы по 8 МБ помещаются в кеш процессора.

# %% slideshow={"slide_type": "fragment"}
from python_lecture.bench.harness import load_latest

data = load_latest("montecarlo")
print(f"{'вариант':<15}{'N':>12}{'медиана, с':>12}{'статус':>14}")
for r in data["rows"]:
    t = f"{r['median']:.3f}" if r["status"] == "ok" else "—"
    print(f"{r['variant']:<15}{r['n']:>12,}{t:>12}{r['status']:>14}")

# %% [markdown] slideshow={"slide_type": "slide"}
# ## Почему NumPy падает
# При $N = 10^8$ каждый массив `float64` занимает 800 МБ.

# %% [markdown] slideshow={"slide_type": "fragment"}
# В `pi_numpy` одновременно живут `x`, `y`, `x*x`, `y*y` и их сумма: около 4 ГБ.
# Блок `chunked` держит только кусок фиксированного размера, поэтому память не зависит от $N$.

# %% slideshow={"slide_type": "fragment"}
from python_lecture.bench.harness import load_latest

for variant in ["numpy", "chunked"]:
    try:
        r = load_latest(f"memory_{variant}")
        print(f"{variant:8} N={r['n']:>13,}  лимит {r['limit_gb']} ГБ  →  {r['status']}")
    except FileNotFoundError:
        print(f"{variant:8} результат не найден, надо запустить memory_demo")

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
# Сложение не "одна инструкция процессора": внутри проверяются типы операндов,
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

print(f"list:  указатели {ptrs_mb:.1f} МБ + сами int {objs_mb:.1f} МБ = {ptrs_mb + objs_mb:.1f} МБ")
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
# - **Python 3.11+**: адаптивный интерпретатор специализирует часто выполняемый байт-код,
#   если типы стабильны. Это ускорение, но не компиляция в машинный код.
# - **Python 3.13**: экспериментальный JIT, по умолчанию выключен.
#
# Эти изменения сокращают разрыв, но не отменяют перечисленное выше.
# Дальше посмотрим, что дают сторонние инструменты.
