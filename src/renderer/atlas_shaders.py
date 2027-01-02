"""OpenGL 3.3 shaders. The bottom framebuffer row is the top of the movie."""
FULL = """#version 330
void main(){
    gl_Position=vec4(gl_VertexID==1?3.:-1., gl_VertexID==2?3.:-1.,0.,1.);
}
"""

CAMERA = """
uniform vec2 size;
uniform vec4 camera; // x, y, zoom, focal
uniform vec4 basis;  // cos yaw, sin yaw, cos tilt, sin tilt
vec2 center(){ return size*vec2(.5,size.y>size.x?.475:.495); }
"""

GRID = "#version 330\n" + CAMERA + """
uniform vec2 outputSize;
uniform vec3 innerColor, outerColor, minorColor, majorColor, lamp;
uniform bool grid;
out vec4 color;
vec3 octave(vec3 col, vec2 world, float stepSize, float alpha) {
    vec2 p=world/stepSize, k=floor(p+.5);
    vec2 base=floor(camera.xy/stepSize);
    vec2 grad=sqrt(dFdx(p)*dFdx(p)+dFdy(p)*dFdy(p));
    vec2 dist=abs(p-k)/max(grad,vec2(1e-7));
    if(any(greaterThan(abs(p-base),vec2(54.)))) return col;
    vec2 major=1.-step(vec2(.5),mod(k,4.));
    vec2 width=mix(vec2(.9),vec2(1.35),major)*outputSize.x/size.x;
    vec2 line=min(width,clamp(.5+width*.5-dist,0.,1.));
    vec2 mn=line*(1.-major), mj=line*major;
    col=mix(col,minorColor,alpha*max(mn.x,mn.y));
    return mix(col,majorColor,alpha*max(mj.x,mj.y));
}
void main() {
    vec2 p=gl_FragCoord.xy*size/outputSize;
    // Solve the two-circle radial gradient used by drawWorld.
    vec2 d=p-size*vec2(.5,.44);
    float r=size.x*.05, dr=max(size.x,size.y)*.72-r, dy=size.y*.04;
    float a=dr*dr-dy*dy,b=d.y*dy+r*dr;
    float t=(sqrt(max(0.,b*b+a*(dot(d,d)-r*r)))-b)/a;
    vec3 col=mix(innerColor,outerColor,clamp(t,0.,1.));
    if(grid) {
        d=p-center();
        float inv=basis.z+d.y*basis.w/camera.w;
        vec2 v=d*vec2(basis.z,1.)/inv;
        vec2 world=camera.xy+vec2(dot(v,basis.xy),dot(v,vec2(-basis.y,basis.x)))/camera.z;
        float level=-log2(max(.04,camera.z)), spacing=72.*exp2(floor(level));
        if(inv>0. && v.y*basis.w<.78*camera.w) {
            col=octave(col,world,spacing,1.-fract(level));
            col=octave(col,world,spacing*2.,fract(level));
        }
        if(lamp.r>=0.) col=mix(col,lamp,.208*max(0.,1.-length(p-vec2(.19*size.x,0.))/(size.x*.65)));
    }
    color=vec4(col,1.);
}
"""

VERT = "#version 330\n" + CAMERA + """
in vec4 originX, axisY, rect, style, bounds;
out vec2 local, world;
flat out mat2 inverseAxes;
flat out vec4 uv, mode, clipBox;
flat out vec3 extent;
void main() {
    vec2 corner=vec2(gl_VertexID&1,gl_VertexID>>1);
    vec2 span=vec2(length(originX.zw),length(axisY.xy));
    // Analytic primitives need an extra border for subpixel coverage.
    local=corner;
    inverseAxes=inverse(mat2(originX.zw,axisY.xy));
    if(bounds.z>0.) local+=(2.*corner-1.)*8./max(span,vec2(.001));
    world=originX.xy+originX.zw*local.x+axisY.xy*local.y;
    uv=rect; mode=style; clipBox=bounds; extent=vec3(span,axisY.w);
    if(axisY.z < -999999.) {
        gl_Position=vec4(2.*world/size-1.,0.,1.);
        return;
    }
    vec2 v=(world-camera.xy)*camera.z;
    float rx=v.x*basis.x-v.y*basis.y, ry=dot(v,basis.yx), dz=axisY.z*camera.z;
    float depth=ry*basis.w+dz*basis.z;
    float w=max(.22,1.-depth/camera.w);
    vec2 screen=center()*w+vec2(rx,ry*basis.z-dz*basis.w);
    gl_Position=vec4(2.*screen/size-w,0.,w);
}
"""

FRAG = """#version 330
uniform sampler2DArray atlas;
uniform vec4 camera, basis;
flat in mat2 inverseAxes;
in vec2 local, world;
flat in vec4 uv, mode, clipBox;
flat in vec3 extent;
out vec4 color;
float box(vec2 p,vec2 h,float r){
    vec2 q=abs(p)-h+r;
    return length(max(q,0.))+min(max(q.x,q.y),0.)-r;
}
void main(){
    vec2 st=local;
    if(clipBox.z>0.) {
        if(box(world-clipBox.xy,clipBox.zw,20.)>0.) discard;
        // Folio ink was authored against Canvas' 8x6 sub-triangle sampler.
        // Correct only the ink UVs, retaining homogeneous geometry. Screen
        // barycentrics are world barycentrics weighted by clip-space w.
        vec2 halfSize=clipBox.zw+22.;
        vec2 cell=2.*halfSize/vec2(8.,clipBox.w>=200.?6.:4.);
        vec2 f=fract((world-clipBox.xy+halfSize)/cell);
        vec2 dw=-cell*basis.yx*basis.w*camera.z/camera.w;
        float crossTerm=min(f.x,f.y)-f.x*f.y;
        vec2 delta=(f*(1.-f)*dw+crossTerm*dw.yx)*cell*gl_FragCoord.w;
        st+=inverseAxes*delta;
    }
    if(mode.x>=0.) {
        if(any(lessThan(st,vec2(0.))) || any(greaterThan(st,vec2(1.)))) discard;
        vec2 coord=(uv.xy+uv.zw*st)/vec2(textureSize(atlas,0).xy);
        color=texture(atlas,vec3(coord,mode.x));
    } else {
        vec2 p=(st-.5)*extent.xy;
        float dist;
        if(mode.x < -1.5) {
            vec2 r=(extent.xy-mode.y)*.5;
            vec2 v=p/r;
            dist=abs(length(v)-1.)*length(normalize(v)*r)-mode.y*.5;
            if(mod(atan(v.y,v.x)-mode.z,6.2831853)>mode.w) discard;
        } else dist=box(p,extent.xy*.5,mode.y);
        float aa=max(.001,length(vec2(dFdx(p.x),dFdy(p.x))));
        color=vec4(uv.rgb,clamp(.5-dist/aa,0.,1.));
    }
    color.a*=extent.z;
}
"""

ACCUMULATE = """#version 330
uniform sampler2D sampleImage;
uniform float weight;
out vec4 color;
void main(){
    color=vec4(texelFetch(sampleImage,ivec2(gl_FragCoord.xy),0).rgb,weight);
}
"""
