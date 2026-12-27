"""Photo-like images of both sides of the PCB from its KiCad layers (green mask, silver pads, white silkscreen).

usage: python3 render_pcb.py [board.kicad_pcb] [output folder]     needs inkscape, numpy and Pillow
The parts are not drawn: this is the bare board.
"""
import os
import subprocess
import sys
import tempfile

import numpy as np
import pcbnew
from PIL import Image, ImageDraw

import design as D
from placement_info import H, KICAD, OX, OY, W

PX = 24         # pixels per mm
pcb = sys.argv[1] if len(sys.argv) > 1 else os.path.join(KICAD, D.PROJECT + ".kicad_pcb")
out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(KICAD, "..")
board = pcbnew.LoadBoard(pcb)
tmp = tempfile.mkdtemp()
w, h = int(W * PX), int(H * PX)


def layer(name, mirror):
    """1 where the layer has something; same scale and origin for every layer, because the outline is always plotted"""
    svg, png = os.path.join(tmp, name + ".svg"), os.path.join(tmp, name + ".png")
    subprocess.run(["kicad-cli", "pcb", "export", "svg", "--layers", name, "--black-and-white", "--page-size-mode", "2",
                    "--exclude-drawing-sheet", "--drill-shape-opt", "0", "-o", svg] + (["--mirror"] if mirror else []) + [pcb],
                   check=True, capture_output=True)
    subprocess.run(["inkscape", "-w", str(w), "-h", str(h), "-b", "white", "-o", png, svg], check=True, capture_output=True)
    return np.asarray(Image.open(png).convert("L")) < 128


def render(side):
    back = side == "back"
    cu, mask, silk = (layer(f"{'B' if back else 'F'}.{n}", back) for n in ("Cu", "Mask", "SilkS"))
    img = np.zeros((h, w, 3), np.uint8)
    img[:] = (28, 92, 40)
    img[cu] = (46, 130, 62)
    img[silk & ~mask] = (245, 245, 245)
    img[mask] = (190, 170, 120)
    img[mask & cu] = (200, 205, 205)

    img = Image.fromarray(img)
    draw = ImageDraw.Draw(img)

    def hole(pos, d):
        x, y = (pos.x / 1e6 - OX) * PX, (pos.y / 1e6 - OY) * PX
        x, r = w - x if back else x, max(1, d / 2 * PX)
        draw.ellipse((x - r, y - r, x + r, y + r), fill=(18, 18, 18))
    for fp in board.GetFootprints():
        for p in fp.Pads():
            if p.GetDrillSize().x:
                hole(p.GetPosition(), p.GetDrillSize().x / 1e6)
    for t in board.GetTracks():
        if t.Type() == pcbnew.PCB_VIA_T:        # tented: the mask covers them
            hole(t.GetPosition(), 0.12)
    m = 30
    canvas = Image.new("RGB", (w + 2 * m, h + 2 * m), (235, 235, 235))
    canvas.paste(img, (m, m))
    f = os.path.join(out, f"{D.PROJECT}_{side}.png")
    canvas.save(f)
    print(f)


render("front")
render("back")
