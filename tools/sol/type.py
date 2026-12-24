"""Build locally hosted display faces from Google Fonts upstream in shots/."""
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools import subset
from urllib.request import urlretrieve
from urllib.parse import quote
import re

families={'oxanium':'Oxanium[wght].ttf','zcoolqingkehuangyou':'ZCOOLQingKeHuangYou-Regular.ttf',
          'jetbrainsmono':None,'ibmplexsans':None,'bigshoulders':None,'notosanssc':None}
src=Path('src')
text=''.join(p.read_text('utf8') for p in [Path('index.html'),*src.rglob('*.js')])
folder=src/'fonts'
notice='# Red Starbase · Font licences\n\n'
for name,ttf in families.items():
    url='https://raw.githubusercontent.com/google/fonts/main/ofl/'+name+'/'
    lic=Path('shots',name+'.txt')
    lic.parent.mkdir(exist_ok=True)
    if not lic.exists():urlretrieve(url+'OFL.txt',lic)
    notice+='## '+name+'\n\n'+url+'OFL.txt\n\n'+lic.read_text('utf8').strip()+'\n\n'
    if not ttf:continue
    file=Path('shots',name+'.ttf')
    if not file.exists():urlretrieve(url+quote(ttf),file)
    font=TTFont(file)
    if name=='zcoolqingkehuangyou':
        sub=subset.Subsetter()
        sub.populate(text=''.join(set(re.findall('[\u3000-\u9fff\uff00-\uffef]',text))))
        sub.subset(font)
    font.flavor='woff2'
    font.save(folder/(name+'.woff2'))
(folder/'LICENSES.md').write_text(notice,'utf8')
