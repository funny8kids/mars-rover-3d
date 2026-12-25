#!/usr/bin/env python3
"""GLB inspector for mega_megablocks.glb (budget, per-node, per-material area / facade split).

Usage: python3 scripts/glb_inspect.py [path/to/mega_megablocks.glb]
"""
import json
import math
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT = os.path.join(HERE, "..", "out", "mega_megablocks.glb")

COMP = {5120: ("b", 1), 5121: ("B", 1), 5122: ("h", 2), 5123: ("H", 2), 5125: ("I", 4), 5126: ("f", 4)}
NCOMP = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}


def read_accessor(data, boff, j, idx):
    a = j["accessors"][idx]
    bv = j["bufferViews"][a["bufferView"]]
    fmt, size = COMP[a["componentType"]]
    n = NCOMP[a["type"]]
    start = boff + bv.get("byteOffset", 0) + a.get("byteOffset", 0)
    stride = bv.get("byteStride", size * n)
    out = []
    for i in range(a["count"]):
        off = start + i * stride
        out.append(struct.unpack_from("<" + fmt * n, data, off))
    return out


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else DEFAULT
    data = open(path, "rb").read()
    clen, _ = struct.unpack("<II", data[12:20])
    j = json.loads(data[20:20 + clen])
    boff = 20 + clen + 8
    acc = j["accessors"]
    print("FILE %s  %.1f KB  nodes=%d meshes=%d materials=%d images=%d" % (
        os.path.basename(path), len(data) / 1024.0, len(j["nodes"]), len(j["meshes"]),
        len(j.get("materials", [])), len(j.get("images", []))))
    for im in j.get("images", []):
        bv = j["bufferViews"][im["bufferView"]]
        b = data[boff + bv.get("byteOffset", 0): boff + bv.get("byteOffset", 0) + bv["byteLength"]]
        if b[:8] == b"\x89PNG\r\n\x1a\n":
            w, h = struct.unpack(">II", b[16:24])
            print("  image %-20s %dx%d  %d B  rawRGBA %.2f MB" % (im.get("name", "?"), w, h, len(b), w * h * 4 / 1e6))
    print("  materials:", ", ".join(m["name"] for m in j.get("materials", [])))
    print("  ext:", j.get("extensionsUsed"))
    tot_t = tot_v = 0
    for m in j["meshes"]:
        nt = nv = 0
        mat_area = {}
        mat_vert = {}
        mn = [1e9] * 3
        mx = [-1e9] * 3
        zsum = 0
        for p in m["primitives"]:
            pn = j["materials"][p["material"]]["name"]
            pos = read_accessor(data, boff, j, p["attributes"]["POSITION"])
            idx = read_accessor(data, boff, j, p["indices"])
            nt += len(idx) // 3
            nv += len(pos)
            for k in range(3):
                mn[k] = min(mn[k], min(v[k] for v in pos))
                mx[k] = max(mx[k], max(v[k] for v in pos))
            a_all = a_vert = 0.0
            for t in range(0, len(idx), 3):
                a = pos[idx[t][0]]
                b = pos[idx[t + 1][0]]
                c = pos[idx[t + 2][0]]
                ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
                vx, vy, vz = c[0] - a[0], c[1] - a[1], c[2] - a[2]
                nx = uy * vz - uz * vy
                ny = uz * vx - ux * vz
                nz = ux * vy - uy * vx
                ln = math.sqrt(nx * nx + ny * ny + nz * nz)
                ar = 0.5 * ln
                a_all += ar
                if abs(ny) < 0.55 * ln:
                    a_vert += ar
            mat_area[pn] = mat_area.get(pn, 0.0) + a_all
            mat_vert[pn] = mat_vert.get(pn, 0.0) + a_vert
        tot_t += nt
        tot_v += nv
        vtot = sum(mat_vert.values())
        print("\nNODE %-12s tris=%5d verts=%5d  bbox x %.2f..%.2f  y %.2f..%.2f  z %.2f..%.2f" % (
            m["name"], nt, nv, mn[0], mx[0], mn[1], mx[1], mn[2], mx[2]))
        print("   vertical facade area %.0f m2  | mega_windows %.0f m2 = %.1f%%" % (
            vtot, mat_vert.get("mega_windows", 0.0),
            100.0 * mat_vert.get("mega_windows", 0.0) / vtot if vtot else 0.0))
        print("   vert by mat: " + "  ".join("%s %.0f" % (k, v) for k, v in sorted(mat_vert.items(), key=lambda kv: -kv[1])))
    print("\nTOTAL tris=%d verts=%d" % (tot_t, tot_v))


if __name__ == "__main__":
    main()
