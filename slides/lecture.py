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
# Интерпретатор, объекты, динамическая типизация

# %% [markdown] slideshow={"slide_type": "slide"}
# ## Окружение

# %%
import subprocess, sys
print(subprocess.run([sys.executable, "bench/env_check.py"],
                     capture_output=True, text=True).stdout)

# %% [markdown] slideshow={"slide_type": "notes"}
# Здесь вывод env_check, снятый на ноутбуке. Если запускается на месте, это займёт секунду.