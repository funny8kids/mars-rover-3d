"""Vector paths from the same OFL display face as the game title."""
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools.pens.basePen import BasePen
from pathlib import Path
import json
font = instantiateVariableFont(TTFont("src/fonts/big-shoulders-600-800.woff2"),{"wght":800})
glyphs=font.getGlyphSet()
class Pen(BasePen):
    def _moveTo(self,p): commands.append(['moveTo',*p])
    def _lineTo(self,p): commands.append(['lineTo',*p])
    def _qCurveToOne(self,p,q): commands.append(['quadraticCurveTo',*p,*q])
    def _curveToOne(self,p,q,r): commands.append(['bezierCurveTo',*p,*q,*r])
    def _closePath(self): commands.append(['closePath'])
out={}
for c in sorted(set("REDSTARBASE")):
    commands=[]
    gl=glyphs[font.getBestCmap()[ord(c)]]
    gl.draw(Pen(glyphs))
    out[c]=[gl.width,commands]
Path('shots/wordmark.json').write_text(json.dumps(out))
