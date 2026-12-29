"""
Journal style presets.

All lengths are in centimeters, font sizes in points.

Cell Press values (from third-party summaries of the Cell Press figure
guidelines; check the current guidelines before submission):
    - widths: 8.5 cm (single column), 11.4 cm (1.5 column), 17.4 cm (full width)
    - font: Arial (Helvetica accepted), text 6-8 pt
    - panel labels: uppercase, bold (A, B, C), upper-left corner of the panel

Nature values (Nature's figure guide, research-figure-guide.nature.com):
    - widths: 8.9 cm (single column), 12-13.6 cm (1.5 column, 12 cm used
      here), 18.3 cm (double column); height at most 17 cm
    - font: Arial or Helvetica, text 5-7 pt
    - panel labels: lowercase, bold (a, b, c); 8 pt is the usual size (the
      guide gives none)

To add another journal, add an entry to STYLES with the same keys.
"""

STYLES = {
    'cell': dict(
        widths={'single': 8.5, '1.5': 11.4, 'double': 17.4},
        # Liberation Sans: same letter widths as Arial, shipped by many Linux
        # distributions; keeps layouts right where Arial is not installed
        font_family='Arial, Helvetica, Liberation Sans, sans-serif',
        font_size=7.,         # default text size (pt)
        min_font_size=6.,     # sizes outside [min, max] raise a warning
        max_font_size=8.,
        label_size=8.,        # panel labels
        label_weight='bold',
        label_case='upper',   # 'upper', 'lower' or None (as given)
        # default matplotlib panel size (cm): three fit a single column,
        # e.g. one trace plot and two bar plots
        panel_size=(2.8, 2.5),
        max_height=None,      # cm; a taller figure raises a warning
    ),
    'nature': dict(
        widths={'single': 8.9, '1.5': 12., 'double': 18.3},
        font_family='Arial, Helvetica, Liberation Sans, sans-serif',
        font_size=7.,
        min_font_size=5.,
        max_font_size=7.,
        label_size=8.,
        label_weight='bold',
        label_case='lower',
        panel_size=(2.9, 2.5),
        max_height=17.,
    ),
}

# accepted spellings of the column widths
WIDTH_ALIASES = {
    'single': 'single', '1': 'single', 'one': 'single', '1-column': 'single',
    '1.5': '1.5', 'one-and-a-half': '1.5', '1.5-column': '1.5',
    'double': 'double', '2': 'double', 'two': 'double', 'full': 'double',
    '2-column': 'double',
}


def get_style(style):
    """Return a copy of a style preset, given by name or as a dict."""
    if isinstance(style, dict):
        return dict(style)
    try:
        return dict(STYLES[style.lower()])
    except KeyError:
        raise ValueError(f"unknown style '{style}', available: {list(STYLES)}")
