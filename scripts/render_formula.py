"""Original isometric artwork for the profile header, projected into a single SVG."""
from math import cos, sin, tau
from random import Random


def project(x, y, z=0):
    # X follows the pit straight, Y runs across the road, Z is height.
    return 445 + 84 * x + 51 * y, 315 - 27 * x + 44 * y - 82 * z


def trace(points, closed=False):
    coords = (f'{u:.1f},{v:.1f}' for u, v in (project(*p) for p in points))
    return 'M' + ' '.join(coords) + ('Z' if closed else '')


def mesh(rows, width=1, *, closed=False, solid=True):
    """Wireframe strips. Across the body, each row is a cross-section."""
    outlines = ''.join(trace(row, closed) for row in rows)
    ribs = ''.join(trace(column) for column in zip(*rows))
    surface = ''
    if solid:
        # Use one silhouette for occlusion so the bright lines stay crisp.
        boundary = rows[0] + [r[-1] for r in rows[1:-1]] + rows[-1][::-1] + [r[0] for r in rows[-2:0:-1]]
        surface = f'<path d="{trace(boundary, True)}" fill="#101016" fill-opacity=".87" stroke="none"/>'
    return f'{surface}<path d="{outlines}{ribs}" stroke-width="{width}"/>'


def wheel(axle, side, radius, depth):
    edge = side * 1.04
    inner = edge - side * depth

    def ring(y, r):
        return [(axle + r * cos(tau * i / 24), y, radius + r * sin(tau * i / 24)) for i in range(24)]

    # Draw the barrel and inner face first, then the nearer rim and spokes.
    faces = [(inner, .93), (inner + side * .036, 1), ((edge + inner) / 2, 1),
             (edge - side * .036, 1), (edge, .93)]
    if side < 0:
        faces.reverse()
    rims = [ring(y, r * radius) for y, r in faces]
    barrel = mesh(rims, .82, closed=True, solid=False)
    near = faces[-1][0]
    spokes = [ring(near, radius * r) for r in (.92, .76, .65, .20, .13)]
    rays = ''.join(trace([spokes[2][i], spokes[3][(i + 2) % 24]]) for i in range(0, 24, 2))
    silhouette = rims[0][:12] + rims[-1][12:]
    return (f'<path d="{trace(silhouette, True)}" fill="#101014"/>{barrel}'
            f'<path d="{trace(spokes[0], True)}" fill="#101014" stroke-width="1.45"/>'
            f'<path d="{"".join(trace(r, True) for r in spokes[1:])}{rays}" stroke-width="1.12"/>')


def chassis():
    # A swept nose, raised monocoque, tapered engine cover and sidepods.
    upper = [
        (.02, .08, .18, .23), (.24, .105, .16, .28), (.53, .13, .19, .33),
        (.84, .135, .23, .40), (1.16, .16, .26, .47), (1.54, .22, .19, .55),
        (1.82, .27, .12, .59), (2.15, .31, .1, .62), (2.47, .34, .10, .60),
        (2.83, .34, .1, .58), (3.15, .31, .09, .67), (3.34, .29, .1, .89),
        (3.48, .265, .12, .91), (3.78, .235, .15, .76), (4.22, .19, .17, .60),
        (4.58, .15, .20, .52), (4.9, .12, .22, .45), (5.16, .11, .25, .41),
    ]
    sections = []
    for x, w, low, high in upper:
        sections.append([(x, -w, low), (x, -w, high * .84), (x, -w * .57, high),
                         (x, 0, high + .01), (x, w * .57, high), (x, w, high * .84),
                         (x, w, low), (x, 0, low)])
    result = [mesh(sections, 1.15, closed=True)]
    for side in (-1, 1):
        pods = [(2.23, .46, .42), (2.38, .7, .48), (2.5, .77, .51), (2.7, .77, .51),
                (3.05, .71, .47), (3.35, .62, .39), (3.65, .51, .33), (4.12, .29, .24),
                (4.52, .18, .20)]
        result.append(mesh([[(x, .13 * side, h), (x, w * .75 * side, h + .025),
                             (x, w * side, h * .93), (x, w * side, h * .45),
                             (x, w * .72 * side, .10)] for x, w, h in pods], .98))
    # Cockpit opening and roll hoop.
    rim = [(2.72 + .52*cos(tau*i/20), .255*sin(tau*i/20), .63) for i in range(20)]
    result.append(f'<path d="{trace(rim, True)}" fill="#121116" stroke-width="2"/>')
    helmet = []
    for j in range(5):
        r = .16 * cos(j * tau / 16)
        helmet.append([(2.87 + r * cos(i*tau/12), r * sin(i*tau/12), .65+.16*sin(j*tau/16))
                       for i in range(12)])
    result.append(mesh(helmet, .9, closed=True))
    halo = [(3.14, -.265, .63), (2.8, -.265, .81), (2.52, -.19, .81), (2.4, 0, .79),
            (2.52, .19, .81), (2.8, .265, .81), (3.14, .265, .63)]
    result.append(f'<path d="{trace(halo)}{trace([halo[3],(2.28,0,.61)])}" stroke-width="2.3"/>')
    return ''.join(result)


def car():
    parts = [wheel(4.7, -1, .395, .44), wheel(1.1, -1, .355, .36)]
    floor = [(.5,.17), (1.8,.23), (2.15,.78), (2.44,.84), (3.25,.84),
             (4.1,.82), (4.52,.39), (5.06,.41)]
    parts.append(mesh([[(x,-w,.09), (x,w,.09), (x,w,.055), (x,-w,.055)] for x,w in floor]))
    for side in (-1,1):
        for axle in (1.1,4.7):
            for z in (.18,.4):
                arm = [(axle - .33,0,z), (axle,side*.87,z*.8+.06), (axle + .46,0,z)]
                parts.append(f'<path d="{trace(arm)}" stroke-width="1.7"/>')
    parts.append(chassis())
    # Rear wing and end plates.
    for side in (-1,1):
        parts.append(mesh([[(4.88,side*.43,.32),(5.37,side*.53,.39)],
                           [(4.92,side*.57,.71),(5.36,side*.57,.79)],
                           [(4.91,side*.57,.95),(5.38,side*.57,1.01)]]))
    parts.append(mesh([[(4.91,y,.78),(5.12,y,.85),(5.34,y,.94),(5.36,y,1)]
                       for y in (-.57,-.38,-.19,0,.19,.38,.57)],1.2))
    parts.extend([wheel(4.7,1,.395,.44),wheel(1.1,1,.355,.36)])
    # Multi-element front wing.
    parts.append(mesh([[(.17*y*y, y, .10),(.12+.15*y*y, y,.115),(.26+.1*y*y,y,.15),
                        (.36+.075*y*y,y,.19),(.47,y,.235)] for y in [i/10 for i in range(-10,11,2)]],1.28))
    for side in (-1,1):
        edge = [(.12,side,.08), (.50,side,.08), (.51,side,.255), (.24,side,.22)]
        parts.append(f'<path d="{trace(edge, True)}" stroke-width="1.55"/>')
    return ''.join(parts)


def grandstand():
    rng = Random(22)
    rails = [trace([(-5,-2.32,z),(12,-2.32,z)]) for z in (0,.15,.48,.60,.93)]
    for i in range(-4,18):
        x = i * .56
        rails.append(trace([(x,-2.32,0),(x,-2.32,.93),(x,-2.5,1.02)]))
    for row in range(5):
        y, z = -2.86 - .29*row,.16 + .13*row
        rails.append(trace([(-3,y,z),(12,y,z)]))
        for i in range(35):
            x = i * .23
            if rng.random() < .26:
                continue
            rails.append(trace([(x,y,z),(x,y,z+.16),(x+.1,y,z+.16),(x+.1,y,z)],True))
    return f'<path d="{"".join(rails)}" stroke="#5d5e63" stroke-width=".86" opacity=".63" fill="none"/>'


def road():
    rng = Random(12)
    layers = [grandstand()]
    for side in (-1,1):
        y = side*1.98
        stripe = ''.join(trace([(x,y),(x+.30,y),(x+.30,y+side*.125),(x,y+side*.125)],True)
                         for x in [i*.6 for i in range(-6,20)])
        layers.append(f'<path d="{stripe}" fill="#64666b" opacity=".6"/>')
        rail = trace([(-4,y),(12,y)]) + trace([(-4,y+side*.24),(12,y+side*.24)])
        layers.append(f'<path d="{rail}" stroke="#58595c" stroke-width="1.1"/>')
    # The receding paving carries a ribbon of colour behind the car.
    tile_colours = ('#fad638','#eb55a0','#9963e7','#578bf6','#33d2ca','#afe14d')
    lanes = []
    for i in range(-7,24):
        for j in range(-4,4):
            x,y = .48*i,.49*j
            tile = trace([(x,y),(x+.456,y),(x+.456,y+.457),(x,y+.457)],True)
            shade = rng.choice(['#1b1c1e','#1d1e20','#202123','#18191b'])
            if i >= 9 and -3 <= j < 2 and rng.random() < .65:
                shade = rng.choice(tile_colours)
                lanes.append(tile)
            layers.append(f'<path d="{tile}" fill="{shade}"/>')
    layers.append(f'<path d="{"".join(lanes)}" fill="#121315" opacity=".3"/>')
    return ''.join(layers)


def sparks():
    rng = Random(91)
    layers = []
    for i in range(5):
        marks = []
        for _ in range(42):
            t = rng.random()
            x,y = project(4.88 + t*3.9, rng.gauss(0,.17 + .42*t), rng.random()*.39)
            fill = rng.choice(('#ff5bd6','#ffb56a','#f7ff98','#bd7fff','#ff75a3'))
            marks.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{rng.uniform(.38,2.15):.1f}" fill="{fill}"/>')
        layers.append(f'<g class="sparks" style="animation-delay:-{i*.37}s">{"".join(marks)}</g>')
    return ''.join(layers)


def scene():
    return f"""
<defs>
  <linearGradient id="ink" gradientUnits="userSpaceOnUse" x1="440" y1="309" x2="907" y2="153">
    <stop stop-color="#ccff19"/><stop offset=".24" stop-color="#f6ff42"/>
    <stop offset=".47" stop-color="#ffb438"/><stop offset=".72" stop-color="#ff5777"/>
    <stop offset="1" stop-color="#f340ef"/>
  </linearGradient>
  <linearGradient id="fade">
    <stop offset=".15" stop-color="#101012"/><stop offset=".32" stop-color="#101012" stop-opacity=".94"/>
    <stop offset=".65" stop-color="#101012" stop-opacity="0"/>
  </linearGradient>
  <linearGradient id="base" x2="0" y2="1">
    <stop offset=".65" stop-color="#101012" stop-opacity="0"/><stop offset="1" stop-color="#101012"/>
  </linearGradient>
  <filter id="glow" x="-25%" y="-40%" width="150%" height="180%">
    <feGaussianBlur stdDeviation="5.5"/>
  </filter>
  <g id="formula" fill="none" stroke="url(#ink)" stroke-linejoin="round" stroke-linecap="round">{car()}</g>
</defs>
<style>
  @keyframes stream {{
    0% {{ transform: translate(-20px,6px); opacity:0 }}
    22% {{ opacity:1 }}
    100% {{ transform: translate(100px,-32px); opacity:0 }}
  }}
  @media (prefers-reduced-motion: no-preference) {{
    .sparks {{ animation: stream 1.18s linear infinite }}
  }}
</style>
{road()}
<rect width="1000" height="440" fill="url(#fade)"/>
<rect width="1000" height="440" fill="url(#base)"/>
<use xlink:href="#formula" filter="url(#glow)" opacity=".96"/>
<use xlink:href="#formula"/>
{sparks()}"""
