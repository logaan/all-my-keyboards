from pathlib import Path
import re
import sys

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.pdfgen import canvas
from pypdf import PdfWriter

ROOT = Path(__file__).resolve().parent.parent


def split_geometry(columns, thumbs):
    positions = []
    half = columns // 2
    for row in range(3):
        for col in range(columns):
            x = col + (2 if col >= half else 0)
            positions.append((x, row, 1, 1))
    start = half - thumbs
    for col in range(thumbs * 2):
        x = start + col if col < thumbs else half + 2 + col - thumbs
        positions.append((x, 3.15, 1, 1))
    return positions


def toucan_geometry():
    positions = []
    offsets = [0.37, 0.37, 0.12, 0, 0.12, 0.24, 0.24, 0.12, 0, 0.12, 0.37, 0.37]
    for row in range(3):
        for col, offset in enumerate(offsets):
            positions.append((col + (2 if col >= 6 else 0), row + offset, 1, 1))
    positions.extend((x, y, 1, 1) for x, y in [(3.5, 3.12), (4.5, 3.12), (5.48, 3.28), (7.52, 3.28), (8.5, 3.12), (9.5, 3.12)])
    return positions


def paintbrush_geometry():
    return [(col + (1 if col >= 4 else 0), row, 1, 1) for row in range(2) for col in range(8)]


BOARDS = {
    'blank_slate': ('Blank Slate', 'config/blank_slate.keymap', [(col, row, 1, 1) for row in range(4) for col in range(12)]),
    'chocv': ('ChocV', 'config/chocv.keymap', split_geometry(10, 3)),
    'toucan': ('Toucan 2', 'config/toucan.keymap', toucan_geometry()),
    'paintbrush': ('Paintbrush', 'config/qbf_paintbrush.keymap', paintbrush_geometry()),
}


def keymaps(path):
    source = path.read_text()
    source = re.sub(r'/\*.*?\*/|//[^\n]*', '', source, flags=re.S)
    match = re.search(r'keymap\s*\{(.*)', source, re.S)
    if not match:
        raise ValueError(f'{path}: no keymap node')
    layers = []
    for m in re.finditer(r'(\w+)\s*\{\s*(.*?)\};', match.group(1), re.S):
        body = m.group(2)
        bindings = re.search(r'bindings\s*=\s*<(.*?)>\s*;', body, re.S)
        if not bindings:
            continue
        display = re.search(r'display-name\s*=\s*"([^"]+)"', body)
        name = display.group(1) if display else {'layer_0': 'Base', 'layer_1': 'Braille'}.get(m.group(1), m.group(1).replace('_layer', '').replace('_', ' ').title())
        entries = re.findall(r'&([\w]+)\s*([^&<>]*?)(?=\s*&|$)', bindings.group(1).strip(), re.S)
        layers.append((name, [(behavior, ' '.join(args.split())) for behavior, args in entries]))
    if not layers:
        raise ValueError(f'{path}: no keymap layers found')
    return layers


def label(binding):
    behavior, args = binding
    if behavior == 'kp':
        return args.replace('_', ' ')
    if behavior in ('bc', 'braille'):
        return f'Dot {args}' if args else 'Braille'
    if behavior == 'bspc':
        return 'Braille space'
    if behavior == 'bmode':
        return f'Braille mode {args}'
    if behavior == 'to':
        return f'Go to layer {args}'
    if behavior == 'trans':
        return 'Transparent'
    if behavior == 'none':
        return '-'
    if behavior == 'mo':
        return f'Hold {args}'
    if behavior == 'tog':
        return f'Toggle {args}'
    if behavior == 'bt':
        return f'BT {args.removeprefix("BT ").removeprefix("BT_")}'
    return ' '.join((behavior.replace('_', ' '), args)).strip()


def draw_key(c, x, y, size, binding):
    behavior, _ = binding
    fill = colors.HexColor('#e8f1ef') if behavior in ('bc', 'braille') else colors.HexColor('#f3f5f6')
    if behavior in ('mo', 'tog'):
        fill = colors.HexColor('#f7ead7')
    c.setFillColor(fill)
    c.setStrokeColor(colors.HexColor('#a8b5b9'))
    c.roundRect(x, y, size * .92, size * .92, 4, fill=1, stroke=1)
    text = label(binding)
    width = size * .82
    font_size = min(10, max(6, size * .21))
    while font_size > 5 and c.stringWidth(text, 'Helvetica-Bold', font_size) > width:
        font_size -= .5
    c.setFillColor(colors.HexColor('#1b3036'))
    c.setFont('Helvetica-Bold', font_size)
    c.drawCentredString(x + size * .46, y + size * .46 - font_size * .32, text)


def build(board, name, path, positions):
    layers = keymaps(path)
    for layer, bindings in layers:
        if len(bindings) != len(positions):
            raise ValueError(f'{path}: {layer} has {len(bindings)} bindings, expected {len(positions)}')
    output = ROOT / board / 'keymap.pdf'
    output.parent.mkdir(parents=True, exist_ok=True)
    c = canvas.Canvas(str(output), pagesize=landscape(A4), pageCompression=1)
    c.setTitle(f'{name} keymap')
    page_w, page_h = landscape(A4)
    max_x = max(x + w for x, y, w, h in positions)
    max_y = max(y + h for x, y, w, h in positions)
    for index, (layer, bindings) in enumerate(layers, 1):
        c.setFillColor(colors.HexColor('#17343a'))
        c.setFont('Helvetica-Bold', 23)
        c.drawString(40, page_h - 55, name)
        c.setFillColor(colors.HexColor('#557078'))
        c.setFont('Helvetica', 11)
        c.drawString(40, page_h - 75, f'{layer}  /  keymap')
        c.setStrokeColor(colors.HexColor('#cbd5d7'))
        c.line(40, page_h - 91, page_w - 40, page_h - 91)
        size = min((page_w - 100) / max_x, (page_h - 170) / max_y, 52)
        left = (page_w - max_x * size) / 2
        top = page_h - 120
        for (x, y, w, h), binding in zip(positions, bindings):
            draw_key(c, left + x * size, top - (y + h) * size, size, binding)
        c.setFillColor(colors.HexColor('#657b80'))
        c.setFont('Helvetica', 9)
        if any(behavior == 'bmode' for behavior, args in bindings):
            c.drawString(40, 56, 'Braille mode: tap to switch layers; hold for momentary access.')
        c.setFont('Helvetica', 8)
        c.drawString(40, 30, 'Keymap generated from the ZMK configuration')
        c.drawRightString(page_w - 40, 30, f'{index} / {len(layers)}')
        c.showPage()
    c.save()
    print(output)
    return output


def main():
    selected = sys.argv[1:] or list(BOARDS)
    outputs = []
    for board in selected:
        if board not in BOARDS:
            raise ValueError(f'Unknown keyboard: {board}')
        name, relative, positions = BOARDS[board]
        outputs.append(build(board, name, ROOT / board / relative, positions))
    if not sys.argv[1:]:
        writer = PdfWriter()
        for output in outputs:
            writer.append(str(output))
        combined = ROOT / 'keymaps.pdf'
        with combined.open('wb') as stream:
            writer.write(stream)
        print(combined)


if __name__ == '__main__':
    main()
