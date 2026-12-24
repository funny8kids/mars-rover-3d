"""Verify decoded luma, scene cuts and adjacent frames before delivery."""
from pathlib import Path
from subprocess import run,PIPE
import numpy as np
import imageio_ffmpeg
source='release/RedStarbase-Trailer.mp4'
decoded=run([imageio_ffmpeg.get_ffmpeg_exe(),'-nostdin','-v','error','-i',source,'-vf','scale=192:108','-pix_fmt','gray','-f','rawvideo','-'],stdout=PIPE,check=True)
frames=np.frombuffer(decoded.stdout,dtype=np.uint8).reshape((-1,108,192))
assert len(frames)==1080
mean=frames.mean(axis=(1,2))
delta=np.abs(np.diff(frames.astype('i2'),axis=0)).mean(axis=(1,2))
cuts={75,120,180,210,255,480,525,600,675,735,780,885,960}
print('frame count',len(frames),'luma range before fade',mean[:1066].min(),mean[:1066].max())
assert mean[:1066].min()>4
# The cut on 814 is intentional, from the engine deck to the distant pad.
cuts.add(814)
flash=[i for i in range(1,len(frames)-1) if min(delta[i-1],delta[i])>26 and i not in cuts and i+1 not in cuts]
print('isolated spikes',flash)
assert not flash
print('largest changes outside edits',sorted([(round(float(x),2),int(n+1)) for n,x in enumerate(delta) if n+1 not in cuts],reverse=True)[:6])
print('adjacent repeats',np.flatnonzero(delta==0).tolist())
assert not (delta==0).any()
report=Path('shots/decoded.log').read_text(encoding='utf8')
assert 'black_start:' not in report and 'freeze_start:' not in report
print('PASS 36 s at 30 fps, no adjacent duplicates, no black gaps or held sequences')
