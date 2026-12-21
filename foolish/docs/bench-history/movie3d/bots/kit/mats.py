"""Materials and textures, lifted from the short cut. A textured material loads its files at first use."""
import os

import bpy

from . import boot

D = bpy.data


def mat(name, color, metal=0.0, rough=0.35, coat=0.0, emit=None, es=0.0):
    m = D.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    b.inputs["Coat Weight"].default_value = coat
    b.inputs["Coat Roughness"].default_value = .06
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1)
        b.inputs["Emission Strength"].default_value = es
    return m

def hexc(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c)

GOLD = mat("gold", (.95, .56, .14), 1, .2)
INK = mat("ink", (.006, .005, .005), 0, .25, 1)
RED = mat("red", hexc("#b5160a"), 0, .3, 1)
WOOD = mat("wood", hexc("#b87a3c"), 0, .55)
CREAM = mat("cream", hexc("#f3e2bd"), 0, .5, .3)
GREEN = mat("green", hexc("#0c7a4d"), 0, .3, 1)
DKGREEN = mat("dkgreen", hexc("#04331f"), 0, .3, 1)
ORANGE = mat("orange", hexc("#d2500c"), 0, .3, 1)
BLUE = mat("blue", hexc("#1550b8"), 0, .3, 1)
STEEL = mat("steel", (.5, .55, .62), 1, .3)
LABEL = mat("label", (.95, .60, .18), .35, .35, emit=(1, .52, .10), es=.55)
GLOW = mat("glow", (0, 0, 0), emit=(1, .55, .14), es=9)
GLOWB = mat("glowb", (0, 0, 0), emit=(.15, .5, 1), es=9)
GLOWO = mat("glowo", (0, 0, 0), emit=(1, .25, .03), es=6)
GLOWR = mat("glowr", (0, 0, 0), emit=(1, .04, .02), es=7)
GLOWG = mat("glowg", (0, 0, 0), emit=(1, .62, .12), es=9)      # a lit stud
DARKG = mat("darkg", (.10, .06, .02), 1, .35)                  # a dark stud

# ---------------------------------------------------------------- the city bots film (STORYBOARD_BOTS 9.2)
CITY_HEX = ["#FF5FA2", "#4FA89B", "#3FB6A8", "#D7263D", "#EFE3C2", "#F08A24", "#1F4E9A", "#C8102E"]      # the lead colour of doll 0 (Miami) to 7 (Moscow)
CITY_SECOND = ["#19D3C5", "#1F2A44", "#F7A8B8", "#17141A", "#1C1A1F", "#1B181C", "#AEB6C2", "#E2B33C"]   # the second colour of each doll
CITY = [mat(f"city {i}", hexc(h), 0, .3, 1) for i, h in enumerate(CITY_HEX)]                          # glossy lacquer in each lead colour
PAPER = mat("paper", hexc("#F4EEDC"), 0, .85)                   # sheets, the paper lock, the kite: matte, no coat
FELT_GREY = mat("felt grey", hexc("#7D7F86"), 0, .85)           # the felt of a plain doll or a world with a rule off


def glass(name="glass", tint="#DDE6F2", alpha=.22):
    """Clear glass: blended, so gate G3 sees through it (gates.clear)."""
    m = mat(name, hexc(tint), 0, .04); b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Alpha"].default_value = alpha; b.inputs["IOR"].default_value = 1.45; m.surface_render_method = "BLENDED"
    return m


GLASS = glass()
RAIL = mat("rail", (1, .66, .26), 1, .12)                      # bright wire
BEADR = mat("beadr", hexc("#d4120a"), 0, .18, 1, emit=(1, .04, .01), es=.35)
BEADA = mat("beada", hexc("#f0900c"), 0, .18, 1, emit=(1, .42, .03), es=.35)
SEEDM = mat("seed", (1, .60, .16), 1, .13)
BRASS = mat("brass", (.86, .58, .20), 1, .24)
GREY = mat("grey", hexc("#7d7f86"), 0, .35, .8)
LEATHER = mat("leather", hexc("#6b3a17"), 0, .5, .2)
FELT = mat("felt", hexc("#0c5c3a"), 0, .8)


# The paint of the city bots film. make_textures.sh of bots/ writes it; BOTS_TEX overrides the place.
BOTS_TEX = os.environ.get("BOTS_TEX") or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(boot.TEX or "."))), "movie3d-bots", "tex")


def bots_img(name, data=False):
    """An image of BOTS_TEX, or None when the file is not there."""
    p = os.path.join(BOTS_TEX, name)
    if not os.path.exists(p): return None
    i = D.images.load(p)
    if data: i.colorspace_settings.name = "Non-Color"
    return i


def img(name, data=False):
    i = D.images.load(os.path.join(boot.TEX, name))
    if data:
        i.colorspace_settings.name = "Non-Color"
    return i

def painted(name, ci, mi, rough=.28):
    """Lacquer with gold leaf: the mask turns paint to metal and lifts it a little."""
    m = mat(name, (1, 1, 1), 0, rough, 1)
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    c = nt.nodes.new("ShaderNodeTexImage"); c.image = img(ci); c.extension = "REPEAT"
    k = nt.nodes.new("ShaderNodeTexImage"); k.image = img(mi, True)
    nt.links.new(c.outputs[0], b.inputs["Base Color"])
    mu = nt.nodes.new("ShaderNodeMath"); mu.operation = "MULTIPLY"; mu.inputs[1].default_value = .55; nt.links.new(k.outputs[0], mu.inputs[0]); nt.links.new(mu.outputs[0], b.inputs["Metallic"])
    bu = nt.nodes.new("ShaderNodeBump"); bu.inputs["Strength"].default_value = .25; bu.inputs["Distance"].default_value = .02
    nt.links.new(k.outputs[0], bu.inputs["Height"]); nt.links.new(bu.outputs[0], b.inputs["Normal"])
    return m, c, k

def striped(name, c1, c2, n, twist):
    """The spiral stripes of a St. Basil's dome, from the UV of a lathe."""
    m = mat(name, c1, 0, .28, 1); nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    uv = nt.nodes.new("ShaderNodeUVMap"); sp = nt.nodes.new("ShaderNodeSeparateXYZ")
    a = nt.nodes.new("ShaderNodeMath"); a.operation = "MULTIPLY_ADD"; a.inputs[1].default_value = n
    v = nt.nodes.new("ShaderNodeMath"); v.operation = "MULTIPLY"; v.inputs[1].default_value = twist
    f = nt.nodes.new("ShaderNodeMath"); f.operation = "FRACT"
    r = nt.nodes.new("ShaderNodeValToRGB"); r.color_ramp.interpolation = "CONSTANT"
    e = r.color_ramp.elements; e[0].color = (*c1, 1); e[1].position = .42; e[1].color = (*c2, 1)
    g1 = e.new(.5); g1.color = (*c2, 1); e.new(.93).color = (*c1, 1)
    nt.links.new(uv.outputs[0], sp.inputs[0]); nt.links.new(sp.outputs[0], a.inputs[0]); nt.links.new(sp.outputs[1], v.inputs[0])
    nt.links.new(v.outputs[0], a.inputs[2]); nt.links.new(a.outputs[0], f.inputs[0]); nt.links.new(f.outputs[0], r.inputs[0])
    nt.links.new(r.outputs[0], b.inputs["Base Color"])
    return m


def tex_mat(name, i, emit=0.0):
    m = mat(name, (1, 1, 1), 0, .38, .4); nt = m.node_tree; t = nt.nodes.new("ShaderNodeTexImage"); t.image = img(i) if isinstance(i, str) else i
    b = nt.nodes["Principled BSDF"]; nt.links.new(t.outputs[0], b.inputs["Base Color"])
    if emit: nt.links.new(t.outputs[0], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = emit
    return m


def glass(name, color=(.75, .9, 1), alpha=.22):
    """Thin glass without refraction: cheap, and it reads on a dark floor."""
    m = mat(name, color, 0, .05, 1); m.surface_render_method = "BLENDED"
    m.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = alpha
    return m


def dial(m, key="Emission Strength"):
    """An input of a material that a pose may set: dial(m).default_value = 3. rest() puts it back."""
    return m.node_tree.nodes["Principled BSDF"].inputs[key]


_LAZY = {
    "ATLAS": lambda: tex_mat("atlas", "atlas.png", .25), "BACK": lambda: tex_mat("back", "back.png", .35), "FACE": lambda: tex_mat("face", "card.png", .35),
    "EDGE": lambda: mat("edge", hexc("#efe6cf"), 0, .6),
    "S_GG": lambda: striped("gg", hexc("#0c7a4d"), hexc("#e0a128"), 8, 2.2), "S_RC": lambda: striped("rc", hexc("#b5160a"), hexc("#f3e2bd"), 10, 3),
    "S_TG": lambda: striped("tg", hexc("#0d8f86"), hexc("#f3e2bd"), 9, -2.6), "S_GD": lambda: striped("gd", hexc("#e0a128"), hexc("#b5160a"), 8, 0),
    "S_DG": lambda: striped("dg", hexc("#04331f"), hexc("#54d89b"), 12, -3),
}


def __getattr__(k):
    if k not in _LAZY: raise AttributeError(k)
    globals()[k] = v = _LAZY[k]()
    return v
