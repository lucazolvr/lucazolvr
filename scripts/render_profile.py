"""Compose the continuous GitHub profile panel using local SVG artwork."""
import re
from html import escape
from pathlib import Path
from xml.etree import ElementTree as ET

from render_formula import scene

ASSETS = Path(__file__).resolve().parents[1] / 'assets'
SVG = 'http://www.w3.org/2000/svg'
ET.register_namespace('', SVG)

STACK_ROWS = (
    ('Linguagens', (
        ('TypeScript', 'typescript'), ('JavaScript', 'javascript'), ('Python', 'python'),
        ('Java', 'java'), ('HTML', 'html5'), ('CSS', 'css3'),
    )),
    ('Frontend, UI e mobile', (
        ('React / Native', 'react'), ('Next.js', 'nextjs'), ('Tailwind CSS', 'tailwindcss'),
        ('Vite', 'vitejs'), ('Three.js', 'threejs'), ('Flutter', 'flutter'),
    )),
    ('Backend e APIs', (
        ('Node.js', 'nodejs'), ('Fastify', 'fastify'), ('Spring Boot', 'spring'),
        ('Django', 'django'), ('NestJS', 'nestjs'), ('Postman', 'postman'), ('GitHub', 'github'),
    )),
    ('Dados e cache', (
        ('PostgreSQL', 'postgresql'), ('MySQL', 'mysql'), ('Redis', 'redis'), ('Prisma', 'prisma'),
    )),
)
CONTACTS = ('portfolio', 'linkedin', 'email', 'instagram')
BACKGROUND = '#101012'


def scope_icon_ids(icon, filename):
    # Separate logos often use identical gradient IDs such as "a" and "b".
    for element in icon.iter():
        for key, value in element.attrib.items():
            if key == 'id':
                element.set(key, f'{filename}-{value}')
            elif key.rsplit('}', 1)[-1] == 'href' and value.startswith('#'):
                element.set(key, f'#{filename}-{value[1:]}')
            elif 'url(#' in value:
                element.set(key, re.sub(r'url\(#([^)]+)\)', rf'url(#{filename}-\1)', value))


def stack_row(label, entries, y, *, compact=False):
    items = [f'<path d="M44 {y-52}H956" stroke="#313135"/>',
             f'<text x="44" y="{y+4}" fill="#f2f2f2" font-size="20">{escape(label)}</text>']
    if compact:
        items = [f'<path d="M28 {y-91}H552" stroke="#343438"/>',
                 f'<text x="28" y="{y-51}" font-size="24" fill="#f2f2f2">{escape(label)}</text>']
    for index, (name, filename) in enumerate(entries):
        x, line = 302 + 102 * index, y
        if compact:
            cols = 3 if len(entries) == 6 else 4
            x = round(22 + (index % cols + .5) * 536 / cols)
            line += index // cols * 92
        source = ET.parse(ASSETS / 'stack' / f'{filename}.svg').getroot()
        icon = source.find(f'{{{SVG}}}svg')
        if icon is None:
            icon = source
        scope_icon_ids(icon, filename)
        icon.attrib.update(x=str(x - 19), y=str(line - 26 if compact else line - 32), width='38', height='38')
        if filename == 'nextjs':
            icon.find(f'{{{SVG}}}circle').attrib.update(fill='#050506', stroke='#888a8c')
        if filename in {'django', 'threejs', 'prisma', 'fastify', 'mysql'}:
            for part in icon.iter():
                if part.get('fill') != 'none' and (part is icon or 'fill' in part.attrib):
                    part.set('fill', '#e2e4e9')
        items.append(ET.tostring(icon, encoding='unicode'))
        items.append(f'<text x="{x}" y="{line+(41 if compact else 30)}" font-size="{19 if compact else 15}" fill="#caccd2" '
                     f'text-anchor="middle">{escape(name)}</text>')
    return '\n'.join(items)


def panel(width, height, label, artwork):
    return f"""<svg xmlns="{SVG}" xmlns:xlink="http://www.w3.org/1999/xlink" width="{width}" height="{height}"
  viewBox="0 0 {width} {height}" role="img" aria-label="{escape(label)}">
<title>{escape(label)}</title>
<rect width="{width}" height="{height}" fill="{BACKGROUND}"/>
<g font-family="Arial, Helvetica, sans-serif" fill="#f6f6f6">
{artwork}
</g>
</svg>"""


def contact(name, *, compact=False):
    source = ET.parse(ASSETS / f'contact-{name}.svg').getroot()
    icon = source.find(f'{{{SVG}}}svg')
    icon.attrib.update(x='27', y='22', width='24', height='24', stroke='#ddff54')
    label = source.findtext(f'{{{SVG}}}title')
    if compact:
        icon.attrib.update(x='55', y='16', width='35', height='35')
        return panel(145, 100, label, f"""
<rect x="5" y="4" width="135" height="92" rx="10" fill="#19191b" stroke="#404044"/>
{ET.tostring(icon, encoding='unicode')}
<text x="72.5" y="78" text-anchor="middle" font-size="20" font-weight="bold">{label}</text>
""")
    return panel(250, 68, label, f"""
<rect x="9" y="4" width="232" height="60" rx="9" fill="#19191b" stroke="#404044"/>
{ET.tostring(icon, encoding='unicode')}
<text x="65" y="41" font-size="21" font-weight="bold">{label}</text>
<path d="M209 41l13-13m-12 0h12v12" stroke="#aeafb5" stroke-width="1.8" fill="none"/>
""")


def profile_svgs():
    identity = """<g>
  <path d="M0 22L12 0H21L13 15H23L19 22ZM26 22L22 18L30 3L36 0H50L54 4L46 19L40 22ZM32 15H39L43 7H36Z" fill-rule="evenodd"/>
  <circle cx="54" cy="19" r="3.6" fill="#d4ff45"/>
  <text x="71" y="19" font-size="23" font-weight="bold" letter-spacing="-.8">@lucazolvr</text>
</g>"""
    artwork = scene()
    intro = f"""{artwork}
<g transform="translate(44 41)">{identity}</g>
<g font-size="82" letter-spacing="-3.8" font-weight="bold">
  <text x="40" y="167">Lucas de</text>
  <text x="40" y="243">Oliveira<tspan dx="3" fill="#d4ff45">.</tspan></text>
</g>
<text x="44" y="300" font-size="25" letter-spacing="-.7" fill="#defd71">Desenvolvedor web e mobile</text>
<text x="44" y="351" font-size="20" fill="#c2c2c8">
  Construo interfaces, aplicativos e integrações
  <tspan x="44" dy="28">com atenção à experiência de quem usa.</tspan>
</text>"""
    yield 'profile-intro.svg', panel(1000, 421, 'Lucas de Oliveira, desenvolvedor web e mobile', intro)

    mobile = f"""
<defs><clipPath id="track-window"><rect y="116" width="580" height="360"/></clipPath></defs>
<g clip-path="url(#track-window)">
<g transform="translate(0 116) scale(.918) translate(-340 -6)">
  {artwork}
  <defs>
    <linearGradient id="shade" x2="0" y2="1">
      <stop stop-color="{BACKGROUND}"/><stop offset=".18" stop-color="{BACKGROUND}" stop-opacity="0"/>
      <stop offset=".83" stop-color="{BACKGROUND}" stop-opacity="0"/><stop offset="1" stop-color="{BACKGROUND}"/>
    </linearGradient>
  </defs>
  <rect x="340" y="6" width="632" height="392" fill="url(#shade)"/>
</g></g>
<g transform="translate(28 28)">{identity}</g>
<text x="25" y="118" font-size="59" letter-spacing="-2.7" font-weight="bold">Lucas de Oliveira<tspan dx="2" fill="#d4ff45">.</tspan></text>
<text x="28" y="506" font-size="31" letter-spacing="-.8" fill="#defd71">Desenvolvedor web e mobile</text>
<text x="28" y="555" font-size="24" fill="#c2c2c8">
  Construo interfaces, aplicativos e integrações
  <tspan x="28" dy="33">com atenção à experiência de quem usa.</tspan>
</text>"""
    yield 'profile-intro-mobile.svg', panel(580, 625, 'Lucas de Oliveira, desenvolvedor web e mobile', mobile)
    for name in CONTACTS:
        yield f'profile-contact-{name}.svg', contact(name)
        yield f'profile-contact-{name}-mobile.svg', contact(name, compact=True)

    stack = '\n'.join(stack_row(label, entries, 159 + index * 106)
                      for index, (label, entries) in enumerate(STACK_ROWS))
    heading = '<text x="43" y="78" font-size="34" letter-spacing="-1.2" font-weight="bold">Tecnologias</text>'
    yield 'profile-stack.svg', panel(1000, 533, 'Tecnologias',
                                    heading + stack + '<path d="M44 531H956" stroke="#343438"/>')

    rows = ['<text x="28" y="73" font-size="38" letter-spacing="-1" font-weight="bold">Tecnologias</text>']
    y = 196
    for label, entries in STACK_ROWS:
        rows.append(stack_row(label, entries, y, compact=True))
        y += 257 if len(entries) > 4 else 165
    rows.append(f'<path d="M28 {y-91}H552" stroke="#343438"/>')
    yield 'profile-stack-mobile.svg', panel(580, y-90, 'Tecnologias', '\n'.join(rows))

    # The calendar is linked separately. This panel only signs off the profile.
    quote = 'O importante é o que se faz, não o que se diz.'
    footer = f"""
<defs>
  <linearGradient id="finish" x2="0" y2="1">
    <stop stop-color="#0d0e20"/><stop offset="1" stop-color="{BACKGROUND}"/>
  </linearGradient>
  <linearGradient id="flag">
    <stop stop-color="#d4ff45"/><stop offset=".5" stop-color="#ffb438"/><stop offset="1" stop-color="#f340ef"/>
  </linearGradient>
</defs>
<rect width="1000" height="125" fill="url(#finish)"/>
<path d="M38 10H962" stroke="#343438"/>
<text x="38" y="77" font-size="28" letter-spacing="-.55" fill="#ededf2">{quote}</text>
<path d="M886 78l17-30h13l-17 30zm23 0 17-30h13l-17 30zm23 0 17-30h13l-17 30z" fill="url(#flag)"/>
"""
    yield 'profile-content.svg', panel(1000, 125, quote, footer)
