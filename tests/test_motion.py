"""Regression coverage for the animated README and its reduced-motion fallback."""
import json
import math
import sys
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET

from PIL import ImageChops

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import render_circuit as race
from monoposto import paint_car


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
        for t in (0, .14, .38, .90):
            still = race.draw_frame(self.board, self.car, self.mapping, t, wake=False)
            moving = race.draw_frame(self.board, self.car, self.mapping, t)
            change = ImageChops.difference(still, moving).getbbox()
            self.assertIsNotNone(change)
            x, y, u, v = change
            self.assertGreater(y, 75)
            self.assertLess(v, 520)
            self.assertLess(math.hypot(u-x, v-y), race.TRAIL + 70)
        self.assertIsNone(ImageChops.difference(original, self.board).getbbox())

    def test_svg_motions_share_one_closed_path(self):
        svg = race.circuit_markup(self.board, self.car, self.mapping, race.FRAMES)
        root = ET.fromstring(f'<svg xmlns:xlink="http://www.w3.org/1999/xlink">{svg}</svg>')
        path = root.find('.//path[@id="lap"]').get('d')
        self.assertTrue(path.startswith('M0,0L') and path.endswith('Z'))
        motions = root.findall('.//animateMotion')
        self.assertEqual(len(motions), len(race.particles()) + 1)
        for motion in motions:
            self.assertEqual(motion.get('rotate'), 'auto')
            self.assertEqual(motion.get('dur'), '24s')
            self.assertEqual(motion.find('mpath').get('{http://www.w3.org/1999/xlink}href'), '#lap')
        self.assertIn('prefers-reduced-motion:reduce', svg)
        self.assertIsNotNone(root.find('use[@class="race-still"]'))
        self.assertNotIn('kart-', svg)

    def test_an_incomplete_last_column_has_no_extra_lights(self):
        for days in (364, 365, 366):
            for start, cells in race.tile_lights(days):
                position = (start + race.START - 29) % race.LENGTH
                column = int(position / race.LENGTH * math.ceil(days / 3))
                for vertices, _ in cells:
                    x, y, angle = race.pose(position)
                    offset = sum((b-y)*math.cos(angle) - (a-x)*math.sin(angle)
                                 for a, b in vertices) / len(vertices)
                    lane = round((offset + 19) / 18)
                    self.assertIn(lane, range(3))
                    self.assertLess(3 * column + lane, days)


if __name__ == '__main__':
    unittest.main()
