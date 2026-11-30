"""Pick only archive stars in logical viewport coordinates. Build once per camera pose."""
from collections import defaultdict
from math import hypot, radians, tan
from .cosmos_scene import FOV


class StarPicker:
    cell = 24

    def __init__(self,view):
        self.cells = defaultdict(list)
        self.large = []
        orbit = view.orbit
        width,height = max(1,view.width()),max(1,view.height())
        radial,right,up = (v.toTuple() for v in orbit.basis())
        cx,cy,cz = orbit.target.toTuple()
        focal = height/(2*tan(radians(FOV/2)))
        near,far = min(.05,orbit.distance*.012),max(700.,orbit.distance*8)
        candidates = (view.anchor,) if view.anchor is not None else view.volume.stars
        for star in candidates:
            x,y,z = star.position
            x,y,z = x-cx,y-cy,z-cz
            depth = orbit.distance-(x*radial[0]+y*radial[1]+z*radial[2])
            if not near < depth < far:
                continue
            scale = focal/depth
            px = width/2+scale*(x*right[0]+y*right[1]+z*right[2])
            py = height/2-scale*(x*up[0]+y*up[1]+z*up[2])
            radius = max(5.,scale*star.radius)
            if px+radius<0 or py+radius<0 or px-radius>width or py-radius>height:
                continue
            hit = (px,py,radius,depth,star)
            if radius>self.cell:
                self.large.append(hit)
                continue
            for col in range(int((px-radius)//self.cell),int((px+radius)//self.cell)+1):
                for row in range(int((py-radius)//self.cell),int((py+radius)//self.cell)+1):
                    self.cells[col,row].append(hit)

    def at(self,pos):
        bucket = self.cells.get((int(pos.x()//self.cell),int(pos.y()//self.cell)),())
        best = None
        for hits in (bucket,self.large):
            for x,y,r,depth,star in hits:
                distance = hypot(pos.x()-x,pos.y()-y)
                if distance>r:
                    continue
                # Visible disks occlude farther stars; tiny point sources favor the nearest pixel.
                rank = (0,depth,distance) if r>5 else (1,distance,depth)
                if best is None or rank<best[0]:
                    best = (rank,star)
        return best[1] if best else None
