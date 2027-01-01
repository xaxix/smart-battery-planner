import bpy,bmesh,math,random,sys,json
from mathutils import Vector,Matrix
from bpy_extras.object_utils import world_to_camera_view
season,light,out,W,SPP=sys.argv[1],sys.argv[2],sys.argv[3],int(sys.argv[4]),int(sys.argv[5])
random.seed(4)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene;col=sc.collection
snow=season=="winter";night=light=="night";grey=light=="overcast"
DEV={}
# ---------- materials
def mat(name,c,rough=.6,metal=0,noise=None,bump=0,emit=None,coat=0,snowy=True,trans=0,wet=True,var=.12,tex=None):
    m=bpy.data.materials.new(name);m.use_nodes=True;n=m.node_tree.nodes;l=m.node_tree.links
    p=next(x for x in n if x.type=="BSDF_PRINCIPLED");o=next(x for x in n if x.type=="OUTPUT_MATERIAL")
    p.inputs["Base Color"].default_value=(*c,1);p.inputs["Roughness"].default_value=rough;p.inputs["Metallic"].default_value=metal
    p.inputs["Coat Weight"].default_value=coat;p.inputs["Transmission Weight"].default_value=trans
    if emit:p.inputs["Emission Color"].default_value=(*emit[:3],1);p.inputs["Emission Strength"].default_value=emit[3]
    geo=n.new("ShaderNodeNewGeometry")
    if noise:
        t=n.new("ShaderNodeTexNoise");t.inputs["Scale"].default_value=noise;t.inputs["Detail"].default_value=6;l.new(geo.outputs["Position"],t.inputs["Vector"])
        r=n.new("ShaderNodeValToRGB");r.color_ramp.elements[0].position=.3;r.color_ramp.elements[1].position=.7
        r.color_ramp.elements[0].color=(*[x*(1-var) for x in c],1);r.color_ramp.elements[1].color=(*[min(1,x*(1+var)) for x in c],1)
        l.new(t.outputs["Fac"],r.inputs["Fac"]);l.new(r.outputs["Color"],p.inputs["Base Color"])
        if bump:
            b=n.new("ShaderNodeBump");b.inputs["Strength"].default_value=bump;b.inputs["Distance"].default_value=.02;l.new(t.outputs["Fac"],b.inputs["Height"]);l.new(b.outputs["Normal"],p.inputs["Normal"])
    if tex:
        t=n.new("ShaderNodeTexBrick");t.inputs["Color1"].default_value=(*c,1);t.inputs["Color2"].default_value=(*[x*.86 for x in c],1);t.inputs["Mortar"].default_value=(*[x*.5 for x in c],1)
        t.inputs["Scale"].default_value=1;t.inputs["Brick Width"].default_value=tex[0];t.inputs["Row Height"].default_value=tex[1];t.inputs["Mortar Size"].default_value=.012;t.inputs["Mortar Smooth"].default_value=.3
        l.new(geo.outputs["Position"],t.inputs["Vector"]);l.new(t.outputs["Color"],p.inputs["Base Color"])
        b=n.new("ShaderNodeBump");b.invert=True;b.inputs["Strength"].default_value=.5;b.inputs["Distance"].default_value=.02;l.new(t.outputs["Fac"],b.inputs["Height"]);l.new(b.outputs["Normal"],p.inputs["Normal"])
    if snow and snowy:
        s=n.new("ShaderNodeBsdfPrincipled");s.inputs["Base Color"].default_value=(.9,.93,.97,1);s.inputs["Roughness"].default_value=.55
        sep=n.new("ShaderNodeSeparateXYZ");l.new(geo.outputs["Normal"],sep.inputs[0]);nn=n.new("ShaderNodeTexNoise");nn.inputs["Scale"].default_value=2.2;nn.inputs["Detail"].default_value=5;l.new(geo.outputs["Position"],nn.inputs["Vector"])
        a=n.new("ShaderNodeMath");a.operation="MULTIPLY_ADD";l.new(nn.outputs["Fac"],a.inputs[0]);a.inputs[1].default_value=.5;l.new(sep.outputs[2],a.inputs[2])
        mr=n.new("ShaderNodeMapRange");mr.inputs[1].default_value=.78;mr.inputs[2].default_value=.92;l.new(a.outputs[0],mr.inputs[0])
        mx=n.new("ShaderNodeMixShader");l.new(mr.outputs[0],mx.inputs[0]);l.new(p.outputs[0],mx.inputs[1]);l.new(s.outputs[0],mx.inputs[2]);l.new(mx.outputs[0],o.inputs[0])
    return m
wetf=.55 if grey and not snow else 1
M=dict(
 wall=mat("wall",(.80,.78,.74),.85,noise=14,bump=.15,var=.03),inner=mat("inner",(.78,.66,.5),.8,snowy=False),
 floor=mat("floor",(.42,.25,.13),.45,noise=5,snowy=False),frame=mat("frame",(.03,.032,.036),.4,snowy=False),
 tile=mat("tile",(.035,.038,.045),.5,noise=9,bump=.2,var=.3),trim=mat("trim",(.06,.065,.07),.45),white=mat("white",(.82,.83,.84),.35),
 conc=mat("conc",(.42,.42,.41),.8*wetf,noise=5,bump=.2,var=.12),pave=mat("pave",(.40,.39,.37),.75*wetf,tex=(.9,.6)),edge=mat("edge",(.30,.30,.30),.8,noise=7,bump=.3),
 soil=mat("soil",{"autumn":(.12,.11,.03),"winter":(.1,.1,.05)}.get(season,(.05,.11,.02)),.9,noise=6),
 cell=mat("cell",(.006,.02,.085),.18,metal=.35,coat=1,snowy=False),back=mat("back",(.55,.58,.62),.4,snowy=False),alu=mat("alu",(.7,.71,.73),.3,metal=1,snowy=False),
 glass=None,black=mat("black",(.012,.012,.014),.35,snowy=False),grille=mat("grille",(.05,.05,.055),.5,metal=.5,snowy=False),
 carp=mat("carp",(.78,.79,.80),.25,coat=1,metal=.1),cglass=mat("cglass",(.01,.012,.015),.05,coat=1,snowy=False),tyre=mat("tyre",(.015,.015,.015),.8,snowy=False),
 green=mat("green",(.1,.9,.3),.5,emit=(.1,1,.35,6 if not night else 10),snowy=False),lamp=mat("lamp",(1,.8,.5),.5,emit=(1,.62,.28,4 if not night else 40),snowy=False),
 head=mat("head",(.9,.95,1),.1,emit=(.8,.9,1,1.5),snowy=False),tail=mat("tail",(.5,.01,.01),.2,emit=(1,.03,.02,.6),snowy=False),
 sofa=mat("sofa",(.45,.42,.38),.9,snowy=False),wood=mat("wood",(.38,.2,.09),.5,noise=7,snowy=False),bark=mat("bark",(.13,.09,.06),.9,noise=18,bump=.5),
 cab=mat("cab",(.36,.40,.38),.55))
g=bpy.data.materials.new("glass");g.use_nodes=True;n=g.node_tree.nodes;l=g.node_tree.links;n.clear()
o=n.new("ShaderNodeOutputMaterial");t=n.new("ShaderNodeBsdfTransparent");gl=n.new("ShaderNodeBsdfGlossy");gl.inputs["Roughness"].default_value=.02;fr=n.new("ShaderNodeFresnel");fr.inputs[0].default_value=1.5;mx=n.new("ShaderNodeMixShader")
ge=n.new("ShaderNodeNewGeometry");mm=n.new("ShaderNodeMath");mm.operation="MULTIPLY_ADD";mm.inputs[1].default_value=-1;mm.inputs[2].default_value=1;l.new(ge.outputs["Backfacing"],mm.inputs[0]);m2=n.new("ShaderNodeMath");m2.operation="MULTIPLY";l.new(mm.outputs[0],m2.inputs[0]);l.new(fr.outputs[0],m2.inputs[1]);l.new(m2.outputs[0],mx.inputs[0]);l.new(t.outputs[0],mx.inputs[1]);l.new(gl.outputs[0],mx.inputs[2]);l.new(mx.outputs[0],o.inputs[0]);M["glass"]=g
LEAF={"spring":((.20,.38,.06),(.85,.45,.55)),"summer":((.07,.19,.03),(.12,.26,.05)),"autumn":((.55,.17,.02),(.62,.33,.04)),"winter":((.05,.11,.04),(.06,.13,.05))}[season]
EVER=((.05,.13,.03),(.08,.18,.04))
def leafmat(nm,c):
    m=mat(nm,c,.55,noise=3,var=.45);return m
for k,c in(("l0",LEAF[0]),("l1",LEAF[1]),("b0",EVER[0]),("b1",EVER[1]),("flower",(.85,.82,.8)),("lav",(.28,.18,.5))):M[k]=leafmat(k,c)
M["grass"]=mat("grass",{"spring":(.14,.30,.04),"summer":(.10,.24,.03),"autumn":(.24,.24,.05),"winter":(.14,.18,.07)}[season],.7,noise=1.5,var=.35,snowy=False)
# ---------- mesh helpers
def mesh(name,v,f,m,smooth=False,mi=None):
    me=bpy.data.meshes.new(name);me.from_pydata(v,[],f);ob=bpy.data.objects.new(name,me);col.objects.link(ob)
    for x in(m if isinstance(m,list) else[m]):me.materials.append(M[x])
    if mi:me.polygons.foreach_set("material_index",mi)
    if smooth:me.polygons.foreach_set("use_smooth",[True]*len(f))
    me.update();return ob
def fix(ob):
    bm=bmesh.new();bm.from_mesh(ob.data);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.to_mesh(ob.data);bm.free();return ob
def box(x0,x1,y0,y1,z0,z1,m,bev=0,link=True):
    v=[(x,y,z) for x in(x0,x1) for y in(y0,y1) for z in(z0,z1)];f=[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]
    ob=fix(mesh("b",v,f,m))
    if bev:
        b=ob.modifiers.new("b","BEVEL");b.width=bev;b.segments=4;b.limit_method="NONE"
    return ob
def prism(pts,x0,x1,m):
    k=len(pts);v=[(x0,*p) for p in pts]+[(x1,*p) for p in pts];f=[tuple(range(k))[::-1],tuple(range(k,2*k))]+[(i,(i+1)%k,k+(i+1)%k,k+i) for i in range(k)]
    return fix(mesh("p",v,f,m))
def cyl(c,r,h,m,axis="Z",seg=32,bev=0):
    bm=bmesh.new();bmesh.ops.create_cone(bm,cap_ends=True,segments=seg,radius1=r,radius2=r,depth=h);me=bpy.data.meshes.new("c");bm.to_mesh(me);bm.free();me.materials.append(M[m])
    ob=bpy.data.objects.new("c",me);ob.location=c;ob.rotation_euler={"Z":(0,0,0),"X":(0,math.pi/2,0),"Y":(math.pi/2,0,0)}[axis];col.objects.link(ob)
    for p in me.polygons:p.use_smooth=len(p.vertices)==4
    if bev:b=ob.modifiers.new("b","BEVEL");b.width=bev;b.segments=3;b.limit_method="ANGLE"
    return ob
def cut(ob,cutters):
    for c in cutters:
        b=ob.modifiers.new("x","BOOLEAN");b.operation="DIFFERENCE";b.object=c;b.solver="EXACT";c.hide_render=True;c.hide_viewport=False;c.display_type="WIRE"
def windows(wins,XR,D):
    for s,a,b,z0,z1,k in wins:
        def bx(u0,u1,w0,w1,d0,d1,m,bev=0):
            return box(u0,u1,-D+d0,-D+d1,w0,w1,m,bev) if s=="f" else box(XR-d1,XR-d0,u0,u1,w0,w1,m,bev)
        fw=.07
        bx(a,b,z0,z0+fw,.1,.2,"frame");bx(a,b,z1-fw,z1,.1,.2,"frame")
        for i in range(k+1):
            u=a+(b-a-fw)*i/k;bx(u,u+fw,z0,z1,.1,.2,"frame")
        bx(a+.02,b-.02,z0+.02,z1-.02,.145,.155,"glass")
        if z0>.5:bx(a-.06,b+.06,z0-.06,z0,-.09,.12,"trim")
        c=mat("curtain",(.85,.8,.72),.9,snowy=False) if "curtain" not in M else M["curtain"];M["curtain"]=c
        if z0>.5:bx(a+.08,a+.08+(b-a)*.16,z0,z1,.34,.37,"curtain");bx(b-.08-(b-a)*.16,b-.08,z0,z1,.34,.37,"curtain")
# ---------- plot
def rounded(x0,x1,y0,y1,r,k=10):
    P=[]
    for cx,cy,a in((x1-r,y1-r,0),(x0+r,y1-r,90),(x0+r,y0+r,180),(x1-r,y0+r,270)):
        for i in range(k+1):t=math.radians(a+90*i/k);P.append((cx+r*math.cos(t),cy+r*math.sin(t)))
    return P
def slab(P,z0,z1,m):
    k=len(P);return fix(mesh("s",[(*p,z0) for p in P]+[(*p,z1) for p in P],[tuple(range(k))[::-1],tuple(range(k,2*k))]+[(i,(i+1)%k,k+(i+1)%k,k+i) for i in range(k)],m))
slab(rounded(-11.6,9.4,-10.2,6.2,1.6),-.45,-.06,"edge");slab(rounded(-11.35,9.15,-9.95,5.95,1.45),-.06,0,"pave")
LAWNS=[(-4.9,-.9,-9.3,-6.4,.7),(.9,8.5,-9.3,-7.2,.8),(7.1,8.9,-6.2,5.3,.7),(-10.9,-10.0,-9.0,4,.35),(-10,6.6,4.2,5.6,.6),(-4.9,-.9,-5.6,-4.3,.4)]
gv,gf=[],[]
for a in LAWNS:
    slab(rounded(*a),0,.07,"soil")
    area=(a[1]-a[0])*(a[3]-a[2])
    for _ in range(int(area*(1100 if not snow else 250))):
        x=random.uniform(a[0]+.08,a[1]-.08);y=random.uniform(a[2]+.08,a[3]-.08);t=random.uniform(0,6.28);h=random.uniform(.05,.14);w=.012;i=len(gv)
        gv+=[(x-w*math.cos(t),y-w*math.sin(t),.06),(x+w*math.cos(t),y+w*math.sin(t),.06),(x+random.gauss(0,.03),y+random.gauss(0,.03),.07+h)];gf.append((i,i+1,i+2))
mesh("grass",gv,gf,"grass")
# ---------- house: gable prism, hollow, with real openings
H,D,XL,XR=5.2,3.5,-5,5;PITCH=math.radians(40);RZ=H+D*math.tan(PITCH);t=.32
walls=prism([(-D,0),(D,0),(D,H),(0,RZ),(-D,H)],XL,XR,["wall","inner"])
inner=prism([(-D+t,.12),(D-t,.12),(D-t,H),(0,RZ-t*1.3),(-D+t,H)],XL+t,XR-t,"inner")
wins=[("f",-.1,4.0,.12,2.45,3),("f",-3.7,-1.7,.9,2.35,2),("f",-3.2,-1.5,3.25,4.75,2),("f",1.1,2.8,3.25,4.75,2),("g",.5,2.5,.12,2.4,2),("g",-1.75,-.75,3.1,5.0,1),("g",.75,1.75,3.1,5.0,1)]
cs=[inner]
for s,a,b,z0,z1,k in wins:
    cs.append(box(a,b,-D-.3,-D+t+.3,z0,z1,"inner") if s=="f" else box(XR-t-.3,XR+.3,a,b,z0,z1,"inner"))
cut(walls,cs)
windows(wins,XR,D)
box(XL+t,XR-t,-D+t,D-t,2.7,2.95,"inner");box(XL+t,XR-t,-D+t,D-t,.12,.14,"floor")
# furniture
box(.4,2.4,-1.2,-.4,.14,.55,"sofa",.08);box(.4,2.4,-.55,-.3,.14,1.0,"sofa",.08);box(.8,1.9,-2.3,-1.7,.45,.5,"wood",.02);box(.9,1.0,-2.2,-1.8,.14,.45,"wood");box(1.7,1.8,-2.2,-1.8,.14,.45,"wood")
box(3.0,4.3,.9,1.9,.85,.9,"wood",.02);[box(x,x+.07,y,y+.07,.14,.85,"wood") for x in(3.1,4.1) for y in(1,1.75)]
box(-.5,4.6,.2,.3,.14,2.7,"inner");box(.9,1.9,.12,.2,1.35,2.0,"wood");[box(x,x+.9,.0,.2,1.5,1.54,"wood") for x in(2.6,)]
box(-3,-1.4,-1.5,-1.3,2.95,4.4,"wood");box(1.2,2.6,-1.4,-1.2,2.95,4.3,"wood");box(3.6,3.7,-3,3,2.95,5.2,"inner")
def area(loc,sx,sy,e,c,rot=(0,0,0)):
    L=bpy.data.lights.new("a","AREA");L.shape="RECTANGLE";L.size=sx;L.size_y=sy;L.energy=e;L.color=c;o=bpy.data.objects.new("a",L);o.location=loc;o.rotation_euler=rot;col.objects.link(o)
k={"sun":.45,"overcast":.8,"night":.75,"dawn":.7}[light]
area((1.5,-1.6,2.65),5,2.5,330*k,(1,.72,.42));area((2.5,1.7,2.65),3.5,2,220*k,(1,.72,.42));area((-2.5,-1.8,2.65),2,2,100*k,(1,.72,.42));area((0,-2.1,5.2),7,1.5,260*k,(1,.72,.42));area((4.3,0,5.1),.6,4.5,130*k,(1,.72,.42))
# ---------- roof with single tiles
OH=.55;GX=.45
def slope(side,u,v,h=0): # v: distance down from the ridge
    y=v*math.cos(PITCH)*side;z=RZ+.16-v*math.sin(PITCH);return(u,y+h*math.sin(PITCH)*side,z+h*math.cos(PITCH))
LEN=(D+OH)/math.cos(PITCH)
def sl_box(side,u0,u1,v0,v1,h0,h1,m,bev=0):
    v=[slope(side,u,w,h) for u in(u0,u1) for w in(v0,v1) for h in(h0,h1)];ob=mesh("r",v,[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)],m)
    bm=bmesh.new();bm.from_mesh(ob.data);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.to_mesh(ob.data);bm.free()
    if bev:b=ob.modifiers.new("b","BEVEL");b.width=bev;b.segments=2
    return ob
for s in(-1,1):
    sl_box(s,XL-GX,XR+GX,0,LEN,-.16,0,"white");sl_box(s,XR+GX-.02,XR+GX+.05,0,LEN+.03,-.2,.09,"trim");sl_box(s,XL-GX-.05,XL-GX+.02,0,LEN+.03,-.2,.09,"trim")
    tv,tf=[],[];tw,tl=.3,.36;nu=int((XR-XL+2*GX)/tw);nv=int(LEN/tl)+1
    for i in range(nu):
        for j in range(nv):
            u=XL-GX+i*(XR-XL+2*GX)/nu;v=j*LEN/nv;q=len(tv);pts=6
            for e in(0,1):
                for a in range(pts):
                    x=a/(pts-1);hh=.03+.035*math.sin(math.pi*min(1,x*1.35))*(1 if x<.75 else .2)+(.035 if e else 0)
                    tv.append(slope(s,u+x*tw*1.02,v+e*(LEN/nv)*1.12,hh))
            for a in range(pts):x=a/(pts-1);tv.append(slope(s,u+x*tw*1.02,v+LEN/nv*1.12,0))
            for a in range(pts-1):
                f=(q+a,q+a+1,q+pts+a+1,q+pts+a);f2=(q+pts+a,q+pts+a+1,q+2*pts+a+1,q+2*pts+a);tf+=[f,f2] if s>0 else[f[::-1],f2[::-1]]
    ob=mesh("tiles",tv,tf,"tile",True);bm=bmesh.new();bm.from_mesh(ob.data);bm.normal_update()
    if sum(f.normal.z for f in bm.faces)<0:bmesh.ops.reverse_faces(bm,faces=bm.faces)
    bm.to_mesh(ob.data);bm.free()
    gy=slope(s,0,LEN+.07,-.05);cyl((0,gy[1],gy[2]),.075,XR-XL+2*GX,"trim","X")
for i in range(28):
    w=(XR-XL+2*GX)/28;c=cyl((XL-GX+(i+.5)*w,0,RZ+.17),.13,w*1.06,"tile","X",16);c.rotation_euler[1]+=.04
box(-2.3,-1.4,.5,1.3,RZ-1.4,RZ+.75,"wall");box(-2.4,-1.3,.4,1.4,RZ+.75,RZ+.85,"trim")
cyl((XR+.06,D+.1,H/2),.05,H,"alu")
if snow:
    M["cap"]=mat("cap",(.9,.93,.97),.6,noise=3,bump=.25,var=.02,snowy=False)
    sl_box(1,XL-GX+.03,XR+GX-.03,.06,LEN-.03,.05,.17,"cap",.05);a0,a1,b0,b1=XL+.66,XL+.66+6*1.39+.06,.44,4.62
    for u0,u1,v0,v1 in((XL-GX+.03,a0,.06,LEN-.03),(a1,XR+GX-.03,.06,LEN-.03),(a0,a1,.06,b0),(a0,a1,b1,LEN-.03)):sl_box(-1,u0,u1,v0,v1,.05,.17,"cap",.05)
# ---------- solar modules with cells
PW,PL,G=1.34,2.0,.05;U0=XL+.72;V0=.5
for i in range(6):
    for j in range(2):
        u=U0+i*(PW+G);v=V0+j*(PL+G);sl_box(-1,u,u+PW,v,v+PL,.13,.175,"alu");sl_box(-1,u+.025,u+PW-.025,v+.025,v+PL-.025,.14,.178,"back")
        cv,cf=[],[];a,b=(PW-.07)/6,(PL-.07)/10
        for x in range(6):
            for y in range(10):
                q=len(cv);p=[(u+.035+x*a+.006,v+.035+y*b+.006),(u+.035+(x+1)*a-.006,v+.035+y*b+.006),(u+.035+(x+1)*a-.006,v+.035+(y+1)*b-.006),(u+.035+x*a+.006,v+.035+(y+1)*b-.006)]
                cv+=[slope(-1,*z,.1795) for z in p];cf.append((q+3,q+2,q+1,q))
        mesh("cells",cv,cf,"cell")
# ---------- garage
gx0,gx1,gy0,gy1,gh=-9.7,-5.6,-6.4,.6,2.85
ga=box(gx0,gx1,gy0,gy1,0,gh,["wall","inner"]);cut(ga,[box(gx0+.3,gx1-.3,gy0-1,gy1-.3,.02,2.35,"conc")])
box(gx0-.08,gx1+.08,gy0-.08,gy1+.08,gh,gh+.28,"trim");box(gx0+.15,gx1-.15,gy0+.15,gy1-.15,gh+.2,gh+.285,"conc");box(gx0+.3,gx1-.3,gy0+.1,gy0+.2,2.05,2.36,"frame");area((-7.6,-3,2.3),2,3,60*k,(1,.85,.65))
box(gx1,XL,-3.5,.6,0,gh,"wall");box(gx1,XL,-3.55,.6,gh,gh+.2,"trim")
_b=set(bpy.data.objects.keys())
# wallbox on the garage side
box(gx1,gx1+.16,-5.15,-4.75,1.15,1.75,"white",.05);box(gx1+.15,gx1+.175,-5.09,-4.81,1.22,1.68,"black",.03)
for r in(.07,):
    bpy.ops.mesh.primitive_torus_add(location=(gx1+.18,-4.95,1.5),rotation=(0,math.pi/2,0),major_radius=.07,minor_radius=.012);bpy.context.object.data.materials.append(M["green"])
DEV["wb"]=set(bpy.data.objects.keys())-_b
# ---------- inverter, battery, heat pump, street cabinet
box(XR,XR+.2,-2.75,-2.15,1.9,2.75,"white",.04);box(XR+.195,XR+.21,-2.6,-2.3,2.3,2.42,"black");box(XR+.2,XR+.212,-2.56,-2.53,2.34,2.37,"green")
_b=set(bpy.data.objects.keys())
box(XR+.35,XR+1.05,-3.05,-1.95,.02,1.45,"white",.06);box(XR+1.03,XR+1.065,-2.9,-2.1,.15,1.3,"trim",.03)
[box(XR+1.06,XR+1.075,-2.6,-2.4,.45+i*.13,.54+i*.13,"green") for i in range(4)]
DEV["bat"]=set(bpy.data.objects.keys())-_b
hx,hy=XR+1.0,2.0
_b=set(bpy.data.objects.keys())
box(hx-.1,hx+1.2,hy-.2,hy+1.5,0,.08,"conc");box(hx,hx+.62,hy,hy+1.35,.16,1.3,"white",.04);[box(hx+.05,hx+.55,y,y+.12,.06,.18,"black") for y in(hy+.15,hy+1.05)]
cyl((hx+.62,hy+.78,.74),.44,.03,"grille","X",48);cyl((hx+.63,hy+.78,.74),.1,.05,"black","X")
for a in range(7):
    b=box(-.01,.01,.08,.42,-.06,.06,"black");b.location=(hx+.637,hy+.78,.74);b.rotation_euler=(a*2*math.pi/7,0,0)
for r in(.14,.2,.26,.32,.38,.44):
    bpy.ops.mesh.primitive_torus_add(location=(hx+.655,hy+.78,.74),rotation=(0,math.pi/2,0),major_radius=r,minor_radius=.007,major_segments=48,minor_segments=6);bpy.context.object.data.materials.append(M["alu"])
[box(hx+.05,hx+.57,hy-.012,hy,.3+i*.09,.34+i*.09,"trim") for i in range(10)]
DEV["hp"]=set(bpy.data.objects.keys())-_b
SX,SY=-5.6,-9.45
box(SX-.5,SX+.5,SY-.2,SY+.2,0,1.05,"cab",.02);box(SX-.55,SX+.55,SY-.25,SY+.25,1.05,1.12,"cab",.02);box(SX-.01,SX+.01,SY-.212,SY-.2,.08,1.0,"frame")
# ---------- car
def car(cx,cy,ang):
    X=[0,.14,.75,1.35,2.15,3.1,4.05,4.5,4.62];belt=[.60,.72,.87,.96,1.0,1.03,1.05,1.0,.82];top=[.62,.77,.95,1.02,1.45,1.43,1.13,1.03,.84]
    hw=[.66,.82,.9,.92,.93,.93,.9,.84,.72];tw=[.55,.68,.74,.72,.58,.56,.62,.66,.58];bot=[.34,.24,.2,.2,.2,.2,.22,.28,.4]
    v=[];f=[];mi=[]
    for i,x in enumerate(X):
        r=[(-hw[i]*.9,bot[i]),(-hw[i],.5*(bot[i]+belt[i])),(-hw[i]*.965,belt[i]),(-tw[i],top[i]),(0,top[i]+.035)];r+= [(-a,b) for a,b in r[:-1][::-1]];v+=[(x,a,b) for a,b in r]
    k=9
    for i in range(len(X)-1):
        for j in range(k):
            a,b=i*k+j,i*k+(j+1)%k;f.append((a,b,b+k,a+k));cab=3<=i<=5
            mi.append(1 if(cab and j in(2,5)) or(i in(3,5) and j in(3,4)) or(i==4 and j in(3,4)) else 2 if j==8 else 0)
    f+=[tuple(range(k))[::-1],tuple(range((len(X)-1)*k,len(X)*k))];mi+=[0,0]
    b=mesh("car",v,f,["carp","cglass","black"],True,mi);s=b.modifiers.new("s","SUBSURF");s.levels=s.render_levels=3
    parts=[b]
    for x in(.88,3.68):
        for y in(-1,1):
            parts.append(cyl((x,y*.80,.36),.40,.24,"black","Y",48));parts.append(cyl((x,y*.83,.34),.34,.22,"tyre","Y",48,.03));parts.append(cyl((x,y*.915,.34),.225,.06,"alu","Y",40,.01));parts.append(cyl((x,y*.95,.34),.2,.005,"black","Y",40))
            for a in range(5):
                q=box(-.02,.02,-.012,.012,.03,.21,"alu");q.location=(x,y*.955,.34);q.rotation_euler=(0,a*2*math.pi/5,0);parts.append(q)
    for y in(-1,1):
        h=box(.1,.42,y*.62-.12,y*.62+.12,.66,.75,"head",.03);h.rotation_euler=(0,-.12,y*-.35);h.location=(0,.0,0);parts.append(h)
        parts.append(box(4.5,4.56,y*.5-.22,y*.5+.22,.86,.92,"tail",.02));parts.append(box(1.62,1.82,y*.98-.09,y*.98+.09,.98,1.1,"carp",.04))
    parts.append(box(-.03,.03,-.45,.45,.36,.46,"black",.02))
    e=bpy.data.objects.new("car",None);col.objects.link(e)
    for p in parts:p.parent=e
    e.location=(cx,cy,0);e.rotation_euler=(0,0,ang)
_b=set(bpy.data.objects.keys())
car(-7.75,-9.3,math.pi/2)
DEV["car"]=set(bpy.data.objects.keys())-_b
# ---------- plants
def leaves(name,pts,size,mats,sp,flat=0):
    v,f,mi=[],[],[]
    for p in pts:
        c=Vector(p)+Vector((random.gauss(0,sp),random.gauss(0,sp),random.gauss(0,sp*.8)));n=Vector((random.gauss(0,1),random.gauss(0,1),random.gauss(.5,1))).normalized();a=n.orthogonal().normalized();a.rotate(Matrix.Rotation(random.uniform(0,6.28),3,n));b=n.cross(a);s=size*random.uniform(.6,1.3);q=len(v)
        v+=[tuple(c-a*s),tuple(c+b*s*.5+n*s*.15),tuple(c+a*s),tuple(c-b*s*.5+n*s*.15)];f.append((q,q+1,q+2,q+3));mi.append(random.choices(range(len(mats)),[3]+[1]*(len(mats)-1))[0])
    return mesh(name,v,f,mats,False,mi)
def tree(x,y,hh,n):
    tips=[];bv,bf=[],[]
    def limb(p,d,L,r,lev):
        q=p+d*L;u=d.orthogonal().normalized();w=d.cross(u);i=len(bv);k=7;r2=r*.68
        for e,(c,rr) in enumerate(((p,r),(q,r2))):bv.extend(tuple(c+(u*math.cos(a*6.283/k)+w*math.sin(a*6.283/k))*rr) for a in range(k))
        bf.extend((i+a,i+(a+1)%k,i+k+(a+1)%k,i+k+a) for a in range(k))
        if lev>=3:tips.extend(p.lerp(q,t) for t in(.35,.7,1))
        if lev==6:return
        for _ in range(3 if lev in(1,2) else 2):
            nd=(d+Vector((random.gauss(0,.5),random.gauss(0,.5),random.gauss(.35 if lev<3 else .15,.3)))).normalized();limb(q,nd,L*random.uniform(.68,.85),r2,lev+1)
    limb(Vector((x,y,0)),Vector((.02,0,1)),hh*.26,hh*.024,0);mesh("bark",bv,bf,"bark",True)
    if not snow:
        blobs=[]
        while len(blobs)<46:
            q=Vector([random.uniform(-1,1) for _ in range(3)])
            if .25<q.length<1:blobs.append((Vector((x+q.x*hh*.27,y+q.y*hh*.27,hh*(.66+q.z*.31))),hh*random.uniform(.07,.115)))
        P=[]
        for _ in range(n):
            c,rr=random.choice(blobs);P.append(tuple(c+Vector([random.gauss(0,1) for _ in range(3)]).normalized()*rr*random.uniform(.75,1.05)))
        leaves("tree",P,.085,["l0","l1"],.05)
tree(-10.5,2.6,5.4,30000);tree(7.9,4.6,3.9,17000)
def bush(x,y,r,h,n=2600,mats=("b0","b1")):
    P=[]
    for _ in range(n):
        d=Vector((random.gauss(0,1),random.gauss(0,1),abs(random.gauss(0,1)))).normalized()*random.uniform(.7,1)*(1+.18*math.sin(random.random()*9));P.append((x+d.x*r,y+d.y*r,.06+d.z*h))
    leaves("bush",P,.05,list(mats),.03)
fl=["b0","b1","flower"] if season in("spring","summer") else["b0","b1"];lv=["b0","b1","lav"] if season in("spring","summer") else["b0","b1"]
for a in((-4.3,-6.9,.5,.6),(-3.3,-7.0,.62,.75),(-2.2,-6.9,.5,.55),(-4.2,-8.6,.4,.4),(1.7,-7.9,.6,.7),(2.7,-8.3,.5,.55),(3.6,-7.9,.62,.72),(-10.45,-2,.42,.7),(-10.45,-3.2,.42,.65),(-10.45,-.6,.42,.72),(8.1,3.6,.6,.8),(8.0,2.3,.55,.6),(-4.4,-4.9,.42,.5)):bush(*a)
for a in((8.1,1.0,.42,.4),(8.0,-.1,.4,.38),(5.0,-8.3,.4,.36),(-1.6,-8.5,.36,.34)):bush(*a,1800,fl)
for a in((8.0,-1.7,.36,.45),(8.1,-2.7,.38,.42),(8.0,-3.8,.36,.45),(6.3,-8.2,.4,.45),(7.5,-8.1,.36,.4)):bush(*a,1700,lv)
def gl(x,y):
    cyl((x,y,.25),.045,.5,"trim");cyl((x,y,.5),.05,.1,"lamp");L=bpy.data.lights.new("p","POINT");L.energy=4 if not night else 22;L.color=(1,.65,.32);L.shadow_soft_size=.08;o=bpy.data.objects.new("p",L);o.location=(x,y,.68);col.objects.link(o)
for p in((-1.2,-6.1),(.6,-7.3),(-5.2,-7.6),(6.9,-6.3),(7.2,.6)):gl(*p)
LENS,AIM=57,Vector((-.75,-1.75,1.55))
import os
for _n in filter(None,os.environ.get("NO","").split(",")):
    for _o in DEV[_n]:
        if _o in bpy.data.objects:bpy.data.objects.remove(bpy.data.objects[_o],do_unlink=True)
# ---------- light, camera
w=bpy.data.worlds.new("w");sc.world=w;w.use_nodes=True;n=w.node_tree.nodes;l=w.node_tree.links;bg=next(x for x in n if x.type=="BACKGROUND")
tc=n.new("ShaderNodeTexCoord");sp=n.new("ShaderNodeSeparateXYZ");l.new(tc.outputs["Generated"],sp.inputs[0]);rp=n.new("ShaderNodeValToRGB");l.new(sp.outputs[2],rp.inputs[0]);l.new(rp.outputs[0],bg.inputs[0])
a,b,st={"sun":((.95,.93,.9),(.28,.5,.95),.75),"overcast":((.75,.8,.86),(.62,.68,.76),.85),"night":((.05,.075,.16),(.012,.022,.07),.9),"dawn":((1,.55,.36),(.22,.3,.6),.5)}[light]
rp.color_ramp.elements[0].position=.0;rp.color_ramp.elements[0].color=(*a,1);rp.color_ramp.elements[1].position=.7;rp.color_ramp.elements[1].color=(*b,1);bg.inputs[1].default_value=st
S=bpy.data.lights.new("sun","SUN");S.energy={"sun":3.6 if not snow else 2.8,"overcast":.35,"night":.16,"dawn":3.4}[light];S.color={"sun":(1,.9,.76),"dawn":(1,.5,.22)}.get(light,(.7,.8,1));S.angle=math.radians(1.5 if light in("sun","dawn") else 25)
so=bpy.data.objects.new("sun",S);so.rotation_euler=Vector((.5,-1.15,-1.15 if not snow else -.85)).normalized().to_track_quat("-Z","Y").to_euler() if 0 else Vector((.55,1,-1.05) if light!="dawn" else(.38,1,-.34)).normalized().to_track_quat("-Z","Y").to_euler();col.objects.link(so)
C=bpy.data.cameras.new("c");co=bpy.data.objects.new("c",C);col.objects.link(co);sc.camera=co;aim=AIM;co.location=aim+Vector((1.02,-1,.78)).normalized()*46;co.rotation_euler=(aim-co.location).to_track_quat("-Z","Y").to_euler();C.lens=LENS;C.sensor_width=36
sc.render.engine="CYCLES";sc.cycles.samples=SPP;sc.cycles.use_denoising=True;sc.cycles.max_bounces=7;sc.cycles.caustics_reflective=sc.cycles.caustics_refractive=False;sc.cycles.sample_clamp_indirect=4
sc.render.resolution_x=W;sc.render.resolution_y=int(W*.68);sc.render.film_transparent=True;sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGBA";sc.render.filepath=out
sc.view_settings.exposure={"sun":.3,"overcast":.3,"night":.85,"dawn":.35}[light]
try:sc.view_settings.look="AgX - Medium High Contrast"
except Exception as e:print(e)
bpy.context.view_layer.update()
pts={"T_grid":(SX,SY,1.12),"T_pv":slope(-1,-3.2,1.2,.2),"T_house":(XR,1.25,4.7),"T_bat":(XR+1.06,-2.5,.9),"pv":slope(-1,U0+5.9*(PW+G),V0+2*PL,.18),"pvTop":slope(-1,0,1.6,.2),"eave":slope(-1,XR+GX,LEN*.8,.1),"inv":(XR+.2,-2.45,2.75),"invB":(XR+.2,-2.45,1.9),"invL":(XR+.2,-2.75,2.3),"invR":(XR+.2,-2.15,2.3),"bat":(XR+.7,-2.5,1.45),"batB":(XR+1.05,-2.9,.1),"batC":(XR+1.06,-2.5,.75),"house":(XR,-.6,2.6),"win":(2,-3.5,1.3),"hp":(hx+.3,hy,.75),"hpT":(hx+.3,hy+.7,1.3),"wb":(gx1+.18,-4.95,1.15),"wbT":(gx1+.1,-4.95,1.75),"car":(-7.75,-7,1.4),"grid":(SX,SY,1.12),"gridB":(SX+.5,SY,.05),"corner":(XR+.1,-3.6,.03),"g1":(-3,-6.0,.03),"g2":(4.6,-5.6,.03),"g3":(-5.5,-6.0,.03),"wallF":(4.5,-3.52,2.8),"gcorner":(XR+.9,1.2,.03)}
if out.endswith(".blend"):  # editable Blender file: one collection per device
    for n,names in DEV.items():
        c=bpy.data.collections.new({"wb":"Wallbox","bat":"Battery","hp":"Heat pump","car":"Car"}[n]);sc.collection.children.link(c)
        for o in [bpy.data.objects[x] for x in names if x in bpy.data.objects]:
            for old in list(o.users_collection):old.objects.unlink(o)
            c.objects.link(o)
    sc.render.filepath="//render.png";bpy.ops.wm.save_as_mainfile(filepath=out,compress=True,relative_remap=False);sys.exit()
json.dump({k:[round(v.x,4),round(1-v.y,4)] for k,v in((k,world_to_camera_view(sc,co,Vector(p))) for k,p in pts.items())},open(out+".json","w"))
bpy.ops.render.render(write_still=True)
