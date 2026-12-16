from math import cos, pi, sin
from pathlib import Path
import sys

import bpy
from mathutils import Vector


output = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.samples = 12
scene.cycles.use_denoising = True
scene.render.resolution_x = scene.render.resolution_y = 96
scene.render.resolution_percentage = 100
scene.render.film_transparent = True
scene.view_settings.view_transform = "Standard"
scene.world = bpy.data.worlds.new("Sunset")
scene.world.use_nodes = True
scene.world.node_tree.nodes["Background"].inputs[0].default_value = (.22, .14, .25, 1)
scene.world.node_tree.nodes["Background"].inputs[1].default_value = .45


def material(name, color, metallic, roughness):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    shader = mat.node_tree.nodes["Principled BSDF"]
    shader.inputs["Base Color"].default_value = (*color, 1)
    shader.inputs["Metallic"].default_value = metallic
    shader.inputs["Roughness"].default_value = roughness
    return mat


edge = material("Copper gold", (.64, .22, .025), .55, .27)
gold = material("Sunset gold", (.94, .41, .043), .38, .29)
light_gold = material("Champagne relief", (1., .73, .22), .42, .24)
glow = material("Deep gold", (.66, .24, .026), .47, .26)
coin = bpy.data.objects.new("Sunset Stereo token", None)
scene.collection.objects.link(coin)


def finish(mat, bevel=0):
    obj = bpy.context.object
    obj.parent = coin
    obj.data.materials.append(mat)
    if bevel:
        modifier = obj.modifiers.new("Rounded edges", "BEVEL")
        modifier.width, modifier.segments = bevel, 3
        obj.modifiers.new("Normals", "WEIGHTED_NORMAL")
    return obj


def cylinder(radius, depth, where, mat, bevel=.02):
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=radius, depth=depth, location=where)
    return finish(mat, bevel)


cylinder(1, .22, (0, 0, 0), edge, .035)
for side in (-1, 1):
    for radius, z, mat in ((.965, .108, light_gold), (.803, .128, glow), (.765, .147, gold)):
        cylinder(radius, .024, (0, 0, side * z), mat, .01)
    for radius in (.49, .57):
        bpy.ops.mesh.primitive_torus_add(major_radius=radius, minor_radius=.012, location=(0, 0, .165*side))
        finish(light_gold)
    cylinder(.115, .026, (-.13 * side, -.158, .182*side), light_gold).scale = (1.2, .78, 1)
    for x, y, sx, sy, angle in ((-.023, .075, .034, .238, 0), (.078, .28, .126, .038, -.42), (.17, .212, .027, .10, .5)):
        bpy.ops.mesh.primitive_cube_add(size=2, location=(x*side, y, .182*side))
        obj = finish(light_gold, .014)
        obj.dimensions = (sx*2, sy*2, .056)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        obj.rotation_euler.z = angle*side

for i in range(40):
    a = i * 2*pi / 40
    bpy.ops.mesh.primitive_cube_add(size=2, location=(.987*cos(a), .987*sin(a), 0))
    obj = finish(light_gold, .006)
    obj.dimensions = (.037, .032, .14)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.rotation_euler.z = a


def point_at(obj, point):
    obj.rotation_euler = (Vector(point) - obj.location).to_track_quat("-Z", "Y").to_euler()


bpy.ops.object.camera_add(location=(0, 0, 6))
scene.camera = bpy.context.object
point_at(scene.camera, (0, 0, 0))
scene.camera.data.type = "ORTHO"
scene.camera.data.ortho_scale = 2.42
for where, color, power, size in [
    ((-3, 3, 5), (1, .86, .60), 510, 4),
    ((3, -3, 3), (1, .45, .22), 270, 3),
    ((0, 4, -1), (.65, .76, 1), 190, 3),
]:
    bpy.ops.object.light_add(type="AREA", location=where)
    lamp = bpy.context.object
    lamp.data.color, lamp.data.energy, lamp.data.shape, lamp.data.size = color, power, "DISK", size
    point_at(lamp, (0, 0, 0))

scene.frame_end = 24
for n in range(25):
    a = 2*pi*n/24
    coin.rotation_euler = (.20 + .19*sin(a), a, .14*cos(a))
    coin.keyframe_insert(data_path="rotation_euler", frame=n+1)
scene.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str(output / "sunset-coin.blend"))
scene.render.filepath = str(output / "coin-")
bpy.ops.render.render(animation=True)
