"""Shared gantry, start lights, camera flashes and underfloor sparks."""
from functools import lru_cache
from math import cos, sin
from random import Random

from PIL import Image, ImageDraw, ImageFilter

from race_timing import LAPS, LIGHTS, RED_TIMES

# The two display digits use a seven-segment mask. Order: top, upper right,
# lower right, bottom, lower left, upper left, middle.
GLYPHS = ('012345','12','01643','01623','5612','05623','056234','012','0123456','012356')
GREEN = '#d4ff45'
FLASH = .36
# End of the straight, the stand outside the first hairpin and the home straight.
CAMERAS = ((.42,390,580),(1.19,461,608),(5.43,926,282),(6.3,863,299),
           (6.97,818,311),(22.44,157,485),(23.36,232,511),(23.96,308,548))


class Gantry:
    """A common local display plane for the cabinet, digits and start lights."""

    sockets = tuple((-32+16*i,12,t) for i,t in enumerate(RED_TIMES))

    def __init__(self, near, far, height=110, width=1.24, tilt=.32):
        self.far = far
        self.x = round((near[0]+far[0])/2)
        self.y = round((near[1]+far[1])/2-height)
        # The cabinet flares slightly beyond both kerbs for legibility at profile size.
        self.a = (far[0]-near[0])*width/100
        self.b = (far[1]-near[1])/100
        self.c, self.d = tilt, .92

    def project(self, u, v, depth=0):
        return (self.x + self.a*u + self.c*v - depth,
                self.y + self.b*u + self.d*v - depth*.42)

    @property
    def matrix(self):
        return f'matrix({self.a:.8f} {self.b:.8f} {self.c:g} {self.d:g} {self.x} {self.y})'

    def warp(self, image, scale=1):
        """Map a centred texture to the same plane as the native SVG elements."""
        a,b,c,d = self.a,self.b,self.c,self.d
        determinant = a*d-b*c
        r = 80*scale
        k = image.width/(128*scale)/determinant
        inverse = (d*k, -c*k, image.width/2-r*(d-c)*k,
                   -b*k, a*k, image.height/2-r*(a-b)*k)
        return image.transform((2*r, 2*r), Image.Transform.AFFINE, inverse, Image.Resampling.BICUBIC)


def segments():
    for digit in range(2):
        x,y = 10+16*digit,-15
        for i,(u,v,w,h) in enumerate(((1,0,8,2),(9,1,2,7),(9,9,2,7),(1,15,8,2),
                                       (0,9,2,7),(0,1,2,7),(1,7,8,2))):
            yield digit, str(i), x+u, y+v, w, h


def active(number, digit, seg):
    return seg in GLYPHS[int(f'{number:02d}'[digit])]


def red_count(seconds):
    return sum(seconds >= t for t in RED_TIMES) if seconds < LIGHTS else 0


@lru_cache(maxsize=2)
def flare(red):
    dots = Image.new('RGBA',(37,37))
    draw = ImageDraw.Draw(dots)
    if red:
        draw.ellipse((13,13,23,23), '#ff2436', '#ff8072')
        draw.ellipse((15,14,20,17), '#ffaba0')
    else:
        draw.polygon([(18,9),(19,17),(29,18),(19,19),(18,27),(17,19),(7,18),(17,17)],'#f2f7ff')
        draw.ellipse((16,16,20,20),'#f6fdff')
    glow = Image.new('RGBA',dots.size, '#ff1126' if red else '#b9d8ff')
    glow.putalpha(dots.getchannel('A').filter(ImageFilter.GaussianBlur(4)).point(lambda v:min(190,v*3)))
    glow.alpha_composite(dots)
    return glow


def mix(frame, image, xy, opacity):
    if opacity < .005:
        return
    if opacity < 1:
        image = image.copy()
        image.putalpha(image.getchannel('A').point(lambda a:round(a*opacity)))
    frame.alpha_composite(image,xy)


@lru_cache(maxsize=24)
def projected_leds(sign, number, reds):
    scale = 4
    mask = Image.new('RGBA',(128*scale,80*scale))
    draw = ImageDraw.Draw(mask)
    for digit,seg,x,y,w,h in segments():
        if active(number,digit,seg):
            a,b = (64+x)*scale,(40+y)*scale
            draw.rectangle((a,b,a+w*scale-1,b+h*scale-1),GREEN)
    if reds:
        lamp = flare(True).resize((37*scale,37*scale),Image.Resampling.BICUBIC)
        for x,y,_ in sign.sockets[:reds]:
            mask.alpha_composite(lamp,(round((64+x-18.5)*scale),round((40+y-18.5)*scale)))
    return sign.warp(mask,scale).resize((160,160),Image.Resampling.LANCZOS)


def draw_sign(frame, sign, number, reds=0):
    frame.alpha_composite(projected_leds(sign,number,reds),(sign.x-80,sign.y-80))


def draw_crowd(frame, t, since=1.):
    for sec,x,y in CAMERAS:
        age = (24*t-sec)%24
        if age < FLASH and 24*since >= sec:
            mix(frame,flare(False),(x-18,y-18),min(1,age/.07,(FLASH-age)/.29))


def sign_markup(sign, duration, lap, uri, *, static=False):
    parts = [f'<g class="timing-panel" transform="{sign.matrix}">']
    for digit,seg,x,y,w,h in segments():
        initial = int(active(1,digit,seg))
        if static and not initial:
            continue
        parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{GREEN}" opacity="{initial}">')
        if not static:
            states = [int(active(n,digit,seg)) for n in range(1,LAPS+1)]
            changes = [i for i in range(LAPS) if i == 0 or states[i-1]!=states[i]]
            times = lap.encode([i/LAPS for i in changes])
            values = ';'.join(str(states[i]) for i in changes)
            parts.append(f'<animate attributeName="opacity" calcMode="discrete" keyTimes="{times}" '
                         f'values="{values}" begin="{lap.origin(duration):.7f}s" '
                         f'dur="{duration*LAPS:g}s" repeatCount="indefinite"/>')
        parts.append('</rect>')
    if static:
        return ''.join(parts)+'</g>'
    parts.append('<defs>')
    for name, red in [('lamp',True),('camera',False)]:
        parts.append(f'<image id="{name}" width="37" height="37" xlink:href="{uri(flare(red))}"/>')
    parts.append('</defs>')
    for x,y,sec in sign.sockets:
        parts.append(f'<use xlink:href="#lamp" x="{x-18.5}" y="{y-18.5}" opacity="0">'
                     f'<set attributeName="opacity" to="1" begin="{sec:g}s" dur="{LIGHTS-sec:.3f}s"/></use>')
    parts.append('</g>')
    for sec,x,y in CAMERAS:
        start = lap.origin(duration)+sec*duration/24
        parts.append(f'<use xlink:href="#camera" x="{x-18}" y="{y-18}" opacity="0">'
                     f'<animate attributeName="opacity" values="0;1;0;0" '
                     f'keyTimes="0;{.07/24:.7f};{FLASH/24:.7f};1" begin="{start:.7f}s" '
                     f'dur="{duration:g}s" repeatCount="indefinite"/></use>')
    return ''.join(parts)


@lru_cache(maxsize=1)
def streaks():
    rng = Random(111)
    return [(rng.uniform(-62,-26), rng.uniform(-4,12),rng.uniform(7,19),rng.random())
            for _ in range(13)]


def bursts(lap):
    # Two short showers of titanium sparks along the fastest part of the straight.
    return [max(0,1-abs((d-.041)/.036),1-abs((d-.092)/.02)) for d in lap.points]


def skid(frame, x, y, angle, t, intensity):
    if intensity < .01:
        return
    c,s = cos(angle),sin(angle)
    draw = ImageDraw.Draw(frame)
    for dx,dy,w,shift in streaks():
        phase = (t*96 + shift) % 1
        k = intensity*min(1, phase*6, (1-phase)*3)
        if k < .1:
            continue
        x0 = x+c*(dx-26*phase)-s*dy
        y0 = y+s*(dx-26*phase)+c*dy
        draw.line((x0,y0,x0+c*w*k,y0+s*w*k),fill='#ffb245',width=1)
        draw.line((x0+c*w*k*.5,y0+s*w*k*.5,x0+c*w*k,y0+s*w*k),fill='#fff2ae',width=1)


def sparks_markup(lap, duration):
    pieces = [f'<g opacity="0">{lap.opacity(bursts(lap),duration)}<g>{lap.motion(duration)}']
    for dx,dy,w,shift in streaks():
        cycle = f'dur="{duration/96:.6f}s" begin="{-duration/96*shift:.6f}s" repeatCount="indefinite"'
        pieces.append(f'<g><animateTransform attributeName="transform" type="translate" '
                      f'from="0 0" to="-26 0" {cycle}/><animate attributeName="opacity" '
                      f'values="0;1;1;0" keyTimes="0;.17;.67;1" {cycle}/>'
                      f'<path d="M{dx:.1f},{dy:.1f}h{w:.1f}" stroke="#ffb245" stroke-width="1.5"/>'
                      f'<path d="M{dx+w/2:.1f},{dy:.1f}h{w/2:.1f}" stroke="#fff2ae"/></g>')
    return ''.join(pieces)+'</g></g>'
