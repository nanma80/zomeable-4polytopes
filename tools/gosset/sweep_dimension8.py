"""Bounded golden-field column sweeps for the regular simplices and 8-demicube."""
import argparse
from collections import Counter, defaultdict
from functools import lru_cache
import itertools
import json
import math
from pathlib import Path
import sys
import time

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "a5"))
import zphi_a5_sweep as a5
from emit_demicube_sweep_vzomes import GF, demicube_edges, demicube_vertices
from emit_vzome import COLOR_DIRS
from zphi_full_dedup import spectrum, sig_from_spectrum

col = a5.col


def gram_constraints(gram):
    """The ten coefficient equations for an isotropic 3 by 3 Gram matrix."""
    return (
        gram[0] - gram[2], gram[1] - gram[3],
        gram[0] - gram[4], gram[1] - gram[5], *gram[6:],
    )


def models_for_shape(shape):
    if shape == "1_51":
        signs = demicube_vertices(8)
        return np.array(signs, dtype=np.int64), demicube_edges(signs)
    vertex_count = int(shape.split("_", 1)[0]) + 1
    return np.eye(vertex_count, dtype=np.int64), list(itertools.combinations(range(vertex_count), 2))


def signed_cyclic_images(vector):
    for shift in range(3):
        for signs in itertools.product((-1, 1), repeat=3):
            yield tuple(tuple(signs[i] * x for x in vector[(i + shift) % 3]) for i in range(3))


def exact_axes(radius):
    """Build the coefficient-box direction lookup using exact Zome orbit ratios."""
    axes = {a5.ZERO}
    limit = range(-radius, radius + 1)
    for _, directions in COLOR_DIRS:
        for direction in directions:
            pivot = next(x for x in direction if x != 0)
            norm = pivot.a**2 + pivot.a*pivot.b - pivot.b**2
            conjugate = GF((pivot.a + pivot.b) / norm, -pivot.b / norm)
            ratios = [x * conjugate for x in direction]
            for a, b in itertools.product(limit, repeat=2):
                result = [(a*x.a + b*x.b, a*x.b + b*(x.a + x.b)) for x in ratios]
                if all(c.denominator == 1 and abs(c) <= radius for pair in result for c in pair):
                    axes.add(tuple(tuple(map(int, pair)) for pair in result))
    return axes


def axis_lookup(edge_radius):
    axes = np.asarray(sorted(exact_axes(edge_radius)), dtype=np.int64).reshape(-1, 6)
    side = 2 * edge_radius + 1
    strides = side ** np.arange(5, -1, -1, dtype=np.int64)
    offset = edge_radius * int(strides.sum())
    is_axis = np.zeros(side**6, dtype=bool)
    is_axis[axes @ strides + offset] = True
    return axes, strides, offset, is_axis


def simplex_candidates(radius):
    columns = sorted(exact_axes(radius))
    _, strides, offset, is_axis = axis_lookup(2 * radius)
    codes = np.asarray(columns, dtype=np.int64).reshape(-1, 6) @ strides
    adjacency = [
        int.from_bytes(np.packbits(is_axis[codes - code + offset], bitorder="little"), "little")
        for code in codes
    ]
    return columns, adjacency


def demicube_neighborhoods(radius):
    """Build one compatibility graph at a time, indexed relative to its first column."""
    axes, strides, offset, is_axis = axis_lookup(2 * radius)
    column_side = 2 * radius + 1
    column_strides = column_side ** np.arange(5, -1, -1, dtype=np.int64)
    roots = 0
    start = time.monotonic()
    for first in col.make_columns(radius):
        # Each column can use its canonical sign. The least column of a
        # canonical tuple must also be least under signed cyclic permutations.
        if first > a5.ZERO or first != min(signed_cyclic_images(first)):
            continue
        roots += 1
        if roots % 5000 == 0:
            print(f"  {roots:,} D8 first columns in {time.monotonic() - start:.0f}s", flush=True)
        vector = np.asarray(first, dtype=np.int64).reshape(6)
        candidates = axes - vector
        box = np.all(np.abs(candidates) <= radius, axis=1)
        candidates = candidates[box]
        codes = candidates @ column_strides
        candidates = candidates[(codes <= 0) & (codes >= vector @ column_strides)]
        candidates = candidates[is_axis[(vector - candidates) @ strides + offset]]
        if len(candidates) < 2 or np.linalg.matrix_rank(
            candidates[:, ::2] + col.PHI * candidates[:, 1::2], tol=1e-8,
        ) < 2:
            continue
        codes = candidates @ strides
        graphs = []
        for i, code in enumerate(codes):
            allowed = is_axis[codes + code + offset] & is_axis[codes - code + offset]
            allowed[:i] = False
            graphs.append(int.from_bytes(np.packbits(allowed, bitorder="little"), "little"))
        columns = [tuple(tuple(map(int, row[i:i+2])) for i in (0, 2, 4)) for row in candidates]
        yield first, columns, graphs


def simplex_cliques(columns, adjacency):
    """Maximal compatible anchored supports that can span three dimensions."""
    xyz = np.asarray([col.vfloat(v) for v in columns])
    neighbors = [mask & ~(1 << i) for i, mask in enumerate(adjacency)]
    zero = columns.index(a5.ZERO)
    cliques = []

    def search(chosen, pending, excluded):
        if not pending and not excluded:
            indices = list(col.bit_iter(chosen))
            if len(indices) >= 4 and np.linalg.matrix_rank(xyz[indices], tol=1e-8) == 3:
                cliques.append(chosen)
            return
        pivot = max(col.bit_iter(pending | excluded),
                    key=lambda i: (pending & neighbors[i]).bit_count())
        for i in col.bit_iter(pending & ~neighbors[pivot]):
            bit = 1 << i
            search(chosen | bit, pending & neighbors[i], excluded & neighbors[i])
            pending ^= bit
            excluded |= bit

    search(1 << zero, neighbors[zero], 0)
    return cliques


def simplex_supports(columns, cliques):
    """Reduce supports under signed cyclic permutations and anchored scaling."""
    index = {v: i for i, v in enumerate(columns)}
    transforms = list(zip(*([1 << index[image] for image in signed_cyclic_images(v)]
                            for v in columns)))
    covered = set()
    normalized = set()
    for mask in sorted(cliques, key=int.bit_count, reverse=True):
        if mask in covered:
            continue
        indices = list(col.bit_iter(mask))
        for transform in transforms:
            covered.add(sum(transform[i] for i in indices))
        support = sorted((columns[i] for i in indices), key=lambda v: tuple(col.vfloat(v)))
        offsets = [col.vsub(v, support[0]) for v in support]
        a, b = next(x for v in offsets for x in v if x != (0, 0))
        # Multiplication by the conjugate gives a common rational denominator.
        norm = a * a + a * b - b * b
        numerators = [x for v in offsets for pair in v for x in col.zmul(pair, (a + b, -b))]
        common = math.gcd(norm, *numerators) * (1 if norm > 0 else -1)
        key = (support.index(a5.ZERO), norm // common, *(x // common for x in numerators))
        if key not in normalized:
            normalized.add(key)
            yield indices


@lru_cache(maxsize=16)
def simplex_weights(size, free_columns):
    """Enumerate the columns besides the required occurrence of the zero column."""
    total = math.comb(size + free_columns - 1, free_columns)
    stream = itertools.chain.from_iterable(
        itertools.combinations_with_replacement(range(size), free_columns)
    )
    return np.fromiter(
        stream, dtype=np.min_scalar_type(size - 1), count=free_columns * total
    ).reshape(-1, free_columns)


def sweep(shape, radius):
    start = time.monotonic()
    demicube = shape == "1_51"
    vertices, edges = models_for_shape(shape)
    if demicube:
        columns, adjacency = [], []
    else:
        columns, adjacency = simplex_candidates(radius)
    grams = [col.outer_gram(v) for v in columns]
    final_columns = defaultdict(int)
    positive = [0] * 10
    negative = [0] * 10
    def prepare_demicube():
        positive_bits = [bytearray((len(columns) + 7) // 8) for _ in range(10)]
        negative_bits = [bytearray((len(columns) + 7) // 8) for _ in range(10)]
        final_columns.clear()
        for i, gram in enumerate(grams):
            constraints = gram_constraints(gram)
            final_columns[constraints] |= 1 << i
            for j, coefficient in enumerate(constraints):
                if coefficient:
                    bitsets = positive_bits if coefficient > 0 else negative_bits
                    bitsets[j][i // 8] |= 1 << (i % 8)
        positive[:] = [int.from_bytes(bits, "little") for bits in positive_bits]
        negative[:] = [int.from_bytes(bits, "little") for bits in negative_bits]
    hits = {}
    orthoplex_hits = {}
    stats = Counter()
    evaluated = set()

    def record(indices, first=None):
        chosen = tuple(columns[i] for i in indices)
        if first is not None:
            chosen = (first, *chosen)
        factor = math.gcd(*(x for v in chosen for pair in v for x in pair))
        if not factor:
            return
        chosen = tuple(tuple(tuple(x // factor for x in pair) for pair in v) for v in chosen)
        if chosen in evaluated:
            return
        evaluated.add(chosen)
        variants = [chosen]
        if demicube:
            columns_array = np.asarray(chosen, dtype=np.int64).reshape(8, 6)
            antipodes = np.unique(np.concatenate((columns_array, -columns_array)), axis=0)
            xyz = antipodes[:, ::2] + col.PHI * antipodes[:, 1::2]
            n, distances = spectrum(xyz)
            signature = sig_from_spectrum(n, distances)
            orthoplex_hits.setdefault(signature, {"N": n, "columns": chosen})
            variants.append((col.vscale_int(-1, chosen[0]), *chosen[1:]))
        else:
            variants = [(a5.ZERO, *chosen)]
        for variant in variants:
            # Collapse by exact coefficient pairs before comparing geometry.
            raw = vertices @ np.asarray(variant, dtype=np.int64).reshape(len(variant), 6)
            points, inverse = np.unique(raw, axis=0, return_inverse=True)
            xyz = points[:, ::2] + col.PHI * points[:, 1::2]
            n, distances = spectrum(xyz)
            if n < 4:
                continue
            projected_edges = {
                tuple(sorted((inverse[i], inverse[j])))
                for i, j in edges if inverse[i] != inverse[j]
            }
            lengths = np.sum((xyz[:, None] - xyz[None, :]) ** 2, axis=2)
            shortest = lengths[lengths > 1e-12].min()
            edge_spectrum = tuple(sorted(round(float(lengths[i, j] / shortest), 8)
                                         for i, j in projected_edges))
            signature = sig_from_spectrum(n, (*distances, -1, *edge_spectrum))
            if signature not in hits:
                hits[signature] = {
                    "N": n, "columns": variant, "visible_edges": len(projected_edges),
                }
                print(f"  {shape} R={radius}: hit {len(hits)} {signature}", flush=True)

    def visit(mask, indices, gram, first):
        if not mask:
            return
        remaining = 7 - len(indices)
        constraints = gram_constraints(gram)
        if remaining == 1:
            needed = tuple(-x for x in constraints)
            mask &= final_columns.get(needed, 0)
            for i in col.bit_iter(mask):
                stats["isotropic"] += 1
                record((*indices, i), first)
            return
        for coefficient, pos, neg in zip(constraints, positive, negative):
            if (coefficient > 0 and not mask & neg) or (coefficient < 0 and not mask & pos):
                return
        while mask:
            bit = mask & -mask
            i = bit.bit_length() - 1
            visit(mask & adjacency[i], (*indices, i), col.gram_add(gram, grams[i]), first)
            mask ^= bit

    def visit_simplex(indices):
        # Integer matrix products evaluate the same centered Gram equations
        # for many multisets at once. Filter on xx - yy before the full test.
        vectors = np.asarray([columns[i] for i in indices], dtype=np.int64).reshape(-1, 6)
        vertex_count = len(vertices)
        constraints = vertex_count * np.asarray(
            [gram_constraints(grams[i]) for i in indices], dtype=np.int64
        )
        combinations = simplex_weights(len(indices), vertex_count - 1)
        stats["leaves"] += len(combinations)
        for chunk in np.array_split(combinations, max(1, math.ceil(len(combinations) / 100_000))):
            summed = vectors[chunk].sum(axis=1)
            x, u, y, v = summed[:, :4].T
            mask = constraints[:, 0][chunk].sum(axis=1) == x*x + u*u - y*y - v*v
            candidates = chunk[mask]
            x, u, y, v, z, w = summed[mask].T
            target = np.column_stack((
                2*x*u + u*u - 2*y*v - v*v,
                x*x + u*u - z*z - w*w, 2*x*u + u*u - 2*z*w - w*w,
                x*y + u*v, x*v + u*y + u*v,
                x*z + u*w, x*w + u*z + u*w,
                y*z + v*w, y*w + v*z + v*w,
            ))
            matches = np.all(constraints[:, 1:][candidates].sum(axis=1) == target, axis=1)
            for row in candidates[matches]:
                stats["isotropic"] += 1
                record(tuple(indices[j] for j in row))

    if demicube:
        print(f"{shape} R={radius}: per-column compatibility graphs", flush=True)
        for first, columns, adjacency in demicube_neighborhoods(radius):
            grams = [col.outer_gram(v) for v in columns]
            prepare_demicube()
            visit((1 << len(columns)) - 1, (), col.outer_gram(first), first)
    else:
        print(f"{shape} R={radius}: {len(columns):,} candidates", flush=True)
        cliques = simplex_cliques(columns, adjacency)
        print(f"  {len(cliques):,} maximal full-rank anchored supports", flush=True)
        for indices in simplex_supports(columns, cliques):
            if stats["supports"] % 1000 == 0:
                print(f"  {stats['supports']:,} supports in {time.monotonic() - start:.0f}s", flush=True)
            stats["supports"] += 1
            visit_simplex(indices)
    return {
        "polytope": shape, "R": radius, "status": "complete", "stats": dict(stats),
        "elapsed_s": time.monotonic() - start, "hits": hits,
        **({"orthoplex_hits": orthoplex_hits} if demicube else {}),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("shape", choices=["1_51", "6_simplex", "7_simplex", "8_simplex"])
    parser.add_argument("--R", type=int, required=True)
    parser.add_argument("--out_dir", type=Path, default=Path("ongoing_work/dimension8"))
    args = parser.parse_args()
    if args.R < 1:
        parser.error("--R must be at least 1")
    result = sweep(args.shape, args.R)
    args.out_dir.mkdir(parents=True, exist_ok=True)
    path = args.out_dir / f"column_sweep_{args.shape}_R{args.R}.json"
    path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(f"{path}: {len(result['hits'])} hits in {result['elapsed_s']:.1f}s", flush=True)


if __name__ == "__main__":
    main()
