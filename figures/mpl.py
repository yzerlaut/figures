"""
Matplotlib settings so that panels match the figure style.

Workflow: each panel is made by its own script, which calls `set_style()`,
plots and saves the panel as SVG (e.g. 'panel-a.svg'); a main script then
assembles the panels with `figures.Figure`.

Panels are made at their final size (default: the style's panel_size, or
figsize=figsize(width, height) in cm) and placed at their natural size: font
sizes and line widths then stay exactly as set here. Constrained layout fits
the axes and their labels inside that size: save with plain `savefig`, not
bbox_inches='tight' (which changes the size).
"""
from .styles import get_style


def figsize(width, height):
    """matplotlib figsize (inches) from a size in cm."""
    return (width / 2.54, height / 2.54)


def rc_params(style='cell'):
    """matplotlib rcParams matching a journal style."""
    s = get_style(style)
    families = [f.strip() for f in s['font_family'].split(',')]
    size = s['font_size']
    return {
        'figure.figsize': figsize(*s['panel_size']),
        'figure.constrained_layout.use': True,  # labels fit inside the size
        'font.family': 'sans-serif',
        'font.sans-serif': [f for f in families if f != 'sans-serif'],
        'font.size': size,
        'axes.titlesize': size,
        'axes.labelsize': size,
        'xtick.labelsize': size,
        'ytick.labelsize': size,
        'legend.fontsize': max(s['min_font_size'], size - 1),
        'axes.linewidth': .5,
        'axes.spines.top': False,    # frame: left and bottom axes only
        'axes.spines.right': False,
        'xtick.major.width': .5,
        'ytick.major.width': .5,
        'xtick.major.size': 2.,
        'ytick.major.size': 2.,
        'lines.linewidth': 1.,
        'svg.fonttype': 'none',   # keep text as text (editable, checkable)
        'pdf.fonttype': 42,       # embed TrueType fonts
        'savefig.transparent': True,
    }


def set_style(style='cell'):
    """Apply the journal style to matplotlib."""
    import matplotlib
    matplotlib.rcParams.update(rc_params(style))
