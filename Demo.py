# %% [markdown]
# # Demo: multipanel figures with `figures`
#
# The workflow has two steps:
#
# 1. **One script per panel** (e.g. `panel-a.py`): load the matplotlib
#    settings of `figures` with `mpl.set_style()`, plot, and save the panel
#    as SVG (e.g. `panel-a.svg`).
# 2. **A main script** assembles the SVG panels into the figure, at standard
#    journal width (Cell Press by default), adds panel labels and annotations,
#    and saves it.
#
# All lengths are in cm. Origin at the top-left corner of the figure, y down.
#
# Here each step is a cell; in a project each panel cell is its own script.

# %%
import tempfile, sys
from pathlib import Path

sys.path += ['./', './utils/figures']  # to execute from the root

# where the panels and the figure are saved in this demo
folder = Path(tempfile.gettempdir()) / 'figures-demo'
folder.mkdir(exist_ok=True)
print(folder)

# %% [markdown]
# ## Step 1: panel scripts
#
# `mpl.set_style()` sets Arial 7 pt (ticks too, 6 pt legends), thin lines
# and ticks, no top / right axes, text kept as text in the SVG, and a
# default size of 2.8 x 2.5 cm: three
# panels side by side fill a single column (8.5 cm). Constrained layout fits
# the axes and their labels inside that size.
#
# Save with plain `savefig`: `bbox_inches='tight'` would change the size.

# %%
# ---- panel-a.py: a trace -------------------------------------------------
import numpy as np
import matplotlib.pyplot as plt
from figures import mpl

mpl.set_style()

t = np.linspace(0, 2, 500)
fig, ax = plt.subplots()  # default size: 2.8 x 2.5 cm
ax.plot(t, 5 * np.sin(12 * t) * np.exp(-t))
ax.set_xlabel('time (s)')
ax.set_ylabel('Vm (mV)')
fig.savefig(folder / 'panel-a.svg')

# %%
# ---- panel-b.py: a bar plot ----------------------------------------------
import matplotlib.pyplot as plt
from figures import mpl

mpl.set_style()

fig, ax = plt.subplots(figsize=mpl.figsize(2.1, 2.3))
ax.bar(['ctrl', 'drug'], [3.2, 5.1], yerr=[.4, .6], color=['grey', 'k'])
ax.set_ylabel('rate (Hz)')
fig.savefig(folder / 'panel-b.svg')

# %%
# ---- panel-c.py: another bar plot ----------------------------------------
import matplotlib.pyplot as plt
from figures import mpl

mpl.set_style()

fig, ax = plt.subplots()
ax.bar(['ctrl', 'drug'], [.31, .58], color=['grey', 'k'])
ax.set_ylabel('frac. responsive')
fig.savefig(folder / 'panel-c.svg')

# %%
# ---- panel-d.py: a wider panel, size given in cm -------------------------
import numpy as np
import matplotlib.pyplot as plt
from figures import mpl

mpl.set_style()

fig, ax = plt.subplots(figsize=mpl.figsize(8.4, 3))
ax.imshow(np.random.default_rng(0).random((10, 60)), aspect='auto')
ax.set_xlabel('time (frames)')
ax.set_ylabel('ROI')
fig.savefig(folder / 'panel-d.svg')

# %% [markdown]
# ## Step 2: main script
#
# `Figure('single')`: 8.5 cm wide (`'1.5'`: 11.4 cm, `'double'`: 17.4 cm,
# or a width in cm). `height=None` fits the height to the content.
#
# `add_panel` places an SVG file at (x, y), at its natural size, and returns
# its position and size (`Panel(x, y, width, height)`), handy to place the
# next one. `label=True` adds the next panel label (A, B, ...), bold
# uppercase 8 pt, at the top-left corner, shifted by `label_offset`.

# %%
# ---- figure-1.py -----------------------------------------------------------
from figures import Figure

fig = Figure('single')

x, y = 0, .3  # leave .3 cm above the panels for the labels
for name in ['panel-a.svg', 'panel-b.svg', 'panel-c.svg']:
    p = fig.add_panel(folder / name, x=x, y=y, label=True,
                      label_offset=(0, -.3))
    x = p.x + p.width + .3

d = fig.add_panel(folder / 'panel-d.svg', x=0, y=p.y + p.height + .3,
                  label=True, label_offset=(0, -.3))

# annotations: default 7 pt, any position, alignment, rotation, style
fig.add_text('n = 12 mice', x=fig.width, y=d.y + d.height + .1,
             ha='right', va='top', fontstyle='italic')
fig.add_text('*', x=x - .6, y=.55, size=8, weight='bold',
             color='tab:red', ha='center')  # matplotlib colors work too

fig.save(folder / 'figure-1.svg')
fig  # displays inline (on a white page; saved files are transparent)

# %% [markdown]
# ## More annotations
#
# `add_label` places a label anywhere (text=None: the next letter);
# `add_text` takes several lines ('\n'), `ha`, `va`, `rotation`
# (counterclockwise), `weight`, `fontstyle`, `color`, `size`.
#
# `size` (both functions): in pt, or relative to the style's size:
# 'x-small' (-2 pt), 'small' (-1 pt), 'normal', 'large' (+1 pt),
# 'x-large' (+2 pt).

# %%
fig = Figure('single', height=3.2)
fig.add_panel(folder / 'panel-b.svg', x=.4, y=.3)
fig.add_panel(folder / 'panel-c.svg', x=3.6, y=.3)
fig.add_label(x=0, y=0)         # next letter: A
fig.add_label('b', x=3.4, y=0)  # uppercased by the Cell style: B
fig.add_text('rotated', x=.1, y=1.55, rotation=90, ha='center', va='top')
fig.add_text('two lines\nof text', x=7.9, y=1.2, ha='center', va='top',
             size='small')  # sizes: pt, or 'x-small' ... 'x-large' (+-1 pt)
fig

# %% [markdown]
# ## Font size checks
#
# A panel can be rescaled (`width` and/or `height` in cm, aspect ratio kept),
# but its text is rescaled too: sizes that leave the 6-8 pt range raise a
# warning, as do annotations outside that range. Better: remake the panel at
# the right size.

# %%
fig = Figure('single', height=2.5)
fig.add_panel(folder / 'panel-a.svg', x=0, y=0, width=2)  # shrunk: warns
fig.add_text('too small', x=3, y=1, size=5)                # 5 pt: warns
fig

# %% [markdown]
# ## Other widths and styles
#
# The style is a preset name or a dict, e.g. for lowercase panel labels:

# %%
from figures import STYLES

lowercase = dict(STYLES['cell'], label_case='lower')

fig = Figure(6, style=lowercase)  # 6 cm wide
fig.add_panel(folder / 'panel-b.svg', x=0, y=.3, label=True,
              label_offset=(0, -.3))
fig.add_panel(folder / 'panel-c.svg', x=3, y=.3, label=True,
              label_offset=(0, -.3))
fig

# %% [markdown]
# ## Nature style
#
# Use the same style in the panel scripts and in the main script. Nature:
# 8.9 / 12 / 18.3 cm widths, 5-7 pt text, bold lowercase labels (a, b),
# height at most 17 cm, default panel 2.9 x 2.5 cm.

# %%
# ---- panel script, Nature style --------------------------------------------
import matplotlib.pyplot as plt
from figures import mpl

mpl.set_style('nature')

fig, ax = plt.subplots()  # 2.9 x 2.5 cm
ax.bar(['ctrl', 'drug'], [3.2, 5.1], yerr=[.4, .6], color=['grey', 'k'])
ax.set_ylabel('rate (Hz)')
fig.savefig(folder / 'panel-nature.svg')

# %%
# ---- main script, Nature style ---------------------------------------------
from figures import Figure

fig = Figure('single', style='nature')  # 8.9 cm wide
x = 0
for i in range(3):
    p = fig.add_panel(folder / 'panel-nature.svg', x=x, y=.3, label=True,
                      label_offset=(0, -.3))  # a, b, c
    x = p.x + p.width
fig

# %% [markdown]
# ## Science style
#
# Science has 1, 2 and 3 column widths: `'single'` (5.7 cm), `'double'`
# (12.1 cm), `'triple'` (18.4 cm); `'full'` is the widest in any style. Two
# default panels (2.8 x 2.5 cm) fit one column. Bold uppercase labels.

# %%
# ---- panel script, Science style -------------------------------------------
import matplotlib.pyplot as plt
from figures import mpl

mpl.set_style('science')

fig, ax = plt.subplots()  # 2.8 x 2.5 cm
ax.bar(['ctrl', 'drug'], [3.2, 5.1], yerr=[.4, .6], color=['grey', 'k'])
ax.set_ylabel('rate (Hz)')
fig.savefig(folder / 'panel-science.svg')

# %%
# ---- main script, Science style --------------------------------------------
from figures import Figure

fig = Figure('single', style='science')  # 5.7 cm wide (1 column)
x = 0
for i in range(2):
    p = fig.add_panel(folder / 'panel-science.svg', x=x, y=.3, label=True,
                      label_offset=(0, -.3))  # A, B
    x = p.x + p.width
fig

# %% [markdown]
# ## Saving
#
# `.svg` always; `.pdf` and `.png` need `cairosvg` (`pip install cairosvg`).

# %%
print(fig.save(folder / 'figure-styles.svg'))
