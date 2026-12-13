"""Render the public contribution calendar AS the road, never around a grid.

No token, private repository access, browser, or third-party stats service needed.
python scripts/render_circuit.py --refresh
"""
from __future__ import annotations

import argparse
import base64
import bisect
import html
import json
import io
import math
import re
from datetime import date, datetime, timezone
from functools import lru_cache
from pathlib import Path
from random import Random
from urllib.request import Request, urlopen

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

from race_timing import Lap, LIGHTS, sample
import race_fx as fx

ROOT = Path(__file__).resolve().parents[1]
SOURCE = "https://github.com/users/lucazolvr/contributions"
W, H, FPS, FRAMES = 1000, 836, 20, 480
COLORS = ("#28292e", "#168889", "#9778e9", "#ff69af", "#d4ff45")
BG, TEXT, MUTED, ACCENT = "#101012", "#f6f6f6", "#c2c2c8", "#d4ff45"


def font(size, bold=False):
    # Open fonts supplied by Ubuntu/Pillow, or the local OS; never redistribute OS fonts.
    names = ["DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf",
             "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf"]
    for name in names:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    return ImageFont.load_default(size=size)


def validate(data):
    days = data["days"]
    if not 350 <= len(days) <= 371:
        raise ValueError("Incomplete calendar: keeping the previous artwork")
    for index, day in enumerate(days):
        current = date.fromisoformat(day["date"])
        if type(day["count"]) is not int or day["count"] < 0 or day["level"] not in range(5):
            raise ValueError("Invalid contribution count or intensity")
        if index and (current - date.fromisoformat(days[index-1]["date"])).days != 1:
            raise ValueError("Calendar dates must be unique and consecutive")
    if data["total"] != sum(day["count"] for day in days):
        raise ValueError("Calendar total mismatch")
    return data


def parse_calendar(markup):
    tips = {}
    for attributes, body in re.findall(r'<tool-tip\b([^>]*)>(.*?)</tool-tip>', markup, re.S):
        target = re.search(r'\bfor="([^"]+)"', attributes)
        label = html.unescape(re.sub(r'<[^>]+>', '', body)).strip()
        count = re.match(r'([\d,]+) contributions?\b', label)
        if target and (count or label.startswith("No contributions")):
            tips[target[1]] = int(count[1].replace(',', '')) if count else 0
    days = []
    for attributes in re.findall(r'<td\b([^>]*)>', markup):
        stamp = re.search(r'\bdata-date="(\d{4}-\d{2}-\d{2})"', attributes)
        if not stamp:
            continue
        cell = re.search(r'\bid="([^"]+)"', attributes)
        level = re.search(r'\bdata-level="([0-4])"', attributes)
        if not cell or not level or cell[1] not in tips:
            raise ValueError("GitHub calendar markup changed; refusing fake or partial data")
        days.append(dict(date=stamp[1], count=tips[cell[1]], level=int(level[1])))
    days.sort(key=lambda d: d["date"])
    return validate(dict(login="lucazolvr", source=SOURCE,
                         updatedAt=datetime.now(timezone.utc).isoformat(), days=days,
                         total=sum(day["count"] for day in days)))


def cubic(a, b, c, d, t):
    return tuple((1-t)**3*a[k]+3*(1-t)**2*t*b[k]+3*(1-t)*t*t*c[k]+t**3*d[k] for k in (0, 1))


SEGMENTS = (
    # Grandstand straight and the long left turn past the pit exit.
    ((137, 392), (303, 462), (469, 532), (635, 602)),
    ((635, 602), (715, 635.735), (776, 623), (839, 579)),
    ((839, 579), (888, 544.778), (928, 506), (928, 454)),
    ((928, 454), (928, 394), (864, 370), (787, 392)),
    ((787, 392), (738, 406), (701, 423), (651, 423)),
    # Inner switchback and the uphill sweep.
    ((651, 423), (589, 423), (546, 399), (546, 358)),
    ((546, 358), (546, 316), (585, 301), (644, 278)),
    ((644, 278), (709, 252.661), (759, 238), (759, 195)),
    ((759, 195), (759, 153), (696.8, 140.6), (632, 155)),
    # Offset chicane on the back straight, then the final hairpin.
    ((632, 155), (564.5, 170), (526, 221), (462, 221)),
    ((462, 221), (404, 221), (394, 179), (336, 179)),
    ((336, 179), (285, 179), (255, 204), (206, 229)),
    ((206, 229), (128, 268.796), (74, 286), (74, 327)),
    ((74, 327), (74, 357), (96, 374.711), (137, 392)),
)


# The path is in screen coordinates. Compute lane normals before flattening the ground.
GROUND = .72


def make_track():
    # Closed racing line with an infield chicane, sampled by distance.
    points = [cubic(*segment, step/100) for segment in SEGMENTS for step in range(100)]
    points.append(points[0])
    distances = [0.0]
    for a, b in zip(points, points[1:]):
        distances.append(distances[-1]+math.dist(a, b))
    return points, distances


POINTS, DISTANCES = make_track()
LENGTH = DISTANCES[-1]


def pose(distance, offset=0):
    distance %= LENGTH
    index = min(len(POINTS)-2, max(0, bisect.bisect_right(DISTANCES, distance)-1))
    a, b = POINTS[index:index+2]
    fraction = (distance-DISTANCES[index])/(DISTANCES[index+1]-DISTANCES[index])
    angle = math.atan2(b[1]-a[1], b[0]-a[0])
    yaw = math.atan2(b[1]-a[1], (b[0]-a[0])*GROUND)
    return (a[0]+(b[0]-a[0])*fraction-math.sin(yaw)*offset,
            a[1]+(b[1]-a[1])*fraction+math.cos(yaw)*offset*GROUND, angle)


def road_tile(distance, length, low, high):
    return [pose(distance+length*step/4, low)[:2] for step in range(5)] + [
        pose(distance+length*step/4, high)[:2] for step in range(4, -1, -1)]


LANE = 23
CURB = 39
WALL = 45
STRIPE = 8
START = 229.0
GANTRY = fx.Gantry(pose(START,56)[:2],pose(START,-56)[:2])


def boundary(start, end, offset, lift=0, spacing=4):
    steps = max(1, math.ceil((end-start)/spacing))
    points = [pose(start+(end-start)*i/steps,offset) for i in range(steps+1)]
    return [(x,y-lift) for x,y,_ in points]


def span(day_count):
    return (LENGTH - STRIPE) / math.ceil(day_count/3)


def column_start(column, step):
    # Reserve a gap at the line, so even the first and last days are fully visible.
    return (START + STRIPE/2 + step*column) % LENGTH


def tile_limits(lane):
    return (-1.5 + lane)*LANE + .85, (-.5 + lane)*LANE - .85


def draw_course(c, data):
    days = data['days']
    # Recessed base and extruded edge. The nearer side catches a little light.
    for z, width, color in [(-12, 94, '#09090b'),(-8,92,'#27282e'),(-4,92,'#383b40'),(0,92,'#141519')]:
        for side in (-1, 1):
            c.line(boundary(0,LENGTH,side*width/2,z),color,1.2)
        for d in range(0,math.ceil(LENGTH),14):
            strip = road_tile(d,14.45,-width/2,width/2)
            c.face([(x,y-z) for x,y in strip],color)
    for side in (-1,1):
        for offset, color in [(46,'#53565e'),(42,'#63666e'),(35,'#989aa1')]:
            c.line(boundary(0,LENGTH,side*offset), color, .88)
        # Alternating graphite and silver kerbs on the bends.
        n = round(LENGTH/11)
        for i in range(n):
            d = i*LENGTH/n
            if d < 515:
                continue
            color = '#96989f' if i % 2 else '#31333a'
            c.face(road_tile(d,LENGTH/n-.3, side*CURB-2.6, side*CURB+2.6),color)
    mapping = []
    step = span(len(days))
    for index, day in enumerate(days):
        column, lane = divmod(index, 3)
        d = column_start(column, step)
        low, high = tile_limits(lane)
        vertices = road_tile(d+.8, step-1.6, low, high)
        level = day['level']
        # A bevel on the far edges and a dark seam on the other two.
        c.face(vertices, COLORS[level])
        c.line(vertices[:5], ('#505259','#58c6c6','#c3a8ff','#ffacd6','#ecffa0')[level], .72)
        c.line(vertices[4:6], ('#34363d','#36a8ac','#ad90fe','#ff92c9','#dcff6c')[level], .7)
        c.line(vertices[5:], ('#1d1e23','#105f62','#654bb2','#c14884','#95b72d')[level], 1.2)
        mapping.append(dict(**day, column=column, lane=lane, distance=round((d+.8)%LENGTH,3)))
    for i in range(14):
        for j in range(2):
            c.face(road_tile(START-STRIPE/2+j*STRIPE/2,STRIPE/2,-35+i*5,-30+i*5), '#f6f6f6' if (i+j)%2 else '#0b0c0f')
    # Staggered grid slots on the straight.
    for i in range(9):
        d = START-17-22*i
        s = -1 if i%2 else 1
        c.line([pose(k,l*s)[:2] for k,l in [(d-8,13),(d,13),(d,31),(d-8,31)]],
               '#a5a7ae', .84)
    for side,begin,end in walls():
        height = 6 if side>0 else 9
        upper = boundary(begin,end,side*WALL,height)
        base = boundary(begin,end,side*WALL)
        for i in range(len(base)-1):
            c.face([base[i],base[i+1],upper[i+1],upper[i]],'#23252a')
        for h, col, width in [(0,'#45474e',.7),(height-2,'#60626b',.65),(height,'#999ba3',1.05)]:
            c.line(boundary(begin,end,side*WALL,h),col,width)
        for k in range(int(begin),int(end),16):
            x,y,_=pose(k,side*WALL)
            c.line([(x,y),(x,y-height)],'#75777d',.65)
    # Raised wire fencing along selected outside edges.
    for a,b in [(35,363),(587,902),(1530,1815),(2140,2410)]:
        for z in (13,19):
            c.line(boundary(a,b,WALL,z),'#63666d',.6)
        for d in range(a,b,16):
            x,y,_=pose(d,WALL)
            c.line([(x,y-6),(x,y-19),(x+1.5,y-22)],'#73767e',.76)
    return mapping


def walls():
    return [(1,0,LENGTH),(-1,73,440),(-1,516,LENGTH-6)]


def fmt(value):
    return date.fromisoformat(value).strftime('%d/%m/%Y')


def summary(data):
    days = data["days"]
    streak = longest = 0
    for day in days:
        streak = streak+1 if day['count'] else 0
        longest = max(longest,streak)
    # A tie goes to the latest date. The average includes every calendar day.
    best = max(days, key=lambda d: (d["count"],d["date"]))
    return dict(total=f'{data["total"]:,}'.replace(',', '.'),
                active=sum(day['count']>0 for day in days),
                season=days[-1]['date'][:4],
                best=f'{best["count"]} em {fmt(best["date"])}' if best["count"] else 'Sem atividade',
                pace=f'{data["total"]/len(days):.2f}'.replace('.',',')+' contrib./dia',
                streak=f'{longest} dias seguidos' if longest != 1 else '1 dia')


def draw_board(data):
    if __package__:
        from .paddock import Canvas, scene, gantry, billboard
    else:
        from paddock import Canvas, scene, gantry, billboard

    c = Canvas(W,H,BG)
    scene(c, lambda d, offset: pose(d,offset)[:2])
    billboard(c, 105, 206, -.52, ('React', 'TS'), font)
    billboard(c, 797, 165, .31, ('LO', 'Node.js'), font)
    mapping = draw_course(c, data)
    gantry(c, GANTRY, font)
    board = c.finish()
    draw = ImageDraw.Draw(board)
    draw.text((38, 22), "Circuito de Commits", font=font(31, True), fill=TEXT)
    draw.text((39, 68), "Cada bloco representa um dia.", font=font(18), fill=MUTED)
    days = data["days"]
    stats = summary(data)
    for x, value, label, color in [(466, stats['total'], "contribuições", ACCENT),
                                   (664, str(stats['active']), "dias ativos", TEXT),
                                   (840, stats['season'], "temporada", TEXT)]:
        draw.line((x-27,31,x-27,87), fill='#393a3f')
        draw.text((x,22), value, font=font(33,True),fill=color)
        draw.text((x,68), label, font=font(17),fill=MUTED)
    # Three timing splits. The title uses racing vocabulary and the value gives its unit.
    draw.line((38,688,W-38,688), fill='#343438')
    for x, label, value in [(38, 'FASTEST LAP', stats['best']),
                            (392, 'RACE PACE', stats['pace']),
                            (709, 'BEST STINT', stats['streak'])]:
        draw.polygon([(x,726),(x+5,726),(x+13,710),(x+8,710)],fill=ACCENT)
        draw.text((x+22,707),label,font=font(15,True),fill=MUTED)
        draw.text((x,732),value,font=font(21,True),fill=TEXT)
    draw.line((38,776,W-38,776), fill='#343438')
    draw.text((38,795), "MENOS", font=font(14, True), fill=MUTED)
    for index,color in enumerate(COLORS):
        draw.rounded_rectangle((111+index*26,794,130+index*26,813),radius=3,fill=color)
    draw.text((250,795), "MAIS", font=font(14, True), fill=MUTED)
    period = f'{len(days)} dias  ·  {fmt(days[0]["date"])} — {fmt(days[-1]["date"])}'
    draw.text((W-38,793),period,font=font(17),fill=MUTED,anchor='ra')
    return board, mapping


def car_heading(distance):
    """Use the axle chord to avoid jitter from tiny tangent changes in a bend."""
    back = pose(distance - 16)
    front = pose(distance + 16)
    return math.atan2(front[1] - back[1], front[0] - back[0])


LAP = Lap(LENGTH, lambda d: car_heading(START+d))
CAR_SCALE = 4
TRAIL = 162.0
TILE_INK = ("#ff57a7", "#ac7bff", "#38e2fa", "#ffb438", "#caff43", "#688dff")
SPARK_INK = ("#fffca8", "#ffb838", "#ff489e", "#ff7de8", "#bf89ff", "#72efff")


@lru_cache(maxsize=4)
def tile_lights(day_count):
    """Anchor colour to real tile edges. Never invent a cell for a missing day."""
    lights = []
    step = span(day_count)
    for column in range(math.ceil(day_count / 3)):
        cells = []
        for lane in range(3):
            if column * 3 + lane >= day_count:
                break
            if lane != 1 and (column + lane * 2) % 5 < 3:
                continue
            low, high = tile_limits(lane)
            vertices = road_tile(column_start(column, step) + 1.5, step - 3, low + .7, high - .7)
            color = TILE_INK[(column * 5 + lane * 2 + column // 3) % len(TILE_INK)]
            cells.append((vertices, color))
        if cells:
            # Light up as the rear axle crosses, then cool over several columns.
            lights.append(((column_start(column, step) + step/2 + 29 - START) % LENGTH, cells))
    return [(LAP.time(d),cells) for d,cells in lights]


@lru_cache(maxsize=1)
def particles():
    """Short packets of light sampled behind the car along the same racing line."""
    packets = []
    rng = Random(54)
    # The rear wing is closer to the centre in front and rear views.
    for index in range(-4, 21):
        fraction = max(0, index / 21)
        lag = 42 + (120 * fraction if index >= 0 else 6 * index)
        spread = 3.0 + fraction * 7
        dots = []
        for _ in range(9 if index < 10 else 5):
            x = rng.uniform(-4.5, 4.5)
            y = max(-17, min(17, rng.gauss(0, spread)))
            r = rng.uniform(.68, 1.95) * (1 - .4 * fraction)
            dots.append((x, y, r, rng.choice(SPARK_INK)))
        packets.append((lag, (1 - fraction) ** .7, dots))
    return packets


def exhaust_height(lag):
    return max(0, 6 - .05*lag)


# Colour is confined to the edge of the kerbs and the exposed faces of the rails.
# One set of strips drives the GIF alpha mask and the native SVG luminance mask.
REFLECTIONS = ((-34,'#fe47da'), (0,'#ff9c41'), (34,'#dbff35'))
LIGHT_RADIUS = 66


@lru_cache(maxsize=1)
def rail_strips():
    strips = []
    for side, begin, end in walls():
        z = 6 if side > 0 else 9
        for offset, height, width, brightness in [
                (WALL,z/2,7,100), (WALL,z,2.2,255), (39,0,3.8,137)]:
            strips.append((boundary(begin,end,side*offset,height,5),width,brightness))
    return strips


@lru_cache(maxsize=1)
def light_mask():
    mask = Image.new("L", (W*2,H*2))
    draw = ImageDraw.Draw(mask)
    for points,width,value in rail_strips():
        draw.line([(round(2*x),round(2*y)) for x,y in points],fill=value,width=round(width*2))
    return mask.resize((W,H),Image.Resampling.LANCZOS)


@lru_cache(maxsize=1)
def falloff():
    r = LIGHT_RADIUS
    image = Image.new("L",(r*2,r*2))
    image.putdata([round(255*min(1, max(0,(r-math.hypot(x-r,y-r))/(r-24))))
                   for y in range(2*r) for x in range(2*r)])
    return image


def reflect(frame, distance):
    x, y, angle = pose(START + distance)
    r = LIGHT_RADIUS
    for shift, color in REFLECTIONS:
        u = round(x + shift*math.cos(angle))
        v = round(y + shift*math.sin(angle)-4)
        bounds = u-r, v-r, u+r, v+r
        alpha = ImageChops.multiply(light_mask().crop(bounds), falloff())
        frame.paste(color, bounds, alpha)


@lru_cache(maxsize=1)
def reflection_defs():
    parts = [f'<mask id="rails" maskUnits="userSpaceOnUse" x="0" y="0" width="{W}" height="{H}">']
    for points,width,value in rail_strips():
        path = ' '.join(f'{x:.1f},{y:.1f}' for x,y in points)
        parts.append(f'<polyline points="{path}" stroke="rgb({value},{value},{value})" '
                     f'stroke-width="{width}" fill="none"/>')
    parts.append('</mask>')
    for i, (_, color) in enumerate(REFLECTIONS):
        parts.append(f'<radialGradient id="bounce-{i}"><stop offset=".36" stop-color="{color}"/>'
                     f'<stop offset="1" stop-color="{color}" stop-opacity="0"/></radialGradient>')
    return ''.join(parts)


def reflection_markup(x, y, duration):
    lights = ''.join(f'<circle cx="{shift}" cy="0" r="{LIGHT_RADIUS}" fill="url(#bounce-{i})"/>'
                     for i,(shift, _) in enumerate(REFLECTIONS))
    return (f'<g mask="url(#rails)"><g transform="translate({x:.2f} {y-4:.2f})">'
            f'<g opacity="0"><animate attributeName="opacity" values="0;1" '
            f'begin="{LAP.origin(duration):.7f}s" dur=".12s" fill="freeze"/>'
            f'{LAP.motion(duration)}{lights}</g></g></g>')


def draw_wake(frame, mapping, t, since):
    distance = LAP.distance(t)
    if since >= .005:
        reflect(frame, distance)
    light = Image.new("RGBA", frame.size)
    draw = ImageDraw.Draw(light)
    for start, cells in tile_lights(len(mapping)):
        age = ((t-start) % 1)*LENGTH
        if age >= TRAIL or since < start:
            continue
        strength = min(age / 12, (TRAIL - age) / (TRAIL - 12))
        for vertices, color in cells:
            draw.polygon(vertices, fill=color + f'{round(150 * strength):02x}',
                         outline=color + f'{round(225 * strength):02x}')
    frame.alpha_composite(light)
    light.paste((0, 0, 0, 0), (0, 0, W, H))
    for i, (lag, opacity, dots) in enumerate(particles()):
        delay = lag/LENGTH
        if since < delay:
            continue
        x, y, angle = pose(START + LAP.distance(t-delay))
        y -= exhaust_height(lag)
        c, s = math.cos(angle), math.sin(angle)
        phase = (t * 40 + i * .37) % 1
        pulse = min(1, phase * 6, (1 - phase) * 4)
        drift = 6 - 20 * phase
        for dx, dy, r, color in dots:
            u, v = x + (dx+drift)*c - dy*s, y + (dx+drift)*s + dy*c
            draw.ellipse((u-r, v-r, u+r, v+r), fill=color + f'{round(255 * opacity * pulse):02x}')
    # Only blur the short wake. The rest of the board stays perfectly still.
    extent = light.getbbox()
    if not extent:
        return
    x0, y0, x1, y1 = extent
    bounds = (x0-6, y0-6, x1+6, y1+6)
    glow = light.crop(bounds).filter(ImageFilter.GaussianBlur(2))
    frame.alpha_composite(glow, bounds[:2])
    frame.alpha_composite(light)


def turntable_keys(samples):
    """Change views at the sampled turn boundaries, including the closing pose."""
    from monoposto import cell, view_for

    times, offsets = [], []
    for k in range(samples + 1):
        direction = view_for(car_heading(START + LAP.distance(k/samples)))
        x, y = cell(direction)
        offset = f'{-x} {-y}'
        if not offsets or offset != offsets[-1] or k == samples:
            offsets.append(offset)
            times.append(f'{k/samples:.8f}')
    return ';'.join(times), ';'.join(offsets)


def draw_car(frame, car, distance, heat):
    from monoposto import ORIGIN, rotors, view_for

    x, y, _ = pose(START+distance)
    index = view_for(car_heading(START+distance))
    xy = (round(x-ORIGIN[0]), round(y-ORIGIN[1]))
    frame.alpha_composite(car[1][index], xy)
    if heat > .005:
        fx.mix(frame, rotors()[1][index], xy, heat)


def draw_frame(board, car, mapping, progress, *, wake=True, number=1, since=1.):
    frame = board.convert("RGBA")
    t = progress % 1
    distance = LAP.distance(t)
    fx.draw_sign(frame,GANTRY, number)
    if wake:
        draw_wake(frame, mapping, t, since)
        fx.draw_crowd(frame, t, since)
        x,y,angle = pose(START+distance)
        fx.skid(frame,x,y,angle,t,sample(LAP.times, fx.bursts(LAP), t))
    draw_car(frame, car, distance, LAP.brake(t) if wake else 0)
    return frame.convert("RGB")


def grid_frame(board, car, seconds, duration):
    frame = board.convert("RGBA")
    fx.draw_sign(frame,GANTRY, 1, fx.red_count(seconds))
    f = (seconds-LIGHTS)/(LAP.launch*duration)
    draw_car(frame,car,LAP.grid(f),0)
    return frame.convert("RGB")


def motion_path():
    """Start at the stripe, splitting the straight so the closing tangent is continuous."""
    x, y, _ = pose(START)

    def point(pair):
        return f'{pair[0]-x:.2f},{pair[1]-y:.2f}'

    path = 'M0,0L' + point(SEGMENTS[0][-1])
    for segment in SEGMENTS[1:]:
        path += 'C' + ' '.join(point(p) for p in segment[1:])
    return path + 'Z'


def wake_markup(day_count, duration):
    # Begin each light on the first crossing. Subsequent laps share the same clock.
    clock = f'dur="{duration:g}s" repeatCount="indefinite"'
    tiles = []
    for start, cells in tile_lights(day_count):
        delay = LAP.origin(duration)+duration*start
        tiles.append(f'<g opacity="0"><animate attributeName="opacity" begin="{delay:.6f}s" '
                     f'values="0;1;0;0" keyTimes="0;{12/LENGTH:.7f};{TRAIL/LENGTH:.7f};1" {clock}/>')
        for vertices, color in cells:
            points = ' '.join(f'{x:.1f},{y:.1f}' for x, y in vertices)
            tiles.append(f'<polygon points="{points}" fill="{color}" stroke="{color}"/>')
        tiles.append('</g>')
    sparks = []
    for i, (lag, opacity, dots) in enumerate(particles()):
        delay = LAP.origin(duration) + duration * lag/LENGTH
        sparks.append(f'<g transform="translate(0 {-exhaust_height(lag):.3f})" opacity="0">'
                      f'<set attributeName="opacity" to="{opacity:.3f}" begin="{delay:.7f}s" dur="indefinite"/>'
                      f'<g>{LAP.motion(duration,offset=lag/LENGTH)}')
        cycle = (f'begin="-{(i*.37)%1*duration/40:.6f}s" dur="{duration/40:.6f}s" '
                 'repeatCount="indefinite"')
        sparks.append(f'<g opacity="0"><animate attributeName="opacity" values="0;1;1;0" '
                      f'keyTimes="0;.16667;.75;1" {cycle}/>'
                      f'<animateTransform attributeName="transform" type="translate" '
                      f'from="6 0" to="-14 0" {cycle}/>')
        for dx, dy, radius, color in dots:
            sparks.append(f'<circle cx="{dx:.2f}" cy="{dy:.2f}" r="{radius*2:.2f}" fill="{color}" '
                          f'opacity=".22"/><circle cx="{dx:.2f}" cy="{dy:.2f}" r="{radius:.2f}" fill="{color}"/>')
        sparks.append('</g></g></g>')
    return ''.join(tiles), ''.join(sparks)


def circuit_markup(board, car, mapping, frames):
    """Use one continuous SVG path for the car and every packet in the wake."""
    from monoposto import WIDTH, HEIGHT, ORIGIN, COLUMNS, VIEWS, rotors

    def uri(image):
        buffer = io.BytesIO()
        image.save(buffer, format='PNG', optimize=True)
        return 'data:image/png;base64,' + base64.b64encode(buffer.getvalue()).decode('ascii')

    # Indexed backdrop keeps both self-contained SVGs compact.
    backdrop = board.quantize(colors=256, method=Image.Quantize.MEDIANCUT)
    duration = frames / FPS
    tiles, sparks = wake_markup(len(mapping), duration)
    x, y, _ = pose(START)
    sheet, _ = car
    ox, oy = ORIGIN
    # Oversample at 120 Hz for a smooth change of heading between GIF frames.
    times, offsets = turntable_keys(frames * 6)
    first_view = offsets.split(';',1)[0]
    gx,gy,_ = pose(START-LAP.runway)
    grid = f'{gx-x:.4f} {gy-y:.4f}'
    begin = LAP.origin(duration)
    sw,sh = WIDTH*COLUMNS,HEIGHT*(VIEWS//COLUMNS)
    return f'''<style>
    .race-still{{display:none}}
    @media (prefers-reduced-motion:reduce){{.race-moving{{display:none}}.race-still{{display:inline}}}}
</style>
<image width="{W}" height="{H}" xlink:href="{uri(backdrop)}"/>
<defs>
  {reflection_defs()}
  <path id="lap" d="{motion_path()}"/>
  <clipPath id="view-window"><rect x="{-ox}" y="{-oy}" width="{WIDTH}" height="{HEIGHT}"/></clipPath>
  <image id="turntable" x="{-ox}" y="{-oy}" width="{WIDTH*COLUMNS}" height="{HEIGHT*(VIEWS//COLUMNS)}" xlink:href="{uri(sheet)}"/>
  <image id="rotors" x="{-ox}" y="{-oy}" width="{sw}" height="{sh}" xlink:href="{uri(rotors()[0])}"/>
  <g id="parked" clip-path="url(#view-window)"><use transform="translate({first_view})" xlink:href="#turntable"/></g>
</defs>
<g class="race-moving">
  {fx.sign_markup(GANTRY,duration,LAP,uri)}
  {reflection_markup(x, y, duration)}
  <g fill-opacity=".59" stroke-opacity=".88" stroke-width="1">{tiles}</g>
  <g transform="translate({x:.2f} {y:.2f})">
    {sparks}
    {fx.sparks_markup(LAP,duration)}
    <g transform="translate({grid})">
      <animateTransform attributeName="transform" type="translate" values="{grid};0 0"
          keyTimes="0;1" calcMode="spline" keySplines=".333333 0 .666667 .333333"
          begin="{LIGHTS:g}s" dur="{duration*LAP.launch:.7f}s" fill="freeze"/>
      <g>
        {LAP.motion(duration,rotate='0')}
        <g clip-path="url(#view-window)">
          <g transform="translate({first_view})">
            <animateTransform attributeName="transform" type="translate" calcMode="discrete"
                keyTimes="{times}" values="{offsets}" begin="{begin:.7f}s" dur="{duration:g}s" repeatCount="indefinite"/>
            <use xlink:href="#turntable"/>
            <g opacity="0">{LAP.opacity(LAP.heat,duration)}<use xlink:href="#rotors"/></g>
          </g>
        </g>
      </g>
    </g>
  </g>
</g>
<g class="race-still">{fx.sign_markup(GANTRY,duration,LAP,uri,static=True)}
  <use xlink:href="#parked" transform="translate({x:.2f} {y:.2f})"/>
</g>'''


def write_svg(name, document):
    target = ROOT / 'assets' / name
    temporary = target.with_suffix('.tmp.svg')
    temporary.write_text(document + '\n', encoding='utf-8')
    temporary.replace(target)


def render_svg(markup):
    write_svg('commit-circuit.svg', f'''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-labelledby="title desc">
<title id="title">Circuito de Commits — Lucas de Oliveira</title>
<desc id="desc">Um monoposto neon larga sob cinco luzes, acelera na reta e freia nas curvas. Cada placa representa um dia do calendário de contribuições.</desc>
{markup}
</svg>''')


def preview(board, car, mapping, frames):
    """Launch, one flying lap and a cooldown lap ending back on the grid."""
    duration = frames/FPS
    for index in range(round(LAP.origin(duration)*FPS)):
        yield grid_frame(board,car,index/FPS,duration)
    for index in range(frames):
        t = index/frames
        yield draw_frame(board,car,mapping,t,since=t)
    # The SVG keeps running. The finite GIF brakes back to its opening pose
    # over the final straight, so the loop can restart without teleporting.
    stop = LAP.time(-LAP.runway)
    coast = stop - LAP.time(-LAP.runway-74)
    cut = stop - coast
    for index in range(round((stop+coast)*frames)):
        t = index/frames
        if t < cut:
            yield draw_frame(board,car,mapping,t,number=2)
            continue
        f = min(1,(t-cut)/(2*coast))
        clock = stop-coast*(1-f)**2
        distance = LAP.distance(clock)
        frame = board.convert('RGBA')
        fx.draw_sign(frame,GANTRY,2)
        wake = frame.copy()
        draw_wake(wake,mapping,clock,1.)
        fx.draw_crowd(wake,clock)
        frame = Image.blend(frame,wake,(1-f)**1.5)
        draw_car(frame,car,distance,min(1,f*5,(1-f)*2))
        yield frame.convert('RGB')


def save_preview(board,car,mapping,frames):
    from PIL import GifImagePlugin

    # One shared palette, with index 255 reserved for unchanged pixels.
    swatches = draw_frame(board, car, mapping, .12)
    for index, sprite in enumerate(car[1][::6]):
        swatches.paste(sprite, (index * sprite.width, 0), sprite)
    for index, color in enumerate(TILE_INK + SPARK_INK + ('#ff2338','#ff6506','#ffbe47',ACCENT)):
        ImageDraw.Draw(swatches).rectangle((index*14, 0, index*14+12, 12), fill=color)
    # Reserve the red lamp gradient, white kerbs and orange disc cores.
    # A still from a flying lap alone contains too few pixels of these colours.
    extra = ('#ff2133','#ff6857','#ffb3a2','#b02534','#821d2b','#5e1b27','#381821',
             '#23151c','#ff7914','#ffbc37','#fff2b0','#dadddf','#eef0f5','#ffffff',ACCENT)
    palette = swatches.quantize(colors=255-len(extra),method=Image.Quantize.MEDIANCUT)
    from PIL import ImageColor
    palette.putpalette(palette.getpalette()[:3*(255-len(extra))] +
                       [ch for value in extra for ch in ImageColor.getrgb(value)])
    palette.putpalette(palette.getpalette()[:765]+palette.getpalette()[:3])
    temporary = ROOT/'assets/commit-circuit.tmp.gif'
    # Encode one crop at a time instead of holding two laps of full frames in memory.
    previous = None
    ms = round(1000/FPS)
    with temporary.open('wb') as stream:
        for rgb in preview(board,car,mapping,frames):
            current = rgb.quantize(palette=palette,dither=Image.Dither.NONE)
            indices = Image.frombytes('L',current.size,current.tobytes())
            if previous is None:
                stream.writelines(GifImagePlugin.getheader(current,info={'loop':0,'optimize':False})[0])
                parts, xy, delay = current,(0,0),ms
            else:
                diff = ImageChops.difference(previous,indices)
                bbox = diff.getbbox()
                if not bbox:
                    delay += ms
                    continue
                stream.writelines(GifImagePlugin.getdata(parts,xy,duration=delay,disposal=1,transparency=255))
                parts, xy, delay = current.crop(bbox),bbox[:2],ms
                mask = diff.crop(bbox).point([255]+[0]*255)
                parts.paste(255, (0,0,*parts.size),mask)
            previous = indices
        stream.writelines(GifImagePlugin.getdata(parts,xy,duration=delay+300,disposal=1,transparency=255))
        stream.write(b';')
    temporary.replace(ROOT/'assets/commit-circuit.gif')

def render(data, frames=FRAMES):
    from render_profile import profile_svgs
    from monoposto import paint_car

    board, mapping = draw_board(validate(data))
    car = paint_car(CAR_SCALE)
    still = draw_frame(board, car, mapping, 0, wake=False)
    still.save(ROOT/'assets/commit-circuit.png', optimize=True)
    markup = circuit_markup(board, car, mapping, frames)
    render_svg(markup)
    for name, document in profile_svgs(markup):
        write_svg(name, document)
    save_preview(board,car,mapping,frames)
    (ROOT/'assets/circuit-map.json').write_text(json.dumps(dict(
        source=SOURCE,total=data['total'],dayCount=len(mapping),days=mapping),indent=2)+'\n',encoding='utf-8')
    print(f'Rendered {len(mapping)} real days as the road, {data["total"]} contributions, {frames} frames per lap.')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--refresh',action='store_true')
    parser.add_argument('--frames',type=int,default=FRAMES)
    args = parser.parse_args()
    data_path = ROOT/'data/contributions.json'
    if args.refresh:
        request = Request(SOURCE,headers={'User-Agent':'lucazolvr-profile-circuit','Accept':'text/html'})
        with urlopen(request,timeout=30) as response:
            data = parse_calendar(response.read().decode('utf-8'))
    else:
        data = validate(json.loads(data_path.read_text(encoding='utf-8')))
    if args.frames < 2:
        raise ValueError('At least two animation frames are required')
    render(data,args.frames)
    data_path.write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8')


if __name__ == '__main__':
    main()
