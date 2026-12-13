"""Distance, elapsed time and energy loss for one flying lap, shared by SVG and GIF."""
from bisect import bisect_right
from math import atan2, cos, sin, sqrt

LIGHTS = 2.4
RED_TIMES = (.14, .51, .88, 1.25, 1.62)
LAPS = 99
SAMPLES = 200


def sample(keys, values, t):
    i = max(0, min(len(keys)-2, bisect_right(keys, t)-1))
    f = (t-keys[i]) / (keys[i+1]-keys[i])
    return values[i] + f*(values[i+1]-values[i])


def smooth(values, n):
    weights = [n+1-abs(j) for j in range(-n,n+1)]
    return [sum(values[(i+j-n)%len(values)]*w for j,w in enumerate(weights))/sum(weights)
            for i in range(len(values))]


class Lap:
    """Solve a cyclic speed envelope, then normalize the integrated time to one lap."""
    def __init__(self, length, angle):
        self.length = length
        n = SAMPLES
        ds = length/n
        self.points = [i/n for i in range(n+1)]
        limits = []
        for i in range(n):
            delta = angle(i*ds+29) - angle(i*ds-29)
            curvature = abs(atan2(sin(delta), cos(delta))) / 58
            limits.append(min(175, sqrt(84/max(curvature, .0001))))
        # v² = u² + 2as. Plan braking backwards from each apex, then limit
        # acceleration forwards. Run twice to propagate through the timing line.
        for _ in range(2):
            for i in reversed(range(n)):
                limits[i] = min(limits[i], sqrt(limits[(i+1)%n]**2 + 2*95*ds))
            for i in range(n):
                limits[i] = min(limits[i], sqrt(limits[i-1]**2 + 2*42*ds))
        v = smooth(limits, 3)
        elapsed = [0.]
        for i in range(n):
            elapsed.append(elapsed[-1]+2*ds/(v[i]+v[(i+1)%n]))
        self.times = [t/elapsed[-1] for t in elapsed]
        self.pace = [speed*elapsed[-1]/length for speed in v+[v[0]]]
        # The near-side discs stay hot briefly after the pedal is released.
        heat = [max(0,min(1,((v[i-1]**2-v[i]**2)/(2*ds)-20)/65)) for i in range(n)]
        for i in range(2*n):
            j = i%n
            heat[j] = max(heat[j], .68*heat[j-1])
        heat = [h if h >= .005 else 0. for h in smooth(heat, 1)]
        self.heat = heat+[heat[0]]
        self.runway = 94.
        self.launch = 2*self.runway/(self.pace[0]*length)
        self.keys = 'keyPoints="' + self.encode(self.points) + '" keyTimes="' + self.encode(self.times) + '"'

    @staticmethod
    def encode(values):
        return ';'.join(f'{v:.7f}'.rstrip('0').rstrip('.') for v in values)

    def distance(self, t):
        return self.length*sample(self.times, self.points, t%1)

    def time(self, distance):
        return sample(self.points, self.times, (distance%self.length)/self.length)

    def brake(self, t):
        return sample(self.times, self.heat, t%1)

    def grid(self, f):
        return self.runway*(min(1,max(0,f))**2-1)

    def origin(self, duration):
        return LIGHTS + self.launch*duration

    def motion(self, duration, rotate='auto', offset=0):
        begin = self.origin(duration) + offset*duration
        return (f'<animateMotion rotate="{rotate}" calcMode="linear" {self.keys} '
                f'begin="{begin:.7f}s" dur="{duration:g}s" repeatCount="indefinite">'
                f'<mpath xlink:href="#lap"/></animateMotion>')

    def opacity(self, values, duration):
        return (f'<animate attributeName="opacity" calcMode="linear" '
                f'keyTimes="{self.encode(self.times)}" values="{self.encode(values)}" '
                f'begin="{self.origin(duration):.7f}s" dur="{duration:g}s" repeatCount="indefinite"/>')
