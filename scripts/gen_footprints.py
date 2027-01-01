"""Footprints of the JST PA top entry headers with boss (BnnB-PASK-1), which KiCad does not have, and their 3D envelopes.

Dimensions from JST's ePA.pdf (docs/datasheets/), pages 3 and 9, board seen from the component side:
pin holes 0.7 +0.1/0 mm on a 2.0 mm pitch; boss hole 1.1 +0.1/0 mm, 1.5 mm beyond pin 1 and 1.7 mm off the pin row;
body: 2.0 mm beyond the end pins, 2.2 mm from the pin row on the boss side, 5.3 mm deep, 7.7 mm high.
The origin is pin 1, the other pins go towards +x, the boss is on the +y side and the latch on the -y side.
Writes kicad/MyzharBot.pretty/, kicad/MyzharBot.3dshapes/ (a plain box: size only, not the real shape) and kicad/fp-lib-table.
"""
import os

KICAD = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "hardware", "motor-sensor-control", "kicad")
PITCH, DRILL, BOSS = 2.0, 0.75, 1.15        # hole sizes in the middle of JST's tolerance
PAD = 1.2, 1.75
Y0, Y1, HEIGHT = 2.2 - 5.3, 2.2, 7.7


def line(layer, w, *pts):
    return "".join(f"  (fp_line (start {a[0]:g} {a[1]:g}) (end {b[0]:g} {b[1]:g}) (stroke (width {w}) (type solid)) (layer {layer}))\n"
                   for a, b in zip(pts, pts[1:]))


def rect(layer, w, x0, y0, x1, y1):
    return line(layer, w, (x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0))


def footprint(n):
    name = f"JST_PA_B{n:02d}B-PASK-1_1x{n:02d}_P2.00mm_Vertical"
    x0, x1 = -2.0, PITCH * (n - 1) + 2.0
    s = (f'(footprint "{name}" (version 20221018) (generator gen_footprints)\n  (layer "F.Cu")\n'
         f'  (descr "JST PA header with boss, top entry, B{n:02d}B-PASK-1, {n} circuits, 2.0 mm pitch (JST ePA.pdf)")\n'
         '  (tags "connector JST PA vertical boss")\n  (attr through_hole)\n')
    for what, text, y, layer in (("reference", "REF**", Y0 - 1.3, "F.SilkS"), ("value", name, Y1 + 1.3, "F.Fab")):
        s += f'  (fp_text {what} "{text}" (at {(x0 + x1) / 2:g} {y:g}) (layer "{layer}") (effects (font (size 1 1) (thickness 0.15))))\n'
    s += rect("F.Fab", 0.1, x0, Y0, x1, Y1)
    s += rect("F.SilkS", 0.12, x0 - 0.2, Y0 - 0.2, x1 + 0.2, Y1 + 0.2)
    s += line("F.SilkS", 0.12, (x0 - 0.5, Y0 + 0.95), (x0 - 0.5, Y0 - 0.5), (x0 + 0.95, Y0 - 0.5))         # pin 1 corner
    s += line("F.Fab", 0.1, (-0.6, Y0), (0, Y0 + 0.85), (0.6, Y0))
    s += rect("F.CrtYd", 0.05, x0 - 0.5, Y0 - 0.5, x1 + 0.5, Y1 + 0.5)
    s += f'  (pad "" np_thru_hole circle (at -1.5 1.7) (size {BOSS} {BOSS}) (drill {BOSS}) (layers "*.Cu" "*.Mask"))\n'
    for i in range(n):
        s += (f'  (pad "{i + 1}" thru_hole {"roundrect" if i == 0 else "oval"} (at {PITCH * i:g} 0) (size {PAD[0]} {PAD[1]}) (drill {DRILL}) '
              f'(layers "*.Cu" "*.Mask"){" (roundrect_rratio 0.2)" if i == 0 else ""})\n')
    s += f'  (model "${{KIPRJMOD}}/MyzharBot.3dshapes/{name}.step" (offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))\n)\n'
    return name, s, (x0, -Y1, 0.0, x1, -Y0, HEIGHT)       # 3D: y up


def step_box(name, x0, y0, z0, x1, y1, z1):
    """A box as a STEP AP214 solid"""
    ent = []

    def e(s):
        ent.append(s)
        return f"#{len(ent)}"
    point = lambda p: e("CARTESIAN_POINT('',(%.4f,%.4f,%.4f))" % p)
    direction = lambda d: e("DIRECTION('',(%.1f,%.1f,%.1f))" % d)
    corners = [(x, y, z) for z in (z0, z1) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    vertex = [e(f"VERTEX_POINT('',{point(c)})") for c in corners]
    edges = {}

    def edge(a, b):
        if (b, a) in edges:
            return e(f"ORIENTED_EDGE('',*,*,{edges[b, a]},.F.)")
        if (a, b) not in edges:
            d = [q - p for p, q in zip(corners[a], corners[b])]
            n = sum(abs(v) for v in d)
            vec = e(f"VECTOR('',{direction(tuple(v / n for v in d))},1.)")
            edges[a, b] = e(f"EDGE_CURVE('',{vertex[a]},{vertex[b]},{e(f'LINE({chr(39) * 2},{point(corners[a])},{vec})')},.T.)")
        return e(f"ORIENTED_EDGE('',*,*,{edges[a, b]},.T.)")
    faces = []
    for loop, normal, ref in (((0, 3, 2, 1), (0, 0, -1), (1, 0, 0)), ((4, 5, 6, 7), (0, 0, 1), (1, 0, 0)), ((0, 1, 5, 4), (0, -1, 0), (1, 0, 0)),
                              ((1, 2, 6, 5), (1, 0, 0), (0, 1, 0)), ((2, 3, 7, 6), (0, 1, 0), (1, 0, 0)), ((3, 0, 4, 7), (-1, 0, 0), (0, 1, 0))):
        es = ",".join(edge(a, b) for a, b in zip(loop, loop[1:] + loop[:1]))
        bound = e(f"FACE_OUTER_BOUND('',{e(f'EDGE_LOOP({chr(39) * 2},({es}))')},.T.)")
        ax = e(f"AXIS2_PLACEMENT_3D('',{point(corners[loop[0]])},{direction(normal)},{direction(ref)})")
        faces.append(e(f"ADVANCED_FACE('',({bound}),{e(f'PLANE({chr(39) * 2},{ax})')},.T.)"))
    solid = e(f"MANIFOLD_SOLID_BREP('{name}',{e(f'CLOSED_SHELL({chr(39) * 2},(' + ','.join(faces) + '))')})")
    origin = e(f"AXIS2_PLACEMENT_3D('',{point((0, 0, 0))},{direction((0, 0, 1))},{direction((1, 0, 0))})")
    mmu, rad, sr = (e("(LENGTH_UNIT() NAMED_UNIT(*) SI_UNIT(.MILLI.,.METRE.))"), e("(NAMED_UNIT(*) PLANE_ANGLE_UNIT() SI_UNIT($,.RADIAN.))"),
                    e("(NAMED_UNIT(*) SI_UNIT($,.STERADIAN.) SOLID_ANGLE_UNIT())"))
    unc = e(f"UNCERTAINTY_MEASURE_WITH_UNIT(LENGTH_MEASURE(1.E-05),{mmu},'distance_accuracy_value','')")
    ctx = e(f"(GEOMETRIC_REPRESENTATION_CONTEXT(3) GLOBAL_UNCERTAINTY_ASSIGNED_CONTEXT(({unc})) "
            f"GLOBAL_UNIT_ASSIGNED_CONTEXT(({mmu},{rad},{sr})) REPRESENTATION_CONTEXT('',''))")
    colour = e("COLOUR_RGB('',0.93,0.91,0.85)")
    style = e(f"FILL_AREA_STYLE('',({e(f'FILL_AREA_STYLE_COLOUR({chr(39) * 2},{colour})')}))")
    style = e(f"PRESENTATION_STYLE_ASSIGNMENT(({e(f'SURFACE_STYLE_USAGE(.BOTH.,' + e(f'SURFACE_SIDE_STYLE({chr(39) * 2},(' + e(f'SURFACE_STYLE_FILL_AREA({style})') + '))') + ')')}))")
    styled = e(f"STYLED_ITEM('',({style}),{solid})")
    e(f"MECHANICAL_DESIGN_GEOMETRIC_PRESENTATION_REPRESENTATION('',({styled}),{ctx})")
    shape = e(f"ADVANCED_BREP_SHAPE_REPRESENTATION('',({origin},{solid}),{ctx})")
    app = e("APPLICATION_CONTEXT('core data for automotive mechanical design processes')")
    e(f"APPLICATION_PROTOCOL_DEFINITION('international standard','automotive_design',2000,{app})")
    product = e(f"PRODUCT('{name}','{name}','',({e(f'PRODUCT_CONTEXT({chr(39) * 2},{app},{chr(39)}mechanical{chr(39)})')}))")
    e(f"PRODUCT_RELATED_PRODUCT_CATEGORY('part',$,({product}))")
    pd = e(f"PRODUCT_DEFINITION('design','',{e(f'PRODUCT_DEFINITION_FORMATION({chr(39) * 2},{chr(39) * 2},{product})')},"
           f"{e(f'PRODUCT_DEFINITION_CONTEXT({chr(39)}part definition{chr(39)},{app},{chr(39)}design{chr(39)})')})")
    e(f"SHAPE_DEFINITION_REPRESENTATION({e(f'PRODUCT_DEFINITION_SHAPE({chr(39) * 2},{chr(39) * 2},{pd})')},{shape})")
    return ("ISO-10303-21;\nHEADER;\nFILE_DESCRIPTION(('envelope'),'2;1');\n"
            f"FILE_NAME('{name}.step','2027-01-01T00:00:00',(''),(''),'','','');\n"
            "FILE_SCHEMA(('AUTOMOTIVE_DESIGN { 1 0 10303 214 1 1 1 1 }'));\nENDSEC;\nDATA;\n"
            + "".join(f"#{i}={s};\n" for i, s in enumerate(ent, 1)) + "ENDSEC;\nEND-ISO-10303-21;\n")


if __name__ == "__main__":
    for folder in ("MyzharBot.pretty", "MyzharBot.3dshapes"):
        os.makedirs(os.path.join(KICAD, folder), exist_ok=True)
    for n in (2, 4, 6):
        name, mod, body = footprint(n)
        open(os.path.join(KICAD, "MyzharBot.pretty", name + ".kicad_mod"), "w").write(mod)
        open(os.path.join(KICAD, "MyzharBot.3dshapes", name + ".step"), "w").write(step_box(name, *body))
        print(name)
    open(os.path.join(KICAD, "fp-lib-table"), "w").write(
        '(fp_lib_table\n  (version 7)\n  (lib (name "MyzharBot")(type "KiCad")(uri "${KIPRJMOD}/MyzharBot.pretty")(options "")(descr "JST PA headers, from scripts/gen_footprints.py"))\n)\n')
