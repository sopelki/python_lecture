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

# %% [markdown] slideshow={"slide_type": "slide"}
# # Почему Python медленный
# Проверка конвейера слайдов

# %% [markdown] slideshow={"slide_type": "slide"}
# ## Окружение

# %% slideshow={"slide_type": "fragment"}
from python_lecture.bench.harness import machine_info

machine_info()



# %% [markdown] slideshow={"slide_type": "slide"}
# ## Задача: оценить π
# Бросаем точки в квадрат $[0,1]^2$. Доля попаданий в четверть круга ≈ $\pi/4$.
#
# $$\pi \approx \frac{4 \cdot \text{попаданий}}{N}$$

# %% [markdown] slideshow={"slide_type": "slide"}
# ## Результаты замеров
# Замерено заранее на ноутбуке, данные из `results/`.

# %% slideshow={"slide_type": "fragment"}
from python_lecture.bench.harness import load_latest

data = load_latest("montecarlo")
print(f"{'вариант':<15}{'N':>12}{'медиана, с':>12}{'статус':>14}")
for r in data["rows"]:
    t = f"{r['median']:.3f}" if r["status"] == "ok" else "—"
    print(f"{r['variant']:<15}{r['n']:>12,}{t:>12}{r['status']:>14}")

# %% [markdown] slideshow={"slide_type": "slide"}
# ## Почему `numpy` падает
# При $N = 10^8$ массив `float64` занимает 800 МБ.
# В `pi_numpy` одновременно живут `x`, `y`, `x*x`, `y*y` и сумма, то есть около 4 ГБ.
#
# Блок `chunked` держит только кусок фиксированного размера, поэтому память не зависит от $N$.

# %% slideshow={"slide_type": "fragment"}
for variant in ["numpy", "chunked"]:
    try:
        r = load_latest(f"memory_{variant}")
        print(f"{variant:8} N={r['n']:>13,}  лимит {r['limit_gb']} ГБ  →  {r['status']}")
    except FileNotFoundError:
        print(f"{variant:8} результат не найден, запустите memory_demo")