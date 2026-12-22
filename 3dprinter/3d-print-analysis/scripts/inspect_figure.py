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


def surface_profile(overrides=None):
    """Resolve adjustable, experimental screening parameters, never pass limits."""
    profile = {"nozzle_mm": 0.4, "layer_height_mm": 0.08,
               "reference_figure_height_mm": 150,
               "provisional_min_angle_deg": 3.0,
               "provisional_max_angle_deg": 45.0}
    overrides = {} if overrides is None else overrides
    require(type(overrides) is dict, "Surface profile must be a JSON object")
    allowed = set(profile) | {"provisional_min_span_mm", "provisional_min_sagitta_proxy_mm"}
    require(set(overrides) <= allowed, "Unknown surface profile keys")
    require(all(number(v) and v > 0 for v in overrides.values()),
            "Surface profile values must be finite positive numbers")
    profile.update(overrides)
    profile.setdefault("provisional_min_span_mm", 3 * profile["nozzle_mm"])
    profile.setdefault("provisional_min_sagitta_proxy_mm", profile["layer_height_mm"] / 2)
    require(0 < profile["provisional_min_angle_deg"] <= profile["provisional_max_angle_deg"] < 180,
            "Surface profile angle range must satisfy 0 < min <= max < 180")
    require(all(number(v) and v > 0 for v in profile.values()), "Invalid resolved surface profile")
    return profile


def surface_precision(local, world, tris, profile=None):
    """Advisory geometry-only screen, all lengths in physical mm.
    No smoothing normals, mesh edits, or assumptions about artistic intent.
    """
    profile = surface_profile(profile)
    min_span = profile["provisional_min_span_mm"]
    min_angle = profile["provisional_min_angle_deg"]
    max_angle = profile["provisional_max_angle_deg"]
    min_proxy = profile["provisional_min_sagitta_proxy_mm"]

    def distribution(values):
        values = sorted(values)
        if not values:
            return {"count": 0, "p50": None, "p90": None, "p95": None, "max": None}
        def q(p):
            return values[math.ceil(p * len(values)) - 1]
        return {"count": len(values), "p50": q(.5), "p90": q(.9),
                "p95": q(.95), "max": values[-1]}

    from collections import defaultdict
    edges = defaultdict(list)
    normals, areas, longest = [], [], []
    for i, (a, b, c) in enumerate(tris):
        u, v, w = local[a], local[b], local[c]
        cross = (v - u).cross(w - u)
        area = cross.length / 2
        areas.append(area)
        normals.append(cross.normalized() if area > 0 else None)
        longest.append(max((v-u).length, (w-v).length, (u-w).length))
        for x, y in ((a,b), (b,c), (c,a)):
            edges[tuple(sorted((x,y)))].append((i, x, y))
    adjacency = defaultdict(set)
    bends = []
    angles, proxies = [], []
    skipped = 0
    for (a,b), incident in edges.items():
        if len(incident) != 2:
            skipped += 1
            continue
        (i,x,y), (j,r,s) = incident
        length = (local[b]-local[a]).length
        if (normals[i] is None or normals[j] is None or length == 0
                or (x,y) != (s,r)):
            skipped += 1
            continue
        adjacency[i].add(j)
        adjacency[j].add(i)
        angle = math.degrees(normals[i].angle(normals[j]))
        angles.append(angle)
        if angle < min_angle:
            continue
        # Mean face altitude perpendicular to the shared edge.
        # Circular-arc sagitta approximation; not a measured CAD deviation.
        span = (areas[i] + areas[j]) / length
        proxy = span * math.tan(math.radians(angle) / 4) / 2
        moderate = angle <= max_angle
        if moderate:
            proxies.append(proxy)
        bends.append((i,j,a,b,angle,span,proxy,moderate))

    # A smooth-ish faceted surface typically has repeated bends across nearby
    # faces. Allow one intervening triangle (e.g. triangulated quad diagonals).
    by_face = defaultdict(set)
    for k, (i,j,*_) in enumerate(bends):
        if bends[k][-1]:
            by_face[i].add(k)
            by_face[j].add(k)
    candidates, isolated, sharp = [], [], []
    flagged_faces = set()
    for k, (i,j,a,b,angle,span,proxy,moderate) in enumerate(bends):
        near = {i,j} | adjacency[i] | adjacency[j]
        neighbors = set().union(*(by_face[f] for f in near)) - {k}
        # Exclude nearly collinear continuation of the same crease.
        direction = (local[b]-local[a]).normalized()
        support = 0
        for h in neighbors:
            _,_,c,d,*_ = bends[h]
            other = (local[d]-local[c]).normalized()
            # Parallel but displaced edges are meaningful (cylinder strips).
            offset = local[c]-local[a]
            if abs(direction.dot(other)) > .98 and offset.cross(direction).length < 1e-4:
                continue
            support += 1
        item = {"triangles": [i,j], "edge_vertices": [a,b],
                "world_mm": [list(world[a]), list(world[b])],
                "angle_deg": angle, "cross_edge_span_mm": span,
                "triangle_longest_edges_mm": [longest[i], longest[j]],
                "sagitta_proxy_mm": proxy if moderate else None,
                "nearby_distinct_moderate_bends": support}
        if not moderate:
            sharp.append(item)
        elif span >= min_span and proxy >= min_proxy:
            if support:
                candidates.append(item)
                flagged_faces.update((i,j))
            else:
                isolated.append(item)

    def top(items, key):
        examples = sorted(items, key=lambda x: x[key], reverse=True)[:20]
        for item in examples:
            i, j = item["triangles"]
            patch = {i, j} | adjacency[i] | adjacency[j]
            item["local_one_ring"] = {
                "triangle_area_mm2": distribution(areas[t] for t in patch),
                "triangle_longest_edge_mm": distribution(longest[t] for t in patch),
            }
        return examples

    total_area = math.fsum(areas)
    return {
        "status": "inspect_candidates" if candidates else "no_candidates_in_screen",
        "advisory_only": True,
        "profile": profile,
        "triangle_area_mm2": distribution(areas),
        "triangle_longest_edge_mm": distribution(longest),
        "adjacent_geometric_normal_angle_deg": distribution(angles),
        "moderate_bend_sagitta_proxy_mm": distribution(proxies),
        "skipped_edge_count": skipped,
        "candidate_edge_count": len(candidates),
        "candidate_triangle_count": len(flagged_faces),
        "candidate_triangle_area_fraction": (
            math.fsum(areas[i] for i in flagged_faces) / total_area if total_area else None),
        "candidate_examples": top(candidates, "sagitta_proxy_mm"),
        "isolated_moderate_bend_count": len(isolated),
        "isolated_moderate_bend_examples": top(isolated, "sagitta_proxy_mm"),
        "sharp_bend_count": len(sharp),
        "sharp_bend_examples": top(sharp, "angle_deg"),
        "limits": "Estimate only: repeated bends can be intentional; isolated or sharp bends can be unwanted. "
                  "No reference surface, visibility, slicer/toolpath or print evidence. "
                  "Small or very coarse/irregular facets may escape the heuristic. "
                  "No change to topology/fit review or automatic pass/fail.",
    }


def inspect(obj, graph, factor, check_surface=False, profile=None):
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
        if check_surface:
            report["surface_precision"] = surface_precision(local, world, tris, profile)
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
    parser.add_argument("--surface", action="store_true",
                        help="Advisory local surface screen for all planned parts")
    parser.add_argument("--surface-part", action="append", default=[],
                        help="Advisory surface screen for selected planned parts (repeatable)")
    parser.add_argument("--surface-profile", type=Path,
                        help="Optional JSON overrides for experimental surface screening")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    require(bpy.data.filepath and bpy.app.background, "Open a saved copy in background mode")
    require(args.out.suffix.lower() == ".json" and not args.out.exists(),
            "Choose a new .json output path")
    require(args.plan or not (args.surface or args.surface_part), "Surface screening requires --plan")
    require(not (args.surface and args.surface_part), "Choose --surface or --surface-part")
    require(not args.surface_profile or (args.surface or args.surface_part),
            "--surface-profile requires --surface or --surface-part")
    profile = (surface_profile(json.loads(args.surface_profile.read_text(encoding="utf-8-sig")))
               if args.surface_profile else None)
    report = inventory()
    if args.plan:
        plan = json.loads(args.plan.read_text(encoding="utf-8-sig"))
        check_plan(plan, report)
        require(set(args.surface_part) <= set(plan["parts"]), "Surface part not in plan")
        factor = report["mm_per_bu"] = plan["mm_per_bu"]
        graph = bpy.context.evaluated_depsgraph_get()
        report["parts"], cache = {}, {}
        involved = {p[k] for p in plan["pulls"] for k in ("moving", "fixed")}
        for name in plan["parts"]:
            report["parts"][name], data = inspect(
                bpy.context.view_layer.objects[name], graph, factor,
                args.surface or name in args.surface_part, profile)
            if name in involved:
                cache[name] = data
            del data
        report["pulls"] = [sweep(p, cache) for p in plan["pulls"]]
        report["review"] = (any(r["review"] for r in report["parts"].values())
                            or any(p["seat_needs_review"] or p["first_hit_inward_mm"] is not None
                                   for p in report["pulls"]))
        if args.surface or args.surface_part:
            screened = [name for name in plan["parts"]
                        if args.surface or name in args.surface_part]
            report["surface_review"] = {
                "screened_parts": screened,
                "not_screened_parts": [name for name in plan["parts"] if name not in screened],
                "parts_with_candidates": [name for name in screened
                    if report["parts"][name]["surface_precision"]["candidate_edge_count"]],
                "advisory_only": True,
            }
        report["scope"] = "Only named meshes and listed surface samples. No print or fit verdict."
    payload = json.dumps(report, allow_nan=False, ensure_ascii=False, indent=2)
    with args.out.open("x", encoding="utf-8") as file:
        file.write(payload + "\n")
    print("WROTE", args.out.name, "review =", report.get("review", "inventory only"))


if __name__ == "__main__":
    main()
