"""Camera and synthetic, immutable vertex data for the Phase A render experiment."""
from array import array
from dataclasses import dataclass, field
from math import cos, exp, log1p, pi, radians, sin, sqrt, tan
from functools import lru_cache
from random import Random
from PySide6.QtGui import QMatrix4x4, QVector3D

FOV = 40.0
SAMPLE_COUNT = 10_000
# Each row is position.xyz, linear tint.rgb and sprite width in world units.
STRIDE = 7
ENV_COUNTS = (440, 1250, 2600)
DUST_COUNTS = (550, 2400, 5900)


@dataclass
class Orbit:
    yaw: float = -.28
    pitch: float = .53
    distance: float = 48.0
    target: QVector3D = field(default_factory=QVector3D)

    def copy(self):
        return Orbit(self.yaw,self.pitch,self.distance,QVector3D(self.target))

    def towards(self, other, fraction):
        turn = (other.yaw-self.yaw+pi)%(2*pi)-pi
        return Orbit(self.yaw+turn*fraction,
                     self.pitch+(other.pitch-self.pitch)*fraction,
                     self.distance*(other.distance/self.distance)**fraction,
                     self.target+(other.target-self.target)*fraction)

    def basis(self):
        radial = QVector3D(cos(self.pitch)*sin(self.yaw), sin(self.pitch), cos(self.pitch)*cos(self.yaw))
        right = QVector3D(cos(self.yaw), 0, -sin(self.yaw))
        return radial, right, QVector3D.crossProduct(radial, right)

    def rotate(self, dx, dy):
        self.yaw = (self.yaw - dx*.007) % (2*pi)
        self.pitch = min(1.55, max(-1.55, self.pitch + dy*.007))

    def pan(self, dx, dy, height):
        _, right, up = self.basis()
        scale = 2*self.distance*tan(radians(FOV/2))/max(1,height)
        self.target += (-dx*right + dy*up)*scale

    def zoom(self, steps, close=False, limits=None):
        lo,hi = limits or (1.35 if close else 5.0,160.)
        self.distance = max(lo, min(hi, self.distance*exp(-.15*max(-12,min(12,steps)))))

    def matrix(self, width, height, fov=FOV):
        radial, _, up = self.basis()
        eye = self.target + radial*self.distance
        view = QMatrix4x4()
        view.lookAt(eye, self.target, up)
        projection = QMatrix4x4()
        projection.perspective(fov, max(1,width)/max(1,height), min(.05,self.distance*.012),
                               max(700.,self.distance*8.))
        return projection*view


@lru_cache(maxsize=1)
def background_vertices():
    vertices = array("f")
    rng = Random(0xDA7A)
    for _ in range(ENV_COUNTS[-1]):
        height = rng.uniform(-1,1)
        angle = rng.uniform(0,2*pi)
        radius = rng.uniform(105,240)
        flat = sqrt(1-height*height)
        power = rng.uniform(.21,.9)
        vertices.extend((radius*flat*cos(angle),radius*height,radius*flat*sin(angle),
                         power*.84,power*.88,power, rng.uniform(.18,.66)))

    return vertices.tobytes()


def sample_volume(count=SAMPLE_COUNT):
    """Independent synthetic benchmark retained for the gate A acceptance tool."""
    vertices = array("f")
    vertices.frombytes(background_vertices())
    rng = Random(0xDA7A)
    def point(dust):
        if rng.random() < .14:
            # A three-dimensional, warm central bulge seen even when the disk is edge-on.
            x,y,z = rng.gauss(0,1.65),rng.gauss(0,.85),rng.gauss(0,1.45)
            r = sqrt(x*x+z*z)
        else:
            r = rng.gammavariate(2.3,3.1)
            while r > 22:
                r = rng.gammavariate(2.3,3.1)
            arm = rng.choices((0,1,2),weights=(.42,.36,.22))[0]
            angle = arm*2*pi/3 + 2.9*log1p(r*.32) + rng.gauss(0,.16+1/(r+3))
            if rng.random() < .23:
                angle = rng.uniform(0,2*pi)
            x,z = r*cos(angle),r*sin(angle)
            y = rng.gauss(0,.20+.62*exp(-r/6)) + .36*sin(angle+.3)*r/17
        t = min(1,r/13)
        if dust:
            blue = rng.random() < .72*t
            color = (.036,.059,.098) if blue else (.090,.056,.035)
            return (x,y,z,*color,rng.uniform(1.,3.25))
        warm = rng.random() < .72-.47*t
        color = (1,.77,.55) if warm else (.67,.81,1)
        intensity = rng.uniform(.25,.78)
        return (x,y,z,*(c*intensity for c in color), .053+.22*(rng.random()**3))
    for _ in range(count): vertices.extend(point(False))
    for _ in range(DUST_COUNTS[-1]): vertices.extend(point(True))
    return vertices.tobytes()
