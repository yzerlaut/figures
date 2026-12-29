"""
Multipanel figures for journal submission, built from scripts.

    from figures import Figure
"""
from .figure import Figure, Panel, PT_PER_CM
from .styles import STYLES
from . import mpl

__all__ = ['Figure', 'Panel', 'PT_PER_CM', 'STYLES', 'mpl']
