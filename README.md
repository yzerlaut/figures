# figures

Common lab repository for building multipanel figures with scripts, following
journal guidelines. Everything is in centimeters.

Three journal styles: Cell Press (`'cell'`, the default), Nature (`'nature'`)
and Science (`'science'`).

| | Cell Press (`'cell'`) | Nature (`'nature'`) | Science (`'science'`) |
|---|---|---|---|
| widths | single 8.5, 1.5 11.4, double 17.4 cm | single 8.9, 1.5 12 (12–13.6), double 18.3 cm | single 5.7, double 12.1, triple 18.4 cm |
| max height | – | 17 cm | – |
| font | Arial | Arial | Arial |
| text | 6–8 pt (default 7) | 5–7 pt (default 7) | 5–8 pt (default 7) |
| panel labels | bold uppercase (A, B), 8 pt | bold lowercase (a, b), 8 pt | bold uppercase (A, B), 8 pt |
| default panel (matplotlib) | 2.8 × 2.5 cm (3 per column) | 2.9 × 2.5 cm (3 per column) | 2.8 × 2.5 cm (2 per column) |

`Figure('full')` is the widest width of the style. Font fallbacks: Helvetica,
Liberation Sans.

Sources: Cell Press values come from summaries of its figure guidelines; Nature
values from [Nature's figure guide](https://research-figure-guide.nature.com/figures/preparing-figures-our-specifications),
except the 8 pt label size (usual, not given by the guide); Science widths and
text size (about 7 pt, at least 5 pt) from
[Science's instructions](https://www.science.org/content/page/instructions-preparing-initial-manuscript),
font and labels from Science's usual practice (not given by the instructions).
Check the current guidelines before submission. Styles for other journals can
be added in [figures/styles.py](figures/styles.py).

Use the same style for the panels and the figure:
e.g. `mpl.set_style('nature')` in the panel scripts and
`Figure(..., style='nature')` in the main script.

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

Two steps (see [Demo.py](Demo.py)):

**1. One script per panel**, saving it as SVG:

```python
# panel-a.py
import matplotlib.pyplot as plt
from figures import mpl

mpl.set_style()  # Arial 7 pt, thin lines, no top/right axes, 2.8 x 2.5 cm

fig, ax = plt.subplots()  # or figsize=mpl.figsize(width, height) in cm
ax.plot(t, vm)
ax.set_xlabel('time (s)')
ax.set_ylabel('Vm (mV)')
fig.savefig('panel-a.svg')  # not bbox_inches='tight': it changes the size
```

The default size (2.8 x 2.5 cm) fits three panels in a single column, e.g. a
trace and two bar plots. Constrained layout fits the axes and their labels
inside the figure size.

**2. A main script** assembling the panels:

```python
# figure-1.py
from figures import Figure

fig = Figure('single')  # 'single', '1.5', 'double' or a width in cm

x = 0
for name in ['panel-a.svg', 'panel-b.svg', 'panel-c.svg']:
    p = fig.add_panel(name, x=x, y=.3, label=True, label_offset=(0, -.3))
    x = p.x + p.width

fig.add_text('n = 12 mice', x=fig.width, y=3.2, ha='right', fontstyle='italic')
fig.save('figure-1.svg')  # or .pdf / .png with cairosvg
```

- Coordinates: origin at the top-left corner of the figure, y downwards.
- `add_panel(source, x, y, width=None, height=None, label=None)`: an SVG file
  (or SVG bytes, or a matplotlib figure). Without width/height a panel keeps
  its natural size, so its font sizes are kept. Returns its position and size
  (`Panel(x, y, width, height)`, cm).
- `add_label(text=None, x, y)`: panel label; `None` (or `label=True` in
  `add_panel`) gives the next letter.
- `add_text(text, x, y, size, weight, fontstyle, color, ha, va, rotation)`:
  any annotation; `'\n'` for several lines, rotation counterclockwise.
- `size`, in `add_text` and `add_label`: in pt, or relative to the style's
  size: `'x-small'` (-2 pt), `'small'` (-1), `'normal'`, `'large'` (+1),
  `'x-large'` (+2).
- Font sizes outside the style's range raise a warning, for annotations and
  for the text inside panels (when it is kept as text: `svg.fonttype='none'`,
  set by `mpl.set_style()`).
- Height: give it, or leave `height=None` to fit the content.
- In Jupyter / VS Code interactive, `fig` displays itself.

Note: with pyplot and an interactive backend (e.g. macOS), matplotlib rounds the
figure size to whole screen pixels (up to ~0.03 cm off). The panel is still
placed at its true size.

## Tests

```bash
pytest utils/figures/tests
```
