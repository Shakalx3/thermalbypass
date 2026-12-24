"""Starter Blender scene for headless GitHub Actions rendering.

Create your scene with bpy, then save:
  output/scene.blend
  output/preview.png

Arguments after '--' are supplied by the workflow.
"""
import argparse
import os
import sys

import bpy


def output_dir_from_args():
    argv = sys.argv
    argv = argv[argv.index("--") + 1:] if "--" in argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", default="output")
    args, _ = parser.parse_known_args(argv)
    return os.path.abspath(args.output_dir)


def main():
    out = output_dir_from_args()
    os.makedirs(out, exist_ok=True)

    # Clean factory scene and build a simple test object.
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)

    bpy.ops.mesh.primitive_monkey_add(location=(0, 0, 1))
    obj = bpy.context.object
    obj.name = "MCP_Model_Test"
    obj.data.name = "MCP_Model_Test_Mesh"

    mat = bpy.data.materials.new("Neutral Gray")
    mat.diffuse_color = (0.32, 0.38, 0.48, 1.0)
    obj.data.materials.append(mat)

    bpy.ops.object.camera_add(location=(4, -6, 3.2))
    camera = bpy.context.object
    direction = obj.location - camera.location
    camera.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    camera.data.lens = 50
    bpy.context.scene.camera = camera

    bpy.ops.object.light_add(type="AREA", location=(1, -4, 6))
    light = bpy.context.object
    light.data.energy = 850
    light.data.shape = "DISK"
    light.data.size = 5

    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE_NEXT" if bpy.app.version >= (4, 2, 0) else "BLENDER_EEVEE"
    scene.render.resolution_x = 1024
    scene.render.resolution_y = 1024
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = os.path.join(out, "preview.png")
    scene.render.film_transparent = False

    # Neutral world illumination.
    if scene.world:
        scene.world.color = (0.12, 0.12, 0.12)

    bpy.ops.render.render(write_still=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, "scene.blend"))


if __name__ == "__main__":
    main()
