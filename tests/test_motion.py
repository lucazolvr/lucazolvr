"""Regression coverage for the animated README and its reduced-motion fallback."""
import bisect
import json
import math
import sys
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET

from PIL import Image, ImageChops

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import render_circuit as race
from monoposto import COLUMNS, HEIGHT, VIEWS, WIDTH, cell, paint_car, view_for


class MotionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        data = json.loads((ROOT / 'data/contributions.json').read_text(encoding='utf-8'))
        cls.board, cls.mapping = race.draw_board(data)
        cls.car = paint_car(race.CAR_SCALE)

    def test_no_jump_at_the_start_finish_stripe(self):
        first, last = [race.draw_frame(self.board, self.car, self.mapping, t) for t in (0, 1)]
        self.assertIsNone(ImageChops.difference(first, last).getbbox())
        self.assertNotEqual(first.tobytes(), self.board.tobytes())

    def test_lights_are_local_and_leave_the_calendar_intact(self):
        original = self.board.copy()
        for t in (0, .14, .38, .52, .70, .90):
            still = race.draw_frame(self.board, self.car, self.mapping, t, wake=False)
            moving = race.draw_frame(self.board, self.car, self.mapping, t)
            change = ImageChops.difference(still, moving).getbbox()
            self.assertIsNotNone(change)
            x, y, u, v = change
            self.assertGreater(y, 100)
            self.assertLess(v, race.H - 90)
            # The trailing tiles and the nose reflection have different extents.
            d = race.LAP.distance(t)
            history = (d-race.LAP.distance(t-race.TRAIL/race.LENGTH))%race.LENGTH
            self.assertLess(math.hypot(u-x,v-y),history+3*race.LIGHT_RADIUS)
            cx, cy, _ = race.pose(race.START+d)
            self.assertLess(max(abs(u-cx),abs(x-cx),abs(v-cy),abs(y-cy)),history+65)
        self.assertIsNone(ImageChops.difference(original, self.board).getbbox())

    def test_svg_motions_share_one_closed_path(self):
        svg = race.circuit_markup(self.board, self.car, self.mapping, race.FRAMES)
        root = ET.fromstring(f'<svg xmlns:xlink="http://www.w3.org/1999/xlink">{svg}</svg>')
        path = root.find('.//path[@id="lap"]').get('d')
        self.assertTrue(path.startswith('M0,0L') and path.endswith('Z'))
        motions = root.findall('.//animateMotion')
        self.assertEqual(len(motions), len(race.particles()) + 3)
        self.assertIsNotNone(root.find('.//mask[@id="rails"]'))
        self.assertIsNotNone(root.find('.//g[@mask="url(#rails)"]//animateMotion'))
        # The sparks and reflections follow the tangent. Rotating the sprite would tip its wheels.
        self.assertTrue(all(m.get('rotate') == 'auto' for m in motions[:-1]))
        self.assertEqual(motions[-1].get('rotate'), '0')
        for motion in motions:
            self.assertEqual(motion.get("calcMode"),"linear")
            self.assertEqual(motion.get("keyPoints"),race.LAP.encode(race.LAP.points))
            self.assertEqual(motion.get("keyTimes"),race.LAP.encode(race.LAP.times))
            self.assertEqual(motion.get('dur'), '24s')
            self.assertEqual(motion.find('mpath').get('{http://www.w3.org/1999/xlink}href'), '#lap')
        self.assertIn('prefers-reduced-motion:reduce', svg)
        self.assertIsNotNone(root.find('g[@class="race-still"]/use'))
        self.assertNotIn('kart-', svg)

    def test_svg_and_gif_share_all_projected_headings(self):
        svg = race.circuit_markup(self.board, self.car, self.mapping, race.FRAMES)
        root = ET.fromstring(f'<svg xmlns:xlink="http://www.w3.org/1999/xlink">{svg}</svg>')
        window = root.find('.//clipPath[@id="view-window"]/rect')
        self.assertEqual((int(window.get('width')), int(window.get('height'))), (WIDTH, HEIGHT))
        animation = root.find('.//animateTransform[@calcMode="discrete"]')
        times = [float(t) for t in animation.get('keyTimes').split(';')]
        positions = [tuple(map(int, pair.split())) for pair in animation.get('values').split(';')]
        self.assertEqual(len(times), len(positions))
        self.assertTrue(all(b > a for a, b in zip(times, times[1:])))
        self.assertEqual((times[0], times[-1]), (0, 1))
        self.assertEqual(positions[0], positions[-1])
        sequence = []
        for frame in range(race.FRAMES+1):
            t = frame / race.FRAMES
            view = view_for(race.car_heading(race.START + race.LAP.distance(t)))
            index = bisect.bisect_right(times, t + 1e-8) - 1
            x, y = cell(view)
            self.assertEqual(positions[index], (-x, -y))
            sequence.append(view)
        self.assertEqual(len(set(sequence)), VIEWS)
        self.assertTrue(all((b-a) % VIEWS in (0, 1, VIEWS-1)
                            for a, b in zip(sequence, sequence[1:])))

    def test_front_rear_and_side_are_distinct_views(self):
        sheet, sprites = self.car
        self.assertEqual(sheet.size, (COLUMNS*WIDTH*2, VIEWS//COLUMNS*HEIGHT*2))
        self.assertEqual(len(sprites), VIEWS)
        self.assertEqual(len({image.tobytes() for image in sprites}), VIEWS)

        def footprint(angle):
            alpha = sprites[view_for(angle)].getchannel('A')
            x, y, u, v = alpha.point(lambda a: 255 if a > 180 else 0).getbbox()
            return u-x, v-y

        side = footprint(0)
        for angle in (math.pi/2, -math.pi/2):
            end = footprint(angle)
            self.assertLess(end[0], side[0]*.65)
            self.assertLess(end[1], side[0]*.8)

    def test_rail_reflections_are_local_and_never_repaint_the_track(self):
        mask = race.light_mask()
        for d in (0, 620, 975, 1650, 2250):
            frame = Image.new("RGB", self.board.size)
            race.reflect(frame, d)
            x0,y0,x1,y1 = frame.getbbox()
            self.assertLessEqual(max(x1-x0, y1-y0), 2*(race.LIGHT_RADIUS+34))
            spill = ImageChops.multiply(frame.convert('L'),mask.point(lambda v: 255 if not v else 0))
            self.assertIsNone(spill.getbbox())
            x,y,_ = race.pose(d + race.START)
            self.assertEqual(frame.getpixel((round(x),round(y))), (0,0,0))

    def test_lap_clock_is_invertible_and_braking_precedes_apex(self):
        lap = race.LAP
        self.assertEqual((lap.times[0],lap.times[-1]),(0,1))
        self.assertTrue(all(b>a for a,b in zip(lap.times,lap.times[1:])))
        for k in range(1200):
            t = k/1200
            self.assertAlmostEqual(lap.time(lap.distance(t)),t)
        def span(t):
            return (lap.distance(t)-lap.distance(t-.05))%race.LENGTH
        self.assertGreater(span(.06),1.9*span(.41))
        self.assertGreater(lap.brake(.36),.55)
        self.assertLess(lap.brake(.41),.25)
        self.assertEqual(lap.brake(.04),0)
        self.assertEqual(lap.grid(0),-lap.runway)
        self.assertEqual(lap.grid(1),0)
        self.assertAlmostEqual(2*lap.runway/lap.launch,lap.pace[0]*race.LENGTH)

    def test_launch_counter_and_motion_reduction(self):
        fx = race.fx
        self.assertEqual([fx.red_count(t) for t in (0,.2,.6,1,1.5,2,2.4)],list(range(6))+[0])
        svg = race.circuit_markup(self.board,self.car,self.mapping,race.FRAMES)
        root = ET.fromstring(f'<svg xmlns:xlink="http://www.w3.org/1999/xlink">{svg}</svg>')
        start = race.LAP.origin(24)
        moving = root.find('g[@class="race-moving"]')
        static = root.find('g[@class="race-still"]')
        self.assertFalse(any(e.tag.startswith("animate") or e.tag == "set" for e in static.iter()))
        display = moving.find('g[@class="timing-panel"]')
        for group in (moving,static):
            self.assertEqual(group.find('g[@class="timing-panel"]').get('transform'),race.GANTRY.matrix)
        self.assertEqual(len(display.findall('use/set')),5)
        self.assertTrue(all(abs(float(m.get('begin')[:-1])+float(m.get('dur')[:-1])-2.4)<.001
                            for m in display.findall('use/set')))
        counter = display.findall('rect/animate')
        self.assertEqual(len(counter),14)
        for anim,(digit,segment,*_) in zip(counter,fx.segments()):
            self.assertAlmostEqual(float(anim.get('begin')[:-1]),start)
            self.assertEqual(anim.get('dur'),f'{fx.LAPS*24}s')
            keys = list(map(float,anim.get('keyTimes').split(';')))
            states = list(map(int,anim.get('values').split(';')))
            for n in range(1,fx.LAPS+1):
                state = states[bisect.bisect_right(keys,(n-.5)/fx.LAPS)-1]
                self.assertEqual(state,fx.active(n,digit,segment))
        self.assertEqual(len(set(fx.GLYPHS)),10)
        self.assertEqual(len({tuple(fx.active(n,d,s) for d,s,*_ in fx.segments())
                              for n in range(1,100)}),99)

    def test_gantry_lights_follow_the_display_and_clear_the_road(self):
        g = race.GANTRY
        left, right = g.project(-48,0), g.project(48,0)
        self.assertLess(left[0], right[0])
        self.assertGreater(left[1], right[1])
        for u in (-51,51):
            x,y = g.project(u,22)
            tx,ty,angle = race.pose(race.START,-race.WALL)
            self.assertLess(y,ty+math.tan(angle)*(x-tx))
        for count in range(6):
            frame = self.board.convert("RGBA")
            race.fx.draw_sign(frame,g,1,reds=count)
            for i,(u,v,_) in enumerate(g.sockets):
                xy = tuple(round(k) for k in g.project(u,v))
                self.assertEqual(frame.getpixel(xy)[0] > 200, i < count)
        for number in (1,2,10,88,99):
            leds = race.fx.projected_leds(g,number,0)
            for digit,seg,u,v,w,h in race.fx.segments():
                x,y = g.project(u+w/2,v+h/2)
                pixel = leds.getpixel((int(x-g.x+80),int(y-g.y+80)))
                self.assertEqual(pixel[3] > 100,race.fx.active(number,digit,seg))

    def test_calendar_summary_and_statistical_ties(self):
        days = [dict(date='2026-01-0'+str(i+1),count=n) for i,n in enumerate([5,0,4,5])]
        s = race.summary(dict(total=14,days=days))
        self.assertEqual(s,dict(active=3, best='5 em 04/01/2026',season='2026',total='14',
                                pace='3,50 contrib./dia',streak='2 dias seguidos'))
        for d in days:
            d['count'] = 0
        self.assertEqual(race.summary(dict(total=0,days=days))['best'],'Sem atividade')

    def test_an_incomplete_last_column_has_no_extra_lights(self):
        for days in (364,365,366,371):
            step = race.span(days)
            for start, cells in race.tile_lights(days):
                column = round(((race.LAP.distance(start) - 29 - race.STRIPE/2) % race.LENGTH) / step - .5)
                self.assertIn(column, range(math.ceil(days/3)))
                d = race.column_start(column, step)
                expected = []
                for lane in range(min(3,days - 3*column)):
                    low,high = race.tile_limits(lane)
                    expected.append(race.road_tile(d+1.5, step-3, low+.7, high-.7))
                for vertices,_ in cells:
                    self.assertIn(vertices,expected)


if __name__ == '__main__':
    unittest.main()
