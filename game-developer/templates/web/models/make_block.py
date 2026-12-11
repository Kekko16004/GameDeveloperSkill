"""Builds the block in Blender from its design and writes block.glb into the folder given.

    PYTHONPATH=. blender -b --factory-startup --python-use-system-env -P models/make_block.py -- <absolute output folder>
"""
import sys
from pathlib import Path

import bpy

from design.block import plan

out = Path(sys.argv[sys.argv.index("--") + 1])
bpy.ops.wm.read_factory_settings(use_empty=True)

width, height, length = plan.DESIGN["size"]
x, y, z = plan.centre()
# The design has y up and z forward, Blender z up: the glTF export turns it back.
bpy.ops.mesh.primitive_cube_add(size=1, location=(x, -z, y))
block = bpy.context.object
block.name = "block"
block.scale = (width, length, height)
bpy.ops.object.transform_apply(location=True, rotation=False, scale=True)

bevel = block.modifiers.new("bevel", "BEVEL")
bevel.width = plan.DESIGN["bevel"]
bevel.segments = 3

material = bpy.data.materials.new("block")
material.use_nodes = True
# One side only: faces turned inside out then show at once, instead of being lit wrongly.
material.use_backface_culling = True
shader = material.node_tree.nodes["Principled BSDF"]
shader.inputs["Base Color"].default_value = (*plan.DESIGN["colour"], 1.0)
shader.inputs["Roughness"].default_value = 0.5
block.data.materials.append(material)

out.mkdir(parents=True, exist_ok=True)
glb = out / "block.glb"
bpy.ops.export_scene.gltf(filepath=str(glb), export_format="GLB", export_apply=True)
print(f"block.glb: {glb.stat().st_size} bytes")
