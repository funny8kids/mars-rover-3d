"""Encode the in-engine performance and timed bilingual lower thirds."""
from pathlib import Path
from subprocess import run, STDOUT
import imageio_ffmpeg
import json
import sys
import re

ff=imageio_ffmpeg.get_ffmpeg_exe()
folder=Path('shots/liftoff')
events=json.loads((folder/'events.json').read_text(encoding='utf8'))
video='release/RedStarbase-Flight.mp4'

styles="""[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
ScaledBorderAndShadow: yes
YCbCr Matrix: TV.709
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Chinese,Microsoft YaHei,47,&H00E7F5FF,&H000000FF,&H99110603,&H88181102,-1,0,0,0,100,100,1.1,0,1,0.8,2,1,85,80,71,1
Style: Guide,Consolas,29,&H006BB6FF,&H000000FF,&H99110603,&H88181102,-1,0,0,0,100,100,1.2,0,1,0.8,2,1,87,80,136,1
Style: Mark,Consolas,25,&H15EDF7FF,&H000000FF,&H99110603,&H88181102,-1,0,0,0,100,100,2,0,1,0.7,1.2,9,80,78,64,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
def fmt(t):
    n=round(t*100)
    return '0:%02d:%02d.%02d'%(n//6000,n//100%60,n%100)
def title(t0,t1,style,txt):
    global styles
    styles+=fr'Dialogue: 0,{fmt(t0)},{fmt(t1)},{style},,0,0,0,,{{\fad(180,320)\blur0.4}}{txt}'+'\n'
title(.25,4.9,'Mark','RED STARBASE   /   IFT 05')
title(169.32,175.44,'Mark','RED STARBASE   /   06')
for i,(s,t,id,zh,en) in enumerate(events):
    if i==0:
        zh='星舰   /   第五次试飞重现'
        en='FLIGHT 05   IN-GAME RECONSTRUCTION'
    if id=='meco':
        zh='助推器关闭大部分发动机'
        en='MOST ENGINES CUTOFF'
    if id=='release':
        zh='发射台解锁'
    stop=min(events[i+1][0] if i+1<len(events) else 175.5,s+(5 if i==0 or id=='splash' else 4.24))
    n=abs(t)
    met=('T−' if t<0 else 'T+')+'%02d:%02d:%02d'%(n//3600,n//60%60,n%60)
    title(s+.03,stop,'Guide',met+'  /  '+en.upper())
    title(s+.03,stop,'Chinese',zh)
(folder/'labels.ass').write_text(styles,encoding='utf-8-sig')
filters='scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p,ass=shots/liftoff/labels.ass'
def encode(args,log):
    with open('shots/'+log+'.log','wb') as out:
        run([ff,'-hide_banner','-nostdin','-y',*args],stdout=out,stderr=STDOUT,check=True)
if 'proof' in sys.argv:
    encode(['-i','shots/liftoff/00071.jpg','-vf','setpts=PTS+2/TB,'+filters+',scale=960:540','-frames:v','1','-q:v','2','shots/film-title.jpg'],'title')
    sys.exit()
# A partial retake replaces only the two pad segments.
frames=sorted(folder.glob('*.jpg'))
assert (folder/'camera.ndjson').exists()
assert len(frames)==5280 and all(f.name=='%05d.jpg'%k and f.stat().st_size>24000 for k,f in enumerate(frames))
encode(['-framerate','30','-i','shots/liftoff/%05d.jpg','-i','shots/flight.wav','-vf',filters+',fade=t=in:d=0.4,fade=t=out:st=174.9:d=1.1',
    '-c:v','libx264','-threads','10','-crf','16','-preset','fast','-profile:v','high','-pix_fmt','yuv420p',
    '-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-movflags','+faststart',
    '-c:a','aac','-b:a','320k','-ar','48000','-t','176',video],'flight-encode')
encode(['-i',video,'-vf','blackdetect=d=0.23:pix_th=0.06,freezedetect=n=-50dB:d=0.4','-af','ebur128=peak=true','-f','null','-'],'flight-decoded')
check=Path('shots/flight-decoded.log').read_text(encoding='utf8',errors='replace')
print(check[:1100],check[-600:])
assert 'Duration: 00:02:56.00' in check and 'freeze_start' not in check and '5280' in check
assert all(float(t)<.5 or float(t)>174 for t in re.findall(r'black_start:([\d.]+)',check))
encode(['-i',video,'-vf','fps=1/4,scale=340:192,tile=4x6','-fps_mode','vfr','-q:v','2','shots/flight-board-%d.jpg'],'flight-board')
print('PASS all 5280 frames, H264 and AAC')
