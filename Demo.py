# %% [markdown]
# # Demo: multipanel figures with `figures`
#
# Build journal figures from scripts: panels made with matplotlib (or any
# SVG), placed in centimeters on a figure of standard width, with panel labels
# and annotations following the journal guidelines (Cell Press by default).
#
# All lengths are in cm. Origin at the top-left corner of the figure, y down.

# %%
import os, sys
import tempfile

import numpy as np
from matplotlib.figure import Figure as MplFigure

sys.path += ['./', './utils/figures']
from figures import Figure, mpl

# matplotlib in the journal style: Arial, 7 pt text and ticks, 6 pt legends,
# text kept as text in the SVGs (editable, and its size can be checked)
mpl.set_style('cell') # Cell Press style by default

out_dir = tempfile.gettempdir()

# %% [markdown]
# ## Making panels
#
# Make each panel **at its final size** (`mpl.figsize` takes cm): placed at its
# natural size, its fonts keep the sizes set by the style.
#
# Use `matplotlib.figure.Figure` rather than `plt.figure`: with an interactive
# backend, pyplot rounds the figure size to whole screen pixels.

# %%
t = np.linspace(0, 2, 500)


def trace_panel(width, height, freq=2.):
    fig = MplFigure(figsize=mpl.figsize(width, height))
    ax = fig.subplots()
    fig.subplots_adjust(left=.25, bottom=.25, right=.95, top=.95)
    ax.plot(t, np.sin(2 * np.pi * freq * t) * np.exp(-t))
    ax.set_xlabel('time (s)')
    ax.set_ylabel('Vm (mV)')
    for side in ['top', 'right']:
        ax.spines[side].set_visible(False)
    return fig


def bar_panel(width, height):
    fig = MplFigure(figsize=mpl.figsize(width, height))
    ax = fig.subplots()
    fig.subplots_adjust(left=.3, bottom=.25, right=.95, top=.95)
    ax.bar(['ctrl', 'drug'], [3.2, 5.1], yerr=[.4, .6], color=['grey', 'k'])
    ax.set_ylabel('rate (Hz)')
    for side in ['top', 'right']:
        ax.spines[side].set_visible(False)
    return fig


def image_panel(width, height):
    fig = MplFigure(figsize=mpl.figsize(width, height))
    ax = fig.subplots()
    fig.subplots_adjust(left=.05, bottom=.05, right=.95, top=.9)
    ax.imshow(np.random.default_rng(0).random((30, 30)), cmap='viridis')
    ax.set_title('FOV')
    ax.axis('off')
    return fig


# %% [markdown]
# ## Single column figure
#
# `Figure('single')`: 8.5 cm wide. `add_panel` returns the panel's position
# and size (`Panel(x, y, width, height)`), handy to place the next one.
# `label=True` adds the next panel label (A, B, ...), bold uppercase 8 pt.

# %%
fig = Figure('single', height=4.5)

a = fig.add_panel(trace_panel(5, 4), x=0, y=.5, label=True)
fig.add_panel(bar_panel(3.3, 4), x=a.x + a.width + .2, y=.5, label=True)

fig  # displays inline (on a white page; saved files are transparent)

# %% [markdown]
# Panel labels go at the top-left corner of the panel; move them with
# `label_offset=(dx, dy)` in cm, or add them yourself with `add_label`.

# %%
fig = Figure('single', height=4.5)
fig.add_panel(trace_panel(5, 4), x=0, y=.5)
fig.add_panel(bar_panel(3.3, 4), x=5.2, y=.5)
fig.add_label(x=0, y=.2)         # next letter: A
fig.add_label('b', x=5.2, y=.2)  # uppercased by the Cell style: B
fig

# %% [markdown]
# ## Double column figure, with SVG files and annotations
#
# `Figure('double')`: 17.4 cm wide (`'1.5'`: 11.4 cm). Panels can be SVG
# files made by any software. `height=None` fits the height to the content.

# %%
# an SVG file on disk, standing for a panel made elsewhere
svg_file = os.path.join(out_dir, 'image_panel.svg')
image_panel(4.5, 4.5).savefig(svg_file)

fig = Figure('double')  # height fitted to the content

a = fig.add_panel(svg_file, x=0, y=.4, label=True)
b = fig.add_panel(trace_panel(7, 4.5, freq=4), x=a.x + a.width + .3, y=.4,
                  label=True)
c = fig.add_panel(bar_panel(5.2, 4.5), x=b.x + b.width + .3, y=.4,
                  label=True)

# annotations: default 7 pt, any position, alignment, rotation, style
fig.add_text('n = 12 mice', x=c.x + c.width, y=c.y + c.height + .1,
             ha='right', va='top', fontstyle='italic')
fig.add_text('two lines\nof text', x=b.x + b.width / 2, y=b.y + .6,
             ha='center', va='top', size=6)
fig.add_text('rotated (90°)', x=a.x + a.width + .05, y=a.y + a.height / 2,
             rotation=90, ha='center', va='top')
fig.add_text('*', x=c.x + .81 * c.width, y=c.y + .3, size=8, weight='bold',
             color='tab:red', ha='center')  # matplotlib colors work too
fig

# %% [markdown]
# ## Resizing a panel
#
# `width` and/or `height` (cm) rescale a panel (aspect ratio kept). Its text is
# rescaled too: a size that leaves the 6-8 pt range raises a warning.
# Prefer remaking the matplotlib panel at the right size.

# %%
fig = Figure('1.5', height=4)
fig.add_panel(trace_panel(5, 4), x=0, y=0, width=3)  # shrunk: warns
fig.add_text('too small', x=.2, y=3.8, size=5)        # 5 pt: warns
fig

# %% [markdown]
# ## Any width, other styles
#
# A number gives a width in cm. The style is a preset name or a dict, e.g. to
# get lowercase panel labels:

# %%
from figures import STYLES

lowercase = dict(STYLES['cell'], label_case='lower')

fig = Figure(12, height=4.5, style=lowercase)
a = fig.add_panel(trace_panel(6, 4), x=0, y=.5, label=True)
fig.add_panel(trace_panel(6, 4, freq=5), x=6, y=.5, label=True)
fig

# %% [markdown]
# ## Saving
#
# `.svg` always; `.pdf` and `.png` need `cairosvg` (`pip install cairosvg`).

# %%
path = fig.save(os.path.join(out_dir, 'demo-figure.svg'))
print(path)

# %%
