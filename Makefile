.PHONY: kernel notebook slides serve present

kernel:
	uv run python -m ipykernel install --user --name lecture-py313 --display-name "Python 3.13 (lecture)"

notebook:
	uv run jupytext --to ipynb slides/lecture.py -o slides/lecture.ipynb

slides: notebook
	uv run jupyter nbconvert slides/lecture.ipynb --to slides --execute \
		--output lecture.slides --output-dir slides

serve: notebook
	uv run jupyter nbconvert slides/lecture.ipynb --to slides --execute --post serve --output-dir slides

present: notebook
	uv run jupyter lab slides/lecture.ipynb