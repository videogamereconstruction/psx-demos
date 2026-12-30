# The other dimension: outside the windows there is only red and black paint that flows (tools/pour.py). Panes of paint in front of the windows color the light, so the pattern falls into the room.
import sys, os, math, numpy as np, bpy; from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/tools'); import pour
from lib import *
def nodes(m): m.use_nodes = True; return m.node_tree.nodes, m.node_tree.links
HF, PAL, PX = pour.field(), (pour.palette() / 255) ** 2.2, 37.5      # dots of paint per meter, as in the nursery
PANES = []; SUNS = []; GLOW = []
def pane(o, u, w, h, shift=0):
    'a pane: lower left corner seen from the room, unit direction along the wall, width, height'
    a, d = Vector(o), Vector(u); v = [a, a + d * w, a + d * w + Vector((0, 0, h)), a + Vector((0, 0, h))]; m = bpy.data.materials.new('paint outside'); N, K = nodes(m); t = N.new('ShaderNodeTexImage'); g = N.new('ShaderNodeBsdfTransparent'); c = N.new('ShaderNodeUVMap'); c.uv_map = 'pane'
    K.new(c.outputs[0], t.inputs['Vector']); K.new(t.outputs['Color'], g.inputs['Color']); K.new(g.outputs[0], N['Material Output'].inputs['Surface']); p = mesh('pane', [tuple(q) for q in v], [(0, 1, 2, 3)], m, 'BOTH'); p.visible_camera = False
    uv = p.data.uv_layers.new(name='pane'); [setattr(uv.data[i], 'uv', q) for i, q in enumerate(((0, 0), (1, 0), (1, 1), (0, 1)))]; PANES.append((t, round(w * PX), round(h * PX), shift)); return dict(o=list(v[3]), u=list(d), shift=shift)
def paint_at(t):
    for k, (n, w, h, s) in enumerate(PANES):    # new images each time: Cycles keeps the old dots of a changed one
        i = bpy.data.images.new(f'pour {k} {t}', w, h, float_buffer=True); i.colorspace_settings.name = 'Non-Color'; a = np.ones((h, w, 4), np.float32); a[..., :3] = PAL[pour.frame(HF, t + s, w, h)][::-1]; i.pixels.foreach_set(a.ravel()); i.update(); n.image = i
def sun(direction, watts, deg=1.6): o = moon_light(direction, watts, sky=0); o.data.angle = math.radians(deg); SUNS.append(o); return o
def light(i, step):       # i < 0: the still part, glow without a pattern. The moving part: only what comes through the paint
    if 'LAMP' in bpy.data.objects: bpy.data.objects['LAMP'].hide_render = True
    for o in SUNS: o.hide_render = i < 0
    for o in GLOW: o.hide_render = i >= 0
    if i >= 0: paint_at(i * step)
