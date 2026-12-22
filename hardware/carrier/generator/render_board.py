"""Photo-like top and bottom renders of the carrier from its KiCad layers (green mask, HASL, white silk)."""
import os
import subprocess

import cairosvg
import cv2
import numpy as np
import pcbnew

PX_MM = 40  # render resolution
OUT = "render"
os.makedirs(OUT, exist_ok=True)

board = pcbnew.LoadBoard("carrier.kicad_pcb")
bb = board.GetBoardEdgesBoundingBox()
x0, y0 = pcbnew.ToMM(bb.GetX()), pcbnew.ToMM(bb.GetY())
w_mm, h_mm = pcbnew.ToMM(bb.GetWidth()), pcbnew.ToMM(bb.GetHeight())
W, H = int(round(w_mm * PX_MM)), int(round(h_mm * PX_MM))


def layer_mask(layer, mirror):
    svg = f"{OUT}/{layer.replace('.', '_')}{'_m' if mirror else ''}.svg"
    args = ["kicad-cli", "pcb", "export", "svg", "--layers", layer, "--black-and-white",
            "--page-size-mode", "2", "--exclude-drawing-sheet", "--drill-shape-opt", "0", "-o", svg]
    if mirror:
        args.append("--mirror")
    subprocess.run(args + ["carrier.kicad_pcb"], check=True, capture_output=True)
    png = cairosvg.svg2png(url=svg, output_width=W, output_height=H, background_color="white")
    img = cv2.imdecode(np.frombuffer(png, np.uint8), cv2.IMREAD_GRAYSCALE)
    return (img < 128).astype(np.uint8)


def render(side):
    mirror = side == "bottom"
    p = "F" if side == "top" else "B"
    cu, mask_open, silk = (layer_mask(f"{p}.{n}", mirror) for n in ("Cu", "Mask", "SilkS"))
    edge = layer_mask("Edge.Cuts", mirror)
    # board area: flood fill from the centre inside the outline
    ff = (1 - edge).astype(np.uint8) * 255
    fmask = np.zeros((H + 2, W + 2), np.uint8)
    cv2.floodFill(ff, fmask, (W // 2, H // 2), 128)
    board_area = ((ff == 128) | (edge == 1)).astype(np.uint8)

    img = np.zeros((H, W, 3), np.uint8)
    img[:] = (16, 16, 16)  # background (BGR)
    laminate_masked = np.array((40, 92, 28), np.uint8)    # dark green mask over FR-4
    copper_masked = np.array((60, 128, 44), np.uint8)     # lighter green over copper
    hasl = np.array((205, 205, 200), np.uint8)            # silver lead-free HASL
    fr4 = np.array((120, 170, 190), np.uint8)             # bare FR-4 in mask openings
    silk_c = np.array((245, 245, 245), np.uint8)
    b = board_area == 1
    img[b] = laminate_masked
    img[b & (cu == 1)] = copper_masked
    img[b & (mask_open == 1)] = fr4
    img[b & (mask_open == 1) & (cu == 1)] = hasl
    img[b & (silk == 1) & (mask_open == 0)] = silk_c

    # drill holes
    def to_px(x, y):
        u = (x - x0) * PX_MM
        if mirror:
            u = W - u
        return int(round(u)), int(round((y - y0) * PX_MM))
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            d = pcbnew.ToMM(pad.GetDrillSize().x)
            if d > 0:
                pos = pad.GetPosition()
                cv2.circle(img, to_px(pcbnew.ToMM(pos.x), pcbnew.ToMM(pos.y)), int(d / 2 * PX_MM),
                           (16, 16, 16), -1, cv2.LINE_AA)
    for t in board.GetTracks():
        if t.GetClass() == "PCB_VIA":
            pos = t.GetPosition()
            d = pcbnew.ToMM(t.GetDrillValue())
            cv2.circle(img, to_px(pcbnew.ToMM(pos.x), pcbnew.ToMM(pos.y)), max(1, int(d / 2 * PX_MM)),
                       (16, 16, 16), -1, cv2.LINE_AA)
    # soft edge shading for a little depth
    img = cv2.GaussianBlur(img, (3, 3), 0)
    pad = 60
    canvas = np.zeros((H + 2 * pad, W + 2 * pad, 3), np.uint8)
    canvas[:] = (23, 17, 13)
    canvas[pad:pad + H, pad:pad + W] = img
    cv2.imwrite(f"{OUT}/carrier-{side}.png", canvas)
    print(side, canvas.shape)


render("top")
render("bottom")
