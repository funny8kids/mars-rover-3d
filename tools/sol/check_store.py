from pathlib import Path
import imageio_ffmpeg,subprocess,re
ff=imageio_ffmpeg.get_ffmpeg_exe()
base=Path('release/Steam')
assets={'Header.png':(920,430),'Small.png':(462,174),'Main.png':(1232,706),'Vertical.png':(748,896),
  'Library-Capsule.png':(600,900),'Library-Hero.png':(3840,1240),'Library-Header.png':(920,430),
  'Library-Logo.png':(1280,720),'AppIcon.jpg':(184,184),'Shortcut.png':(256,256)}
for n in range(1,11):assets[f'Screenshots/{n:02d}.jpg']=(1920,1080)
for file,(w,h) in assets.items():
    p=base/file
    log=subprocess.run([ff,'-nostdin','-hide_banner','-i',str(p),'-frames:v','1','-f','null','-'],capture_output=True,check=True).stderr.decode(errors='replace')
    info=next(l for l in log.splitlines() if 'Video:' in l)
    assert f'{w}x{h}' in info,(info,w,h)
    if file=='Library-Logo.png':assert 'rgba' in info
    print('PASS',file,w,h,p.stat().st_size)
