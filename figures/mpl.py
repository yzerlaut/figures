"""
Matplotlib settings so that panels match the figure style.

Make each panel at its final size (figsize in cm) and place it at its natural
size: font sizes and line widths then stay exactly as set here.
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
        'font.family': 'sans-serif',
        'font.sans-serif': [f for f in families if f != 'sans-serif'],
        'font.size': size,
        'axes.titlesize': size,
        'axes.labelsize': size,
        'xtick.labelsize': size,
        'ytick.labelsize': size,
        'legend.fontsize': s['min_font_size'],
        'axes.linewidth': .5,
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
