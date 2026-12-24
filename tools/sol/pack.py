"""Package local exports with relative paths, then re-read every member."""
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
from hashlib import sha256
import sys
root=Path('release')
def digest(f):
    with f.open('rb') as stream:
        return sha256(stream.read()).hexdigest()
def pack(name):
    folder=root/name
    assert folder.is_dir()
    files=sorted(f for f in folder.rglob('*') if f.is_file())
    if name=='RedStarbase-Win64':
        assert (folder/'RedStarbase.exe').is_file() and (folder/'resources/app/web/index.html').is_file()
        assert len(list((folder/'resources/app/web/assets').glob('index-*.js')))==1
    if name=='Steam':
        assert len(list((folder/'Screenshots').glob('*.jpg')))>=5
    out=root/(name+'.zip')
    with ZipFile(out,'w',compression=ZIP_DEFLATED,compresslevel=4) as z:
        for f in files: z.write(f,f.relative_to(root).as_posix())
    with ZipFile(out) as z:
        assert len(z.namelist())==len(files)
        for f in files:
            assert sha256(z.read(f.relative_to(root).as_posix())).hexdigest()==digest(f),f
    print('PASS',out,len(files),out.stat().st_size)
if '--hash-only' not in sys.argv:
    for name in sys.argv[1:] or ['RedStarbase-Win64','Steam']:pack(name)
with (root/'SHA256SUMS.txt').open('w',encoding='ascii') as s:
    for name in ['RedStarbase-Win64.zip','RedStarbase-Trailer.mp4','RedStarbase-Flight.mp4','Steam.zip','RedStarbase-Win64/RedStarbase.exe']:
        if (root/name).is_file():print(digest(root/name),' ',name,file=s)
