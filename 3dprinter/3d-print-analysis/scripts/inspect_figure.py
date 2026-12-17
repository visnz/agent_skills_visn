"""Read-only Blender mesh checks. See references/figure-qa.md for scope and limits."""
import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def require(condition, message):
    if not condition:
        raise ValueError(message)


def number(x):
    return type(x) in (int, float) and math.isfinite(x)


def inventory():
    scene = bpy.context.scene
    units = scene.unit_settings
    return {
        "file": Path(bpy.data.filepath).name,
        "blender": bpy.app.version_string,
        "scene": scene.name,
        "view_layer": bpy.context.view_layer.name,
        "frame": scene.frame_current,
        "units": units.system,
        "scene_scale_length": units.scale_length,
        "meshes": sorted(o.name for o in bpy.context.view_layer.objects
                         if o.type == 'MESH' and o.visible_get()),
    }


def check_plan(plan, info):
    keys = {"file", "scene", "view_layer", "frame", "mm_per_bu", "parts", "pulls"}
    require(type(plan) is dict and set(plan) == keys, "Required keys: " + str(sorted(keys)))
    for k in ("file", "scene", "view_layer", "frame"):
        require(plan[k] == info[k], "Target mismatch: " + k)
    factor = plan["mm_per_bu"]
    require(number(factor) and factor > 0, "Need a measured mm_per_bu")
    if info["units"] != 'NONE':
        require(math.isclose(factor, 1000 * info["scene_scale_length"], rel_tol=1e-5),
                "Check mm_per_bu against scene units and a known length")
    parts = plan["parts"]
    require(type(parts) is list and parts and all(type(x) is str for x in parts)
            and len(parts) == len(set(parts)), "Use unique mesh names")
    missing = set(parts) - set(info["meshes"])
    require(not missing, "Missing, hidden or wrong view layer: " + str(sorted(missing)))
    require(type(plan["pulls"]) is list, "pulls must be a list")
    for p in plan["pulls"]:
        require(type(p) is dict and set(p) == {"moving", "fixed", "axis_world", "mm"},
                "Check pull fields")
        require(p["moving"] in parts and p["fixed"] in parts and p["moving"] != p["fixed"],
                "Pull needs two distinct listed parts")
        axis, steps = p["axis_world"], p["mm"]
        require(type(axis) is list and len(axis) == 3 and all(number(x) for x in axis)
                and math.hypot(*axis) > 1e-9, "Specify a nonzero world withdrawal direction")
        require(type(steps) is list and len(steps) >= 2 and all(number(x) for x in steps)
                and steps[0] == 0 and steps == sorted(set(steps)), "Use 0 then increasing positive mm")


def island_count(bm):
    remaining = set(bm.verts)
    n = 0
    while remaining:
        n += 1
        stack = [remaining.pop()]
        while stack:
            v = stack.pop()
            for e in v.link_edges:
                w = e.other_vert(v)
                if w in remaining:
                    remaining.remove(w)
                    stack.append(w)
    return n


def tree(verts, tris):
    return BVHTree.FromPolygons(verts, tris, all_triangles=True, epsilon=0.0)


def inspect(obj, graph, factor):
    evaluated = obj.evaluated_get(graph)
    mesh = evaluated.to_mesh()
    bm = bmesh.new()
    try:
        require(mesh is not None and len(mesh.polygons), "Empty mesh: " + obj.name)
        matrix = evaluated.matrix_world.copy()
        bm.from_mesh(mesh)
        mesh.calc_loop_triangles()
        tris = [tuple(t.vertices) for t in mesh.loop_triangles]
        # Keep the local check close to the origin. Test a world-space copy too.
        linear = matrix.to_3x3()
        shift = matrix.translation * factor
        local = [(linear @ v.co) * factor for v in mesh.vertices]
        world = [(matrix @ v.co) * factor for v in mesh.vertices]
        require(all(math.isfinite(c) for v in world for c in v), "Non-finite coordinates")
        defects = {
            "boundary_edges": sum(e.is_boundary for e in bm.edges),
            "nonmanifold_edges": sum(not e.is_manifold for e in bm.edges),
            "nonmanifold_verts": sum(not v.is_manifold for v in bm.verts),
            "winding_edges": sum(e.is_manifold and not e.is_contiguous for e in bm.edges),
            "loose_edges": sum(e.is_wire for e in bm.edges),
            "loose_verts": sum(not v.link_edges for v in bm.verts),
        }
        n = island_count(bm)
        vol = math.fsum(local[a].dot(local[b].cross(local[c])) for a, b, c in tris) / 6
        defects["zero_area_world"] = sum(
            (world[b] - world[a]).cross(world[c] - world[a]).length_squared == 0
            for a, b, c in tris)
        digest = hashlib.sha256()
        digest.update(repr([list(row) for row in matrix]).encode())
        for v in mesh.vertices:
            digest.update(repr(tuple(v.co)).encode())
        for t in tris:
            digest.update(repr(t).encode())
        examples = {}
        for label, coords in (("local", local), ("world", world)):
            bvh = tree(coords, tris)
            hits = 0
            for i, j in bvh.overlap(bvh):
                if i < j and set(tris[i]).isdisjoint(tris[j]):
                    hits += 1
                    if hits == 1:
                        examples[label] = {"triangles": [i, j],
                                           "world_mm": [[list(world[k]) for k in tris[t]]
                                                        for t in (i, j)]}
            defects["self_pairs_" + label] = hits
        report = {
            "mesh_sha256": digest.hexdigest(), "triangles": len(tris),
            "size_world_mm": [max(col) - min(col) for col in zip(*world)],
            "origin_world_mm": list(shift), "islands": n, "signed_volume_mm3": vol,
            "defects": defects, "first_self_examples": examples,
            "review": bool(n != 1 or vol <= 0 or any(defects.values())),
        }
        return report, (world, tris, bvh)
    finally:
        bm.free()
        evaluated.to_mesh_clear()


def sweep(p, cache):
    vs, ts, initial = cache[p["moving"]]
    fixed = cache[p["fixed"]][2]
    axis = Vector(p["axis_world"]).normalized()
    samples = []
    for distance in p["mm"]:
        moving = initial if distance == 0 else tree([v + axis * distance for v in vs], ts)
        pairs = moving.overlap(fixed)
        samples.append({"mm": distance, "surface_pairs": len(pairs), "example": pairs[:1]})
    return {"input": p, "samples": samples, "seat_needs_review": bool(samples[0]["surface_pairs"]),
            "first_hit_inward_mm": next((s["mm"] for s in reversed(samples[1:])
                                         if s["surface_pairs"]), None)}


def main():
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--list", action="store_true")
    mode.add_argument("--plan", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    require(bpy.data.filepath and bpy.app.background, "Open a saved copy in background mode")
    require(args.out.suffix.lower() == ".json" and not args.out.exists(),
            "Choose a new .json output path")
    report = inventory()
    if args.plan:
        plan = json.loads(args.plan.read_text(encoding="utf-8-sig"))
        check_plan(plan, report)
        factor = report["mm_per_bu"] = plan["mm_per_bu"]
        graph = bpy.context.evaluated_depsgraph_get()
        report["parts"], cache = {}, {}
        involved = {p[k] for p in plan["pulls"] for k in ("moving", "fixed")}
        for name in plan["parts"]:
            report["parts"][name], data = inspect(bpy.context.view_layer.objects[name], graph, factor)
            if name in involved:
                cache[name] = data
            del data
        report["pulls"] = [sweep(p, cache) for p in plan["pulls"]]
        report["review"] = (any(r["review"] for r in report["parts"].values())
                            or any(p["seat_needs_review"] or p["first_hit_inward_mm"] is not None
                                   for p in report["pulls"]))
        report["scope"] = "Only named meshes and listed surface samples. No print or fit verdict."
    payload = json.dumps(report, allow_nan=False, ensure_ascii=False, indent=2)
    with args.out.open("x", encoding="utf-8") as file:
        file.write(payload + "\n")
    print("WROTE", args.out.name, "review =", report.get("review", "inventory only"))


if __name__ == "__main__":
    main()
