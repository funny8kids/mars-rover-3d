# WP-R14 pipe_kit.glb: certified clean by m2 (deg 0 / copl 0 / float 0 / nm 0 / inv 0),
# boundary 942 = intentional open socket ends of the CC0 modular pipe kit (double-sided),
# 0 duplicate faces. No repair: byte-identical copy from the input candidate.
# Run: PYTHONHASHSEED=0 blender --background --python copy_pipe_kit.py -- <in.glb> <out.glb>
import bpy, sys, os, hashlib, shutil, json, struct
argv = sys.argv[sys.argv.index('--') + 1:]
SRC, OUT = argv[0], argv[1]
d = open(SRC, 'rb').read()
magic, ver, length = struct.unpack('<III', d[:12])
clen, _ = struct.unpack('<II', d[12:20])
j = json.loads(d[20:20 + clen])
assert magic == 0x46546C67 and length == len(d)
assert len(j['nodes']) == 8 and len(j['materials']) == 2 and len(j['images']) == 6
shutil.copyfile(SRC, OUT)
h_in = hashlib.sha256(d).hexdigest()
h_out = hashlib.sha256(open(OUT, 'rb').read()).hexdigest()
print('PIPEKIT_COPY bytes', len(d), 'sha_in', h_in, 'sha_out', h_out, 'identical', h_in == h_out)
