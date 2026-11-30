"""Projected star quads with a continuous optical core, photosphere and seeded corona."""

NOISE = """
float lattice(vec3 p) {
    p = fract(p*vec3(.1031,.11369,.1273));
    return fract((p.x+p.z)*(p.y+dot(p,p.zxy+19.17)));
}
float cloud(vec3 p) {
    vec3 a=floor(p), t=fract(p);
    t=t*t*(3.-2.*t);
    vec4 l=vec4(lattice(a),lattice(a+vec3(1,0,0)),lattice(a+vec3(0,1,0)),lattice(a+vec3(1,1,0)));
    a.z+=1.;
    vec4 h=vec4(lattice(a),lattice(a+vec3(1,0,0)),lattice(a+vec3(0,1,0)),lattice(a+vec3(1,1,0)));
    vec4 b=mix(l,h,t.z);
    return mix(mix(b.x,b.y,t.x),mix(b.z,b.w,t.x),t.y);
}
"""

VERTEX = """#version 330 core
layout(location=0) in vec3 location;
layout(location=1) in vec3 tint;
layout(location=2) in float diameter;
layout(location=3) in float identity;
uniform mat4 viewProjection;
out VS {vec3 pos; vec3 tint; float radius; float id;} v;
void main() {
    gl_Position=viewProjection*vec4(location,1.);
    v.pos=location; v.tint=tint; v.radius=diameter*.5; v.id=identity;
}
"""

GEOMETRY = """#version 330 core
layout(points) in;
layout(triangle_strip,max_vertices=4) out;
in VS {vec3 pos; vec3 tint; float radius; float id;} v[];
uniform vec2 viewport;
uniform float focalPixels;
uniform int diskPass, anchorIndex;
uniform float anchorPixels;
noperspective out vec2 pixel;
flat out vec3 starPosition, starTint;
flat out float screenRadius, starRadius, identity, visibility, journalMark;
void corner(vec2 signXY, float halfWidth, vec4 anchor) {
    pixel=signXY*halfWidth;
    gl_Position=anchor+vec4(pixel*2./viewport*anchor.w,0.,0.);
    EmitVertex();
}
void main() {
    vec4 c=gl_in[0].gl_Position;
    if(c.w<=0.) return;
    // During active observation, nearby neighbours fade as the chosen surface resolves.
    bool neighbour = anchorIndex>=0 && gl_PrimitiveIDIn!=anchorIndex;
    visibility = neighbour ? 1.-smoothstep(1.8,18.,anchorPixels) : 1.;
    if(visibility<=.001) return;
    float radius=abs(v[0].radius);
    float r=focalPixels*radius/max(c.w,.0001);
    if(diskPass!=0 && r<1.0) return;
    // Expand for perspective at very close range and away from the optical axis.
    float extent=max(4.,r*2.1)*(1.+.4*length(c.xy/c.w));
    journalMark=(v[0].radius<0. && anchorIndex<0) ? smoothstep(.65,1.6,r) : 0.;
    if(journalMark>0.) extent=max(extent,2.*r+4.);
    vec2 margin=extent*2./viewport;
    if(any(greaterThan(abs(c.xy/c.w),1.+margin))) return;
    screenRadius=r; starRadius=radius; identity=v[0].id;
    starPosition=v[0].pos; starTint=v[0].tint;
    corner(vec2(-1,-1),extent,c); corner(vec2(1,-1),extent,c);
    corner(vec2(-1,1),extent,c); corner(vec2(1,1),extent,c); EndPrimitive();
}
"""

FRAGMENT = "#version 330 core\n" + NOISE + """
noperspective in vec2 pixel;
flat in vec3 starPosition, starTint;
flat in float screenRadius, starRadius, identity, visibility, journalMark;
uniform int diskPass, detail;
uniform float seconds;
uniform vec3 eye, radial, rightAxis, upAxis;
uniform vec2 viewport;
uniform float focalPixels;
out vec4 color;
void main(){
    float px=length(pixel);
    float resolve=smoothstep(1.,4.5,screenRadius);
    // Unresolved stars use a compact PSF with a readable minimum optical footprint.
    float sigma=clamp(.87+.18*screenRadius,.87,1.9);
    float psf=.91*exp(-.5*px*px/(sigma*sigma))+.10*exp(-px/1.8);
    if(diskPass==0 && resolve<.001) {
        color=vec4(starTint*psf*(.40+.78*fract(identity))*visibility,1.); return;
    }
    vec2 xy=(gl_FragCoord.xy-viewport*.5)/focalPixels;
    vec3 dir=normalize(-radial+xy.x*rightAxis+xy.y*upAxis);
    vec3 origin=(eye-starPosition)/starRadius;
    float along=-dot(origin,dir);
    vec3 nearPoint=origin+along*dir;
    float r=length(nearPoint);
    float phase=seconds*.065;
    vec3 shift=vec3(identity*.41,identity*.23,identity*.37);
    if(diskPass==0){
        float outer=max(0.,r-1.);
        float halo=exp(-outer*8.)*.14;
        if(screenRadius>9. && r>.92 && r<1.92){
            vec3 n=normalize(nearPoint);
            float streamer=cloud(n*6.+shift+.10*phase);
            float threads=cloud(n*28.+streamer*3.+shift-vec3(0,.19*phase,0));
            halo+=exp(-outer*(16.-10.*streamer))*(.07+.57*pow(threads,2.));
            halo+=.16*exp(-outer*64.);
            // Narrow, local coronal arches; their positions follow the individual star.
            vec3 axis=normalize(vec3(.67,.17,.72));
            float latitude=dot(n,axis);
            float loop=.055+.12*(1.-pow(clamp((latitude-.06)/.24,-1.,1.),2.));
            float arc=exp(-abs(outer-loop)*110.)*exp(-pow((latitude-.06)/.18,4.));
            halo+=.11*arc*smoothstep(.43,.75,streamer);
        }
        float glow=mix(psf,halo*(1.-smoothstep(1.5,1.9,r)),resolve);
        float arc=exp(-2.*abs(px-(screenRadius*1.42+2.)))*smoothstep(.18,.43,pixel.y/max(px,.01));
        color=vec4((starTint*glow+vec3(.57,.72,.78)*arc*journalMark*.68)*visibility,1.); return;
    }
    float aa=max(fwidth(r),.0002);
    if(r>1.+aa || along<=0.) discard;
    float mu=sqrt(max(0.,1.-r*r));
    vec3 n=normalize(nearPoint-dir*mu);
    float surfaceDetail=smoothstep(5.,25.,screenRadius);
    float brightness=.9;
    if(surfaceDetail>0.){
        vec3 p=n+shift;
        float broad=cloud(n*4.7+shift+vec3(0,phase*.08,0));
        float ridge=cloud(n*14.+shift+2.*broad-phase*.10);
        vec3 warp=.037*vec3(ridge,broad,cloud(p*9.+phase*.11));
        vec3 q=(n+warp)*67.+shift+vec3(phase*.38,-phase*.16,0);
        float grain=cloud(q);
        if(detail>0) grain=.70*grain+.30*cloud(q*2.11+ridge);
        if(detail>1) grain=.85*grain+.15*cloud(q*4.03+phase*.21);
        float lanes=smoothstep(.24,.73,grain);
        float pores=(1.-smoothstep(.16,.32,broad+.07*ridge))*.32;
        brightness=mix(.93,.63+.35*lanes+.17*ridge-pores,surfaceDetail);
    }
    float limb=.55+.45*pow(mu,.47);
    vec3 centerTint=mix(starTint,vec3(1.),.17);
    vec3 warmEdge=starTint*vec3(.99,.88,.76);
    vec3 chroma=mix(warmEdge,centerTint,mu);
    chroma*=limb*brightness;
    // Hotter faculae lift toward ivory while cooler lanes retain the stellar tone.
    chroma=mix(chroma,vec3(1.,.98,.92),.19*smoothstep(.84,1.10,brightness)*mu);
    float coverage=visibility*resolve*(1.-smoothstep(1.-aa,1.+aa,r));
    color=vec4(chroma,coverage);
}
"""
