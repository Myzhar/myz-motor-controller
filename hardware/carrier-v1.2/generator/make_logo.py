"""Turn the MyzharBot SVG into filled silkscreen polygons (mm), as JSON."""
import json, sys
import cairosvg, cv2, numpy as np

H_MM = float(sys.argv[2]) if len(sys.argv) > 2 else 10.0
RES = 1600
cairosvg.svg2png(url=sys.argv[1], write_to="/tmp/logo_hi.png", output_width=RES, output_height=RES,
                 background_color="white")
img = cv2.imread("/tmp/logo_hi.png")
b, g, r = [img[:, :, i].astype(int) for i in range(3)]
lum = (0.299 * r + 0.587 * g + 0.114 * b)
bg = (lum > 240).astype(np.uint8)
n, lab = cv2.connectedComponents(bg, connectivity=4)
outside = np.isin(lab, np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]])))
outside &= bg.astype(bool)
inside = ~outside
ys, xs = np.nonzero(inside)
x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
px_mm = H_MM / (y1 - y0)
dark = ((lum < 62) & inside).astype(np.uint8) * 255
# black line art becomes bare board; widen it so every gap is >= ~0.16 mm
kd = max(1, int(round(0.035 / px_mm)))
dark = cv2.dilate(dark, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * kd + 1, 2 * kd + 1)))
mask = (inside & (dark == 0)).astype(np.uint8) * 255
kr = int(round(0.2 / px_mm))
ins8 = inside.astype(np.uint8) * 255
ring = cv2.subtract(ins8, cv2.erode(ins8, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * kr + 1, 2 * kr + 1))))
mask = cv2.bitwise_or(mask, ring)
# drop silk slivers narrower than ~0.16 mm
ko = max(1, int(round(0.08 / px_mm)))
mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * ko + 1, 2 * ko + 1)))
k = ko
cnts, hier = cv2.findContours(mask, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
minarea = (0.15 / px_mm) ** 2
out = []
for i, c in enumerate(cnts):
    if hier[0][i][3] != -1 or cv2.contourArea(c) < minarea:
        continue
    poly = cv2.approxPolyDP(c, 0.6, True)[:, 0, :]
    holes = []
    j = hier[0][i][2]
    while j != -1:
        if cv2.contourArea(cnts[j]) >= minarea:
            holes.append(cv2.approxPolyDP(cnts[j], 0.6, True)[:, 0, :])
        j = hier[0][j][0]
    to_mm = lambda p: [[round((x - cx) * px_mm, 4), round((y - cy) * px_mm, 4)] for x, y in p]
    out.append({"outline": to_mm(poly), "holes": [to_mm(h) for h in holes]})
w_mm = (x1 - x0) * px_mm
json.dump({"w": w_mm, "h": H_MM, "polys": out}, open(sys.argv[3] if len(sys.argv) > 3 else "logo_polys.json", "w"))
prev = np.full_like(mask, 255); prev[mask > 0] = 0
cv2.imwrite("/tmp/logo_silk_preview.png", prev[y0 - 20:y1 + 20, x0 - 20:x1 + 20])
print(f"logo {w_mm:.2f} x {H_MM:.2f} mm, {len(out)} polygons, px {px_mm*1000:.1f} um, dilate {k}px")
