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

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
SOURCE = "https://github.com/users/lucazolvr/contributions"
W, H, FPS, FRAMES = 1000, 610, 20, 480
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
    ((145, 386), (270, 386), (480, 386), (610, 386)),
    ((610, 386), (740, 386), (792, 358), (792, 296)),
    ((792, 296), (792, 241), (735, 230), (670, 230)),
    ((670, 230), (620, 230), (566, 230), (520, 230)),
    ((520, 230), (449, 230), (420, 206), (420, 167)),
    ((420, 167), (420, 126), (475, 114), (550, 114)),
    ((550, 114), (600, 114), (659, 114), (710, 114)),
    ((710, 114), (823, 114), (916, 132), (916, 270)),
    ((916, 270), (916, 427), (842, 476), (690, 476)),
    ((690, 476), (510, 476), (280, 476), (145, 476)),
    ((145, 476), (24, 476), (24, 386), (145, 386)),
)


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
    return (a[0]+(b[0]-a[0])*fraction-math.sin(angle)*offset,
            a[1]+(b[1]-a[1])*fraction+math.cos(angle)*offset, angle)


def road_tile(distance, length, low, high):
    return [pose(distance+length*step/4, low)[:2] for step in range(5)] + [
        pose(distance+length*step/4, high)[:2] for step in range(4, -1, -1)]


def draw_board(data, *, transparent=False):
    board = Image.new("RGBA", (W, H)) if transparent else Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(board)
    # Sparse print texture concentrated around the actual road, not a rectangular backdrop.
    if not transparent:
        for y in range(100, 525, 8):
            for x in range(30, 970, 8):
                intensity = math.exp(-((x-710)/340)**2-((y-330)/180)**2)
                if intensity > .16:
                    color = tuple(round(a+(b-a)*intensity*.34) for a, b in zip((16,16,18),(100,100,106)))
                    draw.rectangle((x,y,x+1,y+1), fill=color)
    draw.text((38, 27), "Circuito de Commits", font=font(32, True), fill=TEXT)
    draw.text((38, 69), "Cada bloco representa um dia.", font=font(18), fill=MUTED)
    draw.text((38, 139), f'{data["total"]:,}'.replace(',', '.'), font=font(52, True), fill=ACCENT)
    draw.text((39, 200), "contribuições no período", font=font(19), fill=TEXT)
    active_days = sum(day['count'] > 0 for day in data['days'])
    current_streak = longest_streak = 0
    for day in data['days']:
        current_streak = current_streak+1 if day['count'] else 0
        longest_streak = max(longest_streak,current_streak)
    draw.text((39, 232), str(active_days), font=font(26, True), fill=TEXT)
    draw.text((173, 232), f'{longest_streak} dias', font=font(26, True), fill=TEXT)
    draw.text((39, 264), "dias ativos", font=font(17), fill=MUTED)
    draw.text((173, 264), "maior sequência", font=font(17), fill=MUTED)
    draw.line(POINTS, fill="#09090c", width=76, joint="curve")
    # Discrete curbs, continuously following the racing line.
    for index in range(math.ceil(LENGTH/13)):
        d = index*13
        for side in (-1, 1):
            draw.polygon(road_tile(d, 11, side*34-2, side*34+2), fill="#b4b6bd" if index % 5 == 0 else "#54555d")
    columns = math.ceil(len(data["days"])/3)
    step = LENGTH/columns
    mapping = []
    for index, day in enumerate(data["days"]):
        column, lane = divmod(index, 3)
        d, low = column*step+1, -27+lane*18
        draw.polygon(road_tile(d, step-2, low, low+16), fill=COLORS[day["level"]])
        mapping.append(dict(**day, column=column, lane=lane, distance=round(d, 3)))
    # A small start/finish stripe crossing all three contribution lanes.
    for row in range(10):
        for col in range(2):
            draw.polygon(road_tile(47+col*4, 4, -29+row*6, -23+row*6),
                         fill="#f6f6f6" if (row+col)%2 else "#17171b")
    draw.text((145, 308), "LARGADA / CHEGADA", font=font(13, True), fill=ACCENT)
    draw.text((38, 533), "MENOS", font=font(13, True), fill=MUTED)
    for index, color in enumerate(COLORS):
        draw.rounded_rectangle((107+index*24,532,124+index*24,549),radius=3,fill=color)
    draw.text((238, 533), "MAIS", font=font(13, True), fill=MUTED)
    days = data["days"]
    def fmt(value):
        return date.fromisoformat(value).strftime('%d/%m/%Y')
    period = f'{len(days)} dias  ·  {fmt(days[0]["date"])} — {fmt(days[-1]["date"])}'
    draw.text((W-38-draw.textlength(period,font=font(17)),532),period,font=font(17),fill=MUTED)
    updated = fmt(data["updatedAt"][:10])
    draw.text((38, 574), f'github.com/lucazolvr · Atualizado em {updated}', font=font(17), fill=MUTED)
    return board, mapping


CAR_SCALE = 4
START = 47.0
TRAIL = 202.0
TILE_INK = ("#ff57a7", "#ac7bff", "#38e2fa", "#ffb438", "#caff43", "#688dff")
SPARK_INK = ("#fffca8", "#ffb838", "#ff489e", "#ff7de8", "#bf89ff", "#72efff")


@lru_cache(maxsize=4)
def tile_lights(day_count):
    """Anchor colour to real tile edges. Never invent a cell for a missing day."""
    lights = []
    step = LENGTH / math.ceil(day_count / 3)
    for column in range(math.ceil(day_count / 3)):
        cells = []
        for lane in range(3):
            if column * 3 + lane >= day_count:
                break
            if lane != 1 and (column + lane * 2) % 5 < 3:
                continue
            low = -27 + lane * 18
            vertices = road_tile(column * step + 2, step - 4, low + 1, low + 15)
            color = TILE_INK[(column * 5 + lane * 2 + column // 3) % len(TILE_INK)]
            cells.append((vertices, color))
        if cells:
            # Light up as the rear axle crosses, then cool over several columns.
            lights.append((((column + .5) * step + 29 - START) % LENGTH, cells))
    return lights


@lru_cache(maxsize=1)
def particles():
    """Short packets of light sampled behind the car along the same racing line."""
    packets = []
    rng = Random(54)
    # The rear wing is closer to the centre in front and rear views.
    for index in range(-4, 21):
        fraction = max(0, index / 21)
        lag = 42 + (146 * fraction if index >= 0 else 6 * index)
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


def draw_wake(frame, mapping, distance):
    light = Image.new("RGBA", frame.size)
    draw = ImageDraw.Draw(light)
    for start, cells in tile_lights(len(mapping)):
        age = (distance - start) % LENGTH
        if age >= TRAIL:
            continue
        strength = min(age / 12, (TRAIL - age) / (TRAIL - 12))
        for vertices, color in cells:
            draw.polygon(vertices, fill=color + f'{round(150 * strength):02x}',
                         outline=color + f'{round(225 * strength):02x}')
    frame.alpha_composite(light)
    light.paste((0, 0, 0, 0), (0, 0, W, H))
    for i, (lag, opacity, dots) in enumerate(particles()):
        x, y, angle = pose(distance + START - lag)
        y -= exhaust_height(lag)
        c, s = math.cos(angle), math.sin(angle)
        phase = (distance / LENGTH * 40 + i * .37) % 1
        pulse = min(1, phase * 6, (1 - phase) * 4)
        drift = 6 - 20 * phase
        for dx, dy, r, color in dots:
            u, v = x + (dx+drift)*c - dy*s, y + (dx+drift)*s + dy*c
            draw.ellipse((u-r, v-r, u+r, v+r), fill=color + f'{round(255 * opacity * pulse):02x}')
    # Only blur the short wake. The rest of the board stays perfectly still.
    x0, y0, x1, y1 = light.getbbox()
    bounds = (x0-6, y0-6, x1+6, y1+6)
    glow = light.crop(bounds).filter(ImageFilter.GaussianBlur(2))
    frame.alpha_composite(glow, bounds[:2])
    frame.alpha_composite(light)


def car_heading(distance):
    """Use the axle chord to avoid jitter from tiny tangent changes in a bend."""
    back = pose(distance - 16)
    front = pose(distance + 16)
    return math.atan2(front[1] - back[1], front[0] - back[0])


def turntable_keys(samples):
    """Change views at the sampled turn boundaries, including the closing pose."""
    from monoposto import cell, view_for

    times, offsets = [], []
    for k in range(samples + 1):
        direction = view_for(car_heading(START + LENGTH*k/samples))
        x, y = cell(direction)
        offset = f'{-x} {-y}'
        if not offsets or offset != offsets[-1] or k == samples:
            offsets.append(offset)
            times.append(f'{k/samples:.8f}')
    return ';'.join(times), ';'.join(offsets)


def draw_frame(board, car, mapping, progress, *, wake=True):
    from monoposto import ORIGIN, view_for

    frame = board.convert("RGBA")
    distance = progress * LENGTH
    if wake:
        draw_wake(frame, mapping, distance)
    x, y, _ = pose(distance + START)
    _, sprites = car
    sprite = sprites[view_for(car_heading(distance + START))]
    frame.alpha_composite(sprite, (round(x-ORIGIN[0]), round(y-ORIGIN[1])))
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
    # A single repeating timeline, including the tail of the previous lap at t=0.
    clock = f'dur="{duration:g}s" repeatCount="indefinite"'
    tiles = []
    for start, cells in tile_lights(day_count):
        delay = duration * (1 - start / LENGTH)
        tiles.append(f'<g opacity="0"><animate attributeName="opacity" begin="-{delay:.6f}s" '
                     f'values="0;1;0;0" keyTimes="0;{12/LENGTH:.7f};{TRAIL/LENGTH:.7f};1" {clock}/>')
        for vertices, color in cells:
            points = ' '.join(f'{x:.1f},{y:.1f}' for x, y in vertices)
            tiles.append(f'<polygon points="{points}" fill="{color}" stroke="{color}"/>')
        tiles.append('</g>')
    sparks = []
    for i, (lag, opacity, dots) in enumerate(particles()):
        delay = duration * (1 - lag / LENGTH)
        sparks.append(f'<g transform="translate(0 {-exhaust_height(lag):.3f})" opacity="{opacity:.3f}">'
                      f'<g><animateMotion rotate="auto" calcMode="paced" '
                      f'begin="-{delay:.6f}s" {clock}><mpath xlink:href="#lap"/></animateMotion>')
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
    from monoposto import WIDTH, HEIGHT, ORIGIN, COLUMNS, VIEWS

    def uri(image):
        buffer = io.BytesIO()
        image.save(buffer, format='PNG', optimize=True)
        return 'data:image/png;base64,' + base64.b64encode(buffer.getvalue()).decode('ascii')

    duration = frames / FPS
    tiles, sparks = wake_markup(len(mapping), duration)
    x, y, _ = pose(START)
    sheet, _ = car
    ox, oy = ORIGIN
    # Oversample at 120 Hz for a smooth change of heading between GIF frames.
    times, offsets = turntable_keys(frames * 6)
    return f'''<style>
    .race-still{{display:none}}
    @media (prefers-reduced-motion:reduce){{.race-moving{{display:none}}.race-still{{display:inline}}}}
</style>
<image width="{W}" height="{H}" xlink:href="{uri(board)}"/>
<defs>
  <path id="lap" d="{motion_path()}"/>
  <clipPath id="view-window"><rect x="{-ox}" y="{-oy}" width="{WIDTH}" height="{HEIGHT}"/></clipPath>
  <image id="turntable" x="{-ox}" y="{-oy}" width="{WIDTH*COLUMNS}" height="{HEIGHT*(VIEWS//COLUMNS)}" xlink:href="{uri(sheet)}"/>
  <g id="parked" clip-path="url(#view-window)"><use xlink:href="#turntable"/></g>
</defs>
<g class="race-moving">
  <g fill-opacity=".59" stroke-opacity=".88" stroke-width="1">{tiles}</g>
  <g transform="translate({x:.2f} {y:.2f})">
    {sparks}
    <g>
      <animateMotion rotate="0" calcMode="paced" dur="{duration:g}s" repeatCount="indefinite"><mpath xlink:href="#lap"/></animateMotion>
      <g clip-path="url(#view-window)">
        <g>
          <animateTransform attributeName="transform" type="translate" calcMode="discrete"
              keyTimes="{times}" values="{offsets}" dur="{duration:g}s" repeatCount="indefinite"/>
          <use xlink:href="#turntable"/>
        </g>
      </g>
    </g>
  </g>
</g>
<use class="race-still" xlink:href="#parked" transform="translate({x:.2f} {y:.2f})"/>'''


def write_svg(name, document):
    target = ROOT / 'assets' / name
    temporary = target.with_suffix('.tmp.svg')
    temporary.write_text(document + '\n', encoding='utf-8')
    temporary.replace(target)


def render_svg(board, car, mapping, frames):
    write_svg('commit-circuit.svg', f'''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-labelledby="title desc">
<title id="title">Circuito de Commits — Lucas de Oliveira</title>
<desc id="desc">Um monoposto neon em perspectiva percorre a pista. Cada bloco representa um dia do calendário de contribuições.</desc>
{circuit_markup(board, car, mapping, frames)}
</svg>''')


def render(data, frames=FRAMES):
    from render_profile import profile_svgs
    from monoposto import paint_car

    board, mapping = draw_board(validate(data))
    car = paint_car(CAR_SCALE)
    still = draw_frame(board, car, mapping, 0, wake=False)
    still.save(ROOT/'assets/commit-circuit.png', optimize=True)
    render_svg(board, car, mapping, frames)
    panel_board, _ = draw_board(data, transparent=True)
    for name, document in profile_svgs(circuit_markup(panel_board, car, mapping, frames)):
        write_svg(name, document)
    # One shared palette prevents background flicker and allows tiny GIF delta frames.
    swatches = draw_frame(board, car, mapping, .12)
    for index, sprite in enumerate(car[1][::6]):
        swatches.paste(sprite, (index * sprite.width, 0), sprite)
    for index, color in enumerate(TILE_INK + SPARK_INK):
        ImageDraw.Draw(swatches).rectangle((index*14, 0, index*14+12, 12), fill=color)
    palette = swatches.quantize(colors=256, method=Image.Quantize.MEDIANCUT)
    sequence = [draw_frame(board, car, mapping, index/frames).quantize(
        palette=palette, dither=Image.Dither.NONE) for index in range(frames)]
    temporary = ROOT/'assets/commit-circuit.tmp.gif'
    sequence[0].save(temporary,save_all=True,append_images=sequence[1:],duration=round(1000/FPS),
                     loop=0,disposal=1,optimize=True)
    temporary.replace(ROOT/'assets/commit-circuit.gif')
    (ROOT/'assets/circuit-map.json').write_text(json.dumps(dict(
        source=SOURCE,total=data['total'],dayCount=len(mapping),days=mapping),indent=2)+'\n',encoding='utf-8')
    print(f'Rendered {len(mapping)} real days as the road, {data["total"]} contributions, {frames} frames.')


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
