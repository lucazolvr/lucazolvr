"""Greyscale architecture around the contribution circuit, drawn in local 3D axes."""
from math import cos, sin, tau
from random import Random

from PIL import Image, ImageChops, ImageDraw, ImageFilter


class Canvas:
    """Draw in the same screen units used by the track and downsample once."""
    def __init__(self, width, height, background, scale=3):
        self.scale = scale
        self.size = width, height
        self.im = Image.new('RGB', (width*scale, height*scale), background)
        self.draw = ImageDraw.Draw(self.im)
        self.lights = []

    def path(self, points):
        return [(round(x*self.scale), round(y*self.scale)) for x, y in points]

    def line(self, points, color, width=.8):
        self.draw.line(self.path(points), fill=color, width=max(1, round(width*self.scale)), joint='curve')

    def face(self, points, fill, edge=None, width=.76):
        points = list(points)
        self.draw.polygon(self.path(points), fill=fill)
        if edge:
            self.line(points + points[:1], edge, width)

    def finish(self):
        image = self.im.resize(self.size, Image.Resampling.LANCZOS)
        # Pools of neutral light behind the floodlights. Only the car casts colour.
        lamps = Image.new('RGB', self.size)
        for x, y in self.lights:
            ImageDraw.Draw(lamps).ellipse((x-7, y-2, x+7, y+2), fill='#a1a4b0')
        for radius in (4, 9):
            image = ImageChops.screen(image, lamps.filter(ImageFilter.GaussianBlur(radius)))
        return image


def axes(x, y, along, across):
    def project(u, v, z=0):
        return x + u*along[0] + v*across[0], y + u*along[1] + v*across[1] - z
    return project


def box(c, p, x, y, z, width, depth, height, edge='#62656d', top='#27292e', front='#16171c'):
    """Cuboid with two visible sides and a rim-lit roof."""
    a, b = x+width, y+depth
    low = [p(x,y,z), p(a,y,z), p(a,b,z), p(x,b,z)]
    high = [(u,v-height) for u,v in low]
    for i in range(4):
        j = (i+1)%4
        if (low[i][1] + low[j][1]) > (low[0][1] + low[2][1]) + .01:
            c.face([low[i], low[j], high[j], high[i]], front if i%2 == 0 else '#111216', edge, .6)
    c.face(high, top, edge, .7)


def spectators(c, p, length, rows, rng, step=7.2):
    # Small, unevenly occupied banks of outlined seats, with clear aisles.
    for row in reversed(range(rows)):
        y, z = row*step, row*3.7
        box(c, p, 0, y, 0, length, step, z+2, edge='#494a53', top='#1a1b20')
        for index in range(int(length/6)):
            if index%9 == 0 or rng.random() < .23:
                continue
            x = index*6 + rng.uniform(.2, 1.5)
            color = rng.choice(('#505158', '#595d65', '#65666e', '#42464e', '#858690'))
            box(c, p, x, y+1, z+2, 2.8, 3, rng.uniform(3.5, 8.5), edge=color, top='#303238')


def grandstand(c, p, length, rng):
    spectators(c, p, length, 6, rng)
    # Cantilever canopy with three bays, ribs and tension rods.
    for i in range(4):
        u = length*i/3
        c.line([p(u,40,24), p(u,40,69), p(u,1,49)], '#74767e', 1.1)
        c.line([p(u,39,24), p(u,10,48)], '#53555e', .8)
    for i in range(3):
        u, v = length*i/3, length*(i+1)/3
        c.face([p(u,0,48), p(v,0,48), p(v,42,54), p(u,42,54)], '#25272b', '#888c92')
        c.line([p(u,0,45),p(v,0,45)], '#676972')
        for j in range(0, 8):
            a = u+(v-u)*j/8
            c.line([p(a,0,48), p(a,42,54)], '#3d4048', .6)
        c.line([p(u,0,48), p((u+v)/2,42,67), p(v,0,48)], '#7d7e85', .75)
    c.line([p(0,0,47), p(length,0,47)], '#a5a7ad', 1.2)
    c.line([p(0,-2,6), p(length,-2,6)], '#777981', .9)


def terrace(c, p, rng):
    # The spectator bank on the near side of the straight, seen from the back.
    for i in range(4):
        start = 32+109*i
        q = lambda u, v, z=0: p(start+u, 84+v, z)
        box(c, q, 0, -3, 0, 100, 65, 6, '#454851')
        for j in range(6):
            y, z = j*9, 7+j*2.9
            box(c, q, 0, y, 0, 100, 9, z, '#4f5057', '#202226')
            for k in range(15):
                if k == 7 or rng.random() < .21:
                    continue
                color = rng.choice(('#565962','#45464a','#787a82','#65666e'))
                box(c, q, 6+k*6, y, z, 3, 3, rng.uniform(4,9), color, '#27292e')
        box(c, q, 0, 54, 0, 100, 5, 24, '#61636b')
        for k in range(10):
            x = k*10
            c.line([q(x,59),q(x,59,33)], '#474951', .68)
            c.line([q(x,59,24), q(x+10,59,9)], '#35373c', .58)
        for z in (6, 24, 33):
            c.line([q(0,59,z),q(100,59,z)], '#6d7079', .78)
        for side in (0, 100):
            c.line([q(side,-2,15), q(side,59,40), q(side,59,0)], '#686c73', 1)
        for x in (0, 100):
            c.line([q(x,-2,15),q(x,21,20),q(x,55,35)], '#94969d',.9)
        c.line([q(0,59,27),q(100,59,27)], '#84868d',1.1)
        c.line([q(0,59,3),q(100,59,3)], '#65686f',.85)
    for d in range(36,452,16):
        c.line([p(d,150),p(d+8,169)], '#30333b', .95)


def race_control(c, x, y):
    """Faceted control tower. The two rows of windows follow the curved cabin."""
    def ring(r,z):
        return [(x+r*cos(tau*i/12), y+.44*r*sin(tau*i/12)-z) for i in range(12)]

    def floor(r0, z0, r1, z1, face, edge):
        low, high = ring(r0,z0), ring(r1,z1)
        for j in range(6):
            c.face([low[j], low[j+1], high[j+1], high[j]], face, edge, .72)
        c.face(high, '#23252b', edge)

    floor(24,0,18,9,'#17181c','#575961')
    floor(18,9,13,46,'#17181c','#575961')
    floor(13,46,30,60,'#1c1e23','#6a6e77')
    floor(30,60,32,64,'#27292e','#8b8e95')
    floor(31,64,36,78,'#15171e','#898b92')
    floor(38,78,38,81,'#3b4047','#afb0b7')
    floor(38,81,16,88,'#26282e','#717680')
    for h in (20, 32, 53, 71):
        radius = {20:16.5,32:15,53:21.5,71:33.5}[h]
        c.line(ring(radius,h)[:7], '#737780', .78)
    c.line([(x,y-88),(x,y-109)], '#a2a4ae', 1.1)
    c.line([(x+6,y-86),(x+6,y-99)], '#80838d', 1)


def pits(c, p):
    # Parallel lane with separate, tapering entry and exit.
    lane = [(6,26),(60,58),(103,73),(370,73),(442,62),(523,29)]
    for width, color in [(27,'#484951'),(25,'#17181c')]:
        c.line([p(u,-v) for u,v in lane], color, width)
    for x in range(94,399,12):
        c.line([p(x,-67),p(x+6,-67)], '#85878c', 1.1)
    for x, v, slope in [(60,58,.45), (394,69,-.14), (431,64,-.25)]:
        c.line([p(x-4,-v+4),p(x+3,-v-3*slope),p(x-4,-v-4)], '#a2a4ac',1.5)

    q = lambda x,y,z=0: p(x,-y,z)
    box(c,q,89,89,0,259,42,32)
    for i in range(10):
        x = 92+25*i
        c.face([q(x,88,1),q(x+22,88,1),q(x+22,88,18),q(x,88,18)], '#090a0e', '#71737c')
        c.line([q(x+2,88,15),q(x+20,88,15)],'#b7bac0',1.2)
        # Shallow recesses and lit lintels distinguish the garage openings.
        c.line([q(x+6,88,2),q(x+6,88,10),q(x+21,88,10)], '#323439',1)
        c.line([q(x+2,88,19),q(x+10,88,19)], '#dde1e9',.8)
        c.line([q(x+3,88,2),q(x+3,88,12),q(x+20,88,12)], '#393b42', .8)
        for k in range(3):
            box(c,q,x+1+k*8,88,22,7,.7,7,'#696b74','#38393e','#23252c')
        c.line([q(x,88),q(x,78),q(x+11,78)], '#797b82',.8)
        if i % 3:
            box(c,q,x+4,80,0,5,5,4,'#63646c')
    for i in range(11):
        u = 89+i*25.9
        c.line([q(u,89,32),q(u,89,44),q(u,130,45)], '#747680',.8)
    # Overhangs and roof air intakes.
    box(c,q,86,84,18,265,8,2,'#898a91')
    box(c,q,85,84,42,267,51,2,'#858892')
    for i in range(10):
        x = 89+26*i
        c.line([q(x,84,44), q(x,135,44)], '#51545d', .72)
        if i not in (2,4,5,8):
            box(c,q,x+6,109,44,14,10,3,'#666972')
    # Forward edge of the pit building and its continuous hospitality windows.
    box(c,q,89,88,31,257,3,11,'#787b83','#3a3d43','#1d1e24')
    for x in range(91,345,7):
        c.line([q(x,87,32),q(x,87,41)], '#5c5f66', .8)
    c.line([q(86,84,42),q(349,84,42)],'#b7bac0',1.25)
    # The same triple slash as the profile signature, stencilled on the roof.
    for x in (196,207,218):
        c.face([q(x,95,44.4),q(x+6,95,44.4),q(x+13,123,44.4),q(x+7,123,44.4)], '#afb1b9')
    for x in range(111,346,30):
        box(c,q,x,51,0,22,7,6,'#585b64')
        c.line([q(x,51,7),q(x+22,51,7)], '#9b9da4')


def lamp(c, x, y, height):
    c.lights.append((x,y-height-1))
    c.line([(x,y),(x,y-height)], '#868891', 1.35)
    c.line([(x-3,y),(x,y-height*.8),(x+2,y)], '#484a52', .84)
    c.face([(x-8,y-height-4),(x+9,y-height-4),(x+8,y-height+2),(x-7,y-height+2)],
           '#363941','#a6a8ad')
    for k in range(5):
        u = x-6+k*3
        c.line([(u,y-height-2),(u+.6,y-height+.3)],'#e0e2e9',1.85)


def scene(c, straight):
    rng = Random(207)
    # Subtle ground grid on the same two axes as the pit wall.
    x0, y0 = straight(0,0)
    u = straight(1,0)
    v = straight(0,1)
    p = axes(x0, y0, (u[0]-x0, u[1]-y0), (v[0]-x0, v[1]-y0))
    for slope, intercept in ((.422, 0),(-.422, 200)):
        for j in range(-480,1050,26):
            b = j+intercept
            a, d = sorted([(116-b)/slope,(670-b)/slope])
            a, d = max(a,12), min(d,988)
            if a<d:
                c.line([(a,a*slope+b),(d,d*slope+b)],'#1e1f23',.57)
    # Access roads, apron markings and low-profile service buildings.
    road = [p(50,-106),p(120,-190),p(250,-191),p(435,-136),p(560,-117)]
    road += [(812,461),(854,425)]
    for width,col in [(20,'#282a30'),(18,'#15161a')]:
        c.line(road,col,width)
    for x in range(391,521,28):
        q = lambda u,v,z=0: p(u,-v,z)
        box(c,q,x,72,0,22,19,11,'#50545d','#24262a')
        c.line([q(x+1,72,8),q(x+20,72,8)],'#535962')
        for k in range(3):
            c.line([q(x+4+k*6,78,11), q(x+4+k*6,87,11)],'#44474c')
    for k in range(5):
        c.line([p(362+k*4,-80),p(369+k*4,-107)], '#4b4d51',1)
    for k in range(5):
        c.line([p(63+k*4,-87),p(70+k*4,-114)], '#4b4d51',1)
    grandstand(c, axes(804,332,(.97,-.22),(-.31,-.68)),153,rng)
    race_control(c,*p(150,-148))
    pits(c,p)
    terrace(c,p,rng)
    for x, y, h in [(355,630,60),(464,661,53),(143,530,50),(963,359,74),(787,353,59),
                    (489,351,53),(202,353,58),(704,533,56),(63,249,62)]:
        lamp(c,x,y,h)


def billboard(c, x, y, slope, names, font):
    """Backlit type on foreshortened trackside hoardings."""

    scale = c.scale
    for n, label in enumerate(names):
        w, h = 80, 22
        a = x + n*(w+2)
        b = y + n*(w+2)*slope
        p = axes(a,b,(1,slope),(-.54,.44))
        for u in (7,w-7):
            c.line([p(u,0,-5),p(u,0,h)], '#747781', 1.4)
        box(c,p,0,-4,0,w,4,h,edge='#767881',top='#3d4049',front='#17181d')
        face = [p(0,0),p(w,0),p(w,0,h),p(0,0,h)]
        c.face(face,'#191a20','#83858c')
        mask = Image.new('L',(w*scale,h*scale))
        d = ImageDraw.Draw(mask)
        if label == 'LO':
            for i in [0,6,12]:
                d.polygon(c.path([(16+i,16),(19+i,16),(25+i,6),(22+i,6)]),fill=255)
        d.text(((w/2+10*(label=='LO'))*scale, h*scale/2), label, 255,
               font=font(14*scale, True), anchor='mm')
        dy = min(0, slope*w)
        mask = mask.transform((w*scale, round((h+abs(slope*w))*scale)), Image.Transform.AFFINE,
                              (1,0,0,-slope,1,dy*scale), Image.Resampling.BICUBIC)
        c.im.paste('#c0c2ca',(round(a*scale),round((b-h+dy)*scale)),mask)


def gantry(c, sign, font):
    """A trussed cantilever with a recessed timing panel in the crossbeam."""
    p = sign.project
    x,y = sign.far
    # A single pit-wall support keeps the racing line clear in this projection.
    top = p(46,16,5)[1]
    n = max(1, round((y-top)/10))
    step = (y-top)/n
    for side in (-1,1):
        c.line([(x+side*4,y),(x+side*4,top)],'#a3a6af',1.4)
    for i in range(n):
        h = y-i*step
        c.line([(x-4,h),(x+4,h-step),(x-4,h-step)],'#767b86',.95)
        c.line([(x-4,h),(x+4,h)],'#777b85',.65)
    c.face([(x-7,y),(x+7,y),(x+6,y-7),(x-6,y-7)],'#343640','#91949f')
    # Underslung triangular gusset ties the tower into the lower spar.
    for t in (3,9):
        c.line([p(-5,22,t),(x+3-t*.45,y-25),p(45,22,t)],'#9096a1',1.4)
    a,b = p(-5,22,3)
    for i in range(1,5):
        u,v = p(-5+i*8,22,3)
        c.line([(u,v),(u,b+(y-25-b)*(u-a)/(x+1.65-a))],'#767b85',.9)
    # Exposed upper flange, end cap and a reinforced channel along the face.
    c.face([p(-51,-22),p(51,-22),p(51,-22,10),p(-51,-22,10)],'#32353c','#a4a9b5',1)
    for i in range(-50,50,10):
        c.line([p(i,-22),p(i+5,-22,10),p(i+10,-22)],'#8c9099',.75)
    c.face([p(-51,-22),p(-51,22),p(-51,22,10),p(-51,-22,10)],'#16171c','#878d99')
    for j in (-22,-8,6):
        c.line([p(-51,j,9),p(-51,j+14),p(-51,j+14,9)],'#7c828c',.7)
    for w,h,col,line in [(51,22,'#272930','#b6bbc4'),(48,19.5,'#0a0b0f','#747884')]:
        c.face([p(-w,-h),p(w,-h),p(w,h),p(-w,h)],col,line,.9)
    c.line([p(-47,5),p(47,5)],'#484d56',.9)
    for j in range(3):
        u = -44+3.6*j
        c.line([p(u,0),p(u+3.8,-13)],'#a6abb7',1.6)
    size = c.scale
    face = Image.new('RGBA',(128*size, 80*size))
    d = ImageDraw.Draw(face)
    d.text((33*size,33*size),'LAP','#f2f3f8',font=font(17*size,True),anchor='lm')
    for dx,dy,_ in sign.sockets:
        u,v = 64+dx,40+dy
        d.ellipse(c.path([(u-5.4,v-5.4),(u+5.4,v+5.4)]),fill='#321f25',outline='#734d53',width=2)
    inset = sign.warp(face, size)
    c.im.paste(inset,((sign.x-80)*size,(sign.y-80)*size),inset)
