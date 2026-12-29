import sys
import warnings
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from figures import Figure, PT_PER_CM, mpl  # noqa: E402

SVG = '{http://www.w3.org/2000/svg}'


def simple_svg(width='100pt', height='50pt', viewbox='0 0 100 50',
               text_size=7):
    vb = f' viewBox="{viewbox}"' if viewbox else ''
    return (f'<svg xmlns="http://www.w3.org/2000/svg" '
            f'xmlns:xlink="http://www.w3.org/1999/xlink" width="{width}" '
            f'height="{height}"{vb}>'
            '<defs><clipPath id="c"><rect width="10" height="10"/></clipPath>'
            '<path id="m" d="M0 0L1 1"/></defs>'
            '<g clip-path="url(#c)"><use xlink:href="#m"/></g>'
            f'<text style="font: {text_size}px \'Arial\'">t</text>'
            '</svg>').encode()


def parse(fig):
    return ET.fromstring(fig.to_svg().split('?>', 1)[1])


@pytest.mark.parametrize('width, cm', [('single', 8.5), ('1.5', 11.4),
                                       ('double', 17.4), ('full', 17.4),
                                       (12.3, 12.3)])
def test_widths(width, cm):
    fig = Figure(width, height=5)
    root = parse(fig)
    assert fig.width == cm
    assert root.get('width') == f'{cm:g}cm'
    assert float(root.get('viewBox').split()[2]) == pytest.approx(
        cm * PT_PER_CM, abs=1e-3)


def test_bad_width():
    with pytest.raises(ValueError):
        Figure('triple')
    with pytest.warns(UserWarning):
        Figure(20)


@pytest.mark.filterwarnings('ignore:.*outside')
def test_panel_natural_and_scaled_size():
    fig = Figure('double', height=5)
    p = fig.add_panel(simple_svg(), x=1, y=2)
    assert p.width == pytest.approx(100 / PT_PER_CM)
    assert p.height == pytest.approx(50 / PT_PER_CM)
    p = fig.add_panel(simple_svg(), x=0, y=0, width=4)
    assert (p.width, p.height) == (pytest.approx(4), pytest.approx(2))
    p = fig.add_panel(simple_svg(), x=0, y=0, width=4, height=1)  # fit
    assert (p.width, p.height) == (pytest.approx(2), pytest.approx(1))


@pytest.mark.filterwarnings('ignore:.*outside')
def test_panel_without_viewbox_in_px():
    fig = Figure('single')
    p = fig.add_panel(simple_svg('200px', '100px', viewbox=None))
    assert p.width == pytest.approx(150 / PT_PER_CM)


def test_ids_are_unique_and_references_follow():
    fig = Figure('single', height=5)
    fig.add_panel(simple_svg())
    fig.add_panel(simple_svg(), x=4)
    root = parse(fig)
    ids = [el.get('id') for el in root.iter() if el.get('id')]
    assert len(ids) == len(set(ids))
    groups = root.findall(f'{SVG}g')
    assert groups[1].find(f'.//{SVG}g').get('clip-path') == 'url(#p2-c)'
    use = groups[1].find(f'.//{SVG}use')
    assert use.get('{http://www.w3.org/1999/xlink}href') == '#p2-m'


def test_labels_follow_style():
    fig = Figure('single', height=5)
    fig.add_panel(simple_svg(), label=True)
    fig.add_panel(simple_svg(), label='c')
    fig.add_label(x=1, y=1)
    texts = parse(fig).findall(f'{SVG}text')
    assert [t.text for t in texts] == ['A', 'C', 'D']
    assert all(t.get('font-weight') == 'bold' for t in texts)
    assert all(t.get('font-size') == '8' for t in texts)
    assert texts[0].get('font-family').startswith('Arial')


def test_text_options_and_font_size_warning():
    fig = Figure('single', height=5)
    t = fig.add_text('two\nlines', 2, 3, ha='center', rotation=90)
    assert t.get('text-anchor') == 'middle'
    assert t.get('transform').startswith('rotate(-90')
    assert [s.text for s in t] == ['two', 'lines']
    with pytest.warns(UserWarning, match='outside'):
        fig.add_text('tiny', 0, 0, size=4)


def test_panel_font_check():
    fig = Figure('single')
    with warnings.catch_warnings():
        warnings.simplefilter('error')
        fig.add_panel(simple_svg())  # 7 pt at natural size: fine
    with pytest.warns(UserWarning, match='outside'):
        fig.add_panel(simple_svg(), width=10)  # scaled up: 7 * 10/3.5 pt


def test_height_fits_content():
    fig = Figure('single')
    fig.add_panel(simple_svg(), y=1)
    assert parse(fig).get('height') == f'{1 + 50 / PT_PER_CM:g}cm'


def test_matplotlib_panels(tmp_path):
    # matplotlib.figure.Figure keeps the exact size (pyplot with an
    # interactive backend rounds it to whole screen pixels)
    mfig = pytest.importorskip('matplotlib.figure')
    mpl.set_style()
    fig = Figure('1.5', height=5)
    for i in range(2):
        f = mfig.Figure(figsize=mpl.figsize(5, 4))
        ax = f.subplots()
        ax.plot([0, 1], [0, 1])
        ax.set_xlabel('time (s)')
        with warnings.catch_warnings():
            warnings.simplefilter('error')
            p = fig.add_panel(f, x=5.5 * i, y=.5, label=True)
        assert p.width == pytest.approx(5)
    out = fig.save(tmp_path / 'fig.svg')
    root = ET.parse(out).getroot()
    ids = [el.get('id') for el in root.iter() if el.get('id')]
    assert len(ids) == len(set(ids))
    assert root.get('width') == '11.4cm'


def test_background_only_in_preview():
    fig = Figure('single', height=2)
    assert 'rect' not in fig.to_svg()
    assert 'fill="white"' in fig._repr_svg_()


def test_multiline_text_has_no_whitespace_and_colors_convert():
    pytest.importorskip('matplotlib')
    fig = Figure('single', height=2)
    fig.add_text('a\nb', 1, 1, ha='center', color='tab:red')
    text = parse(fig).find(f'{SVG}text')
    assert text.text is None and all(s.tail is None for s in text)
    assert text.get('fill') == '#d62728'


def test_default_panel_size_from_style(tmp_path):
    mfig = pytest.importorskip('matplotlib.figure')
    mpl.set_style()
    f = mfig.Figure()  # default size and constrained layout from the style
    ax = f.subplots()
    ax.plot([0, 1], [0, 1])
    ax.set_xlabel('time (s)')
    ax.set_ylabel('rate (Hz)')
    f.savefig(tmp_path / 'panel.svg')
    fig = Figure('single')
    with warnings.catch_warnings():
        warnings.simplefilter('error')  # fonts in range
        p = fig.add_panel(tmp_path / 'panel.svg')
    assert (p.width, p.height) == (pytest.approx(2.8), pytest.approx(2.5))
    assert 3 * p.width <= fig.width  # three fit a single column


@pytest.mark.parametrize('width, cm', [('single', 8.9), ('1.5', 12.),
                                       ('double', 18.3)])
def test_nature_widths(width, cm):
    assert Figure(width, style='nature').width == cm


def test_nature_labels_and_text_sizes():
    fig = Figure('single', height=5, style='nature')
    with warnings.catch_warnings():
        warnings.simplefilter('error')  # 8 pt labels are fine in Nature
        fig.add_panel(simple_svg(), label=True)
        fig.add_label('B', x=4, y=0)
        fig.add_text('5 pt is fine', 0, 4, size=5)
    texts = parse(fig).findall(f'{SVG}text')
    assert [t.text for t in texts[:2]] == ['a', 'b']
    assert texts[0].get('font-size') == '8'
    with pytest.warns(UserWarning, match='outside'):
        fig.add_text('8 pt text is too large', 0, 4.5, size=8)


def test_max_height():
    with pytest.warns(UserWarning, match='maximum height'):
        Figure('single', height=18, style='nature').to_svg()
    with warnings.catch_warnings():
        warnings.simplefilter('error')
        Figure('single', height=18).to_svg()  # no limit set for Cell


def test_mpl_nature_style():
    rc = mpl.rc_params('nature')
    assert rc['font.size'] == 7 and rc['xtick.labelsize'] == 7
    assert rc['legend.fontsize'] == 6
    assert rc['figure.figsize'] == pytest.approx(mpl.figsize(2.9, 2.5))
    assert 3 * 2.9 <= Figure('single', style='nature').width


@pytest.mark.parametrize('name, pt', [('x-small', 5), ('small', 6),
                                      ('normal', 7), ('large', 8),
                                      ('x-large', 9)])
def test_named_text_sizes(name, pt):
    fig = Figure('single', height=2)
    with warnings.catch_warnings():
        warnings.simplefilter('ignore')  # 5 and 9 pt are out of range
        t = fig.add_text('t', 1, 1, size=name)
    assert t.get('font-size') == f'{pt:g}'


def test_named_label_sizes_and_errors():
    fig = Figure('single', height=2)
    assert fig.add_label(size='small').get('font-size') == '7'
    with pytest.warns(UserWarning, match='outside'):
        fig.add_label(size='large')  # 9 pt
    with pytest.raises(ValueError):
        fig.add_text('t', 0, 0, size='huge')


@pytest.mark.parametrize('width, cm', [('single', 5.7), ('1', 5.7),
                                       ('double', 12.1), ('triple', 18.4),
                                       ('3', 18.4), ('full', 18.4)])
def test_science_widths(width, cm):
    assert Figure(width, style='science').width == cm


def test_science_has_no_1_5_column_and_labels():
    with pytest.raises(ValueError, match='triple'):
        Figure('1.5', style='science')
    fig = Figure('single', height=3, style='science')
    assert fig.add_label('a').text == 'A'
    with warnings.catch_warnings():
        warnings.simplefilter('error')
        fig.add_text('5 pt is fine', 0, 2, size=5)
    assert 2 * mpl.rc_params('science')['figure.figsize'][0] * 2.54 \
        <= fig.width
