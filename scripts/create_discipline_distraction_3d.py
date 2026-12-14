import bpy, math, os, glob, subprocess
from mathutils import Vector

# Cinematic 3D adaptation of the supplied Discipline / Distraction reference.
W, H, FPS, DURATION = 720, 1280, 24, 36
END = FPS * DURATION
OUT = os.environ.get("OUTPUT_MP4", "output/discipline-distraction-3d.mp4")
OUT_DIR = os.path.dirname(os.path.abspath(OUT))
os.makedirs(OUT_DIR, exist_ok=True)

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
scene = bpy.context.scene
# Blender's Eevee engine identifier changed across major releases.
available_engines = bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items.keys()
if "BLENDER_EEVEE_NEXT" in available_engines:
    scene.render.engine = "BLENDER_EEVEE_NEXT"
elif "BLENDER_EEVEE" in available_engines:
    scene.render.engine = "BLENDER_EEVEE"
elif "CYCLES" in available_engines:
    scene.render.engine = "CYCLES"
else:
    raise RuntimeError(f"No supported render engine found: {tuple(available_engines)}")

# Keep the original Eevee look while making CPU-only CI rendering practical.
# Blender's defaults (64 TAA + 64 volumetric samples) are excessive for this
# portrait animation; the final MP4 is still encoded at the original 720x1280.
if scene.render.engine in {"BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"}:
    eevee = scene.eevee
    if hasattr(eevee, "taa_render_samples"):
        eevee.taa_render_samples = 16
    if hasattr(eevee, "volumetric_samples"):
        eevee.volumetric_samples = 16
    if hasattr(eevee, "volumetric_tile_size"):
        eevee.volumetric_tile_size = "16"
    if hasattr(eevee, "use_volumetric_shadows"):
        eevee.use_volumetric_shadows = False

scene.render.resolution_x, scene.render.resolution_y = W, H
scene.render.resolution_percentage = 100
scene.render.fps = FPS
scene.frame_end = END
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"
scene.render.film_transparent = False
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.view_settings.exposure = -0.25
scene.render.image_settings.compression = 18
scene.render.threads_mode = "FIXED"
scene.render.threads = 4
scene.render.use_file_extension = True
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"

def mat(name, color, rough=0.55, metal=0.0, emission=None, strength=0.0):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    m.use_nodes = True
    p = m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = (*color, 1)
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metal
    if emission:
        p.inputs["Emission Color"].default_value = (*emission, 1)
        p.inputs["Emission Strength"].default_value = strength
    return m

def cube(name, loc, scale, material, bevel=0.04):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object
    o.name = name
    o.dimensions = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.data.materials.append(material)
    if bevel:
        b = o.modifiers.new("Machined bevels", "BEVEL")
        b.width = bevel
        b.segments = 3
        o.modifiers.new("Weighted corner normals", "WEIGHTED_NORMAL")
    return o

def cylinder(name, loc, radius, depth, material, vertices=24, rotation=None):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth, location=loc)
    o = bpy.context.object
    o.name = name
    o.data.materials.append(material)
    if rotation:
        o.rotation_euler = rotation
    b = o.modifiers.new("Edge bevel", "BEVEL")
    b.width = min(radius * 0.16, 0.035)
    b.segments = 2
    o.modifiers.new("Weighted normals", "WEIGHTED_NORMAL")
    return o

def sphere(name, loc, scale, material):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, location=loc)
    o = bpy.context.object
    o.name = name
    o.scale = scale
    o.data.materials.append(material)
    bpy.ops.object.shade_smooth()
    return o

def text_obj(body, loc, size, material, name):
    c = bpy.data.curves.new(name, "FONT")
    c.body = body
    c.size = size
    c.extrude = 0.003
    c.bevel_depth = 0.001
    o = bpy.data.objects.new(name, c)
    scene.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = (math.radians(90), 0, 0)
    o.data.materials.append(material)
    return o

def action_fcurves(owner):
    """Return F-curves for an animated ID on Blender 4.4+ and 5.x."""
    animation = getattr(owner, "animation_data", None)
    if not animation or not animation.action:
        return []
    action = animation.action
    if bpy.app.version >= (5, 0, 0):
        slot = getattr(animation, "action_slot", None)
        if slot is None:
            return []
        from bpy_extras.anim_utils import action_get_channelbag_for_slot
        channelbag = action_get_channelbag_for_slot(action, slot)
        return channelbag.fcurves if channelbag else []
    return action.fcurves

# Palette: charcoal architectural space, disciplined cool white, temptation violet / amber.
floor_mat = mat("Graphite polished floor", (0.018, 0.025, 0.039), 0.23, 0.38)
step_mat = mat("Brushed dark concrete", (0.12, 0.15, 0.19), 0.48, 0.22)
step_edge = mat("Stair edge metal", (0.38, 0.46, 0.54), 0.26, 0.78)
rail_mat = mat("Blackened steel", (0.025, 0.035, 0.05), 0.24, 0.82)
white_glow = mat("Discipline luminous lettering", (0.82, 0.91, 1.0), 0.25, 0.1, (0.55, 0.75, 1.0), 1.8)
violet_glow = mat("Distraction violet", (0.32, 0.07, 0.65), 0.24, 0.1, (0.42, 0.06, 1.0), 2.8)
amber_glow = mat("Temptation amber", (0.85, 0.27, 0.035), 0.25, 0.05, (1.0, 0.15, 0.015), 2.0)
phone_mat = mat("Phone glass", (0.006, 0.014, 0.028), 0.12, 0.4)
screen_mat = mat("Phone screen", (0.02, 0.12, 0.28), 0.18, 0.1, (0.015, 0.18, 0.65), 2.4)
gold = mat("Coin gold", (0.72, 0.43, 0.08), 0.24, 0.78)
food_mat = mat("Warm snack", (0.55, 0.19, 0.035), 0.4)
black = mat("Deep shadow", (0.006, 0.009, 0.016), 0.92)

# Environment / floor.
cube("Infinite dark stage", (2.8, 0.0, -0.34), (28, 22, 0.55), floor_mat, 0.12)
# Back wall gives the scene depth without clutter.
cube("Rear architectural wall", (2.8, 5.2, 5.0), (28, 0.45, 11), black, 0.1)
for x in [-7, -3, 1, 5, 9, 13]:
    cube("Vertical wall rib", (x, 4.93, 5.0), (0.055, 0.08, 10.0), rail_mat, 0.015)

# Staircase: broad, individually modeled steps with metal nosings and twin rails.
step_count = 18
run, rise = 0.56, 0.205
for i in range(step_count):
    x = i * run
    z = i * rise
    cube(f"Stair tread {i+1:02d}", (x, 0.0, z + 0.10), (run + 0.025, 3.7, 0.20), step_mat, 0.035)
    cube(f"Stair nosing {i+1:02d}", (x + run*0.47, -0.005, z + 0.19), (0.055, 3.73, 0.035), step_edge, 0.012)
# Side stringers and rails.
for side in [-1, 1]:
    cylinder("Stair stringer", (4.75, side*1.93, 1.72), 0.075, 10.5, rail_mat, 16, (0, math.radians(19), 0))
    for i in range(0, step_count, 2):
        x = i * run
        z = i * rise + 0.5
        cylinder("Railing upright", (x, side*1.93, z), 0.035, 1.0, rail_mat, 12)
    cylinder("Continuous handrail", (4.75, side*1.93, 2.18), 0.065, 10.5, step_edge, 16, (0, math.radians(19), 0))

# A clear, vertical discipline beacon at the top landing.
cube("Upper landing", (10.4, 0, 3.82), (3.4, 4.0, 0.24), step_mat, 0.06)
text_obj("DISCIPLINE", (8.75, -2.05, 5.45), 0.54, white_glow, "DISCIPLINE title")
# Distraction portal behind the stairs.
cube("Distraction portal frame", (3.7, 3.9, 3.3), (3.1, 0.18, 5.5), violet_glow, 0.08)
cube("Portal dark inset", (3.7, 3.78, 3.3), (2.8, 0.10, 5.2), black, 0.03)
text_obj("DISTRACTION", (2.2, 3.62, 5.1), 0.43, violet_glow, "DISTRACTION title")

# Temptation props staged along the route, each with a small animated pulse.
phone = cube("Glowing smartphone", (0.9, -2.45, 0.85), (0.55, 0.10, 0.95), phone_mat, 0.07)
phone.rotation_euler[1] = math.radians(-18)
cube("Phone display", (0.9, -2.515, 0.86), (0.46, 0.018, 0.78), screen_mat, 0.025)
sphere("Phone notification", (1.05, -2.55, 1.12), (0.07, 0.025, 0.07), amber_glow)
# Gaming controller.
controller = sphere("Game controller body", (3.1, -2.35, 1.12), (0.62, 0.20, 0.25), violet_glow)
for x in [2.83, 3.35]:
    sphere("Controller thumbstick", (x, -2.55, 1.27), (0.09, 0.05, 0.09), gold)
# Snack / comfort temptation.
cube("Snack tray", (5.5, -2.3, 0.58), (1.1, 0.65, 0.12), gold, 0.035)
for i in range(3):
    sphere("Snack piece", (5.18 + i*0.30, -2.3, 0.78), (0.19, 0.13, 0.12), food_mat)
# Coins in a small pile.
for i in range(5):
    cylinder("Gold coin", (6.9 + (i%2)*0.16, -2.25, 0.48 + (i//2)*0.055), 0.13, 0.045, gold, 32)
# Floating icon-like symbols, softly animated.
for idx, (x, z) in enumerate([(0.9, 2.0), (3.1, 2.55), (5.5, 2.8), (7.2, 3.8)]):
    orb = sphere("Distraction energy orb", (x, -2.8, z), (0.15, 0.15, 0.15), violet_glow if idx%2 else amber_glow)
    orb.keyframe_insert(data_path="location", frame=1)
    orb.location.z += 0.22
    orb.keyframe_insert(data_path="location", frame=36)
    orb.location.z -= 0.22
    orb.keyframe_insert(data_path="location", frame=72)
    if orb.animation_data:
        for fc in action_fcurves(orb):
            for kp in fc.keyframe_points:
                kp.interpolation = "SINE"
            fc.modifiers.new("CYCLES")

# Generate and import rigged human models. The workflow creates these with Ara3D.
glbs = sorted(set(glob.glob("characters/**/*.glb", recursive=True) + glob.glob("characters/*.glb")))
if len(glbs) < 2:
    raise RuntimeError("Two licensed rigged GLB human characters are required; no procedural body fallback is allowed.")

def import_actor(path, label, position, scale_target=1.75):
    before = set(bpy.data.objects)
    old_actions = set(bpy.data.actions)
    bpy.ops.import_scene.gltf(filepath=os.path.abspath(path))
    imported = [o for o in bpy.data.objects if o not in before]
    armatures = [o for o in imported if o.type == "ARMATURE"]
    meshes = [o for o in imported if o.type == "MESH"]
    actions = [a for a in bpy.data.actions if a not in old_actions]
    if not armatures or not meshes or not actions:
        raise RuntimeError(f"GLB {path} lacks a skinned mesh, armature, or baked animation.")
    root = bpy.data.objects.new(label + " motion root", None)
    scene.collection.objects.link(root)
    root.empty_display_type = "PLAIN_AXES"
    root.location = position
    for obj in imported:
        matrix = obj.matrix_world.copy()
        obj.parent = root
        obj.matrix_world = matrix
    coords = [obj.matrix_world @ Vector(corner) for obj in meshes for corner in obj.bound_box]
    height = max(v.z for v in coords) - min(v.z for v in coords)
    if height <= 0.01:
        raise RuntimeError("Imported human model has invalid height.")
    factor = scale_target / height
    root.scale = (factor, factor, factor)
    arm = armatures[0]
    arm.name = label + " humanoid rig"
    return root, arm, actions

male_path = next((p for p in glbs if "detective" in os.path.basename(p).lower()), glbs[0])
female_path = next((p for p in glbs if ("female" in os.path.basename(p).lower() or "executive" in os.path.basename(p).lower()) and p != male_path), next(p for p in glbs if p != male_path))

def find_action(actions, terms):
    for term in terms:
        a = next((a for a in actions if term in a.name.lower()), None)
        if a:
            return a
    return None

def set_nla(arm, actions, walk=True, walk_until=260):
    walk_action = find_action(actions, ["walk", "walking"]) if walk else None
    idle_action = find_action(actions, ["idle", "standing"])
    if not idle_action:
        idle_action = actions[0]
    if not arm.animation_data:
        arm.animation_data_create()
    arm.animation_data.action = None
    arm.animation_data.use_nla = True
    track = arm.animation_data.nla_tracks.new()
    track.name = "Performance"
    start = 1
    if walk_action:
        walk_duration = max(1.0, float(walk_action.frame_range[1] - walk_action.frame_range[0]))
        walk_strip = track.strips.new("Walk cycle", start, walk_action)
        walk_strip.repeat = max(1.0, (walk_until - start) / walk_duration)
        walk_strip.blend_in = 8
        walk_strip.blend_out = 0
        # NLA frame_end can lag behind repeat updates in Blender 5; use the
        # planned transition frame to keep the next strip outside this strip.
        start = int(walk_until) + 1
    idle_duration = max(1.0, float(idle_action.frame_range[1] - idle_action.frame_range[0]))
    idle = track.strips.new("Idle / reaction", start, idle_action)
    idle.repeat = max(1.0, (END - start) / idle_duration)
    idle.blend_in = 10
    idle.blend_out = 10
    if not track.strips:
        raise RuntimeError("Could not build animation track.")

climber, climber_rig, climber_actions = import_actor(male_path, "DISCIPLINE climber", (-0.45, -0.1, 0.0))
distractor, distractor_rig, distractor_actions = import_actor(female_path, "DISTRACTION figure", (4.0, 0.35, 1.45))
set_nla(climber_rig, climber_actions, True, walk_until=260)
set_nla(distractor_rig, distractor_actions, False)

# Root motion follows the stair incline. The walk cycle covers the ascent; then the actor pauses at the landing.
def key_location(obj, frame, xyz):
    obj.location = xyz
    obj.keyframe_insert(data_path="location", frame=frame)
def key_rotation(obj, frame, angle):
    obj.rotation_euler[2] = math.radians(angle)
    obj.keyframe_insert(data_path="rotation_euler", frame=frame)

key_location(climber, 1, (-1.45, -0.1, 0.0))
key_location(climber, 260, (7.15, -0.1, 2.665))
key_location(climber, 864, (7.15, -0.1, 2.665))
key_rotation(climber, 1, 0)
key_rotation(climber, 260, 0)
key_rotation(climber, 864, 0)
key_location(distractor, 1, (4.0, 0.35, 1.45))
key_location(distractor, 864, (4.0, 0.35, 1.45))
key_rotation(distractor, 1, 180)
key_rotation(distractor, 864, 180)

# Smooth interpolation for every transform channel.
for obj in [climber, distractor]:
    if obj.animation_data and obj.animation_data.action:
        for fc in action_fcurves(obj):
            for kp in fc.keyframe_points:
                kp.interpolation = "BEZIER"
                kp.handle_left_type = "AUTO_CLAMPED"
                kp.handle_right_type = "AUTO_CLAMPED"

# Cinematic lighting: cool key, warm rim, violet portal spill.
def area(name, loc, target, energy, color, size):
    bpy.ops.object.light_add(type="AREA", location=loc)
    o = bpy.context.object
    o.name = name
    o.data.energy = energy
    o.data.color = color
    o.data.shape = "DISK"
    o.data.size = size
    o.rotation_euler = (Vector(target)-o.location).to_track_quat("-Z", "Y").to_euler()
    return o
area("Cool key light", (1, -8, 10), (3, 0, 2), 2600, (0.52, 0.68, 1.0), 8)
area("Warm stair rim", (10, 1, 8), (5, 0, 2), 2200, (1.0, 0.48, 0.2), 6)
area("Violet distraction spill", (3, 2.5, 5), (3, 0, 2), 1100, (0.38, 0.12, 1.0), 3)
area("Front character fill", (-3, -5, 4), (1, 0, 1.4), 900, (0.8, 0.88, 1.0), 5)

# Vertical portrait camera, with a slow push-in and a slight tracking move.
bpy.ops.object.camera_add(location=(4.1, -18.5, 7.3))
cam = bpy.context.object
cam.name = "Portrait cinematic camera"
cam.data.lens = 48
cam.data.dof.use_dof = False
cam.rotation_euler = (Vector((4.1, 0.0, 2.5))-cam.location).to_track_quat("-Z", "Y").to_euler()
scene.camera = cam
cam.location = (4.1, -18.5, 7.3)
cam.keyframe_insert(data_path="location", frame=1)
cam.location = (4.7, -16.8, 7.0)
cam.keyframe_insert(data_path="location", frame=864)
for fc in action_fcurves(cam):
    for kp in fc.keyframe_points:
        kp.interpolation = "BEZIER"
        kp.handle_left_type = "AUTO_CLAMPED"
        kp.handle_right_type = "AUTO_CLAMPED"

# Subtle volumetric haze for depth.
vol = bpy.data.materials.new("Atmospheric haze")
vol.use_nodes = True
nodes = vol.node_tree.nodes
nodes.clear()
out = nodes.new("ShaderNodeOutputMaterial")
volume = nodes.new("ShaderNodeVolumePrincipled")
volume.inputs["Density"].default_value = 0.012
volume.inputs["Anisotropy"].default_value = 0.35
vol.node_tree.links.new(volume.outputs["Volume"], out.inputs["Volume"])
cube("Haze volume", (3.0, 0.0, 5.0), (25, 18, 12), vol, 0)

# Representative preview frame and complete render.
scene.frame_set(420)
scene.render.resolution_percentage = 75
scene.render.image_settings.file_format = "JPEG"
scene.render.filepath = os.path.join(OUT_DIR, "preview.jpg")
bpy.ops.render.render(write_still=True)

# Render the source frames at 75% and upscale with a high-quality Lanczos
# filter during encoding. This preserves the published 720x1280 dimensions.
scene.render.resolution_percentage = 75
scene.render.image_settings.file_format = "PNG"
scene.render.filepath = os.path.join(OUT_DIR, "frame_")
scene.frame_step = 2
scene.frame_set(1)
bpy.ops.render.render(animation=True)

# Encode at 12 fps then motion-interpolate to 24 fps for smoother playback.
subprocess.run([
    "ffmpeg", "-y", "-framerate", "12", "-pattern_type", "glob",
    "-i", os.path.join(OUT_DIR, "frame_*.png"),
    "-vf", "minterpolate=fps=24:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1,scale=720:1280:flags=lanczos",
    "-c:v", "libx264", "-preset", "medium", "-crf", "17",
    "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-an", OUT
], check=True)

probe = subprocess.run([
    "ffprobe", "-v", "error", "-show_entries", "format=duration:stream=width,height,avg_frame_rate",
    "-of", "json", OUT
], check=True, capture_output=True, text=True)
import json
data = json.loads(probe.stdout)
duration = float(data["format"]["duration"])
stream = data["streams"][0]
if duration < 35.5 or int(stream["width"]) != W or int(stream["height"]) != H:
    raise RuntimeError(f"Quality gate failed: duration={duration}, stream={stream}")
if stream.get("avg_frame_rate") != f"{FPS}/1":
    raise RuntimeError(f"Quality gate failed: expected {FPS} fps, got {stream.get('avg_frame_rate')}")
if os.path.getsize(OUT) < 1_000_000:
    raise RuntimeError("Quality gate failed: MP4 is unexpectedly small.")
if not os.path.exists(os.path.join(OUT_DIR, "preview.jpg")):
    raise RuntimeError("Quality gate failed: preview frame missing.")
print("QUALITY_GATE_PASSED", OUT, os.path.getsize(OUT), duration, stream)
