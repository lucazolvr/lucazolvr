"""Top view of the header's open-wheel car. One high-res sprite for SVG and GIF."""
from PIL import Image, ImageColor, ImageDraw, ImageFilter

LENGTH, WIDTH = 104, 62  # includes the glow around the 80 x 33 car
INK = [(-40, "#f340ef"), (-20, "#ff5777"), (1, "#ffb438"),
       (22, "#f6ff42"), (39, "#ccff19")]


def paint_car(scale):
    """Draw the wireframe in masks, then light it along the longitudinal axis."""
    size = (LENGTH * scale, WIDTH * scale)
    body = Image.new("L", size)
    mask = Image.new("L", size)
    solid, mesh = ImageDraw.Draw(body), ImageDraw.Draw(mask)

    def points(coords):
        return [(round((LENGTH / 2 + x) * scale), round((WIDTH / 2 + y) * scale))
                for x, y in coords]

    def wire(*coords, width=1.1, value=255):
        mesh.line(points(coords), fill=value, width=round(width * scale), joint="curve")

    def part(*coords, width=1.25):
        solid.polygon(points(coords), fill=255)
        mesh.polygon(points(coords), fill=0)
        wire(*coords, coords[0], width=width)

    def disc(x, y, radius, value):
        box = points([(x-radius, y-radius), (x+radius, y+radius)])
        solid.ellipse(box, fill=255)
        mesh.ellipse(box, fill=value)

    # Suspension wishbones, rear tyres and narrower fronts.
    for side in (-1, 1):
        for axle, half, inset in [(-25, 6.2, 8.3), (22, 5.7, 9.6)]:
            for spread in (4, 9):
                wire((axle-spread, side*2), (axle, side*12), (axle+spread, side*2))
            a, b, u, v = axle-half, axle+half, side*inset, side*16.2
            part((a, u+side), (a+1, u), (b-1, u), (b, u+side),
                 (b, v-side), (b-1, v), (a+1, v), (a, v-side))
            for x in (a+2.6, axle, b-2.6):
                wire((x, u), (x, v), width=.68, value=190)
            wire((a, v-2*side), (b, v-2*side), width=.65)

    # Floor, sidepods and tapering engine cover.
    for s in (-1, 1):
        part((-26, 0), (-19, 8*s), (-14, 11*s), (5, 11*s),
             (8, 8*s), (8, 2*s), (5, 0))
        wire((-24, 0), (-11, 7*s), (5, 8*s), (8, 5*s), width=1)
        for x in (-14, -9, -4, 1, 5):
            wire((x-3, s*3), (x, 7*s), (x, 11*s), width=.7)
    part((-35, -1.6), (-24, -2), (-10, -5), (6, -5), (15, -3), (35, -1.6),
         (35, 1.6), (15, 3), (6, 5), (-10, 5), (-24, 2), (-35, 1.6))
    wire((-35, 0), (35, 0), width=1.4)
    for x, w in [(-25, 2), (-20, 3), (-15, 4), (-10, 5), (10, 4),
                 (15, 3), (20, 2.6), (25, 2), (30, 1.8)]:
        wire((x, -w), (x+1, 0), (x, w), width=.65)
    # Halo, helmet and visor.
    part((-8, -3.8), (1, -4.6), (6, 0), (1, 4.6), (-8, 3.8))
    disc(-2.3, 0, 3.1, 255)
    disc(-2.3, 0, 2, 35)
    wire((-1, -2.4), (0, 0), (-1, 2.4), width=1)
    wire((6, 0), (2, 0))
    # Curved front wing and rear endplates.
    part((31, -15), (37, -15), (40, -5), (40, 5), (37, 15), (31, 15),
         (33, 5), (33, -5))
    wire((34, -15), (37, -5), (37, 5), (34, 15))
    part((-40, -10), (-33, -10), (-33, 10), (-40, 10), width=1.5)
    wire((-36.5, -10), (-36.5, 10))
    for y in range(-10, 11, 5):
        wire((-40, y), (-33, y), width=.8)
        wire((33 - abs(y)*.1, y), (40 - abs(y)*.16, y), width=.8)
    for s in (-1, 1):
        wire((30, 15*s), (38, 15*s), width=2)
        wire((-41, 10*s), (-32, 10*s), width=2)

    # The outline stays readable even while passing over the brightest days.
    ink = Image.new("RGBA", size)
    gradient = ImageDraw.Draw(ink)
    for column in range(size[0]):
        x = min(INK[-1][0], max(INK[0][0], column / scale - LENGTH / 2))
        for (a, first), (b, last) in zip(INK, INK[1:]):
            if a <= x <= b:
                color = tuple(round(i + (j-i)*(x-a)/(b-a))
                              for i, j in zip(ImageColor.getrgb(first), ImageColor.getrgb(last)))
                gradient.line((column, 0, column, size[1]-1), fill=color)
                break
    sprite = Image.new("RGBA", size, "#060511")
    sprite.putalpha(body.filter(ImageFilter.MaxFilter(4 * scale - 1)))
    light = ink.copy()
    light.putalpha(mask.filter(ImageFilter.GaussianBlur(scale * 3.2)).point(lambda v: min(225, v*2)))
    sprite.alpha_composite(light)
    sprite.paste("#080813", mask=body)
    ink.putalpha(mask)
    sprite.alpha_composite(ink)
    return sprite
