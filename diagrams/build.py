from pathlib import Path
import re
import math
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
    for x, y, angle, rx, ry in [(3.5, 3.12, 0, 0, 0), (4.5, 3.12, 12, 4.5, 4.12), (5.48, 3.28, 24, 5.48, 4.33), (7.52, 3.28, -24, 8.52, 4.33), (8.5, 3.12, -12, 9.5, 4.12), (9.5, 3.12, 0, 0, 0)]:
        radians = math.radians(angle)
        cx, cy = x + .5, y + .5
        if angle:
            cx, cy = (rx + math.cos(radians) * (cx - rx) - math.sin(radians) * (cy - ry),
                      ry + math.sin(radians) * (cx - rx) + math.cos(radians) * (cy - ry))
        positions.append((cx - .5, cy - .5, 1, 1, angle))
    return positions


def paintbrush_geometry():
    return [(col + (1 if col >= 4 else 0), row, 1, 1) for row in range(2) for col in range(8)]


def sofle_geometry():
    offsets = [.5, .375, .125, 0, .125, .25, .25, .125, 0, .125, .375, .5]
    positions = [(col + (4.5 if col >= 6 else 0), row + offset, 1, 1) for row in range(3) for col, offset in enumerate(offsets)]
    positions.extend([(col, 3 + offsets[col], 1, 1) for col in range(6)])
    positions.extend([(6, 2.75, 1, 1), (9.5, 2.75, 1, 1)])
    positions.extend([(col + 4.5, 3 + offsets[col], 1, 1) for col in range(6, 12)])
    positions.extend((x, y, 1, h) for x, y, h in [(1.5,4.375,1),(2.5,4.125,1),(3.5,4.15,1),(4.5,4.25,1),(6,4.25,1.5),(9.5,4.25,1.5),(11,4.25,1),(12,4.15,1),(13,4.125,1),(14,4.375,1)])
    return positions


BOARDS = {
    'blank_slate': ('Blank Slate', 'config/blank_slate.keymap', [(col, row, 1, 1) for row in range(4) for col in range(12)]),
    'chocv': ('ChocV', 'config/chocv.keymap', [(0.132, 0.0, 1, 1, -4.0), (1.29, 0.122, 1, 1, -8.0), (2.28, 0.261, 1, 1, -8.0), (3.27, 0.401, 1, 1, -8.0), (4.26, 0.54, 1, 1, -8.0), (6.493, 0.54, 1, 1, 8.0), (7.483, 0.401, 1, 1, 8.0), (8.474, 0.261, 1, 1, 8.0), (9.464, 0.122, 1, 1, 8.0), (10.622, 0.001, 1, 1, 4.0), (0.066, 0.943, 1, 1, -4.0), (1.158, 1.057, 1, 1, -8.0), (2.148, 1.197, 1, 1, -8.0), (3.139, 1.336, 1, 1, -8.0), (4.129, 1.475, 1, 1, -8.0), (6.625, 1.475, 1, 1, 8.0), (7.615, 1.336, 1, 1, 8.0), (8.605, 1.197, 1, 1, 8.0), (9.595, 1.057, 1, 1, 8.0), (10.688, 0.943, 1, 1, 4.0), (0.0, 1.885, 1, 1, -4.0), (1.027, 1.993, 1, 1, -8.0), (2.017, 2.132, 1, 1, -8.0), (3.007, 2.271, 1, 1, -8.0), (3.998, 2.41, 1, 1, -8.0), (6.756, 2.41, 1, 1, 8.0), (7.746, 2.271, 1, 1, 8.0), (8.737, 2.132, 1, 1, 8.0), (9.727, 1.993, 1, 1, 8.0), (10.754, 1.885, 1, 1, 4.0), (1.886, 3.067, 1, 1, -8.0), (2.876, 3.206, 1, 1, -8.0), (3.866, 3.346, 1, 1, -8.0), (6.888, 3.346, 1, 1, 8.0), (7.878, 3.206, 1, 1, 8.0), (8.868, 3.067, 1, 1, 8.0)]),
    'toucan': ('Toucan 2', 'config/toucan.keymap', toucan_geometry()),
    'sofle': ('Sofle Choc', 'config/sofle.keymap', sofle_geometry()),
    'viterbi': ('Viterbi', 'config/viterbi.keymap', [(col + (2 if col >= 7 else 0), row, 1, 1) for row in range(5) for col in range(14)]),
    'keyball61': ('Keyball 61', 'config/keyball61.keymap', [(0.0, 0.614, 1, 1, 0), (1.0, 0.614, 1, 1, 0), (2.0, 0.247, 1, 1, 0), (3.0, 0.0, 1, 1, 0), (4.0, 0.131, 1, 1, 0), (5.0, 0.262, 1, 1, 0), (9.95, 0.262, 1, 1, 0), (10.95, 0.131, 1, 1, 0), (11.95, 0.0, 1, 1, 0), (12.95, 0.247, 1, 1, 0), (13.95, 0.614, 1, 1, 0), (14.95, 0.614, 1, 1, 0), (0.0, 1.614, 1, 1, 0), (1.0, 1.614, 1, 1, 0), (2.0, 1.247, 1, 1, 0), (3.0, 1.0, 1, 1, 0), (4.0, 1.131, 1, 1, 0), (5.0, 1.262, 1, 1, 0), (9.95, 1.262, 1, 1, 0), (10.95, 1.131, 1, 1, 0), (11.95, 1.0, 1, 1, 0), (12.95, 1.247, 1, 1, 0), (13.95, 1.614, 1, 1, 0), (14.95, 1.614, 1, 1, 0), (0.0, 2.614, 1, 1, 0), (1.0, 2.614, 1, 1, 0), (2.0, 2.247, 1, 1, 0), (3.0, 2.0, 1, 1, 0), (4.0, 2.131, 1, 1, 0), (5.0, 2.262, 1, 1, 0), (9.95, 2.262, 1, 1, 0), (10.95, 2.131, 1, 1, 0), (11.95, 2.0, 1, 1, 0), (12.95, 2.247, 1, 1, 0), (13.95, 2.614, 1, 1, 0), (14.95, 2.614, 1, 1, 0), (0.0, 3.614, 1, 1, 0), (1.0, 3.614, 1, 1, 0), (2.0, 3.247, 1, 1, 0), (3.0, 3.0, 1, 1, 0), (4.0, 3.131, 1, 1, 0), (5.0, 3.262, 1, 1, 0), (6.0, 3.446, 1, 1, 0), (8.95, 3.446, 1, 1, 0), (9.95, 3.262, 1, 1, 0), (10.95, 3.131, 1, 1, 0), (11.95, 3.0, 1, 1, 0), (12.95, 3.247, 1, 1, 0), (13.95, 3.614, 1, 1, 0), (14.95, 3.614, 1, 1, 0), (0.0, 4.614, 1, 1, 0), (1.0, 4.614, 1, 1, 0), (2.0, 4.247, 1, 1, 0), (3.0, 4.0, 1, 1, 0), (4.21, 4.509, 1, 1, -180.0), (5.342, 4.604, 1, 1, 170.0), (6.44, 4.893, 1, 1, 160.0), (8.51, 4.893, 1, 1, -160.0), (9.608, 4.604, 1, 1, -170.0), (13.95, 4.614, 1, 1, 0), (14.95, 4.614, 1, 1, 0)]),
    'keychron_k0_max': ('Keychron K0 Max', 'config/k0_max.keymap', [(x, 4.25 if y == 5.25 and x == 4.25 else y, w, h) for y, cols in [(0, [(0,1,1),(1.25,1,1),(2.25,1,1),(3.25,1,1),(4.25,1,1)]), (1.25, [(0,1,1),(1.25,1,1),(2.25,1,1),(3.25,1,1),(4.25,1,1)]), (2.25, [(0,1,1),(1.25,1,1),(2.25,1,1),(3.25,1,1),(4.25,1,2)]), (3.25, [(0,1,1),(1.25,1,1),(2.25,1,1),(3.25,1,1)]), (4.25, [(0,1,1),(1.25,1,1),(2.25,1,1),(3.25,1,1)]), (5.25, [(0,1,1),(1.25,2,1),(3.25,1,1),(4.25,1,2)])] for x,w,h in cols]),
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


def draw_key(c, x, y, size, binding, angle=0, height=1, key_width=1):
    c.saveState()
    c.translate(x + size * .46, y + size * .46)
    c.rotate(-angle)
    c.translate(-size * .46, -size * .46)
    x, y = 0, 0
    behavior, _ = binding
    fill = colors.HexColor('#e8f1ef') if behavior in ('bc', 'braille') else colors.HexColor('#f3f5f6')
    if behavior in ('mo', 'tog'):
        fill = colors.HexColor('#f7ead7')
    c.setFillColor(fill)
    c.setStrokeColor(colors.HexColor('#a8b5b9'))
    c.roundRect(x, y, size * (key_width - .08), size * (height - .08), 4, fill=1, stroke=1)
    text = label(binding)
    width = size * (key_width - .18)
    font_size = min(16, max(7, size * .21))
    while font_size > 5 and c.stringWidth(text, 'Helvetica-Bold', font_size) > width:
        font_size -= .5
    c.setFillColor(colors.HexColor('#1b3036'))
    c.setFont('Helvetica-Bold', font_size)
    c.drawCentredString(x + size * (key_width - .08) / 2, y + size * (height - .08) / 2 - font_size * .32, text)
    c.restoreState()


def build(board, name, path, positions):
    layers = keymaps(path)
    for layer, bindings in layers:
        if len(bindings) != len(positions):
            raise ValueError(f'{path}: {layer} has {len(bindings)} bindings, expected {len(positions)}')
    output = ROOT / board / 'keymap.pdf'
    output.parent.mkdir(parents=True, exist_ok=True)
    c = canvas.Canvas(str(output), pagesize=landscape(A4), pageCompression=1, invariant=1)
    c.setTitle(f'{name} keymap')
    page_w, page_h = landscape(A4)
    bounds = []
    for position in positions:
        x, y, w, h = position[:4]
        angle = math.radians((position[4] + 90) % 180 - 90 if len(position) > 4 else 0)
        half_x = (abs(math.cos(angle)) * w + abs(math.sin(angle)) * h) / 2
        half_y = (abs(math.sin(angle)) * w + abs(math.cos(angle)) * h) / 2
        bounds.append((x + w / 2 - half_x, y + h / 2 - half_y, x + w / 2 + half_x, y + h / 2 + half_y))
    min_x = min(b[0] for b in bounds)
    min_y = min(b[1] for b in bounds)
    max_x = max(b[2] for b in bounds)
    max_y = max(b[3] for b in bounds)
    for index, (layer, bindings) in enumerate(layers, 1):
        c.setFillColor(colors.HexColor('#17343a'))
        c.setFont('Helvetica-Bold', 23)
        c.drawString(40, page_h - 40, name)
        c.setFillColor(colors.HexColor('#557078'))
        c.setFont('Helvetica', 11)
        c.drawString(40, page_h - 56, f'{layer}  /  keymap')
        c.setStrokeColor(colors.HexColor('#cbd5d7'))
        c.line(40, page_h - 68, page_w - 40, page_h - 68)
        available_width = page_w - 80
        available_height = page_h - 130
        size = min(available_width / (max_x - min_x), available_height / (max_y - min_y))
        left = (page_w - (max_x - min_x) * size) / 2 - min_x * size
        top = 55 + (available_height + (max_y - min_y) * size) / 2 + min_y * size
        for position, binding in zip(positions, bindings):
            x, y, w, h = position[:4]
            angle = (position[4] + 90) % 180 - 90 if len(position) > 4 else 0
            draw_size = size * .88 if board == "chocv" else size
            inset = (size - draw_size) / 2
            draw_key(c, left + x * size + inset, top - (y + h) * size + inset, draw_size, binding, angle, h, w)
        c.setFillColor(colors.HexColor('#657b80'))
        c.setFont('Helvetica', 9)
        if board != 'paintbrush' and any(behavior == 'bmode' for behavior, args in bindings):
            c.drawString(40, 42, 'Braille mode: tap to switch layers; hold for momentary access.')
        if board == 'paintbrush':
            c.drawRightString(page_w - 40, 42, 'Braille-only layout')
        if board == 'keychron_k0_max':
            c.drawRightString(page_w - 40, 42, 'USB only  |  Encoder: volume down / up')
        if board == 'keyball61':
            c.drawRightString(page_w - 40, 42, 'Right trackball: pointing input not enabled')
        if board == 'sofle':
            c.drawRightString(page_w - 40, 42, 'nice!nano replacement  |  Encoders: volume down / up')
        if board == 'viterbi':
            c.drawRightString(page_w - 40, 42, 'Assumes nice!nano-compatible controllers')
        c.setFont('Helvetica', 8)
        c.drawString(40, 25, 'Keymap generated from the ZMK configuration')
        c.drawRightString(page_w - 40, 25, f'{index} / {len(layers)}')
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
