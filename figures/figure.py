"""
Multipanel figures assembled from SVG panels, with all positions in cm.

Coordinates: origin at the top-left corner of the figure, x to the right,
y downwards (as on a page).
"""
import io
import re
import string
import warnings
from collections import namedtuple
from pathlib import Path
import xml.etree.ElementTree as ET

from .styles import WIDTH_ALIASES, get_style

PT_PER_CM = 72. / 2.54

SVG_NS = 'http://www.w3.org/2000/svg'
XLINK_NS = 'http://www.w3.org/1999/xlink'
_NAMESPACES = {
    '': SVG_NS,
    'xlink': XLINK_NS,
    'inkscape': 'http://www.inkscape.org/namespaces/inkscape',
    'sodipodi': 'http://sodipodi.sourceforge.net/DTD/sodipodi-0.dtd',
    'rdf': 'http://www.w3.org/1999/02/22-rdf-syntax-ns#',
    'dc': 'http://purl.org/dc/elements/1.1/',
    'cc': 'http://creativecommons.org/ns#',
}
for _prefix, _uri in _NAMESPACES.items():
    ET.register_namespace(_prefix, _uri)

# length units of SVG width/height attributes, in pt (no unit = px)
_UNIT_TO_PT = {'pt': 1., 'px': .75, '': .75, 'pc': 12., 'in': 72.,
               'mm': 72. / 25.4, 'cm': PT_PER_CM}

# panel elements not copied into the figure
_DROPPED_TAGS = {f'{{{SVG_NS}}}metadata',
                 f'{{{_NAMESPACES["sodipodi"]}}}namedview'}

_URL_REF = re.compile(r'''url\(\s*["']?#([^)"'\s]+)["']?\s*\)''')
_FONT_SIZE = re.compile(
    r'font(?:-size)?\s*:\s*(?:[a-z-]+\s+)*([\d.]+)\s*(px|pt)?')

# Arial metrics, as fractions of the font size, to place text vertically
_CAP_HEIGHT, _DESCENT, _LINE_SPACING = .716, .212, 1.2

# named font sizes: steps of 1 pt around the style's size
SIZE_STEPS = {'x-small': -2, 'small': -1, 'normal': 0, 'large': 1,
              'x-large': 2}

Panel = namedtuple('Panel', ['x', 'y', 'width', 'height'])
Panel.__doc__ = "Position and size (cm) of a panel placed in a Figure."


def _tag(name):
    return f'{{{SVG_NS}}}{name}'


def _length_to_pt(value):
    match = re.fullmatch(r'\s*([-+\d.eE]+)\s*([a-z%]*)\s*', value)
    if match is None or match.group(2) not in _UNIT_TO_PT:
        raise ValueError(f"unsupported SVG length '{value}'")
    return float(match.group(1)) * _UNIT_TO_PT[match.group(2)]


def _load_svg_root(source, dpi=600):
    """Root element of an SVG given as a path, bytes or a matplotlib figure.

    A matplotlib figure is saved at `dpi`: the resolution of the images it
    embeds (imshow...); its vector content does not depend on it.
    """
    if hasattr(source, 'savefig'):  # matplotlib figure
        buffer = io.BytesIO()
        source.savefig(buffer, format='svg', dpi=dpi)
        return ET.fromstring(buffer.getvalue())
    if isinstance(source, bytes):
        return ET.fromstring(source)
    return ET.parse(Path(source)).getroot()


def _svg_geometry(root):
    """(viewBox x, y, width, height) in user units and natural width in pt."""
    width, height = root.get('width'), root.get('height')
    viewbox = root.get('viewBox')
    if viewbox is not None:
        vx, vy, vw, vh = (float(v) for v in
                          re.split(r'[\s,]+', viewbox.strip()))
    elif width is not None and height is not None:
        # no viewBox: one user unit is one px
        vx, vy = 0., 0.
        vw, vh = _length_to_pt(width) / .75, _length_to_pt(height) / .75
    else:
        raise ValueError("the SVG has neither a viewBox nor width and height")
    if width is not None:
        natural_width = _length_to_pt(width)
    elif height is not None:
        natural_width = _length_to_pt(height) * vw / vh
    else:
        natural_width = vw * .75
    return (vx, vy, vw, vh), natural_width


def _prefix_ids(element, prefix):
    """Make the ids of a panel unique, and update the references to them."""
    ids = {el.get('id') for el in element.iter() if el.get('id')}
    if not ids:
        return

    def new_url(match):
        if match.group(1) in ids:
            return f'url(#{prefix}{match.group(1)})'
        return match.group(0)

    href_keys = ('href', f'{{{XLINK_NS}}}href')
    for el in element.iter():
        for key, value in list(el.attrib.items()):
            if key == 'id':
                new = prefix + value
            elif key in href_keys and value.startswith('#') \
                    and value[1:] in ids:
                new = '#' + prefix + value[1:]
            else:
                new = _URL_REF.sub(new_url, value)
            if new != value:
                el.set(key, new)
        if el.tag == _tag('style') and el.text:
            el.text = _URL_REF.sub(new_url, el.text)


def _svg_color(color):
    """An SVG color from any matplotlib color ('tab:red', 'k', (r, g, b)...)."""
    try:
        from matplotlib.colors import to_hex
        return to_hex(color, keep_alpha=False)
    except (ImportError, ValueError):
        return str(color)


def _font_sizes(element):
    """Font sizes (in the element's user units) of the text it contains."""
    sizes = []
    for el in element.iter():
        if el.get('font-size'):
            try:
                sizes.append(_length_to_pt(el.get('font-size')) / .75)
            except ValueError:
                pass
        for value, unit in _FONT_SIZE.findall(el.get('style', '')):
            sizes.append(float(value) * (4. / 3. if unit == 'pt' else 1.))
    return sizes


class Figure:
    """
    A multipanel figure following journal guidelines, in centimeters.

    Parameters
    ----------
    width : str or float
        Column width of the journal style: 'single', '1.5', 'double' (Cell,
        Nature), 'single', 'double', 'triple' (Science: 1, 2, 3 columns);
        also '1', '2', '3'; 'full': the widest. Or any width in cm.
    height : float or None
        Height in cm. None: fit the content when saving.
    style : str or dict
        Journal style preset: 'cell' (default), 'nature' or 'science', or a
        dict (see figures.styles.STYLES). Use the same style in
        `mpl.set_style`.

    Example
    -------
    >>> fig = Figure('double', height=10)
    >>> a = fig.add_panel('raster.svg', x=0, y=0, label='A')
    >>> fig.add_panel('rates.svg', x=a.x + a.width + .5, y=0, label='B')
    >>> fig.add_text('n = 12 mice', x=1, y=9.5)
    >>> fig.save('figure1.svg')
    """

    def __init__(self, width='single', height=None, style='cell'):
        self.style = get_style(style)
        self.width = self._resolve_width(width)
        self.height = height
        self._items = []          # SVG elements, in drawing order
        self._content_bottom = 0. # lowest point of the content (cm)
        self._n_panels = 0
        self._next_label = 0      # index of the next automatic label

    def _resolve_width(self, width):
        widths = self.style['widths']
        if isinstance(width, str):
            key = WIDTH_ALIASES.get(width.lower(), width.lower())
            if key == 'full':
                return max(widths.values())
            if key not in widths:
                raise ValueError(f"unknown width '{width}' for this style: "
                                 f"use one of {list(widths) + ['full']} or a "
                                 f"width in cm")
            return widths[key]
        width = float(width)
        if width > max(widths.values()):
            warnings.warn(f"width {width} cm is larger than the full page "
                          f"width of the style ({max(widths.values())} cm)")
        return width

    # ------------------------------------------------------------------
    # panels
    # ------------------------------------------------------------------
    def add_panel(self, source, x=0., y=0., width=None, height=None,
                  label=None, label_offset=(0., 0.)):
        """
        Place an SVG as a panel, its top-left corner at (x, y) in cm.

        Parameters
        ----------
        source : path, bytes or matplotlib figure
            The SVG file (or its content), or a matplotlib figure, saved as SVG.
        width, height : float or None
            Size in cm. None for both: the natural size of the SVG (keeps the
            font sizes of a matplotlib figure made at its final size). One of
            them: scaled to it. Both: scaled to fit inside, aspect kept.
        label : str, True or None
            Panel label placed at the top-left corner: a string, True for the
            next letter, None for no label.
        label_offset : (dx, dy) in cm
            Shift of the label from the top-left corner of the panel.

        Returns
        -------
        Panel(x, y, width, height), in cm.
        """
        root = _load_svg_root(source)
        (vx, vy, vw, vh), natural_width = _svg_geometry(root)

        if width is not None and height is not None:
            scale = min(width * PT_PER_CM / vw, height * PT_PER_CM / vh)
        elif width is not None:
            scale = width * PT_PER_CM / vw
        elif height is not None:
            scale = height * PT_PER_CM / vh
        else:
            scale = natural_width / vw

        self._n_panels += 1
        group = ET.Element(_tag('g'), {
            'id': f'panel{self._n_panels}',
            'transform': (f'translate({x * PT_PER_CM:.4f} {y * PT_PER_CM:.4f})'
                          f' scale({scale:.6g}) translate({-vx:g} {-vy:g})')})
        for child in root:
            if child.tag not in _DROPPED_TAGS:
                group.append(child)
        _prefix_ids(group, f'p{self._n_panels}-')
        self._check_panel_fonts(group, scale, source)
        self._items.append(group)

        panel = Panel(x, y, vw * scale / PT_PER_CM, vh * scale / PT_PER_CM)
        self._content_bottom = max(self._content_bottom, y + panel.height)

        if label is not None:
            self.add_label(None if label is True else label,
                           x + label_offset[0], y + label_offset[1])
        return panel

    def _check_panel_fonts(self, group, scale, source):
        sizes = [s * scale for s in _font_sizes(group)]
        low, high = self.style['min_font_size'], self.style['max_font_size']
        out = [s for s in sizes if not low - .05 <= s <= high + .05]
        if out:
            name = source if isinstance(source, (str, Path)) else 'panel'
            warnings.warn(
                f"{name}: font sizes {min(out):.1f}-{max(out):.1f} pt are "
                f"outside the {low:g}-{high:g} pt range of the style")

    # ------------------------------------------------------------------
    # annotations
    # ------------------------------------------------------------------
    def add_text(self, text, x, y, size=None, weight='normal',
                 fontstyle='normal', color='black', ha='left', va='baseline',
                 rotation=0., family=None, _check=True):
        """
        Add text at (x, y) in cm.

        Parameters
        ----------
        text : str
            Text; '\\n' starts a new line.
        size : float or str
            Font size in pt, or relative to the style's text size: 'x-small'
            (-2 pt), 'small' (-1 pt), 'normal', 'large' (+1 pt), 'x-large'
            (+2 pt). Default: the style's text size. A size outside the
            style's range raises a warning.
        weight : 'normal' or 'bold'
        fontstyle : 'normal' or 'italic'
        color : SVG or matplotlib color ('tab:red', 'k'...)
        ha : 'left', 'center' or 'right'
            Horizontal alignment relative to x.
        va : 'baseline', 'top', 'center' or 'bottom'
            Vertical alignment relative to y ('top' puts the top of capital
            letters at y).
        rotation : float
            Angle in degrees, counterclockwise (as in matplotlib), around (x, y).
        """
        size = self._font_size(size, self.style['font_size'])
        if _check:
            self._check_font_size(size, text)
        anchors = {'left': 'start', 'center': 'middle', 'right': 'end'}
        if ha not in anchors:
            raise ValueError("ha must be 'left', 'center' or 'right'")

        lines = str(text).split('\n')
        block = (len(lines) - 1) * _LINE_SPACING * size  # 1st to last baseline
        offsets = {
            'baseline': 0.,
            'top': _CAP_HEIGHT * size,
            'bottom': -(block + _DESCENT * size),
            'center': -(block + _DESCENT * size - _CAP_HEIGHT * size) / 2,
        }
        if va not in offsets:
            raise ValueError("va must be 'baseline', 'top', 'center' "
                             "or 'bottom'")

        x_pt, y_pt = x * PT_PER_CM, y * PT_PER_CM
        attributes = {
            'x': f'{x_pt:.4f}', 'y': f'{y_pt + offsets[va]:.4f}',
            'font-family': family or self.style['font_family'],
            'font-size': f'{size:g}', 'font-weight': weight,
            'font-style': fontstyle, 'fill': _svg_color(color),
            'text-anchor': anchors[ha]}
        if rotation:
            attributes['transform'] = \
                f'rotate({-rotation:g} {x_pt:.4f} {y_pt:.4f})'
        element = ET.Element(_tag('text'), attributes)
        if len(lines) == 1:
            element.text = lines[0]
        else:
            for i, line in enumerate(lines):
                tspan = ET.SubElement(element, _tag('tspan'), {
                    'x': f'{x_pt:.4f}',
                    'dy': '0' if i == 0 else f'{_LINE_SPACING * size:g}'})
                tspan.text = line
        self._items.append(element)
        self._content_bottom = max(
            self._content_bottom,
            y + (offsets[va] + block + _DESCENT * size) / PT_PER_CM)
        return element

    def add_label(self, text=None, x=0., y=0., size=None, **kwargs):
        """
        Add a panel label, its top-left corner at (x, y) in cm.

        text=None gives the next letter (A, B, C...). Size, weight and case
        follow the style (Cell: 8 pt, bold, uppercase). size: in pt, or
        relative to the style's label size ('x-small', 'small', 'normal',
        'large', 'x-large': -2 to +2 pt). Other arguments: as add_text.
        """
        if text is None:
            text = string.ascii_uppercase[self._next_label % 26]
        if len(text) == 1 and text.upper() in string.ascii_uppercase:
            self._next_label = string.ascii_uppercase.index(text.upper()) + 1
        case = self.style.get('label_case')
        if case == 'upper':
            text = text.upper()
        elif case == 'lower':
            text = text.lower()
        kwargs.setdefault('weight', self.style['label_weight'])
        kwargs.setdefault('va', 'top')
        size = self._font_size(size, self.style['label_size'])
        # labels may be larger than the text (Nature: 8 pt labels, 7 pt text)
        self._check_font_size(size, text, high=max(
            self.style['max_font_size'], self.style['label_size']))
        return self.add_text(text, x, y, size=size, _check=False, **kwargs)

    @staticmethod
    def _font_size(size, base):
        """Font size in pt from a size in pt, a name or None (base)."""
        if size is None:
            return base
        if isinstance(size, str):
            try:
                return base + SIZE_STEPS[size]
            except KeyError:
                raise ValueError(f"unknown size '{size}': use a size in pt "
                                 f"or one of {list(SIZE_STEPS)}") from None
        return float(size)

    def _check_font_size(self, size, text, high=None):
        low = self.style['min_font_size']
        high = self.style['max_font_size'] if high is None else high
        if not low <= size <= high:
            warnings.warn(f"'{text}': font size {size:g} pt is outside the "
                          f"{low:g}-{high:g} pt range of the style")

    # ------------------------------------------------------------------
    # output
    # ------------------------------------------------------------------
    def to_svg(self, background=None):
        """The figure as an SVG string.

        background : color of a background rectangle (default: transparent).
        """
        height = self.height if self.height is not None \
            else self._content_bottom
        max_height = self.style.get('max_height')
        if max_height is not None and height > max_height:
            warnings.warn(f"height {height:g} cm is larger than the maximum "
                          f"height of the style ({max_height:g} cm)")
        root = ET.Element(_tag('svg'), {
            'version': '1.1',
            'width': f'{self.width:g}cm', 'height': f'{height:g}cm',
            'viewBox': f'0 0 {self.width * PT_PER_CM:.4f} '
                       f'{height * PT_PER_CM:.4f}'})
        if background is not None:
            ET.SubElement(root, _tag('rect'), {
                'width': '100%', 'height': '100%', 'fill': background})
        root.extend(self._items)
        ET.indent(root)
        for text in root.iter(_tag('text')):
            # indentation inside a text element would be rendered as spaces
            if len(text):
                text.text = None
                for tspan in text:
                    tspan.tail = None
        return ET.tostring(root, encoding='unicode', xml_declaration=True)

    def save(self, path, dpi=600):
        """
        Save as .svg, or as .pdf / .png (needs the cairosvg package).

        dpi : resolution of a .png (Cell Press asks for 300-1000 dpi
              depending on the content).
        """
        path = Path(path)
        svg = self.to_svg()
        suffix = path.suffix.lower()
        if suffix == '.svg':
            path.write_text(svg, encoding='utf-8')
            return path
        if suffix not in ('.pdf', '.png'):
            raise ValueError("save as .svg, .pdf or .png")
        try:
            import cairosvg
        except ModuleNotFoundError:
            raise ModuleNotFoundError(
                "saving as .pdf or .png needs cairosvg "
                "(pip install cairosvg), or save as .svg") from None
        if suffix == '.pdf':
            cairosvg.svg2pdf(bytestring=svg.encode(), write_to=str(path))
        else:
            cairosvg.svg2png(bytestring=svg.encode(), write_to=str(path),
                             dpi=dpi)
        return path

    def _repr_svg_(self):
        # display in Jupyter / VS Code interactive, on a white page (readable
        # with a dark theme); saved files stay transparent
        return self.to_svg(background='white')
