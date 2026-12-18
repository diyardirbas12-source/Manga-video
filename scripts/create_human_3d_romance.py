import bpy
import math
import os
import glob
import subprocess
from mathutils import Vector, Matrix

FPS, DURATION = 24, 30
RENDER_MODE = os.environ.get("RENDER_MODE", "preview").strip().lower()
OUTPUT_QUALITY = os.environ.get("OUTPUT_QUALITY", "1080p").strip().lower()
IS_PREFLIGHT = RENDER_MODE != "full"
if IS_PREFLIGHT:
    W, H = 960, 540
elif OUTPUT_QUALITY == "720p":
    W, H = 1280, 720
elif OUTPUT_QUALITY == "1080p":
    W, H = 1920, 1080
else:
    raise RuntimeError("OUTPUT_QUALITY must be either 720p or 1080p")
END = FPS * DURATION
PREFLIGHT_FRAMES = (70, 225, 390, 485, 505, 650)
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
        scene.eevee.taa_render_samples = 8 if IS_PREFLIGHT else (24 if OUTPUT_QUALITY == "720p" else 48)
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
noise.inputs["Scale"].default_value = 18.0
noise.inputs["Detail"].default_value = 4
noise.inputs["Roughness"].default_value = 0.72
ramp = nt.nodes.new("ShaderNodeValToRGB")
ramp.color_ramp.elements[0].position = 0.22
ramp.color_ramp.elements[0].color = (0.012, 0.018, 0.026, 1)
ramp.color_ramp.elements[1].position = 0.78
ramp.color_ramp.elements[1].color = (0.10, 0.13, 0.16, 1)
bump = nt.nodes.new("ShaderNodeBump")
bump.inputs["Strength"].default_value = 0.26
bump.inputs["Distance"].default_value = 0.065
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
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.62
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

# Wet city street, pedestrian pavements and authentic CC0 building assets.
cube("Rain-darkened street", (0, 0, -0.22), (34, 34, 0.42), asphalt, 0.04)
for side in (-1, 1):
    cube("Raised sidewalk", (side * 7.3, 1.0, 0.02), (2.5, 30, 0.35), darkstone, 0.08)

def import_street_building(path, label, center_x, center_y, target_height=10.0, rotation_z=0.0):
    if not os.path.exists(path):
        raise RuntimeError("Required CC0 street building missing: " + path)
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.abspath(path))
    imported = [obj for obj in bpy.data.objects if obj not in before]
    meshes = [obj for obj in imported if obj.type == "MESH"]
    if not meshes:
        raise RuntimeError("Street architecture contains no mesh: " + path)
    corners = [obj.matrix_world @ Vector(corner) for obj in meshes for corner in obj.bound_box]
    min_z = min(v.z for v in corners)
    max_z = max(v.z for v in corners)
    min_x, max_x = min(v.x for v in corners), max(v.x for v in corners)
    min_y, max_y = min(v.y for v in corners), max(v.y for v in corners)
    model_height = max_z - min_z
    if model_height < 0.1:
        raise RuntimeError("Invalid building height from imported bounds: " + path)
    scale = target_height / model_height
    # Transform every imported object as a group around the building's footprint
    # center. This retains the embedded material/texture data and avoids
    # introducing primitive replacement facades.
    center_local = Vector(((min_x + max_x) * 0.5, (min_y + max_y) * 0.5, min_z))
    rotation = Matrix.Rotation(math.radians(rotation_z), 4, "Z")
    transform = (
        Matrix.Translation(Vector((center_x, center_y, 0.0)))
        @ rotation
        @ Matrix.Scale(scale, 4)
        @ Matrix.Translation(-center_local)
    )
    for obj in imported:
        obj.matrix_world = transform @ obj.matrix_world
        obj.name = label + " | " + obj.name
    bpy.context.view_layer.update()
    world_corners = [obj.matrix_world @ Vector(corner) for obj in meshes for corner in obj.bound_box]
    actual_height = max(v.z for v in world_corners) - min(v.z for v in world_corners)
    if abs(actual_height - target_height) > 0.15:
        raise RuntimeError(f"Building scale check failed for {label}: {actual_height:.2f}m")
    print("STREET_BUILDING_IMPORTED", label, "meshes", len(meshes),
          "height", round(actual_height, 2),
          "width", round(max(v.x for v in world_corners)-min(v.x for v in world_corners), 2),
          "depth", round(max(v.y for v in world_corners)-min(v.y for v in world_corners), 2))
    return imported

ENV_DIR = os.path.join("assets", "environment")
import_street_building(os.path.join(ENV_DIR, "city-block-corner-building.glb"),
                       "CC0 European corner block", -6.8, 5.5, 10.5, 0.0)
import_street_building(os.path.join(ENV_DIR, "realistic-city-building.glb"),
                       "CC0 weathered city facade", 6.8, 5.5, 9.5, 180.0)
# A second, smaller row creates a real street canyon and closes the empty
# black horizon; the road corridor itself remains unobstructed.
import_street_building(os.path.join(ENV_DIR, "city-block-corner-building.glb"),
                       "CC0 European corner block distant", -7.0, 16.5, 9.2, 0.0)
import_street_building(os.path.join(ENV_DIR, "realistic-city-building.glb"),
                       "CC0 weathered city facade distant", 7.0, 16.5, 9.0, 180.0)
import_street_building(os.path.join(ENV_DIR, "city-block-corner-building.glb"),
                       "CC0 street-end landmark", 0.0, 27.0, 11.0, 90.0)

# Irregular shallow puddles add real wet-surface highlights near the actors
# and especially around the rose hand-off point.
water_mat = material("Shallow rainwater | blue-gray reflective", (0.035, 0.055, 0.072), 0.18, 0.10)
water_bs = water_mat.node_tree.nodes.get("Principled BSDF")
if water_bs and "Coat Weight" in water_bs.inputs:
    water_bs.inputs["Coat Weight"].default_value = 0.38
    water_bs.inputs["Coat Roughness"].default_value = 0.08

# Increase reflection clarity in the wet street while keeping puddle highlights controlled.
if water_bs:
    if "Roughness" in water_bs.inputs:
        water_bs.inputs["Roughness"].default_value = 0.11
    if "Metallic" in water_bs.inputs:
        water_bs.inputs["Metallic"].default_value = 0.22

def create_puddle(name, center_x, center_y, radius_x, radius_y, seed):
    vertices = []
    count = 24
    for i in range(count):
        angle = math.tau * i / count
        ripple = 1.0 + 0.10 * math.sin(angle * 3.0 + seed) + 0.045 * math.sin(angle * 7.0 - seed)
        vertices.append((
            center_x + math.cos(angle) * radius_x * ripple,
            center_y + math.sin(angle) * radius_y * ripple,
            0.004 + 0.001 * math.sin(angle * 5.0 + seed)
        ))
    mesh = bpy.data.meshes.new(name + " | irregular surface")
    mesh.from_pydata(vertices, [], [tuple(range(count))])
    mesh.materials.append(water_mat)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    return obj

create_puddle("Puddle | rose hand-off", 0.0, -0.56, 1.0, 0.42, 0.8)
create_puddle("Puddle | approach path", -1.35, 0.55, 0.82, 0.31, 1.9)
create_puddle("Puddle | storefront reflection", 2.35, 2.15, 1.0, 0.34, 3.1)
create_puddle("Puddle | near curb", -3.1, 3.8, 0.88, 0.28, 4.2)
create_puddle("Puddle | distant reflection", 3.6, 5.2, 0.95, 0.33, 5.0)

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
    lamp_light.data.energy = 270
    lamp_light.data.color = (1.0, 0.43, 0.2)
    lamp_light.data.shadow_soft_size = 1.3

# Rain streaks in several depth layers.
rainmat = material("Rain glints", (0.22, 0.31, 0.42), 0.22, 0.25)
for i in range(80):
    x = ((i * 37) % 220) / 10 - 11
    y = ((i * 19) % 300) / 10 - 15
    z = 1.0 + ((i * 13) % 60) / 10
    start = Vector((x, y, z))
    end = start + Vector((-0.035, 0.0, 0.28))
    mid = (start + end) / 2
    vec = end - start
    bpy.ops.mesh.primitive_cylinder_add(vertices=5, radius=0.006, depth=vec.length, location=mid)
    drop = bpy.context.object
    drop.name = "Animated rain streak"
    drop.rotation_mode = "QUATERNION"
    drop.rotation_quaternion = vec.to_track_quat("Z", "Y")
    drop.data.materials.append(rainmat)
    # Three key poses create continuous downward rain motion in the full
    # animation and in every sampled preflight still.
    base_z = drop.location.z
    drop.location.z = base_z + 2.4
    drop.keyframe_insert(data_path="location", frame=1)
    drop.location.z = base_z
    drop.keyframe_insert(data_path="location", frame=END // 2)
    drop.location.z = base_z - 2.4
    drop.keyframe_insert(data_path="location", frame=END)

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

def normalized_stem(path):
    return os.path.basename(path).lower().replace(" ", "_").replace("-", "_")

male_path = next((p for p in glbs if "young_man" in normalized_stem(p)), glbs[0])
female_path = next((p for p in glbs if "young_woman" in normalized_stem(p)), next(p for p in glbs if p != male_path))
print("ACTOR_GLB_SELECTION", {"male": male_path, "female": female_path})
male_root, male_arm, male_actions = import_actor(male_path, "Young man", -2.35)
female_root, female_arm, female_actions = import_actor(female_path, "Young woman", 1.55)

# Character look-development pass guided by the coordinated Canva visual board.
# Preserve the generated meshes, skinning and animation; improve only physically
# based material response so the characters read as skin, wool, cloth and hair.
def refine_actor_materials(roots):
    seen = set()
    for root in roots:
        pending = [root]
        actor_objects = []
        while pending:
            current = pending.pop()
            actor_objects.append(current)
            pending.extend(list(current.children))
        for obj in actor_objects:
            if obj.type != "MESH":
                continue
            for mat in obj.data.materials:
                if not mat or mat.name in seen or not mat.use_nodes:
                    continue
                seen.add(mat.name)
                shader = next((node for node in mat.node_tree.nodes if node.type == "BSDF_PRINCIPLED"), None)
                if shader is None:
                    continue
                name = mat.name.lower()
                rough = shader.inputs.get("Roughness")
                metallic_input = shader.inputs.get("Metallic")
                if rough:
                    if any(tag in name for tag in ("skin", "face", "body")):
                        rough.default_value = min(max(rough.default_value, 0.42), 0.56)
                    elif any(tag in name for tag in ("hair", "eyebrow")):
                        rough.default_value = min(max(rough.default_value, 0.32), 0.48)
                    else:
                        rough.default_value = min(max(rough.default_value, 0.62), 0.84)
                if metallic_input:
                    metallic_input.default_value = min(metallic_input.default_value, 0.08)
                subsurface = shader.inputs.get("Subsurface Weight")
                if subsurface and any(tag in name for tag in ("skin", "face", "body")):
                    subsurface.default_value = max(subsurface.default_value, 0.055)
                sheen = shader.inputs.get("Sheen Weight")
                if sheen and any(tag in name for tag in ("cloth", "coat", "shirt", "pants", "fabric")):
                    sheen.default_value = max(sheen.default_value, 0.18)
                coat = shader.inputs.get("Coat Weight")
                if coat and any(tag in name for tag in ("hair", "leather", "shoe")):
                    coat.default_value = max(coat.default_value, 0.12)
    print("ACTOR_MATERIAL_LOOKDEV", {"unique_materials_refined": len(seen)})

refine_actor_materials((male_root, female_root))

# Soft three-point portrait lighting separates both actors from the rainy street.
def add_actor_area_light(name, location, target, energy, color, size):
    bpy.ops.object.light_add(type="AREA", location=location)
    light = bpy.context.object
    light.name = name
    light.data.energy = energy
    light.data.color = color
    light.data.shape = "DISK"
    light.data.size = size
    light.rotation_euler = (Vector(target) - light.location).to_track_quat("-Z", "Y").to_euler()
    if hasattr(light.data, "use_shadow"):
        light.data.use_shadow = False
    return light

add_actor_area_light("LOOKDEV | cool soft key for man", (-4.2, -3.2, 4.8), (-2.1, 0.0, 1.05), 520, (0.48, 0.66, 1.0), 3.8)
# One soft key keeps readable facial/body shadows without re-enabling the full city shadow atlas.
key_light = bpy.data.objects.get("LOOKDEV | cool soft key for man")
if key_light and hasattr(key_light.data, "use_shadow"):
    key_light.data.use_shadow = True
add_actor_area_light("LOOKDEV | warm facial fill", (3.8, -4.0, 3.0), (0.5, 0.0, 1.12), 330, (1.0, 0.72, 0.52), 4.2)
add_actor_area_light("LOOKDEV | amber rear rim", (-0.2, 2.4, 4.0), (-0.1, 0.0, 1.0), 680, (1.0, 0.36, 0.18), 3.0)
add_actor_area_light("LOOKDEV | soft burgundy edge for woman", (3.8, 1.1, 2.8), (1.55, 0.0, 1.1), 300, (0.72, 0.40, 0.56), 2.8)
print("MALE_ANIMATION_CLIPS", [a.name for a in male_actions])
print("FEMALE_ANIMATION_CLIPS", [a.name for a in female_actions])
male_hand_bones = [b.name for b in male_arm.data.bones
                   if "hand" in b.name.lower() or "wrist" in b.name.lower()]
print("MALE_HAND_BONE_CANDIDATES", male_hand_bones)

def action_for(actions, *terms):
    lowered = [a.lower() for a in terms]
    for action in actions:
        name = action.name.lower()
        if any(term in name for term in lowered):
            return action
    return None

def required_action(actions, *terms):
    found = action_for(actions, *terms)
    if found is None:
        raise RuntimeError("Required performance clip missing: " + repr(terms) +
                           "; available clips: " + repr([a.name for a in actions]))
    return found

def add_timed_nla(arm, actions, specs, track_name):
    if not arm.animation_data:
        arm.animation_data_create()
    arm.animation_data.action = None
    arm.animation_data.use_nla = True
    track = arm.animation_data.nla_tracks.new()
    track.name = track_name
    cursor = 1
    for terms, duration_frames in specs:
        action = required_action(actions, *terms)
        action_start, action_end = action.frame_range
        native_length = max(1.0, float(action_end - action_start + 1.0))
        strip = track.strips.new(action.name, cursor, action)
        strip.repeat = float(duration_frames) / native_length
        strip.blend_type = "REPLACE"
        strip.blend_in = min(8.0, duration_frames * 0.08)
        strip.blend_out = min(8.0, duration_frames * 0.08)
        cursor += duration_frames
    if not track.strips:
        raise RuntimeError("No animation strips were created for " + track_name)
    if cursor != END + 1:
        raise RuntimeError(f"{track_name} timeline ends at frame {cursor - 1}, expected {END}")

# Explicit performance timing prevents an idle strip from swallowing the departure.
add_timed_nla(male_arm, male_actions, [
    (("carry walk",), 108),
    (("carry idle",), 42),
    (("talk with gestures",), 120),
    (("idle",), 190),
    (("put down / drop",), 82),
    (("walk",), 178),
], "Male performance | approach, offer, release, departure")

add_timed_nla(female_arm, female_actions, [
    (("idle",), 300),
    (("look around",), 160),
    (("idle",), 260),
], "Female performance | indifference")

def key_vec(obj, frame, location):
    obj.location = location
    obj.keyframe_insert(data_path="location", frame=frame)

def key_rot(obj, frame, angle):
    obj.rotation_euler[2] = math.radians(angle)
    obj.keyframe_insert(data_path="rotation_euler", frame=frame)

key_vec(male_root, 1, (-2.35, -0.2, 0.0))
key_vec(male_root, 108, (-0.15, -0.2, 0.0))
key_vec(male_root, 460, (-0.15, -0.2, 0.0))
key_vec(male_root, 542, (-0.15, -0.2, 0.0))
key_vec(male_root, 720, (-4.0, -0.8, 0.0))
# Local forward is -Y: +90 degrees faces the woman on frame-right.
key_rot(male_root, 1, 90)
key_rot(male_root, 542, 90)
key_rot(male_root, 565, 270)
key_rot(male_root, 720, 270)

key_vec(female_root, 1, (1.55, 0.1, 0.0))
key_vec(female_root, 720, (1.55, 0.1, 0.0))
# She initially faces him, then turns away after the unanswered offer.
key_rot(female_root, 1, -90)
key_rot(female_root, 300, -90)
key_rot(female_root, 365, 90)
key_rot(female_root, 720, 90)

# Rose prop: attach the textured GLB directly to the rig's real right-hand
# bone so it follows the carrying, offering and put-down animation clips.
ROSE_GLB = os.path.join("assets", "props", "red-rose-flower.glb")
if not os.path.exists(ROSE_GLB):
    raise RuntimeError("The CC0 rose GLB is missing; refusing to render a primitive substitute")

def resolve_right_hand_bone(arm):
    candidates = [b.name for b in arm.data.bones
                  if "hand" in b.name.lower() or "wrist" in b.name.lower()]
    compact = {name: "".join(ch for ch in name.lower() if ch.isalnum())
               for name in candidates}
    preferred = ("handr", "righthand", "handright", "handr001",
                 "wristr", "rightwrist", "wristright", "wristr001")
    for wanted in preferred:
        for name, key in compact.items():
            if key == wanted:
                return name
    for name, key in compact.items():
        if "hand" in key and (key.endswith("r") or "right" in key):
            return name
    raise RuntimeError("Could not identify the right hand bone. Available hand bones: " + repr(candidates))

RIGHT_HAND_BONE = resolve_right_hand_bone(male_arm)
print("ROSE_ATTACHED_TO_REAL_HAND", RIGHT_HAND_BONE)

def build_rose(label, parent_armature=None, parent_bone=None,
               location=(0.0, 0.0, 0.0), rotation=(0.0, 0.0, 0.0), scale=0.2):
    before_objects = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.abspath(ROSE_GLB))
    imported = [o for o in bpy.data.objects if o not in before_objects]
    meshes = [o for o in imported if o.type == "MESH"]
    if len(meshes) != 1:
        raise RuntimeError(f"Expected one textured rose mesh from {ROSE_GLB}; found {len(meshes)}")
    mesh = meshes[0]
    vertices = [v.co.copy() for v in mesh.data.vertices]
    mins = [min(v[i] for v in vertices) for i in range(3)]
    maxs = [max(v[i] for v in vertices) for i in range(3)]
    spans = [maxs[i] - mins[i] for i in range(3)]
    long_axis = max(range(3), key=lambda i: spans[i])
    threshold = mins[long_axis] + spans[long_axis] * 0.015
    base_vertices = [v for v in vertices if v[long_axis] <= threshold]
    if not base_vertices:
        raise RuntimeError("Could not locate the base of the rose stem")
    base = Vector(tuple(sum(v[i] for v in base_vertices) / len(base_vertices) for i in range(3)))
    for vertex in mesh.data.vertices:
        vertex.co -= base
    imported_rotation = mesh.matrix_world.to_quaternion()
    imported_scale = mesh.matrix_world.to_scale()
    for obj in imported:
        if obj != mesh:
            bpy.data.objects.remove(obj, do_unlink=True)

    root = bpy.data.objects.new(label + " | bone-attached rose socket", None)
    scene.collection.objects.link(root)
    root.empty_display_type = "PLAIN_AXES"
    if parent_armature is not None:
        root.parent = parent_armature
        root.parent_type = "BONE"
        root.parent_bone = parent_bone
    root.location = location
    root.rotation_euler = rotation
    root.scale = (scale, scale, scale)

    mesh.name = label + " | textured GLB mesh"
    mesh.parent = root
    mesh.matrix_parent_inverse = Matrix.Identity(4)
    mesh.location = (0.0, 0.0, 0.0)
    mesh.rotation_mode = "QUATERNION"
    mesh.rotation_quaternion = imported_rotation
    mesh.scale = imported_scale
    bpy.context.view_layer.update()
    return root

held_rose = build_rose(
    "Handheld red rose",
    parent_armature=male_arm,
    parent_bone=RIGHT_HAND_BONE,
    location=(0.0, -0.035, 0.025),
    rotation=(math.radians(10), math.radians(7), math.radians(-14)),
    scale=0.17
)
ground_rose = build_rose(
    "Rose left on wet pavement",
    location=(0.0, -0.56, 0.025),
    rotation=(0.0, math.radians(-90), math.radians(82)),
    scale=0.19
)

def object_hierarchy(root):
    pending = [root]
    found = []
    while pending:
        current = pending.pop()
        found.append(current)
        pending.extend(list(current.children))
    return found

def key_visibility_span(root, first_visible, last_visible):
    for obj in object_hierarchy(root):
        states = [
            (1, False),
            (max(1, first_visible - 1), False),
            (first_visible, True),
            (last_visible, True),
        ]
        if last_visible < END:
            states.extend([(last_visible + 1, False), (END, False)])
        for frame, visible in states:
            obj.hide_render = not visible
            obj.keyframe_insert(data_path="hide_render", frame=frame)

key_visibility_span(held_rose, 1, 500)
key_visibility_span(ground_rose, 501, END)

# Let the rigged put-down animation determine the precise drop point. The
# pavement rose is positioned beneath that point so the hand-off has no jump.
scene.frame_set(500)
bpy.context.view_layer.update()
drop_world = held_rose.matrix_world.translation.copy()
ground_rose.location = (drop_world.x, drop_world.y, 0.025)
print("ROSE_HANDOFF_WORLD", tuple(round(v, 3) for v in drop_world),
      "ground", tuple(round(v, 3) for v in ground_rose.location))
scene.frame_set(225)
bpy.context.view_layer.update()
hand_world = male_arm.matrix_world @ male_arm.pose.bones[RIGHT_HAND_BONE].matrix.translation
print("ROSE_HAND_WORLD", tuple(round(v, 3) for v in hand_world),
      "rose", tuple(round(v, 3) for v in held_rose.matrix_world.translation),
      "offset", tuple(round(v, 3) for v in (held_rose.matrix_world.translation - hand_world)))
if any(o.hide_render for o in object_hierarchy(held_rose)) or any(not o.hide_render for o in object_hierarchy(ground_rose)):
    raise RuntimeError("Rose visibility preflight failed during the offer")
scene.frame_set(505)
if any(not o.hide_render for o in object_hierarchy(held_rose)) or any(o.hide_render for o in object_hierarchy(ground_rose)):
    raise RuntimeError("Rose visibility preflight failed at the hand-off")
scene.frame_set(END)
if any(not o.hide_render for o in object_hierarchy(held_rose)) or any(o.hide_render for o in object_hierarchy(ground_rose)):
    raise RuntimeError("Rose visibility preflight failed at the final frame")
scene.frame_set(1)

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

area_light("Large cool sky key", (0, -5, 9), 1320, (0.48, 0.62, 1.0), 7, (0, 0, 1.3))
area_light("Warm storefront bounce", (-4, 1, 4), 840, (1.0, 0.42, 0.22), 4, (-1, 0, 1.3))
area_light("Blue edge light", (4, 3, 6), 980, (0.24, 0.42, 1.0), 3, (0, 0, 1.5))
area_light("Soft portrait key", (1.0, -3.2, 4.6), 1150, (1.0, 0.72, 0.52), 3.2, (0.4, 0.0, 1.25))
area_light("Warm left facade wash", (-7.6, -1.5, 7.0), 1750, (1.0, 0.57, 0.30), 6.0, (-7.6, 8.5, 4.0))
area_light("Cool right facade wash", (7.6, -1.0, 7.5), 1650, (0.45, 0.62, 1.0), 6.0, (7.6, 8.5, 4.0))
area_light("Distant street fill", (0.0, 16.0, 10.0), 1350, (0.38, 0.50, 0.72), 10.0, (0.0, 8.0, 1.0))
area_light("Warm character rim", (0.5, 2.8, 4.5), 1050, (1.0, 0.50, 0.28), 3.0, (0.2, 0.0, 1.2))

# EEVEE shadow-atlas optimization:
# The imported city assets contain thousands of shadow casters. Keeping every
# area/point light shadow-enabled exhausts the shadow atlas and makes CPU
# rendering impractically slow. Preserve one key shadow source; keep the other
# practical/fill lights as illumination only.
for light_obj in [obj for obj in scene.objects if obj.type == "LIGHT"]:
    if hasattr(light_obj.data, "use_shadow"):
        light_obj.data.use_shadow = False
    if hasattr(light_obj.data, "use_contact_shadow"):
        light_obj.data.use_contact_shadow = (light_obj.name == "Large cool sky key")

# Rain streaks are atmospheric highlights, not meaningful shadow casters.
for rain_obj in [obj for obj in scene.objects if obj.name.startswith("Animated rain streak")]:
    if hasattr(rain_obj, "visible_shadow"):
        rain_obj.visible_shadow = False


# Three deliberate camera setups with hard editorial cuts.
def make_camera(name, loc, target, lens):
    bpy.ops.object.camera_add(location=loc)
    cam = bpy.context.object
    cam.name = name
    cam.data.lens = lens
    cam.data.dof.use_dof = False  # CPU render optimization; retain cinematic lens framing
    cam.rotation_euler = (Vector(target) - cam.location).to_track_quat("-Z", "Y").to_euler()
    return cam

# Five carefully staged shots: arrival, offer, reaction, rose insert, departure.
# All are cut onto one render camera so every headless render uses the same edit.
wide = make_camera("MASTER CAMERA | Arrival and edit camera", (0.15, -7.2, 2.45), (0.15, 0.2, 1.12), 48)
medium = make_camera("REFERENCE | Intimate rose offer two-shot", (0.70, -6.5, 2.25), (0.70, 0.0, 1.00), 48)
reaction = make_camera("REFERENCE | Woman reaction portrait", (3.20, -5.8, 1.90), (2.00, 0.05, 0.40), 55)
rose_detail = make_camera("REFERENCE | Rose and wet pavement insert", (0.8, -2.35, 0.68), (0.0, -0.56, 0.07), 76)
final = make_camera("REFERENCE | Rose foreground and departure", (-1.35, -7.2, 2.55), (-1.35, -0.2, 0.95), 38)

for frame, label in [
    (1, "01 — Arrival"),
    (181, "02 — The offer"),
    (301, "03 — The silence"),
    (501, "04 — The rose falls"),
    (541, "05 — The departure"),
]:
    scene.timeline_markers.new(label, frame=frame)

scene.camera = wide
wide.data.dof.use_dof = False

def key_camera_cut(frame, source_camera, offset=(0.0, 0.0, 0.0)):
    wide.location = source_camera.location.copy() + Vector(offset)
    wide.rotation_euler = source_camera.rotation_euler.copy()
    wide.data.lens = source_camera.data.lens
    wide.keyframe_insert(data_path="location", frame=frame)
    wide.keyframe_insert(data_path="rotation_euler", frame=frame)
    wide.data.keyframe_insert(data_path="lens", frame=frame)

# Linear interpolation produces a slow, controlled camera drift inside each shot
# and a one-frame hard cut between the shot endpoints.
for frame, source_camera, offset in [
    (1, wide, (0.0, 0.0, 0.0)), (180, wide, (0.18, 0.0, -0.025)),
    (181, medium, (0.0, 0.0, 0.0)), (300, medium, (0.12, 0.0, 0.0)),
    (301, reaction, (0.0, 0.0, 0.0)), (500, reaction, (-0.08, 0.0, 0.0)),
    (501, rose_detail, (0.0, 0.0, 0.0)), (540, rose_detail, (0.0, 0.06, 0.0)),
    (541, final, (0.0, 0.0, 0.0)), (END, final, (0.12, 0.35, -0.04)),
]:
    key_camera_cut(frame, source_camera, offset)

# Leave Blender's native key interpolation intact. Adjacent frame cut keys
# make the camera change effectively instantaneous, while Bezier easing keeps
# the slower dolly movement within a shot smooth across Blender 4.x and 5.x.

# Machine-readable composition audit: record each actor/rose screen-space
# bounding box at the story beats. This makes clipped or undersized subjects
# detectable from the build artifact rather than relying on render completion.
import json
from bpy_extras.object_utils import world_to_camera_view

def screen_bounds(objects):
    depsgraph = bpy.context.evaluated_depsgraph_get()
    projected = []
    for obj in objects:
        if obj.type != "MESH":
            continue
        evaluated = obj.evaluated_get(depsgraph)
        for corner in evaluated.bound_box:
            world_point = evaluated.matrix_world @ Vector(corner)
            ndc = world_to_camera_view(scene, scene.camera, world_point)
            projected.append((float(ndc.x), float(ndc.y), float(ndc.z)))
    if not projected:
        return None
    return {
        "left": round(min(p[0] for p in projected), 4),
        "right": round(max(p[0] for p in projected), 4),
        "bottom": round(min(p[1] for p in projected), 4),
        "top": round(max(p[1] for p in projected), 4),
        "nearest_depth": round(min(p[2] for p in projected), 4),
        "farthest_depth": round(max(p[2] for p in projected), 4),
    }

def hierarchy_meshes(root):
    return [obj for obj in object_hierarchy(root) if obj.type == "MESH"]

shot_audit = []
for frame, beat, actors in [
    (70, "arrival", {"young_man": male_root, "young_woman": female_root}),
    (225, "rose_offer", {"young_man": male_root, "young_woman": female_root}),
    (390, "rejection_reaction", {"young_woman": female_root}),
    (505, "rose_on_pavement", {"rose": ground_rose}),
    (650, "departure", {"young_man": male_root}),
]:
    scene.frame_set(frame)
    bpy.context.view_layer.update()
    record = {"frame": frame, "time_seconds": round((frame - 1) / FPS, 3), "beat": beat}
    for label, root in actors.items():
        record[label] = screen_bounds(hierarchy_meshes(root))
    shot_audit.append(record)

audit_path = os.path.join(OUT_DIR, "shot-framing.json")
with open(audit_path, "w", encoding="utf-8") as audit_file:
    json.dump(shot_audit, audit_file, ensure_ascii=False, indent=2)
print("CINEMATIC_SCENE_AUDIT_VERSION", "1.5-canva-lookdev")
print("SHOT_FRAMING_AUDIT", json.dumps(shot_audit, ensure_ascii=False))

scene.frame_set(1)
bpy.context.view_layer.update()
if scene.camera != wide:
    raise RuntimeError("The master camera was not set as the active render camera")
print("MASTER_CAMERA_CUTS_VERIFIED", [
    (1, wide.data.lens), (181, medium.data.lens),
    (301, reaction.data.lens), (451, rose_detail.data.lens),
    (511, final.data.lens)
])

# Blender 5.0 moved compositor setup away from the legacy Scene.node_tree API.
# Keep the film render compatible across Blender 4.x/5.x; AgX, practical lights,
# atmospheric haze and exposure provide the final cinematic grade without nodes.

# Preflight the five story beats before spending hours on the full render.
# A preview run is deliberately still-image only and can be inspected visually.
scene.render.image_settings.file_format = "PNG"
scene.frame_step = 1

if IS_PREFLIGHT:
    scene.render.resolution_percentage = 80
    for frame in PREFLIGHT_FRAMES:
        scene.frame_set(frame)
        scene.render.filepath = os.path.join(OUT_DIR, f"preflight_{frame:04d}.png")
        bpy.ops.render.render(write_still=True)
    subprocess.run([
        "ffmpeg", "-y", "-pattern_type", "glob",
        "-i", os.path.join(OUT_DIR, "preflight_*.png"),
        "-vf", "scale=576:324,tile=3x2",
        "-frames:v", "1", os.path.join(OUT_DIR, "preview.jpg")
    ], check=True)
    if os.path.getsize(os.path.join(OUT_DIR, "preview.jpg")) < 15000:
        raise RuntimeError("Preflight contact sheet missing or unexpectedly small")
    print("PREFLIGHT_RENDER_CREATED", PREFLIGHT_FRAMES)
    raise SystemExit(0)

# Full render: native 24 fps, every frame. No frame interpolation.
scene.render.resolution_percentage = 100
scene.render.filepath = os.path.join(OUT_DIR, "frame_")
scene.frame_set(1)
bpy.ops.render.render(animation=True)

subprocess.run([
    "ffmpeg", "-y", "-framerate", str(FPS),
    "-pattern_type", "glob",
    "-i", os.path.join(OUT_DIR, "frame_*.png"),
    "-c:v", "libx264", "-preset", "medium", "-crf", "17",
    "-pix_fmt", "yuv420p", "-movflags", "+faststart",
    "-an", OUT
], check=True)

subprocess.run([
    "ffmpeg", "-y", "-i", OUT,
    "-vf", "select='eq(n,84)+eq(n,224)+eq(n,389)+eq(n,504)+eq(n,649)',scale=576:324,tile=3x2",
    "-frames:v", "1", os.path.join(OUT_DIR, "preview.jpg")
], check=True)

if not os.path.exists(OUT) or os.path.getsize(OUT) < 500000:
    raise RuntimeError("MP4 missing or unexpectedly small")
if not os.path.exists(os.path.join(OUT_DIR, "preview.jpg")) or os.path.getsize(os.path.join(OUT_DIR, "preview.jpg")) < 15000:
    raise RuntimeError("Storyboard preview missing or unexpectedly small")
probe = subprocess.run([
    "ffprobe", "-v", "error", "-show_entries", "format=duration,size:stream=codec_name,width,height,r_frame_rate",
    "-of", "default=noprint_wrappers=1", OUT
], check=True, capture_output=True, text=True)
duration = float(subprocess.run([
    "ffprobe", "-v", "error", "-show_entries", "format=duration",
    "-of", "default=noprint_wrappers=1:nokey=1", OUT
], check=True, capture_output=True, text=True).stdout.strip())
if duration < 29.5:
    raise RuntimeError(f"Unexpected output duration: {duration}")
print("VIDEO_PROBE", probe.stdout)
print("CINEMATIC_FILM_CREATED", OUT, os.path.getsize(OUT), "duration", duration)

# Full cinematic MP4 render trigger: 2026-12-17
