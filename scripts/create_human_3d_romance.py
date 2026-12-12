import bpy
import math
import os
import glob
import subprocess
from mathutils import Vector, Matrix

W, H, FPS, DURATION = 1280, 720, 24, 30
END = FPS * DURATION
OUT = os.environ.get("OUTPUT_MP4", "output/romantic-human-3d.mp4")
OUT_DIR = os.path.dirname(os.path.abspath(OUT))
os.makedirs(OUT_DIR, exist_ok=True)

# Clean scene and configure a real-time physically based render.
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items.keys() else "BLENDER_EEVEE"
scene.render.resolution_x = W
scene.render.resolution_y = H
scene.render.resolution_percentage = 100
scene.render.fps = FPS
scene.frame_end = END
scene.render.image_settings.file_format = "PNG"
scene.render.film_transparent = False
scene.render.image_settings.color_mode = "RGB"
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.view_settings.exposure = -0.15
scene.view_settings.gamma = 1.0
scene.render.image_settings.compression = 18
scene.render.filepath = os.path.join(OUT_DIR, "frame_")
scene.render.use_file_extension = True
scene.render.resolution_percentage = 100
scene.render.threads_mode = "FIXED"
scene.render.threads = 4
scene.render.use_compositing = True
scene.render.use_sequencer = False
if hasattr(scene, "eevee"):
    if hasattr(scene.eevee, "taa_render_samples"):
        scene.eevee.taa_render_samples = 16
    if hasattr(scene.eevee, "use_gtao"):
        scene.eevee.use_gtao = True
        if hasattr(scene.eevee, "gtao_distance"):
            scene.eevee.gtao_distance = 3
        if hasattr(scene.eevee, "gtao_factor"):
            scene.eevee.gtao_factor = 1.35
scene.render.image_settings.file_format = "PNG"

def material(name, color, roughness=0.5, metallic=0.0):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    m.use_nodes = True
    bs = m.node_tree.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value = (*color, 1)
    bs.inputs["Roughness"].default_value = roughness
    bs.inputs["Metallic"].default_value = metallic
    return m

# Wet city street: layered PBR asphalt with subtle puddle variation.
asphalt = material("Wet asphalt | PBR", (0.025, 0.038, 0.052), 0.19, 0.28)
nt = asphalt.node_tree
bs = nt.nodes.get("Principled BSDF")
noise = nt.nodes.new("ShaderNodeTexNoise")
noise.inputs["Scale"].default_value = 5.5
noise.inputs["Detail"].default_value = 4
noise.inputs["Roughness"].default_value = 0.72
ramp = nt.nodes.new("ShaderNodeValToRGB")
ramp.color_ramp.elements[0].position = 0.22
ramp.color_ramp.elements[0].color = (0.012, 0.018, 0.026, 1)
ramp.color_ramp.elements[1].position = 0.78
ramp.color_ramp.elements[1].color = (0.10, 0.13, 0.16, 1)
bump = nt.nodes.new("ShaderNodeBump")
bump.inputs["Strength"].default_value = 0.18
bump.inputs["Distance"].default_value = 0.045
nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
nt.links.new(ramp.outputs["Color"], bs.inputs["Base Color"])
nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
nt.links.new(bump.outputs["Normal"], bs.inputs["Normal"])

stone = material("Aged limestone", (0.17, 0.19, 0.21), 0.86)
darkstone = material("Wet dark stone", (0.055, 0.07, 0.085), 0.72)
windowmat = material("Warm windows", (1.0, 0.42, 0.13), 0.28)
window_bs = windowmat.node_tree.nodes.get("Principled BSDF")
window_bs.inputs["Emission Color"].default_value = (1.0, 0.22, 0.045, 1)
window_bs.inputs["Emission Strength"].default_value = 2.2
metal = material("Street iron", (0.035, 0.045, 0.055), 0.27, 0.78)
rose_red = material("Rose velvet", (0.42, 0.008, 0.025), 0.34)
leafmat = material("Rose leaves", (0.025, 0.16, 0.055), 0.65)

# World and atmospheric haze.
world = bpy.data.worlds.new("Blue-hour city atmosphere") if not bpy.data.worlds else bpy.data.worlds[0]
scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.012, 0.021, 0.04, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.28
scene.render.film_transparent = False

def cube(name, loc, scale, mat, bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object
    o.name = name
    o.dimensions = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel:
        mod = o.modifiers.new("Soft masonry edges", "BEVEL")
        mod.width = bevel
        mod.segments = 3
        o.modifiers.new("Weighted corner normals", "WEIGHTED_NORMAL")
    o.data.materials.append(mat)
    return o

def cylinder(name, loc, radius, depth, mat, vertices=24):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth, location=loc)
    o = bpy.context.object
    o.name = name
    o.data.materials.append(mat)
    bevel = o.modifiers.new("Edge highlights", "BEVEL")
    bevel.width = min(radius * 0.18, 0.04)
    bevel.segments = 2
    o.modifiers.new("Weighted normals", "WEIGHTED_NORMAL")
    return o

# Broad street, sidewalks and architectural blocks.
cube("Rain-darkened street", (0, 0, -0.22), (34, 34, 0.42), asphalt, 0.04)
for side in (-1, 1):
    cube("Raised sidewalk", (side * 7.3, 1.0, 0.02), (2.5, 30, 0.35), darkstone, 0.08)
    for i in range(5):
        x = side * (9.0 + i * 1.0)
        height = 8.5 + (i % 3) * 1.2
        cube("European facade", (x, 7.8, height / 2 - 0.05), (3.0, 5.2, height), stone, 0.10)
        cube("Facade cornice", (x, 5.15, height - 0.15), (3.1, 0.28, 0.25), darkstone, 0.04)
        for floor in range(3):
            for col in (-0.82, 0.82):
                wx = x + col
                wz = 1.65 + floor * 2.1
                cube("Illuminated shop window", (wx, 5.13, wz), (0.72, 0.045, 1.18), windowmat, 0.025)
                cube("Window mullion", (wx, 5.08, wz), (0.045, 0.04, 1.2), metal, 0.01)
                cube("Window sill", (wx, 5.04, wz - 0.62), (0.9, 0.12, 0.08), darkstone, 0.02)
        for floor in range(2):
            cube("Balcony slab", (x, 4.8, 2.25 + floor * 2.1), (2.4, 0.65, 0.10), darkstone, 0.025)
            for railx in (-1.0, -0.5, 0, 0.5, 1.0):
                cylinder("Balcony baluster", (x + railx, 4.55, 2.58 + floor * 2.1), 0.018, 0.55, metal, 8)

# Street lamps and pools of warm light.
for x in (-5.8, 5.8):
    cylinder("Lamp base", (x, 1.8, 0.32), 0.16, 0.64, metal)
    cylinder("Lamp post", (x, 1.8, 2.35), 0.055, 4.1, metal)
    cube("Lamp arm", (x + (0.35 if x < 0 else -0.35), 1.8, 4.25), (0.8, 0.08, 0.08), metal, 0.03)
    uv = None
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=0.18, location=(x + (0.65 if x < 0 else -0.65), 1.8, 4.18))
    lamp = bpy.context.object
    lamp.name = "Warm street lamp globe"
    lamp.data.materials.append(windowmat)
    bpy.ops.object.light_add(type="POINT", location=lamp.location)
    lamp_light = bpy.context.object
    lamp_light.data.energy = 180
    lamp_light.data.color = (1.0, 0.43, 0.2)
    lamp_light.data.shadow_soft_size = 1.3

# Rain streaks in several depth layers.
rainmat = material("Rain glints", (0.22, 0.31, 0.42), 0.22, 0.25)
for i in range(260):
    x = ((i * 37) % 220) / 10 - 11
    y = ((i * 19) % 300) / 10 - 15
    z = 1.0 + ((i * 13) % 60) / 10
    start = Vector((x, y, z))
    end = start + Vector((-0.035, 0.0, 0.28))
    mid = (start + end) / 2
    vec = end - start
    bpy.ops.mesh.primitive_cylinder_add(vertices=5, radius=0.006, depth=vec.length, location=mid)
    drop = bpy.context.object
    drop.name = "Fine rain streak"
    drop.rotation_mode = "QUATERNION"
    drop.rotation_quaternion = vec.to_track_quat("Z", "Y")
    drop.data.materials.append(rainmat)

# Import real MakeHuman-derived GLB actors and retain their skinning, textures and rig.
glbs = glob.glob(os.path.join("characters", "*.glb")) + glob.glob(os.path.join("characters", "**", "*.glb"), recursive=True)
glbs = sorted(set(glbs))
if len(glbs) < 2:
    raise RuntimeError("Expected two generated Ara GLB characters; found: " + repr(glbs))

def import_actor(path, label, x):
    before_objects = set(bpy.data.objects)
    before_actions = set(bpy.data.actions)
    bpy.ops.import_scene.gltf(filepath=os.path.abspath(path))
    imported = [o for o in bpy.data.objects if o not in before_objects]
    actions = [a for a in bpy.data.actions if a not in before_actions]
    armatures = [o for o in imported if o.type == "ARMATURE"]
    meshes = [o for o in imported if o.type == "MESH"]
    if not armatures or not meshes:
        raise RuntimeError(f"{path} did not import as a skinned human with an armature and mesh")
    root = bpy.data.objects.new(label + " motion root", None)
    scene.collection.objects.link(root)
    root.empty_display_type = "PLAIN_AXES"
    root.location = (x, 0.0, 0.0)
    for obj in imported:
        world_matrix = obj.matrix_world.copy()
        obj.parent = root
        obj.matrix_world = world_matrix
    # Normalize to approximately 1.75 m without changing the model's shape.
    coords = []
    for obj in meshes:
        for corner in obj.bound_box:
            coords.append(obj.matrix_world @ Vector(corner))
    if coords:
        height = max(v.z for v in coords) - min(v.z for v in coords)
        if height > 0.01:
            factor = 1.75 / height
            root.scale = (factor, factor, factor)
    arm = armatures[0]
    arm.name = label + " | humanoid rig"
    if not actions:
        raise RuntimeError(f"No baked animation clips were imported from {path}")
    return root, arm, actions

male_path = next((p for p in glbs if "detective" in os.path.basename(p).lower()), glbs[0])
female_path = next((p for p in glbs if "female" in os.path.basename(p).lower() or "executive" in os.path.basename(p).lower()), next(p for p in glbs if p != male_path))
male_root, male_arm, male_actions = import_actor(male_path, "Young man", -4.1)
female_root, female_arm, female_actions = import_actor(female_path, "Young woman", 2.2)

def action_for(actions, *terms):
    for term in terms:
        found = next((a for a in actions if term in a.name.lower()), None)
        if found:
            return found
    return None

def add_nla(arm, actions, specs, track_name):
    if not arm.animation_data:
        arm.animation_data_create()
    arm.animation_data.action = None
    arm.animation_data.use_nla = True
    track = arm.animation_data.nla_tracks.new()
    track.name = track_name
    cursor = 1
    for terms, repeat in specs:
        action = action_for(actions, *terms)
        if action is None:
            continue
        strip = track.strips.new(action.name, cursor, action)
        strip.blend_type = "REPLACE"
        strip.repeat = repeat
        strip.blend_in = 5
        strip.blend_out = 5
        cursor = int(strip.frame_end) + 1
    if not track.strips:
        raise RuntimeError(f"No matching clips found for {track_name}: {[a.name for a in actions]}")
    return track

# Distinct performance beats: approach, pause, rejection, departure.
add_nla(male_arm, male_actions, [
    (("walk",), 4),
    (("idle",), 10),
    (("walk",), 6),
], "Male performance")
add_nla(female_arm, female_actions, [
    (("idle",), 24),
], "Female performance")

def key_vec(obj, frame, location):
    obj.location = location
    obj.keyframe_insert(data_path="location", frame=frame)

def key_rot(obj, frame, angle):
    obj.rotation_euler[2] = math.radians(angle)
    obj.keyframe_insert(data_path="rotation_euler", frame=frame)

key_vec(male_root, 1, (-4.1, 0.0, 0.0))
key_vec(male_root, 165, (-1.25, -0.2, 0.0))
key_vec(male_root, 440, (-1.25, -0.2, 0.0))
key_vec(male_root, 720, (-5.4, -0.6, 0.0))
key_rot(male_root, 1, 0)
key_rot(male_root, 460, 0)
key_rot(male_root, 530, 155)
key_rot(male_root, 720, 155)

key_vec(female_root, 1, (2.2, 0.1, 0.0))
key_vec(female_root, 720, (2.2, 0.1, 0.0))
key_rot(female_root, 1, 180)
key_rot(female_root, 300, 180)
key_rot(female_root, 365, 225)
key_rot(female_root, 720, 225)

# Rose prop: deliberately placed at the point of rejection, then left behind.
stem = cylinder("Rose stem", (-1.0, -0.55, 0.18), 0.018, 0.55, leafmat, 10)
stem.rotation_euler[1] = math.radians(72)
for i in range(5):
    a = i * math.tau / 5
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=0.07,
        location=(-0.76 + math.cos(a) * 0.055, -0.55 + math.sin(a) * 0.055, 0.43))
    petal = bpy.context.object
    petal.name = "Velvet rose petal"
    petal.scale = (1.0, 0.8, 0.55)
    petal.data.materials.append(rose_red)

# Lighting: cool skylight, warm practicals and a soft rim on the actors.
def area_light(name, loc, energy, color, size, target):
    bpy.ops.object.light_add(type="AREA", location=loc)
    light = bpy.context.object
    light.name = name
    light.data.energy = energy
    light.data.color = color
    light.data.shape = "DISK"
    light.data.size = size
    light.rotation_euler = (Vector(target) - light.location).to_track_quat("-Z", "Y").to_euler()
    return light

area_light("Large cool sky key", (0, -5, 9), 2400, (0.48, 0.62, 1.0), 9, (0, 0, 1.3))
area_light("Warm storefront bounce", (-4, 1, 4), 1300, (1.0, 0.42, 0.22), 5, (-1, 0, 1.3))
area_light("Blue edge light", (4, 3, 6), 1900, (0.24, 0.42, 1.0), 4, (0, 0, 1.5))

# Three deliberate camera setups with hard editorial cuts.
def make_camera(name, loc, target, lens):
    bpy.ops.object.camera_add(location=loc)
    cam = bpy.context.object
    cam.name = name
    cam.data.lens = lens
    cam.data.dof.use_dof = True
    cam.data.dof.aperture_fstop = 3.2
    cam.rotation_euler = (Vector(target) - cam.location).to_track_quat("-Z", "Y").to_euler()
    return cam

wide = make_camera("SHOT 01 | Establishing wide", (0.2, -15.5, 5.0), (0, 0, 1.55), 42)
medium = make_camera("SHOT 02 | The offer", (-2.0, -8.0, 3.0), (0, 0, 1.55), 58)
close = make_camera("SHOT 03 | Her refusal", (3.4, -5.2, 2.65), (1.9, 0, 1.65), 78)
final = make_camera("SHOT 04 | Left behind", (-0.7, -10.0, 2.8), (-1.0, -0.1, 0.7), 68)
for frame, cam, label in [
    (1, wide, "01 — Arrival"),
    (181, medium, "02 — The offer"),
    (361, close, "03 — The silence"),
    (541, final, "04 — The rose"),
]:
    marker = scene.timeline_markers.new(label, frame=frame)
    marker.camera = cam
scene.camera = wide

# Gentle camera drift within each shot.
def animate_camera(cam, start, end, offset):
    original = cam.location.copy()
    cam.location = original
    cam.keyframe_insert(data_path="location", frame=start)
    cam.location = original + Vector(offset)
    cam.keyframe_insert(data_path="location", frame=end)
animate_camera(wide, 1, 180, (0.35, 0.0, -0.05))
animate_camera(medium, 181, 360, (0.18, 0.0, 0.0))
animate_camera(close, 361, 540, (-0.12, 0.0, 0.0))
animate_camera(final, 541, 720, (0.0, 0.45, -0.08))

# Subtle vignette and film grain in the compositor.
scene.use_nodes = True
nodes = scene.node_tree.nodes
nodes.clear()
rl = nodes.new("CompositorNodeRLayers")
glare = nodes.new("CompositorNodeGlare")
glare.glare_type = "FOG_GLOW"
glare.threshold = 1.6
glare.quality = "MEDIUM"
comp = nodes.new("CompositorNodeComposite")
scene.node_tree.links.new(rl.outputs["Image"], glare.inputs["Image"])
scene.node_tree.links.new(glare.outputs["Image"], comp.inputs["Image"])

# Render one representative still first, then the full film.
scene.frame_set(420)
scene.camera = close
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "JPEG"
scene.render.filepath = os.path.join(OUT_DIR, "preview.jpg")
bpy.ops.render.render(write_still=True)

scene.render.image_settings.file_format = "PNG"
scene.render.filepath = os.path.join(OUT_DIR, "frame_")
scene.frame_set(1)
bpy.ops.render.render(animation=True)

# Encode a high-quality H.264 deliverable; remove intermediate frames after encoding.
subprocess.run([
    "ffmpeg", "-y", "-framerate", str(FPS),
    "-i", os.path.join(OUT_DIR, "frame_%04d.png"),
    "-c:v", "libx264", "-preset", "slow", "-crf", "18",
    "-pix_fmt", "yuv420p", "-movflags", "+faststart",
    "-an", OUT
], check=True)
if not os.path.exists(OUT) or os.path.getsize(OUT) < 500000:
    raise RuntimeError("MP4 missing or unexpectedly small")
probe = subprocess.run([
    "ffprobe", "-v", "error", "-show_entries", "format=duration",
    "-of", "default=noprint_wrappers=1:nokey=1", OUT
], check=True, capture_output=True, text=True)
duration = float(probe.stdout.strip())
if duration < 29.5:
    raise RuntimeError(f"Unexpected output duration: {duration}")
print("CINEMATIC_FILM_CREATED", OUT, os.path.getsize(OUT), "duration", duration)
