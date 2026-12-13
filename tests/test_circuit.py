import sys
import json
import math
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import render_circuit as circuit


class CircuitTests(unittest.TestCase):
    def test_every_real_day_is_mapped_once_with_unchanged_counts(self):
        data=json.loads((ROOT/'data/contributions.json').read_text(encoding='utf-8'))
        _, mapping=circuit.draw_board(data)
        self.assertEqual(len(mapping),len(data['days']))
        self.assertEqual(sum(day['count'] for day in mapping),data['total'])
        self.assertEqual([{k:d[k] for k in ('date','count','level')} for d in mapping],data['days'])
        self.assertEqual(len({(d['column'],d['lane']) for d in mapping}),len(mapping))

    def test_lap_is_continuous_and_tiles_stay_in_frame(self):
        start=circuit.pose(0)
        end=circuit.pose(circuit.LENGTH-.01)
        self.assertLess(math.dist(start[:2],end[:2]),.02)
        self.assertLess(abs(start[2]-end[2]),.03)
        for distance in range(math.ceil(circuit.LENGTH)):
            for offset in (-47,47):
                x,y,_=circuit.pose(distance,offset)
                self.assertTrue(20<x<circuit.W-20 and 100<y<circuit.H-90)

    def test_every_tile_keeps_its_area_and_clears_the_finish_line(self):
        for count in (350, 364, 365, 366, 371):
            step = circuit.span(count)
            for index in range(count):
                column, lane = divmod(index, 3)
                d = circuit.column_start(column, step)
                relative = (d-circuit.START) % circuit.LENGTH
                self.assertGreaterEqual(relative, circuit.STRIPE/2 - 1e-6)
                self.assertLessEqual(relative + step, circuit.LENGTH - circuit.STRIPE/2 + 1e-6)
                tile = circuit.road_tile(d+.8, step-1.6, *circuit.tile_limits(lane))
                area = sum(x*v-y*u for (x,y),(u,v) in zip(tile,tile[1:]+tile[:1]))/2
                self.assertGreater(area,180)

    def test_pit_straight_and_chicane_do_not_intersect(self):
        # Non-neighbouring sections must clear the track width in ground coordinates.
        samples = range(0, int(circuit.LENGTH), 6)
        ground = [(x,y/circuit.GROUND) for d in samples for x,y,_ in [circuit.pose(d)]]
        for i, a in enumerate(ground):
            for j in range(i+26,len(ground)):
                if circuit.LENGTH - (samples[j] - samples[i]) > 150:
                    self.assertGreater(math.dist(a,ground[j]), 2*circuit.WALL + 2)

    def test_missing_or_duplicate_dates_cannot_become_fake_activity(self):
        data=json.loads((ROOT/'data/contributions.json').read_text(encoding='utf-8'))
        data['days'][5]['date']=data['days'][4]['date']
        with self.assertRaises(ValueError):
            circuit.validate(data)
        with self.assertRaises(ValueError):
            circuit.parse_calendar('<html>Unavailable</html>')


if __name__=='__main__':
    unittest.main()
