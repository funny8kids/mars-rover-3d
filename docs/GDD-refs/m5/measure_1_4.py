import re, os, json, glob
R='/workspace/nucleus/work/projects/p-0c1ba54d6ba2499c848eee473efdfb23/repo'
src=os.path.join(R,'src')
files=[]
for root,_,fs in os.walk(src):
    for f in fs:
        if f.endswith('.js') or f.endswith('.css') or f.endswith('.html'):
            files.append(os.path.join(root,f))
files.append(os.path.join(R,'index.html'))
cjk=re.compile(r'[\u4e00-\u9fff]')
lit=re.compile(r"""'(?:[^'\\]|\\.)*'|"(?:[^"\\]|\\.)*"|`(?:[^`\\]|\\.)*`""")
tot_cn=0; uniq=set(); per={}
for p in files:
    s=open(p,encoding='utf-8').read()
    c=0
    for m in lit.finditer(s):
        t=m.group(0)[1:-1]
        n=len(cjk.findall(t))
        if n>0:
            c+=n; uniq.add(t)
    per[os.path.relpath(p,R)]=c
    tot_cn+=c
print('JS/CSS/HTML files scanned:',len(files))
print('CJK chars in string literals (with duplicates):',tot_cn)
print('unique CJK-containing literals:',len(uniq))
print('CJK chars in unique literals:', sum(len(cjk.findall(t)) for t in uniq))
print('Top 25 files by CJK chars:')
for k,v in sorted(per.items(), key=lambda kv:-kv[1])[:25]:
    print('  %6d  %s'%(v,k))
# lines of JS
js=[p for p in files if p.endswith('.js')]
print('JS files:',len(js),'lines:',sum(1 for p in js for _ in open(p,encoding='utf-8',errors='ignore')))
# glb count / size
glbs=glob.glob(os.path.join(R,'public/assets/*.glb'))
print('GLB files:',len(glbs),'bytes:',sum(os.path.getsize(g) for g in glbs))
# audio
aud=glob.glob(os.path.join(R,'public/assets/audio/*'))
print('audio files:',len(aud),'bytes:',sum(os.path.getsize(a) for a in aud))
