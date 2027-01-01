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
def rounded(x0,x1,y0,y1,r,k=10):
    P=[]
    for cx,cy,a in((x1-r,y1-r,0),(x0+r,y1-r,90),(x0+r,y0+r,180),(x1-r,y0+r,270)):
        for i in range(k+1):t=math.radians(a+90*i/k);P.append((cx+r*math.cos(t),cy+r*math.sin(t)))
    return P
def slab(P,z0,z1,m):
    k=len(P);return fix(mesh("s",[(*p,z0) for p in P]+[(*p,z1) for p in P],[tuple(range(k))[::-1],tuple(range(k,2*k))]+[(i,(i+1)%k,k+(i+1)%k,k+i) for i in range(k)],m))
def area(loc,sx,sy,e,c,rot=(0,0,0)):
    L=bpy.data.lights.new("a","AREA");L.shape="RECTANGLE";L.size=sx;L.size_y=sy;L.energy=e;L.color=c;o=bpy.data.objects.new("a",L);o.location=loc;o.rotation_euler=rot;col.objects.link(o)
k={"sun":.45,"overcast":.8,"night":.75,"dawn":.7}[light]

slab(rounded(-8.4,7.4,-8.4,5.9,1.5),-.45,-.06,"edge");slab(rounded(-8.15,7.15,-8.15,5.65,1.35),-.06,0,"pave")
gv,gf=[],[]
for a in((-7.8,-1.6,-7.7,-5.0,.7),(1.9,6.8,-7.7,-5.0,.7),(5.3,6.8,-4.4,5.2,.6),(-7.8,-5.8,-4.4,5.2,.6)):
    slab(rounded(*a),0,.07,"soil")
    for _ in range(int((a[1]-a[0])*(a[3]-a[2])*(1100 if not snow else 250))):
        x=random.uniform(a[0]+.08,a[1]-.08);y=random.uniform(a[2]+.08,a[3]-.08);t=random.uniform(0,6.28);h=random.uniform(.05,.14);w=.014;i=len(gv)
        gv+=[(x-w*math.cos(t),y-w*math.sin(t),.06),(x+w*math.cos(t),y+w*math.sin(t),.06),(x+random.gauss(0,.03),y+random.gauss(0,.03),.07+h)];gf.append((i,i+1,i+2))
mesh("grass",gv,gf,"grass")
FH,D,XL,XR,t=2.75,3.5,-5,4.6,.32;TOP=4*FH+.3
M["wall2"]=mat("wall2",(.34,.33,.32),.85,noise=14,bump=.15,var=.05)
walls=box(XL,XR,-D,D,0,TOP,["wall","inner"]);cs=[];wins=[]
for f in range(4):
    z=f*FH;cs.append(box(XL+t,XR-t,-D+t,D-t,z+.12,z+FH-.12,"inner"))
    wins+=[("f",-4.3,-2.7,z+1.0,z+2.4,2),("g",-2.3,-1.1,z+1.0,z+2.4,1),("g",.9,2.3,z+1.0,z+2.4,2)]
    wins.append(("f",-1.0,2.6,z+.14,z+2.45,3) if f else("f",-.3,.9,z+.1,z+2.45,1))
for s,a,b,z0,z1,k in wins:cs.append(box(a,b,-D-.3,-D+t+.3,z0,z1,"inner") if s=="f" else box(XR-t-.3,XR+.3,a,b,z0,z1,"inner"))
cut(walls,cs);windows(wins,XR,D)
k={"sun":.45,"overcast":.8,"night":.8,"dawn":.7}[light]
for f in range(4):
    z=f*FH;on=1 if f==2 else(.75 if(f!=1 or not night) else .05)
    box(-2.1,-2.0,-D+t,D-t,z+.12,z+FH-.12,"inner");box(XL+t,XR-t,.6,.7,z+.12,z+FH-.12,"inner")
    area((1.2,-1.4,z+FH-.2),4.5,2.5,190*k*on,(1,.72,.42));area((-3.5,-1.4,z+FH-.2),2,2.5,(90 if f!=3 else 10)*k*on,(1,.72,.42));area((2.6,2.1,z+FH-.2),2.5,2,(110 if f!=0 else 20)*k*on,(1,.72,.42))
    box(.2,2.0,-.3,.5,z+.14,z+.55,"sofa",.08);box(.2,2.0,.3,.58,z+.14,z+1.0,"sofa",.08);box(-4.3,-2.9,.3,.55,z+.14,z+1.9,"wood");box(2.9,4.0,-1.9,-1.0,z+.8,z+.86,"wood",.02)
box(XL-.1,XR+.1,-D-.1,D+.1,TOP,TOP+.35,"trim");box(XL+.15,XR-.15,-D+.15,D-.15,TOP+.2,TOP+.36,"conc");box(-3.2,-2.4,1,1.8,TOP,TOP+1.1,"wall");box(-3.3,-2.3,.9,1.9,TOP+1.1,TOP+1.2,"trim")
bx0,bx1,by=-1.6,3.3,-D-1.5
for f in(1,2,3):
    z=f*FH;box(bx0,bx1,by,-D,z-.1,z+.1,"conc",.02)
    for a in((bx0,bx0+.05,by,-D),(bx1-.05,bx1,by,-D),(bx0,bx1,by,by+.05)):box(*a,z+1.1,z+1.16,"trim")
    for x in(bx0,bx0+1.63,bx0+3.26,bx1-.05):box(x,x+.05,by,by+.05,z+.1,z+1.1,"trim")
    if f!=2:
        for i in range(int((bx1-bx0)/.11)):box(bx0+i*.11,bx0+i*.11+.018,by+.015,by+.035,z+.14,z+1.1,"trim")
    for i in range(int(1.45/.11)):
        for x in(bx0+.015,bx1-.035):box(x,x+.02,by+i*.11,by+i*.11+.018,z+.14,z+1.1,"trim")
box(.35,1.35,-D-1.2,-D,2.55,2.68,"trim") if 0 else None
Z=2*FH
for m in(0,1):
    x0=bx0+.05+m*2.43;x1=x0+2.37;box(x0,x1,by-.09,by-.05,Z-.02,Z+1.2,"alu");box(x0+.025,x1-.025,by-.094,by-.06,Z+.005,Z+1.175,"back")
    a,b=(x1-x0-.07)/12,(1.22-.07)/6;cv,cf=[],[]
    for i in range(12):
        for j in range(6):
            q=len(cv);cv+=[(x0+.035+(i+e)*a+(.006 if not e else -.006),by-.0955,Z+.015+(j+g2)*b+(.006 if not g2 else -.006)) for e,g2 in((0,0),(1,0),(1,1),(0,1))];cf.append((q,q+1,q+2,q+3))
    mesh("cells",cv,cf,"cell")
_b=set(bpy.data.objects.keys())
box(2.7,3.2,-D-.55,-D-.05,Z+.1,Z+1.3,"white",.05);box(2.82,3.08,-D-.565,-D-.54,Z+.75,Z+1.2,"trim",.01);[box(2.88,3.02,-D-.575,-D-.56,Z+.8+i*.09,Z+.86+i*.09,"green") for i in range(4)]
DEV["bat"]=set(bpy.data.objects.keys())-_b
for z,m in((FH,"wood"),(3*FH,"sofa")):box(.2,1.1,-D-1.0,-D-.5,z+.5,z+.56,m,.02)
SX,SY=-.1,-7.3
SX,SY=-5.3,-7.93
box(SX-.5,SX+.5,SY-.2,SY+.2,0,1.05,"cab",.02);box(SX-.55,SX+.55,SY-.25,SY+.25,1.05,1.12,"cab",.02);box(SX-.01,SX+.01,SY-.212,SY-.2,.08,1.0,"frame")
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
tree(-6.7,3.6,6.2,30000);tree(-6.9,-6.2,3.6,15000);tree(6.1,4.2,4.4,18000)
def bush(x,y,r,h,n=2600,mats=("b0","b1")):
    P=[]
    for _ in range(n):
        d=Vector((random.gauss(0,1),random.gauss(0,1),abs(random.gauss(0,1)))).normalized()*random.uniform(.7,1)*(1+.18*math.sin(random.random()*9));P.append((x+d.x*r,y+d.y*r,.06+d.z*h))
    leaves("bush",P,.05,list(mats),.03)

fl=["b0","b1","flower"] if season in("spring","summer") else["b0","b1"]
for a in((-4.4,-5.7,.55,.7),(-3.2,-5.8,.6,.75),(-2.3,-6.6,.45,.45),(3.0,-5.9,.6,.7),(4.1,-5.7,.55,.65),(6.1,1.8,.5,.65),(6.1,.4,.5,.6)):bush(*a)
for a in((5.3,-6.6,.42,.42),(4.2,-7.0,.4,.38),(2.6,-7.1,.38,.36),(6.1,-1.2,.42,.42),(6.1,-2.6,.4,.4)):bush(*a,1800,fl)
def gl(x,y):
    cyl((x,y,.25),.045,.5,"trim");cyl((x,y,.5),.05,.1,"lamp");L=bpy.data.lights.new("p","POINT");L.energy=4 if not night else 22;L.color=(1,.65,.32);L.shadow_soft_size=.08;o=bpy.data.objects.new("p",L);o.location=(x,y,.68);col.objects.link(o)

for p in((-1.2,-6.6),(1.5,-6.0),(1.5,-7.8),(4.95,-4.0)):gl(*p)
LENS,AIM=48,Vector((-.35,-1.2,4.75))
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
pts={"T_grid":(SX,SY,1.12),"T_pv":(-.9,by-.1,Z+1.1),"T_house":(XR,1.6,Z+1.9),"T_bat":(2.95,-D-.56,Z+.95),"pv":(1.4,by-.1,Z+1.2),"pvL":(-.3,by-.1,Z+.0),"bat":(2.95,-D-.3,Z+1.3),"batC":(2.95,-D-.56,Z+.95),"house":(-3.5,-D,Z+1.7),"door":(.8,-D,Z+.9),"inv":(.9,by-.1,Z),"grid":(SX,SY,1.12),"gridB":(SX,SY,.05),"wl":(-2.2,-D,Z+.7),"wb":(-2.2,-D,.05),"wm":(-3.5,-D,Z+1.0),"batB":(2.95,-D-.3,Z+.1)}
if out.endswith(".blend"):  # editable Blender file: one collection per device
    for n,names in DEV.items():
        c=bpy.data.collections.new({"wb":"Wallbox","bat":"Battery","hp":"Heat pump","car":"Car"}[n]);sc.collection.children.link(c)
        for o in [bpy.data.objects[x] for x in names if x in bpy.data.objects]:
            for old in list(o.users_collection):old.objects.unlink(o)
            c.objects.link(o)
    sc.render.filepath="//render.png";bpy.ops.wm.save_as_mainfile(filepath=out,compress=True,relative_remap=False);sys.exit()
json.dump({k:[round(v.x,4),round(1-v.y,4)] for k,v in((k,world_to_camera_view(sc,co,Vector(p))) for k,p in pts.items())},open(out+".json","w"))
bpy.ops.render.render(write_still=True)
