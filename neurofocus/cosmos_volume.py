"""Build the packed GPU buffer once per change of archive scope."""
from array import array
from collections import defaultdict
from dataclasses import dataclass
from math import dist, sqrt
from functools import lru_cache
from random import Random
from .cosmos_catalog import seed, shape_sample
from .cosmos_scene import background_vertices


@lru_cache(maxsize=1)
def archive_background():
    data = array("f")
    data.frombytes(background_vertices())
    packed = array("f")
    for index in range(0,len(data),7):
        packed.extend(data[index:index+7])
        packed.append(0.)
    return packed.tobytes()


@dataclass(slots=True)
class Volume:
    payload: bytes
    stars: list
    dust_count: int
    center: tuple
    extent: float
    sectors: dict

    @classmethod
    def build(cls, catalog, tag=None, topic=None, subject_colors=False):
        stars = list(catalog.stars.values()) if tag is None else catalog.by_tag.get(tag,[])
        if topic is not None:
            stars = [star for star in stars if star.topic==topic]
        points = array("f")
        points.frombytes(archive_background())
        palette = {}
        if subject_colors:
            for key,g in catalog.galaxies.items():
                palette[key] = tuple(int(g.color[i:i+2],16)/255 for i in (1,3,5))
        sectors = defaultdict(list)
        for s in stars:
            sectors[tuple(int(coord//3) for coord in s.position)].append(s)
            # The sign carries the journal flag without another vertex attribute.
            diameter = 2*s.radius
            points.extend((*s.position,*palette.get(s.activity.tag,s.color),
                           -diameter if any(s.activity.note) else diameter,s.surface_seed))
        galaxy_ids = catalog.galaxies if tag is None else (tag,)
        dust_count = 0
        for key in galaxy_ids:
            galaxy = catalog.galaxies[key]
            count = len(catalog.by_tag[key])
            rng = Random(seed("dust",key))
            # Diffuse gas has no archive identity. Sparse subjects retain open space.
            grains = min(950,round(11*sqrt(count))) if count>=3 else 0
            for _ in range(grains):
                p = shape_sample(galaxy.form,rng)
                cold = rng.random()<.61
                color = (.062,.099,.145) if cold else (.16,.087,.052)
                points.extend((*galaxy.to_world(p),*color,rng.uniform(.6,1.8),0.))
            dust_count += grains
        if stars:
            bounds = [(min(s.position[i] for s in stars),max(s.position[i] for s in stars)) for i in range(3)]
            center = tuple((lo+hi)/2 for lo,hi in bounds)
            extent = max(dist(center,s.position)+s.radius for s in stars)
        else:
            center,extent = (0.,0.,0.),1.
        return cls(points.tobytes(),stars,dust_count,center,extent,dict(sectors))
