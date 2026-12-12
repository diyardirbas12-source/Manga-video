import bpy, math, os, subprocess
from mathutils import Vector
from math import radians

# Cinematic 3D romantic short. Rendered with Blender Eevee; all geometry is generated here.
W, H, FPS, DURATION = 1280, 720, 24, 30
OUT = os.environ.get("OUTPUT_MP4", "output/romantic-human-3d.mp4")
scene = bpy.context.scene
bpy.ops.object.select_all(action="SELECT"); bpy.ops.object.delete(use_global=False)
for datablocks in (bpy.data.meshes, bpy.data.curves, bpy.data.materials, bpy.data.cameras, bpy.data.lights):
    pass
scene.render.engine = "BLENDER_EEVEE"  # Ubuntu Blender 5.0 build exposes this engine identifier
scene.render.resolution_x=W; scene.render.resolution_y=H; scene.render.resolution_percentage=100
scene.render.fps=FPS; scene.frame_end=FPS*DURATION
scene.render.image_settings.file_format="PNG"
scene.render.film_transparent=False
scene.world.color=(0.018,0.025,0.05)
scene.view_settings.view_transform="AgX"

def mat(name, color, metallic=0, rough=.55):
    m=bpy.data.materials.new(name); m.diffuse_color=(*color,1); m.use_nodes=True
    bs=m.node_tree.nodes.get("Principled BSDF"); bs.inputs["Base Color"].default_value=(*color,1)
    bs.inputs["Metallic"].default_value=metallic; bs.inputs["Roughness"].default_value=rough
    return m
skin=mat("warm natural skin",(0.62,.36,.25),0,.48)
skin2=mat("soft skin",(0.83,.62,.48),0,.5)
hair=mat("dark brown hair",(.035,.018,.012),0,.72)
coat=mat("charcoal wool coat",(.035,.05,.075),0,.8)
scarf=mat("muted burgundy scarf",(.25,.045,.065),0,.7)
dress=mat("warm beige coat",(.62,.48,.34),0,.75)
trousers=mat("dark trousers",(.055,.065,.09),0,.8)
shoe=mat("leather shoes",(.025,.022,.025),0,.4)
rose=mat("red rose",(.65,.015,.045),0,.4)
green=mat("rose stem",(.04,.22,.08),0,.7)
wet=mat("wet asphalt",(.025,.04,.06),.25,.25)
stone=mat("old city stone",(.12,.15,.19),0,.9)
window=mat("warm lit windows",(1,.42,.12),0,.35)
def uv(name, loc, scale, material, parent=None, seg=24, rings=16):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=rings, location=loc)
    o=bpy.context.object; o.name=name; o.scale=scale; bpy.ops.object.shade_smooth()
    o.data.materials.append(material)
    if parent: o.parent=parent
    return o
def cube(name, loc, scale, material, bevel=.08, parent=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc); o=bpy.context.object; o.name=name; o.dimensions=scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel:
        mod=o.modifiers.new("soft tailored edges","BEVEL"); mod.width=bevel; mod.segments=3
        o.modifiers.new("weighted corner normals","WEIGHTED_NORMAL")
    o.data.materials.append(material)
    if parent:o.parent=parent
    return o
def limb(name,a,b,r1,r2,material,parent=None):
    mid=(Vector(a)+Vector(b))/2; vec=Vector(b)-Vector(a)
    bpy.ops.mesh.primitive_cone_add(vertices=20, radius1=r1, radius2=r2, depth=vec.length, location=mid)
    o=bpy.context.object; o.name=name; o.rotation_mode="QUATERNION"; o.rotation_quaternion=vec.to_track_quat("Z","Y")
    o.data.materials.append(material); o.parent=parent
    bevel=o.modifiers.new("rounded fabric edges","BEVEL"); bevel.width=.025; bevel.segments=2
    o.modifiers.new("smooth normals","WEIGHTED_NORMAL")
    return o
def look(obj, point): obj.rotation_euler=(Vector(point)-obj.location).to_track_quat("-Z","Y").to_euler()
# Rainy European street set
cube("wet street",(0,0,-.18),(30,24,.35),wet,0)
for x in [-9,-6,-3,3,6,9]:
    cube("pavement seam",(x,-1,.005),(.025,18,.012),stone,0)
for side in [-1,1]:
    for i in range(4):
        x=side*(8.2+i*.9); z=3.0+(i%2)*.3
        cube("old European facade",(x,5, z),(3.1,2.4,6.2),stone,.12)
        for floor in range(3):
            cube("glowing shop window",(x,3.77,1.3+floor*1.65),(1.05,.05,.92),window,.025)
            cube("window frame vertical",(x,3.72,1.3+floor*1.65),(.055,.05,.98),stone,.01)
# distant street lamps
for x in [-6,6]:
    limb("lamp post",(x,1,.05),(x,1,4.1),.055,.055,stone)
    uv("lamp glow",(x,1,4.15),(.28,.28,.28),window)
# Character roots
def character(label, x, female=False):
    root=bpy.data.objects.new(label+" root",None); scene.collection.objects.link(root); root.location=(x,0,0)
    # feet and legs
    for s in [-1,1]:
        xx=s*.19
        cube(label+" shoe",(xx,-.12,.13),(.23,.48,.22),shoe,.07,root)
        limb(label+" lower leg",(xx,0,.2),(xx*.95,0,.83),.105,.13,trousers,root)
        limb(label+" upper leg",(xx*.95,0,.83),(s*.15,0,1.42),.14,.19,trousers,root)
    # torso silhouette, tapered coat/body
    limb(label+" torso",(0,0,1.35),(0,0,2.55),.32,.48,dress if female else coat,root)
    uv(label+" shoulders",(0,0,2.35),(.48,.27,.25),dress if female else coat,root)
    uv(label+" neck",(0,0,2.68),(.12,.13,.22),skin2 if female else skin,root)
    uv(label+" face",(0,-.015,3.03),(.29,.27,.39),skin2 if female else skin,root,32,24)
    # ears, nose, eyes
    for s in [-1,1]:
        uv(label+" ear",(s*.285,-.015,3.05),(.07,.08,.12),skin2 if female else skin,root)
        uv(label+" eye",(s*.105,-.264,3.10),(.035,.025,.045),hair,root,16,12)
        uv(label+" pupil",(s*.105,-.286,3.10),(.014,.012,.02),shoe,root,12,8)
    uv(label+" nose",(0,-.29,3.00),(.055,.075,.09),skin2 if female else skin,root)
    # hairstyle
    uv(label+" hair cap",(0,.005,3.29),(.31,.28,.20),hair,root)
    if female:
        uv(label+" long hair",(0,.18,2.96),(.31,.18,.43),hair,root)
        uv(label+" hair side left",(-.27,.02,3.02),(.12,.15,.38),hair,root)
        uv(label+" hair side right",(.27,.02,3.02),(.12,.15,.38),hair,root)
    else:
        uv(label+" swept hair",(0,-.10,3.38),(.29,.22,.12),hair,root)
        cube(label+" scarf",(0,-.015,2.47),(.52,.3,.18),scarf,.06,root)
    # arms, hands
    for s in [-1,1]:
        shoulder=(s*.40,0,2.38); elbow=(s*.58,-.02,1.93); hand=(s*.55,-.12,1.55)
        limb(label+" upper sleeve",shoulder,elbow,.16,.12,dress if female else coat,root)
        limb(label+" forearm",elbow,hand,.12,.075,dress if female else coat,root)
        uv(label+" hand",hand,(.085,.08,.11),skin2 if female else skin,root)
    return root
boy=character("Young man", -3.2,False)
girl=character("Young woman",3.1,True)
# Rose held beside man's hand
stem=limb("rose stem",(.55,-.3,1.25),(.62,-.3,1.55),.018,.018,green,boy)
uv("red rose bloom",(.62,-.3,1.59),(.10,.09,.10),rose,boy)
for i in range(5):
    a=i*math.tau/5
    uv("rose petal",(.62+math.cos(a)*.075,-.3+math.sin(a)*.065,1.61),(.06,.05,.045),rose,boy,16,10)
# Animation: he approaches; she turns away; he lowers the flower and walks off alone.
def keyloc(obj, frame, loc):
    obj.location=loc; obj.keyframe_insert(data_path="location",frame=frame)
keyloc(boy,1,(-3.2,0,0)); keyloc(boy,180,(-1.0,0,0)); keyloc(boy,360,(-1.0,0,0)); keyloc(boy,540,(-1.0,0,0)); keyloc(boy,720,(-4.5,0,0))
keyloc(girl,1,(3.1,0,0)); keyloc(girl,180,(2.3,0,0)); keyloc(girl,360,(2.3,0,0)); keyloc(girl,540,(2.3,0,0)); keyloc(girl,720,(2.3,0,0))
# She turns away at the rejection beat; he turns and departs.
girl.rotation_euler[2]=0; girl.keyframe_insert(data_path="rotation_euler",frame=180)
girl.rotation_euler[2]=radians(-48); girl.keyframe_insert(data_path="rotation_euler",frame=330)
girl.rotation_euler[2]=radians(-48); girl.keyframe_insert(data_path="rotation_euler",frame=720)
boy.rotation_euler[2]=0; boy.keyframe_insert(data_path="rotation_euler",frame=540)
boy.rotation_euler[2]=radians(165); boy.keyframe_insert(data_path="rotation_euler",frame=620)
boy.rotation_euler[2]=radians(165); boy.keyframe_insert(data_path="rotation_euler",frame=720)
# Cinematic camera
bpy.ops.object.camera_add(location=(0,-13,5.0)); cam=bpy.context.object; cam.data.lens=48; look(cam,(0,0,1.8)); scene.camera=cam
cam.location.x=-.5; cam.keyframe_insert(data_path="location",frame=1)
cam.location.x=.4; cam.keyframe_insert(data_path="location",frame=360)
cam.location.x=-.8; cam.keyframe_insert(data_path="location",frame=720)
# Lighting
bpy.ops.object.light_add(type="AREA", location=(0,-5,8)); key=bpy.context.object; key.data.energy=1700; key.data.shape="DISK"; key.data.size=8; look(key,(0,0,1))
bpy.ops.object.light_add(type="AREA", location=(4,3,5)); fill=bpy.context.object; fill.data.energy=1100; fill.data.color=(.35,.48,1); fill.data.size=6; look(fill,(0,0,1.5))
bpy.ops.object.light_add(type="AREA", location=(-5,-1,4)); rim=bpy.context.object; rim.data.energy=900; rim.data.color=(1,.32,.12); rim.data.size=4; look(rim,(0,0,1.5))
# Fine rain streaks, static droplets catch the light
rainmat=mat("rain silver",(.28,.38,.48),.25,.25)
for i in range(150):
    x=((i*37)%170)/10-8.5; y=((i*19)%120)/10-6
    o=limb("rain streak",(x,y,1.5+((i*13)%45)/10),(x-.035,y,1.8+((i*13)%45)/10),.006,.006,rainmat)
# subtle depth of field
cam.data.dof.use_dof=True; cam.data.dof.focus_object=boy; cam.data.dof.aperture_fstop=5.6
scene.render.image_settings.file_format="PNG"
frame_dir=os.path.dirname(os.path.abspath(OUT))
scene.render.filepath=os.path.join(frame_dir,"frame_")
scene.render.resolution_percentage=75
scene.eevee.taa_render_samples=32 if hasattr(scene,"eevee") else 32
scene.frame_set(1)
os.makedirs(os.path.dirname(os.path.abspath(OUT)),exist_ok=True)
bpy.ops.render.render(animation=True)
subprocess.run(["ffmpeg","-y","-framerate",str(FPS),"-i",os.path.join(frame_dir,"frame_%04d.png"),"-c:v","libx264","-preset","veryfast","-crf","20","-pix_fmt","yuv420p","-movflags","+faststart",OUT],check=True)
if not os.path.exists(OUT) or os.path.getsize(OUT)<100000:
    raise RuntimeError("Render failed: MP4 missing or unexpectedly small")
print("VIDEO_CREATED",OUT,os.path.getsize(OUT))

# GitHub Actions render trigger.

# Render workflow trigger enabled.
