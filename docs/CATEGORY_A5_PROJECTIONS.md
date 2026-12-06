# Simplex orthographic projections

Strict orthographic zomeable projections of higher-dimensional simplices and
their uniform relatives.

## 5-simplex family (A5)

This section covers all 19 uniform Wythoff polytopes of the 5-simplex family.

| Source polytope | Ringed nodes | Zomeable projections | Viewer |
|---|---:|---:|---|
| 5-simplex | `1` | 3 | [3D viewer ->](https://nanma80.github.io/zomeable-4polytopes/output/a5_projections/5_simplex.html) |
| Rectified 5-simplex | `2` | 3 | [3D viewer ->](https://nanma80.github.io/zomeable-4polytopes/output/a5_projections/rectified_5_simplex.html) |
| Birectified 5-simplex | `3` | 3 | [3D viewer ->](https://nanma80.github.io/zomeable-4polytopes/output/a5_projections/birectified_5_simplex.html) |
| Truncated 5-simplex | `1,2` | 3 | [3D viewer ->](https://nanma80.github.io/zomeable-4polytopes/output/a5_projections/a5_t12.html) |
| Cantellated 5-simplex | `1,3` | 3 | [3D viewer ->](https://nanma80.github.io/zomeable-4polytopes/output/a5_projections/a5_t13.html) |
| Runcinated 5-simplex | `1,4` | 3 | [3D viewer ->](https://nanma80.github.io/zomeable-4polytopes/output/a5_projections/a5_t14.html) |
| Stericated 5-simplex | `1,5` | 3 | [3D viewer ->](https://nanma80.github.io/zomeable-4polytopes/output/a5_projections/a5_t15.html) |
| Bitruncated 5-simplex | `2,3` | 3 | [3D viewer ->](https://nanma80.github.io/zomeable-4polytopes/output/a5_projections/a5_t23.html) |
| Bicantellated 5-simplex | `2,4` | 3 | [3D viewer ->](https://nanma80.github.io/zomeable-4polytopes/output/a5_projections/a5_t24.html) |
| Cantitruncated 5-simplex | `1,2,3` | 3 | [3D viewer ->](https://nanma80.github.io/zomeable-4polytopes/output/a5_projections/a5_t123.html) |
| Runcitruncated 5-simplex | `1,2,4` | 3 | [3D viewer ->](https://nanma80.github.io/zomeable-4polytopes/output/a5_projections/a5_t124.html) |
| Steritruncated 5-simplex | `1,2,5` | 3 | [3D viewer ->](https://nanma80.github.io/zomeable-4polytopes/output/a5_projections/a5_t125.html) |
| Runcicantellated 5-simplex | `1,3,4` | 3 | [3D viewer ->](https://nanma80.github.io/zomeable-4polytopes/output/a5_projections/a5_t134.html) |
| Stericantellated 5-simplex | `1,3,5` | 3 | [3D viewer ->](https://nanma80.github.io/zomeable-4polytopes/output/a5_projections/a5_t135.html) |
| Bicantitruncated 5-simplex | `2,3,4` | 3 | [3D viewer ->](https://nanma80.github.io/zomeable-4polytopes/output/a5_projections/a5_t234.html) |
| Runcicantitruncated 5-simplex | `1,2,3,4` | 3 | [3D viewer ->](https://nanma80.github.io/zomeable-4polytopes/output/a5_projections/a5_t1234.html) |
| Stericantitruncated 5-simplex | `1,2,3,5` | 3 | [3D viewer ->](https://nanma80.github.io/zomeable-4polytopes/output/a5_projections/a5_t1235.html) |
| Steriruncitruncated 5-simplex | `1,2,4,5` | 3 | [3D viewer ->](https://nanma80.github.io/zomeable-4polytopes/output/a5_projections/a5_t1245.html) |
| Omnitruncated 5-simplex | `1,2,3,4,5` | 3 | [3D viewer ->](https://nanma80.github.io/zomeable-4polytopes/output/a5_projections/a5_t12345.html) |

All 57 labelled models are available in this folder tree:

- [`output/a5_projections/`](../output/a5_projections/)

The ball counts on the viewer pages count distinct 3D ball positions after
projection, not vertices of the original 5-polytope.

A polytope-independent raw-column `Z[phi]^3` sweep saturates at **three distinct
projection geometries**, applied to all 19 A5 Wythoff polytopes (57 models in
total).  Higher-bound checks return the same three geometries, so this category
has reached bounded numerical saturation in the same empirical sense as the
rest of the corpus.

38 of the 57 models are fully buildable with standard vZome struts (a
phi-power strut length, or exactly double one, matched per color orbit); the
remaining 19 are direction-zomeable (every edge parallel to a zometool axis)
but not realizable at standard strut lengths.  Notably the 5-simplex projects
onto a **regular octahedron** (octahedral symmetry, order 48): its 12 edges are
standard Green struts and its 3 long diagonals are exactly double-length Blue
struts.

See [`A5_PROJECTIONS.md`](A5_PROJECTIONS.md) for the sweep method and the
symmetry/buildability audit.

## Regular 6-simplex (A6)

The regular 6-simplex has 3 distinct projections.

[Page 1](../output/gosset_projections/6_simplex.html)

See the [sweep methodology](GOSSET_PROJECTIONS.md#8-demicube-and-8-simplex)
and [model manifest](../output/gosset_projections/6_simplex/manifest.json).

## Regular 7-simplex (A7)

The regular 7-simplex has 18 distinct projections.

[Page 1](../output/gosset_projections/7_simplex.html) ·
[Page 2](../output/gosset_projections/7_simplex_page2.html) ·
[Page 3](../output/gosset_projections/7_simplex_page3.html)

See the [sweep methodology](GOSSET_PROJECTIONS.md#8-demicube-and-8-simplex)
and [model manifest](../output/gosset_projections/7_simplex/manifest.json).

## Regular 8-simplex (A8)

The regular 8-simplex has 42 distinct projections.

[Page 1](../output/gosset_projections/8_simplex.html) ·
[Page 2](../output/gosset_projections/8_simplex_page2.html) ·
[Page 3](../output/gosset_projections/8_simplex_page3.html) ·
[Page 4](../output/gosset_projections/8_simplex_page4.html) ·
[Page 5](../output/gosset_projections/8_simplex_page5.html) ·
[Page 6](../output/gosset_projections/8_simplex_page6.html)

See the [sweep methodology](GOSSET_PROJECTIONS.md#8-demicube-and-8-simplex)
and [model manifest](../output/gosset_projections/8_simplex/manifest.json).
