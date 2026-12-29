# figures

Common lab repository for building multipanel figures with scripts, following
journal guidelines. Everything is in centimeters.

The default style follows Cell Press:

| | |
|---|---|
| widths | 8.5 cm (single), 11.4 cm (1.5 column), 17.4 cm (full width) |
| font | Arial (fallbacks: Helvetica, Liberation Sans), text 6–8 pt (default 7 pt) |
| panel labels | bold, uppercase (A, B, C), 8 pt, upper-left corner |

These values come from summaries of the Cell Press figure guidelines: check the
current guidelines before submission. Styles for other journals can be added in
[figures/styles.py](figures/styles.py).

## Install

Install it (editable) in the Python environment you run your scripts with:
importing `figures` then works from any folder, including the VS Code
Interactive Window, which runs from the workspace root rather than from the
script's folder.

### As a submodule of a lab repository

Add the repository as a submodule, e.g. in `utils/figures`:

```bash
git submodule add https://github.com/yzerlaut/figures.git utils/figures
```

(Cloning a repository that already has it: `git clone --recurse-submodules`,
or `git submodule update --init` in an existing clone.)

### In a `uv` project

Declare it as an editable path dependency in the project's `pyproject.toml`:

```toml
[project]
dependencies = [
    # ...
    "figures",
]

[tool.uv.sources]
figures = { path = "utils/figures", editable = true }
```

then sync the environment:

```bash
uv sync
```

Careful: `uv sync` removes from the environment everything the lockfile does
not ask for, including the packages of optional extras installed earlier. If
the environment was installed with extras, pass them again, e.g.
`uv sync --extra ephys`.

### With pip

```bash
pip install -e utils/figures            # no dependency
pip install -e "utils/figures[export]"  # + cairosvg, to save as .pdf / .png
```

### Without installing

```python
import sys
sys.path.append('/path/to/utils/figures')  # the folder holding this README
from figures import Figure
```

### Optional dependencies

- `matplotlib`: to pass matplotlib figures as panels and use `figures.mpl`.
- `cairosvg`: to save as `.pdf` / `.png` (`.svg` needs nothing).

### Windows, macOS and Linux

The package is pure Python and works the same on all three. Two things differ:

- **Arial on Linux.** Windows and macOS ship Arial, most Linux installs do not.
  Without it, matplotlib warns (`findfont: ...`) and lays the text out with
  another font. The style falls back on Liberation Sans, which has the same
  letter widths as Arial (installed by default on many distributions:
  `fonts-liberation` on Debian/Ubuntu), so layouts stay right. Journals
  require Arial in the submitted files, so install it:

  ```bash
  sudo apt install ttf-mscorefonts-installer  # Debian / Ubuntu
  rm -rf ~/.cache/matplotlib                  # so matplotlib finds it
  ```

- **`.pdf` / `.png` export** uses `cairosvg`, which needs the Cairo library:
  usually present on Linux (`libcairo2`); `brew install cairo` on macOS; on
  Windows, `pip install cairosvg` succeeds but the import fails until a
  Cairo / GTK runtime is installed. Saving as `.svg` needs nothing on any
  system; Inkscape or Illustrator can then convert it.

## Usage

```python
from matplotlib.figure import Figure as MplFigure
from figures import Figure, mpl

mpl.set_style()  # matplotlib: Arial 7 pt, text kept as text in SVGs

# a panel made at its final size: 5.5 x 5 cm
f = MplFigure(figsize=mpl.figsize(5.5, 5))
ax = f.subplots()
ax.plot([0, 1], [0, 1])

fig = Figure('double', height=10)  # 'single', '1.5', 'double' or a width in cm
a = fig.add_panel(f, x=0, y=0, label=True)                 # label A
fig.add_panel('raster.svg', x=a.x + a.width + .3, y=0, label=True)  # label B
fig.add_text('n = 12 mice', x=17, y=9.8, ha='right', fontstyle='italic')
fig.save('figure1.svg')  # or .pdf / .png with cairosvg
```

- Coordinates: origin at the top-left corner of the figure, y downwards.
- `add_panel(source, x, y, width=None, height=None, label=None)`: an SVG file,
  SVG bytes or a matplotlib figure. Without width/height a panel keeps its
  natural size, so the font sizes of a figure made at its final size are kept.
  Returns its position and size (`Panel(x, y, width, height)`, cm).
- `add_label(text=None, x, y)`: panel label; `None` (or `label=True` in
  `add_panel`) gives the next letter.
- `add_text(text, x, y, size, weight, fontstyle, color, ha, va, rotation)`:
  any annotation; `'\n'` for several lines, rotation counterclockwise.
- Font sizes outside the style's range raise a warning, for annotations and
  for the text inside panels (when it is kept as text: `svg.fonttype='none'`,
  set by `mpl.set_style()`).
- Height: give it, or leave `height=None` to fit the content.
- In Jupyter / VS Code interactive, `fig` displays itself.

Note: with pyplot and an interactive backend (e.g. macOS), matplotlib rounds the
figure size to whole screen pixels (~0.02 cm off). Use
`matplotlib.figure.Figure` (as above) for exact panel sizes.

## Tests

```bash
pytest utils/figures/tests
```
