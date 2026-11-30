"""Pure projection of the existing activity ledger into stable three-dimensional positions."""
from collections import defaultdict
from dataclasses import dataclass
from hashlib import blake2b
from math import cos, exp, log1p, pi, sin, sqrt
from random import Random
from unicodedata import normalize

from .history import Activity

FORMS = ("螺旋星系", "棒旋星系", "椭圆星系", "不规则星系", "球状星团", "星云状星系")
GOLDEN_ANGLE = pi * (3 - sqrt(5))
STELLAR_COLORS = ((.76,.84,1.), (.86,.91,1.), (1.,.96,.84), (1.,.84,.62), (1.,.68,.46))


def seed(*parts):
    # Length prefixes disambiguate arbitrary topic text and preserve tuple boundaries.
    digest = blake2b(digest_size=8, person=b"NF-space-v1")
    for part in parts:
        data = str(part).encode("utf-8")
        digest.update(len(data).to_bytes(4,"big"))
        digest.update(data)
    return int.from_bytes(digest.digest(),"big")


@dataclass(frozen=True, slots=True)
class Galaxy:
    tag_id: int
    name: str
    color: str
    archived: bool
    form: int
    center: tuple
    tilt: float
    angle: float

    @classmethod
    def from_tag(cls, tag):
        # Only the persistent tag key participates in the pose. No sibling rank or count.
        rng = Random(seed("galaxy",tag.id))
        theta = tag.id*GOLDEN_ANGLE
        radius = 18*sqrt(tag.id)
        return cls(tag.id,tag.name,tag.color,bool(tag.archived),(tag.id-1)%len(FORMS),
                   (radius*cos(theta),rng.uniform(-4,4),radius*sin(theta)),
                   rng.uniform(-.6,.6),rng.uniform(0,2*pi))

    def to_world(self, local):
        x,y,z = local
        y,z = y*cos(self.tilt)-z*sin(self.tilt), y*sin(self.tilt)+z*cos(self.tilt)
        return (self.center[0]+x*cos(self.angle)-z*sin(self.angle),
                self.center[1]+y, self.center[2]+x*sin(self.angle)+z*cos(self.angle))


def shape_sample(form, rng):
    """A sample from one of six bounded local distributions, in world length units."""
    u = rng.random()
    theta = rng.random()*2*pi
    noise = lambda: max(-2.8,min(2.8,rng.gauss(0,1)))
    if form in (0,1):
        if form == 1 and u < .32:
            return (rng.uniform(-3.,3.),.27*noise(),.42*noise())
        r = 7.2*rng.betavariate(1.55,2.05)
        arms = 3 if form == 0 else 2
        # Two opposing arms begin at the ends of the central bar.
        theta = (rng.randrange(arms)*2*pi/arms + 2.4*log1p(r*.57) + noise()*.16
                 if form==0 else rng.randrange(2)*pi + .76*max(0,r-2.3) + noise()*.12)
        return (r*cos(theta), (.18+.34*exp(-r/2))*noise(), r*sin(theta))
    if form in (2,4):
        r = 6.6*rng.betavariate(1.6,2.45)
        h = rng.uniform(-1,1)
        radial = r*sqrt(1-h*h)
        return (radial*cos(theta),r*h*(.47 if form==2 else 1.),radial*sin(theta)*(.64 if form==2 else 1.))
    if form == 3:
        x,y,z = rng.choice(((-2.8,-.8,.6),(1.2,.7,-1.6),(3.,.15,.9),(-.4,.7,1.4)))
        return (x+1.15*noise(),y+.8*noise(),z+.99*noise())
    t = rng.uniform(-1,1)
    w = .45+.75*(1-abs(t))
    return (6.1*t,1.15*sin(4.1*t)+w*.67*noise(),2.1*sin(3.5*t+.4)+w*noise())


@dataclass(frozen=True, slots=True)
class LearningStar:
    key: tuple
    topic: str
    position: tuple
    radius: float
    color: tuple
    surface_seed: float
    activity: Activity


@dataclass(slots=True)
class Catalog:
    galaxies: dict
    stars: dict
    by_tag: dict
    topics: dict

    def for_activities(self,rows):
        """Reuse the full archive's coordinates and surface seeds during date playback."""
        stars = {}
        by_tag = defaultdict(list)
        topics = {}
        for a in rows:
            star = self.stars.get(a.key)
            if star is None:
                continue
            stars[a.key] = star
            by_tag[a.tag].append(star)
            if star.topic:
                key = (a.tag,star.topic)
                topics[key] = self.topics[key]
        galaxies = {tag:self.galaxies[tag] for tag in by_tag}
        return Catalog(galaxies,stars,dict(by_tag),topics)

    @classmethod
    def project(cls, activities, tags):
        galaxies, stars, anchors = {}, {}, {}
        by_tag = defaultdict(list)
        for activity in activities:
            if activity.ms <= 0:
                continue
            tag = activity.tag
            if tag not in galaxies:
                galaxies[tag] = Galaxy.from_tag(tags[tag])
            galaxy = galaxies[tag]
            topic = normalize("NFC",activity.note[0].strip())
            rng = Random(seed("star",*activity.key))
            local = shape_sample(galaxy.form,rng)
            if topic:
                topic_key = (tag,topic)
                if topic_key not in anchors:
                    anchors[topic_key] = shape_sample(galaxy.form,Random(seed("topic",tag,topic)))
                anchor = anchors[topic_key]
                local = tuple(a+.23*d for a,d in zip(anchor,local))
            star = LearningStar(activity.key,topic,galaxy.to_world(local),
                                .009+.019*rng.random()**1.7,rng.choice(STELLAR_COLORS),
                                rng.random()*100.,activity)
            stars[star.key] = star
            by_tag[tag].append(star)
        topics = {key:galaxies[key[0]].to_world(p) for key,p in anchors.items()}
        return cls(galaxies,stars,dict(by_tag),topics)
