"""Run inside Blender background; uses generated fixtures only."""
import json
import sys
from pathlib import Path
import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import inspect_figure as qa

def measure(obj, factor=1, profile=None):
    mesh = obj.data
    mesh.calc_loop_triangles()
    coords = [(obj.matrix_world @ v.co) * factor for v in mesh.vertices]
    tris = [tuple(t.vertices) for t in mesh.loop_triangles]
    return qa.surface_precision(coords, coords, tris, profile)

def sphere(name, segments, rings):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments, ring_count=rings, radius=40)
    obj = bpy.context.object
    obj.name = name
    return obj

bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
bpy.context.scene.unit_settings.system = 'METRIC'
bpy.context.scene.unit_settings.scale_length = .001
coarse = sphere('CoarseFace', 16, 8)
fine = sphere('FineFace', 128, 64)
bpy.ops.mesh.primitive_cube_add(size=80)
cube = bpy.context.object
cube.name = 'DesignCorner'
bpy.ops.mesh.primitive_plane_add(size=80)
plane = bpy.context.object
plane.name = 'LargeFlat'
bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=40, depth=30)
cylinder = bpy.context.object
cylinder.name = 'CoarseCylinder'
objs = [coarse, fine, cube, plane, cylinder]
res = {o.name: measure(o) for o in objs}
for name,r in res.items():
    print(name, 'candidates=',r['candidate_edge_count'], 'sharp=',r['sharp_bend_count'],
          'proxy_p95=',r['moderate_bend_sagitta_proxy_mm']['p95'])
assert res['CoarseFace']['candidate_edge_count'] > 0
assert res['FineFace']['candidate_edge_count'] == 0
assert res['DesignCorner']['candidate_edge_count'] == 0
assert res['DesignCorner']['sharp_bend_count'] == 12
assert res['LargeFlat']['candidate_edge_count'] == 0
assert res['CoarseCylinder']['candidate_edge_count'] > 0
for p in coarse.data.polygons:
    p.use_smooth = True
assert measure(coarse) == res['CoarseFace']
print('SMOOTH_INVARIANCE_OK')
custom = measure(coarse, profile={"provisional_min_sagitta_proxy_mm": 10})
assert custom['candidate_edge_count'] == 0
assert custom['profile']['provisional_min_sagitta_proxy_mm'] == 10
assert qa.surface_profile({"nozzle_mm": .6, "layer_height_mm": .12})["provisional_min_span_mm"] > 1.79
for invalid in ({"unknown": 1}, {"provisional_min_angle_deg": 90}, {"layer_height_mm": 0}):
    try:
        qa.surface_profile(invalid)
    except ValueError:
        pass
    else:
        raise AssertionError("Invalid profile accepted")
print('ADJUSTABLE_PROFILE_OK')
# Units: same world shape expressed as metres vs millimetres.
coarse.scale = (.001,)*3
bpy.context.view_layer.update()
scaled = measure(coarse, 1000)
assert scaled['candidate_edge_count'] == res['CoarseFace']['candidate_edge_count']
assert abs(scaled['moderate_bend_sagitta_proxy_mm']['p95'] -
           res['CoarseFace']['moderate_bend_sagitta_proxy_mm']['p95']) < 1e-4
coarse.scale = (1,)*3
# 80 mm head-scale fixtures for a 150 mm figure; separate objects.
for i,o in enumerate(objs):
    o.location = (i * 150, 0, 0)
bpy.context.view_layer.update()
out = Path(sys.argv[sys.argv.index('--')+1])
out.mkdir(exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=str(out/'fixtures.blend'))
info = qa.inventory()
plan = {k: info[k] for k in ('file','scene','view_layer','frame')}
plan.update(mm_per_bu=1, parts=[o.name for o in objs], pulls=[{"moving": "LargeFlat", "fixed": "DesignCorner", "axis_world": [-1,0,0], "mm": [0,100,150]}])
(out/'plan.json').write_text(json.dumps(plan), encoding='utf8')
print('SURFACE_FIXTURES_OK')
