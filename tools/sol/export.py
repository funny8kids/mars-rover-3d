"""Encode and re-read the game trailer. Requires imageio-ffmpeg."""
from pathlib import Path
from subprocess import run, PIPE, STDOUT
import imageio_ffmpeg
import json
ff = imageio_ffmpeg.get_ffmpeg_exe()
video = 'release/RedStarbase-Trailer.mp4'
Path('release').mkdir(exist_ok=True)
def process(args):
    return run([ff,'-hide_banner','-nostdin','-y',*args],stdout=PIPE,stderr=STDOUT,check=True).stdout.decode('utf8',errors='replace')
takes = {v['frame']:v for v in map(json.loads,Path('shots/frames/takes.ndjson').read_text().splitlines())}
assert set(takes)==set(range(1080))
assert all(len({tuple(t['camera']) for t in takes.values() if t['i']==k})>1 for k in range(14))
assert takes[479]['grid']==1 and takes[674]['gate']>0
out = process(['-framerate','30','-start_number','0','-i','shots/frames/%04d.jpg','-i','shots/score.wav','-map','0:v','-map','1:a',
    '-vf','scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p,fade=t=out:st=35.55:d=0.45',
    '-c:v','libx264','-crf','15','-preset','fast','-profile:v','high','-pix_fmt','yuv420p',
    '-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-movflags','+faststart',
    '-c:a','aac','-b:a','320k','-ar','48000','-t','36',video])
Path('shots/encode.log').write_text(out,encoding='utf8')
checks=process(['-i',video,'-vf','blackdetect=d=0.12:pix_th=0.06,freezedetect=n=-50dB:d=0.3','-af','ebur128=peak=true','-f','null','-'])
Path('shots/decoded.log').write_text(checks,encoding='utf8')
print(checks[:1300],checks[-730:])
assert 'freeze_start' not in checks and 'Duration: 00:00:36.00' in checks
for n,f in [('contact','fps=2,scale=384:216,tile=4x6'),('cuts','select='+ '+'.join('eq(n\\,%d)'%i for i in [0,74,75,119,120,179,180,209,210,254,255,479,480,524,525,599,600,674,675,734,735,779,780,884,885,959,960,1060])+',scale=384:216,tile=4x7')]:
    process(['-i',video,'-vf',f,'-fps_mode','vfr','-q:v','2','shots/'+n+'-%d.jpg'])

