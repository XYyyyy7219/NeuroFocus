"""Screen-space candidate cells backed by stable world-space sectors."""
from collections import defaultdict
from math import hypot, radians, tan


class StarPicker:
    cell = 24

    def __init__(self,view):
        orbit,fov = view.camera()
        self.width,self.height = max(1,view.width()),max(1,view.height())
        self.radial,self.right,self.up = (v.toTuple() for v in orbit.basis())
        self.center = orbit.target.toTuple()
        self.distance = orbit.distance
        self.focal = self.height/(2*tan(radians(fov/2)))
        self.near,self.far = min(.05,orbit.distance*.012),max(700.,orbit.distance*8)
        self.cells = defaultdict(list)
        self.large = []
        self.projected = {}
        if view.anchor is not None:
            self.large.append((view.anchor,))
            return
        # A cube of side three and the largest archive star fit inside this sphere.
        radius = 3**.5*1.5+.03
        for sector,members in view.volume.sectors.items():
            center = tuple((v+.5)*3 for v in sector)
            x,y,depth = self.axes(center)
            if depth+radius<self.near or depth-radius>self.far:
                continue
            if depth<=radius+self.near:
                self.large.append(members)
                continue
            scale = self.focal/depth
            px,py = self.width/2+x*scale,self.height/2-y*scale
            margin = self.focal*radius/(depth-radius)*(1+max(abs(x),abs(y))/depth)+6
            left,right = max(0,px-margin),min(self.width,px+margin)
            top,bottom = max(0,py-margin),min(self.height,py+margin)
            if right<left or bottom<top:
                continue
            if (right-left)*(bottom-top)>self.cell**2*60:
                self.large.append(members)
                continue
            for col in range(int(left//self.cell),int(right//self.cell)+1):
                for row in range(int(top//self.cell),int(bottom//self.cell)+1):
                    self.cells[col,row].append(members)

    def axes(self,pos):
        x,y,z = (p-c for p,c in zip(pos,self.center))
        def dot(a): return x*a[0]+y*a[1]+z*a[2]
        return dot(self.right),dot(self.up),self.distance-dot(self.radial)

    def hits(self,members):
        key = id(members)
        if key not in self.projected:
            result = []
            for star in members:
                x,y,depth = self.axes(star.position)
                if self.near<depth<self.far:
                    scale = self.focal/depth
                    result.append((self.width/2+x*scale,self.height/2-y*scale,
                                   max(5.,scale*star.radius),depth,star))
            self.projected[key] = result
        return self.projected[key]

    def at(self,pos):
        px,py = pos.x(),pos.y()
        candidates = self.cells.get((int(px//self.cell),int(py//self.cell)),())
        best = None
        for groups in (candidates,self.large):
            for members in groups:
                for x,y,r,depth,star in self.hits(members):
                    if abs(px-x)>r or abs(py-y)>r:
                        continue
                    distance = hypot(px-x,py-y)
                    if distance<=r:
                        rank = (0,depth,distance) if r>5 else (1,distance,depth)
                        if best is None or rank<best[0]:
                            best = (rank,star)
        return best[1] if best else None
