"""Audit and emit the regular simplex and 8-demicube projection collections."""
import argparse
from collections import Counter
from fractions import Fraction
import json
from pathlib import Path
import xml.etree.ElementTree as ET

import numpy as np

from sweep_dimension8 import a5, models_for_shape
from build_gallery_a5 import symmetry_operations
from emit_demicube_sweep_vzomes import (
    GF, ZERO, add, classify_direction, gf_from_pair, pt_str, scale_score,
    vkey, vscale, vsub, write_vzome,
)
from emit_vzome import STRUT_LOOKUP
from fit_vzome_view import VIEW_RE, bounds, parse_point, view_block

TITLES = {
    "1_51": "8-demicube (1_51)",
    **{f"{n}_simplex": f"{n}-simplex (A{n})" for n in (6, 7, 8)},
}
DOUBLE = GF(2)


def point_group(operations):
    identity = np.eye(3)
    rotations = [op for op in operations if np.linalg.det(op) > 0]
    inversion = any(np.allclose(op, -identity, atol=1e-6) for op in operations)
    mirrors = [op for op in operations if np.linalg.det(op) < 0 and abs(np.trace(op) - 1) < 1e-6]
    if len(rotations) == 1:
        return "Ci" if inversion else "Cs" if mirrors else "C1"

    def rotation_order(op):
        angle = np.arccos(np.clip((np.trace(op) - 1) / 2, -1, 1))
        if angle < 1e-6:
            return 1
        for order in range(2, 121):
            if abs(order * angle / (2 * np.pi) - round(order * angle / (2 * np.pi))) < 1e-6:
                return order
        raise ValueError("Could not determine rotation order")

    principal = max(rotations, key=rotation_order)
    n = rotation_order(principal)
    size = len(rotations)
    if (size, n) == (60, 5):
        return "H3" if len(operations) > size else "I"
    if (size, n) == (24, 4):
        return "B3" if len(operations) > size else "O"
    if (size, n) == (12, 3):
        return "Th" if inversion else "Td" if len(operations) > size else "T"
    axis = np.linalg.svd(principal - identity)[2][-1]
    horizontal = any(np.allclose(op @ axis, -axis, atol=1e-6) for op in mirrors)
    if size == 2 * n:
        if len(operations) == size:
            return f"D{n}"
        return f"D{n}{'h' if horizontal else 'd'}"
    if size != n:
        raise ValueError(f"Unexpected point group with {size} rotations and principal order {n}")
    if len(operations) == size:
        return f"C{n}"
    if horizontal:
        return f"C{n}h"
    if mirrors:
        return f"C{n}v"
    return f"C{n}i" if inversion else f"S{2*n}"


def divide(a, b):
    norm = b.a*b.a + b.a*b.b - b.b*b.b
    return a * GF((b.a + b.b) / norm, -b.b / norm)


def component(vector):
    return next(i for i, coordinate in enumerate(vector) if coordinate != 0)


def model_geometry(shape, columns):
    vertices, source_edges = models_for_shape(shape)
    col = a5.col
    gram = col.ZERO_GRAM
    total = a5.ZERO
    for column in columns:
        exact = tuple(tuple(pair) for pair in column)
        gram = col.gram_add(gram, col.outer_gram(exact))
        total = col.vadd(total, exact)
    if shape != "1_51":
        gram = a5.gram_sub(a5.gram_scale_int(gram, len(vertices)), col.outer_gram(total))
    if not col.gram_is_orthographic(gram):
        raise ValueError("Non-isotropic columns in sweep output")

    coords = vertices @ np.asarray(columns, dtype=np.int64).reshape(len(columns), 6)
    denominator = 2 if shape == "1_51" else 1
    points = [tuple(gf_from_pair(tuple(Fraction(int(x), denominator) for x in row[i:i+2]))
                    for i in (0, 2, 4)) for row in coords]
    unique = {}
    balls = []
    indices = []
    for point in points:
        key = vkey(point)
        if key not in unique:
            unique[key] = len(balls)
            balls.append(point)
        indices.append(unique[key])
    center = ZERO
    for point in balls:
        center = add(center, point)
    center = vscale(center, GF(Fraction(1, len(balls))))
    edges = set()
    collapsed = 0
    for a, b in source_edges:
        i, j = indices[a], indices[b]
        if i == j:
            collapsed += 1
        else:
            edges.add(tuple(sorted((i, j))))
    return [vsub(point, center) for point in balls], sorted(edges), collapsed, len(source_edges)


def scale_and_audit(points, edges):
    vectors = [vsub(points[b], points[a]) for a, b in edges]
    directions = Counter()
    lengths = Counter(vectors)
    for vector, count in lengths.items():
        direction = classify_direction(ZERO, vector)
        if direction is None:
            raise ValueError(f"Unsupported edge direction {pt_str(vector)}")
        directions[direction[0]] += count

    # Every common buildable scale maps this edge to a standard or doubled
    # standard strut. Derive all such scales in the repository's length band.
    first = vectors[0]
    i = component(first)
    scales = set()
    for key in STRUT_LOOKUP:
        reference = tuple(gf_from_pair(p) for p in key)
        if reference[i] == 0:
            continue
        factor = divide(reference[i], first[i])
        if factor.a + factor.b * a5.col.PHI > 0 and vscale(first, factor) == reference:
            scales.update((factor, factor * DOUBLE))

    def audit(scale):
        standard, doubled = Counter(), Counter()
        unmatched = 0
        for vector, count in lengths.items():
            delta = vscale(vector, scale)
            match = STRUT_LOOKUP.get(vkey(delta))
            if match:
                standard[f"{match[0]}{match[1]}"] += count
                continue
            match = STRUT_LOOKUP.get(vkey(vscale(delta, GF(Fraction(1, 2)))))
            if match:
                doubled[f"{match[0]}{match[1]}"] += count
            else:
                unmatched += count
        return unmatched, standard, doubled

    def candidate(scale):
        unmatched, standard, doubled = audit(scale)
        score = scale_score({"standard_counts": standard, "doubled_counts": doubled})
        return (unmatched, score, scale.a, scale.b), scale, standard, doubled

    (unmatched, *_), scale, standard, doubled = min(
        (candidate(s) for s in scales), key=lambda item: item[0]
    )
    return [vscale(p, scale) for p in points], {
        "fully_buildable": unmatched == 0,
        "physical_scale": pt_str((scale, GF(0), GF(0))).split()[:2],
        "standard_struts": dict(sorted(standard.items())),
        "doubled_standard_struts": dict(sorted(doubled.items())),
        "direction_counts": dict(sorted(directions.items())),
        "nonstandard_struts": unmatched,
    }


def viewer_pages(shape, records, root):
    title = TITLES[shape]
    dimension = shape.split("_", 1)[0]
    back_link = (
        "[Back to simplex orthographic projections]"
        f"(../../docs/CATEGORY_A5_PROJECTIONS.md#regular-{dimension}-simplex-a{dimension})"
        if shape.endswith("_simplex") else "[Back to Gosset projections index](VIEWER.md)"
    )
    base = "https://nanma80.github.io/zomeable-4polytopes/output/gosset_projections"
    template = (root / "1_41.md").read_text(encoding="utf-8")
    style = template.split("<script", 1)[1].split("<figure", 1)[0]
    pages = [records[i:i+8] for i in range(0, len(records), 8)]
    slugs = [shape if i == 0 else f"{shape}_page{i+1}" for i in range(len(pages))]
    for i, page in enumerate(pages):
        slug = slugs[i]
        nav = " · ".join(
            f"**Page {j+1}**" if j == i else f"[Page {j+1}]({other}.md)"
            for j, other in enumerate(slugs)
        ) if len(pages) > 1 else ""
        lines = [
            f"# {title} - interactive 3D viewer", "",
            f"**[Open this page on GitHub Pages]({base}/{slug}.html)**", "",
            back_link, "",
            f"Strict orthographic zomeable projections of the {title}.",
            "",
            'In the captions, "balls" means distinct 3D ball positions after projection.',
            "", nav, "", "<script" + style.rstrip(), "",
        ]
        for record in page:
            path = f"{shape}/{record['file']}"
            group = "D4" if record["point_group"] == "D4h" else record["point_group"]
            lines.extend([
                '<figure class="vzome-card">',
                f' <vzome-viewer src="{path}" progress="true"></vzome-viewer>',
                f' <figcaption>{title} {group}-symmetric projection - '
                f'{record["balls"]} balls{record.get("variant", "")}</figcaption>',
                '</figure>', "",
            ])
        if nav:
            lines.extend([nav, ""])
        (root / f"{slug}.md").write_text("\n".join(lines), encoding="utf-8")


def emit(inputs, root):
    sweeps = [json.loads(path.read_text(encoding="utf-8")) for path in inputs]
    shape = sweeps[0]["polytope"]
    if any(s["polytope"] != shape or s["status"] != "complete" for s in sweeps):
        raise ValueError("Inputs must be completed sweeps for the same source")
    out = root / shape
    out.mkdir(parents=True, exist_ok=True)
    hits = {}
    for sweep in sorted(sweeps, key=lambda s: s["R"]):
        for signature, hit in sweep["hits"].items():
            hits.setdefault(signature, (sweep["R"], hit))
    records = []
    for signature, (radius, hit) in sorted(hits.items(), key=lambda item: (item[1][1]["N"], item[0])):
        points, edges, collapsed, source_edges = model_geometry(shape, hit["columns"])
        if (len(points), len(edges)) != (hit["N"], hit["visible_edges"]):
            raise ValueError(f"Projected model counts disagree for {signature}")
        points, audit = scale_and_audit(points, edges)
        filename = f"{shape}_{signature}.vZome"
        path = out / filename
        write_vzome(points, edges, path)
        text = path.read_text(encoding="utf-8")
        xyz = np.asarray([parse_point(pt_str(p)) for p in points])
        _, _, center, radius_3d, _ = bounds(xyz)
        # The web viewer derives its narrower frustum from distance alone.
        # At six radii, the newer galleries have room even as the model rotates.
        margin = 1.25 if shape == "8_simplex" else 3.0
        block = view_block(center, radius_3d, margin)
        path.write_text(VIEW_RE.sub("\n" + block, text, count=1), encoding="utf-8")
        parsed = ET.parse(path)
        if (len(parsed.findall(".//ShowPoint")), len(parsed.findall(".//JoinPointPair"))) != (len(points), len(edges)):
            raise ValueError(f"Written XML counts disagree for {signature}")
        operations = symmetry_operations(xyz / radius_3d)
        records.append({
            "signature": signature, "file": filename, "first_R": radius,
            "balls": len(points), "visible_edges": len(edges), "collapsed_source_edges": collapsed,
            "source_edges": source_edges, "symmetry_order": len(operations),
            "point_group": point_group(operations), **audit,
        })
    labels = Counter((r["point_group"], r["balls"]) for r in records)
    variants = Counter()
    for record in records:
        label = record["point_group"], record["balls"]
        if labels[label] > 1:
            record["variant"] = f", variant {chr(ord('a') + variants[label])}"
            variants[label] += 1
    completed_bounds = sorted(s["R"] for s in sweeps)
    manifest = {"polytope": shape, "completed_bounds": completed_bounds, "models": records}
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    viewer_pages(shape, records, root)
    print(f"{shape}: {len(records)} models")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", nargs="+", type=Path)
    parser.add_argument("--out_dir", type=Path, default=Path("output/gosset_projections"))
    args = parser.parse_args()
    emit(args.inputs, args.out_dir)


if __name__ == "__main__":
    main()
