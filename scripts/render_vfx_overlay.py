#!/usr/bin/env python3
"""Build a transparent Blender effects pass from track_vfx_subjects.py output."""
from __future__ import annotations

import argparse
import json
import math
import random
import sys
from pathlib import Path

import bpy


def arguments():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tracking", required=True)
    parser.add_argument("--output-dir", default="output/effects/overlays")
    parser.add_argument("--texture-dir", default="assets/effects/textures")
    parser.add_argument("--blend-output", default="output/effects/blender/wedding-vfx-scene.blend")
    return parser.parse_args(argv)


def emission_material(name, color, strength, noise_path=None):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1.0)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    nodes.clear()
    links = mat.node_tree.links
    emission = nodes.new("ShaderNodeEmission")
    emission.inputs["Color"].default_value = (*color, 1.0)
    emission.inputs["Strength"].default_value = strength
    if noise_path is not None:
        texcoord = nodes.new("ShaderNodeTexCoord")
        image = nodes.new("ShaderNodeTexImage")
        image.image = bpy.data.images.load(str(Path(noise_path).resolve()), check_existing=True)
        image.extension = "REPEAT"
        ramp = nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.0
        ramp.color_ramp.elements[0].color = (0.32, 0.32, 0.32, 1.0)
        ramp.color_ramp.elements[1].position = 1.0
        ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
        links.new(texcoord.outputs["Generated"], image.inputs["Vector"])
        links.new(image.outputs["Color"], ramp.inputs["Fac"])
        links.new(ramp.outputs["Color"], emission.inputs["Strength"])
    output = nodes.new("ShaderNodeOutputMaterial")
    links.new(emission.outputs["Emission"], output.inputs["Surface"])
    return mat


def textured_glow_material(image_path):
    mat = bpy.data.materials.new("Soft radial aura | transparent emissive")
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    nodes.clear()
    links = mat.node_tree.links
    texcoord = nodes.new("ShaderNodeTexCoord")
    image = nodes.new("ShaderNodeTexImage")
    image.image = bpy.data.images.load(str(Path(image_path).resolve()), check_existing=True)
    image.extension = "CLIP"
    try:
        separate = nodes.new("ShaderNodeSeparateColor")
        separate.mode = "RGB"
        channel_name = "Red"
        input_name = "Color"
    except RuntimeError:
        separate = nodes.new("ShaderNodeSeparateRGB")
        channel_name = "R"
        input_name = "Image"
    transparent = nodes.new("ShaderNodeBsdfTransparent")
    emission = nodes.new("ShaderNodeEmission")
    emission.inputs["Color"].default_value = (1.0, 0.48, 0.12, 1.0)
    emission.inputs["Strength"].default_value = 2.8
    mix = nodes.new("ShaderNodeMixShader")
    output = nodes.new("ShaderNodeOutputMaterial")
    links.new(texcoord.outputs["Generated"], image.inputs["Vector"])
    links.new(image.outputs["Color"], separate.inputs[input_name])
    links.new(separate.outputs[channel_name], mix.inputs[0])
    links.new(transparent.outputs["BSDF"], mix.inputs[1])
    links.new(emission.outputs["Emission"], mix.inputs[2])
    links.new(mix.outputs["Shader"], output.inputs["Surface"])
    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "DITHERED"
    elif hasattr(mat, "blend_method"):
        mat.blend_method = "BLEND"
    return mat

def add_curve(name, points, material, bevel):
    curve = bpy.data.curves.new(name, "CURVE")
    curve.dimensions = "3D"
    curve.resolution_u = 1
    curve.bevel_depth = bevel
    curve.bevel_resolution = 2
    spline = curve.splines.new("POLY")
    spline.points.add(len(points) - 1)
    for point, co in zip(spline.points, points):
        point.co = (co[0], co[1], co[2], 1.0)
    obj = bpy.data.objects.new(name, curve)
    bpy.context.scene.collection.objects.link(obj)
    obj.data.materials.append(material)
    return obj


def set_parent(obj, parent):
    obj.parent = parent


def keyframe(obj, data_path, frame):
    obj.keyframe_insert(data_path=data_path, frame=frame)


def main():
    args = arguments()
    tracking_path = Path(args.tracking)
    out = Path(args.output_dir)
    texture_dir = Path(args.texture_dir)
    if not tracking_path.is_file():
        raise SystemExit(f"Tracking data not found: {tracking_path}")
    data = json.loads(tracking_path.read_text(encoding="utf-8"))
    frames = data.get("frames", [])
    width, height = int(data["width"]), int(data["height"])
    fps = float(data.get("fps", 25.0))
    if not frames or width < 2 or height < 2:
        raise SystemExit("Tracking file has no frames or invalid source dimensions.")
    if not (texture_dir / "radial_glow.png").is_file():
        raise SystemExit("Missing radial_glow.png; run scripts/generate_vfx_textures.py first.")

    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items.keys() else "BLENDER_EEVEE"
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.fps = max(1, int(round(fps)))
    scene.frame_start = 1
    scene.frame_end = len(frames)
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.film_transparent = True
    scene.render.image_settings.color_depth = "8"
    scene.render.resolution_percentage = 100
    scene.render.filepath = str(out / "frame_######")
    scene.render.use_file_extension = True
    scene.render.image_settings.compression = 15
    scene.render.use_compositing = True
    # Blender 5 moved the compositor tree to a reusable node-group datablock
    # and replaced the old Composite node with Group Output. Keep a direct,
    # alpha-preserving pass-through until the render is validated on this API.
    if hasattr(scene, "compositing_node_group"):
        comp_tree = bpy.data.node_groups.new("Wedding VFX | compositor", "CompositorNodeTree")
        scene.compositing_node_group = comp_tree
        render_layers = comp_tree.nodes.new(type="CompositorNodeRLayers")
        group_output = comp_tree.nodes.new(type="NodeGroupOutput")
        comp_tree.interface.new_socket(
            name="Image", in_out="OUTPUT", socket_type="NodeSocketColor"
        )
        comp_tree.links.new(group_output.inputs["Image"], render_layers.outputs["Image"])
    else:
        scene.use_nodes = True
        comp_tree = scene.node_tree
        comp_tree.nodes.clear()
        render_layers = comp_tree.nodes.new("CompositorNodeRLayers")
        composite = comp_tree.nodes.new("CompositorNodeComposite")
        comp_tree.links.new(render_layers.outputs["Image"], composite.inputs["Image"])
    scene.view_settings.view_transform = "Standard"
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 4
    out.mkdir(parents=True, exist_ok=True)

    # The orthographic camera maps normalized video coordinates to a 2-unit
    # wide canvas, preserving the original camera framing and aspect ratio.
    bpy.ops.object.camera_add(location=(0, 0, 40))
    camera = bpy.context.object
    camera.name = "Source-footage-matched orthographic camera"
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = 2.0
    scene.camera = camera

    world = bpy.data.worlds.new("Transparent VFX world") if not bpy.data.worlds else bpy.data.worlds[0]
    scene.world = world
    world.color = (0, 0, 0)
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0, 0, 0, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.0

    noise_path = texture_dir / "energy_noise.png"
    gold = emission_material("Warm wedding gold | emissive", (1.0, 0.43, 0.10), 4.0, noise_path)
    pale_gold = emission_material("Soft champagne highlights", (1.0, 0.78, 0.36), 2.4, noise_path)
    electric = emission_material("Electric cyan-white | emissive", (0.30, 0.82, 1.0), 5.2, noise_path)
    particles_mat = emission_material("Floating gold dust", (1.0, 0.68, 0.26), 3.0)
    glow_mat = textured_glow_material(texture_dir / "radial_glow.png")

    names = sorted({name for frame in frames for name in frame.get("subjects", {})})
    if not names:
        raise SystemExit("No subjects found in tracking data.")
    actors = {}
    rng = random.Random(1701)

    for name in names:
        anchor = bpy.data.objects.new(f"TRACK_ANCHOR::{name}", None)
        scene.collection.objects.link(anchor)
        anchor.empty_display_type = "PLAIN_AXES"
        actors[name] = {"anchor": anchor, "rings": [], "glow": None, "arcs": [], "sparks": []}

        # A soft light cloud and two thin elliptical energy bands.
        bpy.ops.mesh.primitive_plane_add(size=2, location=(0, 0, -0.15))
        glow = bpy.context.object
        glow.name = f"Soft aura cloud::{name}"
        glow.data.materials.append(glow_mat)
        set_parent(glow, anchor)
        actors[name]["glow"] = glow

        for idx, (mat, z, bevel) in enumerate(((gold, 0.0, 0.012), (pale_gold, 0.025, 0.006))):
            points = [
                (math.cos(i * math.tau / 96), math.sin(i * math.tau / 96), z)
                for i in range(97)
            ]
            ring = add_curve(f"Energy ring {idx+1}::{name}", points, mat, bevel)
            set_parent(ring, anchor)
            actors[name]["rings"].append(ring)

        # Jagged orbital arcs. Each is a separate curve so the effect remains
        # fine and readable rather than a solid glow covering faces.
        for arc_index in range(3):
            start = arc_index * (math.tau / 3.0) + 0.32
            span = 0.72 + 0.12 * arc_index
            pts = []
            for j in range(13):
                angle = start + span * j / 12
                radius = 1.0 + (rng.random() - 0.5) * 0.17
                pts.append((math.cos(angle) * radius, math.sin(angle) * radius, 0.06 + 0.008*arc_index))
            arc = add_curve(f"Electric arc {arc_index+1}::{name}", pts, electric if arc_index == 1 else pale_gold, 0.0045)
            set_parent(arc, anchor)
            actors[name]["arcs"].append(arc)

        for spark_index in range(12):
            bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=4, radius=1.0, location=(0, 0, 0.1))
            spark = bpy.context.object
            spark.name = f"Floating particle {spark_index+1}::{name}"
            spark.data.materials.append(particles_mat)
            set_parent(spark, anchor)
            base_x = rng.uniform(-0.15, 0.15)
            base_y = rng.uniform(-0.18, 0.18)
            drift_x = rng.uniform(-0.08, 0.08)
            drift_y = rng.uniform(0.10, 0.22)
            start_size = rng.uniform(0.004, 0.009)
            mid = max(2, len(frames) // 2)
            end = len(frames)
            for fr, loc, size in (
                (1, (base_x, base_y, 0.1), start_size),
                (mid, (base_x + drift_x*0.4, base_y + drift_y*0.45, 0.1), start_size*1.9),
                (end, (base_x + drift_x, base_y + drift_y, 0.1), 0.001),
            ):
                spark.location = loc
                spark.scale = (size, size, size)
                keyframe(spark, "location", fr)
                keyframe(spark, "scale", fr)
            actors[name]["sparks"].append(spark)

    # Key each anchor and the local VFX scale to every tracked frame.
    for index, frame_data in enumerate(frames, start=1):
        for name, actor in actors.items():
            entry = frame_data.get("subjects", {}).get(name)
            if not entry:
                # A cut without a configured keyframe disables this actor.
                # Move every child out of view and zero its geometry scale;
                # no stale aura is allowed to remain on a guest/background.
                anchor = actor["anchor"]
                anchor.location = (1000.0, 1000.0, 0.0)
                keyframe(anchor, "location", index)
                actor["glow"].scale = (0.0, 0.0, 0.0)
                keyframe(actor["glow"], "scale", index)
                for ring in actor["rings"]:
                    ring.scale = (0.0, 0.0, 0.0)
                    keyframe(ring, "scale", index)
                for arc in actor["arcs"]:
                    arc.scale = (0.0, 0.0, 0.0)
                    keyframe(arc, "scale", index)
                continue
            cx, cy = entry["center"]
            bw, bh = entry["size"]
            # The central glow sits just above the person's geometric centre.
            y = (0.5 - cy - bh * 0.06) * (2.0 * height / width)
            x = (cx - 0.5) * 2.0
            anchor = actor["anchor"]
            anchor.location = (x, y, 0.0)
            keyframe(anchor, "location", index)

            # A compressed ellipse frames shoulders/torso; it is deliberately
            # outside the face area and remains behind the subject matte.
            sx = max(0.08, bw * 1.22)
            sy = max(0.035, bh * (height / width) * 0.27)
            actor["glow"].location = (0, 0, -0.12)
            actor["glow"].scale = (sx * 0.9, sy * 1.7, 1.0)
            keyframe(actor["glow"], "scale", index)
            for ring_index, ring in enumerate(actor["rings"]):
                ring.scale = (sx * (1.0 + ring_index*0.055), sy * (1.0 + ring_index*0.14), 1.0)
                keyframe(ring, "scale", index)
            for arc_index, arc in enumerate(actor["arcs"]):
                arc.scale = (sx * (1.02 + arc_index*0.035), sy * (1.06 + arc_index*0.07), 1.0)
                keyframe(arc, "scale", index)



    scene.frame_set(1)
    blend_output = Path(args.blend_output)
    blend_output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_output))
    print(f"VFX_SCENE_READY actors={len(actors)} frames={len(frames)} size={width}x{height}")
    bpy.ops.render.render(animation=True)
    expected = out / "frame_000001.png"
    if not expected.is_file() or expected.stat().st_size < 1000:
        raise RuntimeError("Blender did not produce the first transparent VFX frame.")
    print("VFX_OVERLAY_RENDER_COMPLETE", out.resolve())


if __name__ == "__main__":
    main()
