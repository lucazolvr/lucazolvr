"""Render a turntable of the neon single-seater with an elevated, fixed camera."""
from functools import lru_cache
from math import atan2, ceil, cos, hypot, radians, sin, tau

from PIL import Image, ImageColor, ImageDraw, ImageFilter

WIDTH, HEIGHT = 108, 88
ORIGIN = (54, 51)  # tyre contact plane, relative to the image
ELEVATION = radians(23)
VIEWS = 48
COLUMNS = 8
INK = [(-43, "#fb41fa"), (-23, "#ff5498"), (-6, "#ff843a"),
       (10, "#ffcd35"), (23, "#fbff40"), (42, "#caff20")]


@lru_cache(maxsize=None)
def neon(x):
    for (a, first), (b, last) in zip(INK, INK[1:]):
        if a <= x <= b:
            return tuple(round(i + (j-i)*(x-a)/(b-a))
                         for i, j in zip(ImageColor.getrgb(first), ImageColor.getrgb(last)))
    raise ValueError(x)


class Model:
    def __init__(self):
        self.faces = []
        self.edges = []

    def wire(self, *points, width=1.1, brightness=1, color=None):
        for a, b in zip(points, points[1:]):
            self.edges.append((a, b, width, brightness, color))

    def skin(self, rings, ribs=(), cross=(), base="#100f1c", width=1):
        """Join closed sections, choosing which structural lines are lit."""
        self.faces.extend([(rings[0], base), (rings[-1], base)])
        for a, b in zip(rings, rings[1:]):
            for i in range(len(a)):
                self.faces.append(((a[i-1], a[i], b[i], b[i-1]), base))
        for i in ribs:
            self.wire(*(r[i] for r in rings), width=width)
        for i in cross:
            self.wire(*rings[i], rings[i][0], width=width*.87, brightness=.88)


def wheel(model, x, side, radius, inner):
    def circle(y, r):
        return [(x + r*cos(tau*i/24), side*y, radius + r*sin(tau*i/24)) for i in range(24)]

    rings = [circle(inner, radius-.6), circle(inner+.8, radius),
             circle(17.5, radius), circle(18.2, radius-.7)]
    model.skin(rings, cross=(0, 1, 2, 3), width=1.2, base="#080710")
    for i in range(0, 24, 2):
        model.wire(rings[1][i], rings[2][i], width=.68, brightness=.85)
    rim = circle(18.25, radius*.65)
    hub = circle(18.3, 1.65)
    model.wire(*rim, rim[0], width=1.25)
    model.wire(*hub, hub[0], width=1.25)
    for i in range(0, 24, 4):
        model.wire(hub[i], rim[(i+1) % 24], width=.95)


def model_geometry():
    m = Model()

    def section(x, w, bottom, top):
        return [(x, -w, bottom), (x, -w, top*.78), (x, -w*.62, top),
                (x, w*.62, top), (x, w, top*.78), (x, w, bottom)]

    # Undertray, raised nose, sidepods and tapered engine cover.
    m.skin([[(x, -w, 1), (x, -w, 2.8), (x, w, 2.8), (x, w, 1)]
            for x, w in [(-32, 6), (-16, 13), (6, 13), (12, 7), (25, 2)]],
           ribs=(0, 1, 2, 3), cross=(0, 2), base="#110d1d")
    m.skin([section(*s) for s in [
        (-35, 2, 3, 6), (-26, 3, 2, 9), (-17, 4, 2, 11),
        (-9, 5, 2, 12), (1, 5, 2, 12), (9, 4.8, 2, 11),
        (16, 3, 4, 9.2), (23, 2.4, 4, 7.6), (30, 2, 3.4, 6), (37, 1.5, 2, 4)]],
        ribs=(0, 2, 3, 5), cross=range(10), base="#1b1019")
    m.skin([section(*s) for s in [(-29, 1.5, 5, 8), (-21, 2.5, 7, 12),
                                  (-16, 3, 7, 15), (-10, 3, 8, 20.5), (-7, 3.3, 9, 20)]],
           ribs=(0, 2, 3, 5), cross=(1, 2, 3, 4), width=1.2)
    for s in (-1, 1):
        m.skin([[(x, 1*s, 2), (x, w*s, 2), (x, w*s, top-2),
                 (x, (w-2)*s, top), (x, 1*s, top)]
                for x, w, top in [(-23, 4, 5), (-15, 8, 7), (-10, 11, 9),
                                  (-5, 12, 10), (1, 12, 10.5), (6, 10, 10)]],
               ribs=(1, 3), cross=range(6), base="#24111b")
        for axle, radius, inner in [(-25, 8, 8.7), (23.5, 7.3, 10)]:
            for h in (3, 7):
                m.wire((axle-7, s*2, h), (axle, s*11, h), (axle+6, s*2, h), width=1.2)
            wheel(m, axle, s, radius, inner)

        # Tall rear endplates, wing supports and front wing tips.
        m.wire((-27, s*2, 5), (-38, s*3, 15), (-35, s*4, 6), width=1.65)
        for plate in [[(-42, s*11, 21), (-33, s*11, 20), (-34, s*11, 10), (-41, s*11, 7)],
                      [(31.5, s*16, 1), (31.5, s*16, 7), (39, s*16, 5), (40, s*16, 1)]]:
            m.faces.append((plate, "#25132a"))
            m.wire(*plate, plate[0], width=1.4)
            m.wire(plate[0], plate[2], width=.82)
    m.skin([[(-42, y, 21), (-33, y, 18), (-33, y, 15), (-41, y, 13)]
            for y in (-11, -5.5, 0, 5.5, 11)], ribs=range(4), cross=range(5), base="#2c0c29")
    m.skin([[(42-d, y, 1.4), (42-d, y, 3), (34-d, y, 5.5), (34-d, y, 2)]
            for y in range(-16, 17, 4) for d in [2.5*(y/16)**2]],
           ribs=(0, 1, 2, 3), cross=range(9), base="#19190e")
    # Helmet with a narrow cool visor, framed by the halo.
    helmet = [[(4+r*cos(tau*i/16), r*sin(tau*i/16), z) for i in range(16)]
              for z, r in [(11, 3), (14, 4.2), (16.7, 3.6), (18.3, 2)]]
    m.skin(helmet, ribs=(4, 8, 12), cross=(1, 3), width=1.1, base="#37212a")
    m.wire(*[(4+4.4*cos(i*.33), 4.4*sin(i*.33), 15.1) for i in range(-4, 5)],
           width=1.65, color=(125, 244, 255))
    m.wire((-5, -5, 11), (3, -5.5, 14), (9, -4, 15), (12, 0, 14),
           (9, 4, 15), (3, 5.5, 14), (-5, 5, 11), width=1.25)
    m.wire((12, 0, 14), (14, 0, 9), width=1.3)
    return m


MODEL = model_geometry()


def render_view(yaw, scale):
    """Orthographic projection with hidden-line removal at subpixel resolution."""
    w, h = WIDTH*scale, HEIGHT*scale
    c, s = cos(yaw), sin(yaw)
    tilt, lift = sin(ELEVATION), cos(ELEVATION)

    @lru_cache(maxsize=None)
    def project(point):
        x, y, z = point
        across, depth = x*c-y*s, x*s+y*c
        return ((ORIGIN[0]+across)*scale, (ORIGIN[1]+depth*tilt-z*lift)*scale,
                depth*lift + z*tilt)

    surface = Image.new("RGBA", (w, h))
    pixels = surface.load()
    depth = [-1000.0] * (w*h)
    # Rasterise the solid hulls first so the far wheels disappear behind the body.
    for face, color in MODEL.faces:
        poly = [project(p) for p in face]
        fill = ImageColor.getrgb(color) + (255,)
        edges = [(p, q) if p[1] < q[1] else (q, p) for p, q in zip(poly, poly[1:] + poly[:1])]
        for row in range(ceil(min(p[1] for p in poly)), ceil(max(p[1] for p in poly))):
            hits = []
            for (x1, y1, z1), (x2, y2, z2) in edges:
                if y1 <= row < y2:
                    t = (row-y1)/(y2-y1)
                    hits.append((x1 + (x2-x1)*t, z1 + (z2-z1)*t))
            if len(hits) < 2:
                continue
            (left, near), (right, far) = min(hits), max(hits)
            if right <= left:
                continue
            slope = (far-near)/(right-left)
            for col in range(ceil(left), ceil(right)):
                z = near + (col-left)*slope
                index = row*w+col
                if z > depth[index]:
                    depth[index] = z
                    pixels[col, row] = fill

    light = Image.new("RGBA", (w, h))
    draw = ImageDraw.Draw(light)
    for a, b, width, intensity, override in MODEL.edges:
        x, y, z = project(a)
        u, v, d = project(b)
        count = max(1, ceil(hypot(u-x, v-y)))
        radius = max(.6, (width * scale - .8) / 2)
        # Keep the rims closest to the viewer legible against the far tyres.
        far_side = min(1, max(0, -(a[1] + b[1])*c/24))
        intensity *= 1 - .5 * far_side
        for i in range(count+1):
            t = i/count
            px, py = round(x+(u-x)*t), round(y+(v-y)*t)
            if z+(d-z)*t < depth[py*w+px]-1.1:
                continue
            rgb = override or neon(round(a[0]+(b[0]-a[0])*t))
            draw.ellipse((px-radius, py-radius, px+radius, py+radius),
                         fill=tuple(round(ch*intensity) for ch in rgb))

    # A dark edge separates the luminous mesh from bright calendar tiles.
    hull = surface.getchannel('A')
    result = Image.new("RGBA", (w, h), '#05050b')
    result.putalpha(hull.filter(ImageFilter.MaxFilter(2*scale+1)))
    glow = light.convert('RGBa').filter(ImageFilter.GaussianBlur(2.7*scale))
    glow = glow.convert('RGBA')
    glow.putalpha(glow.getchannel('A').point(lambda a: min(200, a*2)))
    result.alpha_composite(glow)
    result.alpha_composite(surface)
    result.alpha_composite(light)
    # The chassis is above the contact plane. Its shadow is on that plane.
    ground = Image.new("RGBA", (w, h))
    outline = [project((x, y, 0))[:2] for x, y in [
        (-38, -9), (-30, -17), (29, -17), (40, -13),
        (40, 13), (29, 17), (-30, 17), (-38, 9)]]
    shadow = Image.new("L", (w, h))
    ImageDraw.Draw(shadow).polygon(outline, fill=168)
    ground.putalpha(shadow.filter(ImageFilter.GaussianBlur(2*scale)))
    ground.alpha_composite(result)
    project.cache_clear()
    return ground


def view_for(angle):
    # Undo the camera foreshortening when mapping a screen heading to 3D yaw.
    yaw = atan2(sin(angle), cos(angle) * sin(ELEVATION))
    return round(yaw * VIEWS / tau) % VIEWS


def cell(index):
    return (index % COLUMNS) * WIDTH, (index // COLUMNS) * HEIGHT


@lru_cache(maxsize=1)
def paint_car(scale):
    """Prepare a 2x PNG sheet for the SVG and the same views at GIF resolution."""
    density = 2
    sheet = Image.new("RGBA", (COLUMNS * WIDTH * density, VIEWS // COLUMNS * HEIGHT * density))
    sprites = []
    for index in range(VIEWS):
        rendered = render_view(tau * index / VIEWS, scale)
        x, y = cell(index)
        sheet.paste(rendered.resize((WIDTH*density, HEIGHT*density), Image.Resampling.LANCZOS),
                    (x*density, y*density))
        sprites.append(rendered.resize((WIDTH, HEIGHT), Image.Resampling.LANCZOS))
    return sheet.quantize(colors=256, method=Image.Quantize.FASTOCTREE), tuple(sprites)


@lru_cache(maxsize=1)
def rotors():
    """Paint only the exposed faces of the near-side discs in each of the 48 views."""
    scale = 3
    sheet = Image.new('RGBA', (COLUMNS*WIDTH, HEIGHT*(VIEWS//COLUMNS)))
    sprites = []
    for index in range(VIEWS):
        yaw = tau * index / VIEWS
        c, s = cos(yaw), sin(yaw)
        side = 18.25 if c > 0 else -18.25
        image = Image.new('RGBA', (WIDTH*scale, HEIGHT*scale))
        draw = ImageDraw.Draw(image)
        for x,z in [(-25,8),(23.5,7.3)]:
            def ring(radius):
                points = []
                for i in range(25):
                    angle = i*tau/24
                    a, b = x+radius*cos(angle), z+radius*sin(angle)
                    u = ORIGIN[0]+a*c-side*s
                    v = ORIGIN[1]+(a*s+side*c)*sin(ELEVATION)-b*cos(ELEVATION)
                    points.append((round(u*scale),round(v*scale)))
                return points
            draw.polygon(ring(4.9), '#ff3206')
            draw.line(ring(3.6), '#ffcc54', width=5)
            draw.polygon(ring(1.7), '#701b16')
        image = image.resize((WIDTH,HEIGHT),Image.Resampling.LANCZOS)
        glow = Image.new('RGBA',image.size,'#ff4405')
        glow.putalpha(image.getchannel('A').filter(ImageFilter.GaussianBlur(3.4)).point(lambda v:min(194,3*v)))
        glow.alpha_composite(image)
        glow.putalpha(glow.getchannel('A').point(lambda v:round(v*min(1,abs(c)*2.5))))
        sprites.append(glow)
        sheet.paste(glow, cell(index))
    return sheet.quantize(colors=96,method=Image.Quantize.FASTOCTREE), tuple(sprites)
