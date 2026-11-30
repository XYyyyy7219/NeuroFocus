"""Original GLSL for the offline render study; no external assets or shader includes."""

POINT_VERTEX = """#version 330 core
layout(location = 0) in vec3 location;
layout(location = 1) in vec3 tint;
layout(location = 2) in float diameter;
uniform mat4 viewProjection;
uniform float focalPixels;
out vec3 flux;
void main() {
    gl_Position = viewProjection * vec4(location, 1.);
    float projected = focalPixels * diameter / max(gl_Position.w, .05);
    gl_PointSize = clamp(projected * 2.2, 1.7, 96.);
    flux = tint * min(1., max(.20, projected));
}
"""

POINT_FRAGMENT = """#version 330 core
in vec3 flux;
uniform int dust;
out vec4 color;
void main() {
    vec2 delta = 2.*gl_PointCoord - 1.;
    float rr = dot(delta, delta);
    if (rr >= 1.) discard;
    float weight = dust != 0 ? .25*exp(-4.*rr)*(1.-rr)
                             : (exp(-12.*rr)+.22*exp(-3.*rr))*(1.-rr);
    color = vec4(flux * weight * (dust != 0 ? .83 : .72), 1.);
}
"""

SCREEN_VERTEX = """#version 330 core
out vec2 plane;
void main() {
    plane = vec2((gl_VertexID == 1) ? 3. : -1., (gl_VertexID == 2) ? 3. : -1.);
    gl_Position = vec4(plane, 0., 1.);
}
"""

RAYS = """
in vec2 plane;
uniform vec3 radial, rightAxis, upAxis, eye;
uniform float aspect, slope;
out vec4 color;
vec3 rayDirection() {
    return normalize(-radial + slope*(rightAxis*plane.x*aspect + upAxis*plane.y));
}
"""

SKY_FRAGMENT = "#version 330 core\n" + RAYS + """
void main() {
    vec3 d = rayDirection();
    float lane = d.y + .25*d.x + .13*sin(d.z*7.+d.x*5.);
    float band = exp(-14.*abs(lane))*(.5+.5*sin(d.x*13.+2.*sin(d.y*6.)));
    vec3 sky = vec3(.012,.022,.048) + vec3(.026,.024,.038)*band;
    color = vec4(sky,1.);
}
"""

from .cosmos_stellar_gl import NOISE

ARCHIVE_SKY = "#version 330 core\n" + RAYS + NOISE + """
uniform float cloudSeconds;
void main(){
    vec3 d=rayDirection();
    vec3 p=d*4.8+vec3(9.,4.,17.)+vec3(.006,-.003,.002)*cloudSeconds;
    float flow=cloud(p)+.42*cloud(2.3*p)+.15*cloud(5.1*p);
    float band=d.y+.46*d.x+.18*sin(3.*d.z)+.53;
    float veil=exp(-band*band*11.)*smoothstep(.39,1.06,flow);
    float dark=exp(-abs(band+.087*sin(8.*d.x+flow*1.9))*10.);
    float filaments=.60*cloud(p*6.+3.*flow)+.28*cloud(p*13.+3.*flow)+.12*cloud(p*31.+flow);
    vec3 gas=mix(vec3(.10,.14,.20),vec3(.19,.12,.089),smoothstep(.55,.94,cloud(p*.76)));
    vec3 sky=vec3(.013,.021,.037)+gas*veil*(.19+.63*filaments)*(1.-.79*dark);
    color=vec4(sky,1.);
}
"""

SURFACE_FRAGMENT = "#version 330 core\n" + RAYS + """
uniform int detail;
float hash3(vec3 v) {
    v = fract(v * vec3(.1091,.1237,.1539));
    v += dot(v, v.yzx + 21.37);
    return fract((v.x+v.z)*v.y);
}
float field(vec3 p) {
    vec3 cell = floor(p);
    vec3 w = fract(p);
    w = w*w*(3.-2.*w);
    vec4 nearSide = vec4(hash3(cell), hash3(cell+vec3(1,0,0)),
                         hash3(cell+vec3(0,1,0)), hash3(cell+vec3(1,1,0)));
    cell.z += 1.;
    vec4 farSide = vec4(hash3(cell), hash3(cell+vec3(1,0,0)),
                        hash3(cell+vec3(0,1,0)), hash3(cell+vec3(1,1,0)));
    vec4 layer = mix(nearSide,farSide,w.z);
    return mix(mix(layer.x,layer.y,w.x),mix(layer.z,layer.w,w.x),w.y);
}
void main() {
    vec3 dir = rayDirection();
    float closest = -dot(eye,dir);
    if (closest <= 0.) discard;
    vec3 tangent = eye + closest*dir;
    float r = length(tangent);
    if (r>1.68) discard;
    if (r>=1.) {
        float gap = r-1.;
        vec3 at = normalize(tangent);
        float plumes = field(at*9.)*.68+field(at*33.)*.32;
        float corona = exp(-gap*(18.-10.*plumes))*(.08+.45*plumes*plumes);
        corona += .26*exp(-gap*72.);
        float a = corona*(1.-smoothstep(.30,.68,gap));
        color=vec4(1.,.47,.19,a);
        return;
    }
    vec3 normal = normalize(tangent - dir*sqrt(max(0.,1.-r*r)));
    float mu = max(0.,dot(normal,-dir));
    float broad = field(normal*5.+2.);
    vec3 warped = normal + .031*vec3(field(normal*13.),field(normal*12.+7.),broad);
    float fine = field(warped*63.);
    if (detail>0) fine = .64*fine+.36*field(warped*127.+fine);
    if (detail>1) fine = .80*fine+.20*field(warped*228.);
    float granules = smoothstep(.22,.79,fine);
    float spots = 1.-smoothstep(.15,.33,broad+.09*field(normal*30.));
    float heat = clamp(.17+.56*granules+.33*broad-.46*spots,0.,1.);
    vec3 chroma = mix(vec3(.67,.21,.075),vec3(1.,.85,.59),heat);
    chroma *= .55+.45*pow(mu,.45);
    color = vec4(chroma,1.);
}
"""
