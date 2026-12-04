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