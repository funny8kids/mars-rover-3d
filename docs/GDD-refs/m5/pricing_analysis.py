import json, statistics as st, os
cp = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../.ultramath/smy1hbekp/m6/comps.json')
if not os.path.exists(cp):
    cp = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'comps.json')
d=json.load(open(cp))
rows=[]
for k,v in d.items():
    if v.get('price_usd') and v.get('median_min'):
        rows.append((v['name'], v['price_usd'], v['median_min'], v['avg_min'], v['reviews_total'], v['pct']))
print(len(rows),'comps with price+playtime')
import numpy as np
P=np.array([r[1] for r in rows]); M=np.array([r[2] for r in rows]); A=np.array([r[3] for r in rows]); Rv=np.array([r[4] for r in rows])
print('corr(price, median_min) = %.2f'%np.corrcoef(P,M)[0,1])
print('corr(price, log median) = %.2f'%np.corrcoef(P,np.log(M))[0,1])
b,a=np.polyfit(np.log(M),P,1)
print('OLS: price = %.2f + %.2f*ln(median_min); price at 540 min = $%.2f, at 1500 min = $%.2f'%(a,b,a+b*np.log(540), a+b*np.log(1500)))
for name,p,m,a2,rv,pct in sorted(rows,key=lambda r:r[2]):
    print('%-34s $%5.2f  med %4d  avg %4d  rev %6d  %s'%(name[:34],p,m,a2,rv,pct))
# price band medians
for lo,hi in [(0,9.99),(10,17.99),(18,24.99),(25,32),(33,50)]:
    sel=[m for p,m in zip(P,M) if lo<=p<=hi]
    if sel: print('band $%.0f-%.0f: n=%d median-of-medians %.0f min'%(lo,hi,len(sel),st.median(sel)))
print('dollar per hour (median): median of price/(median_min/60) = $%.1f'%st.median([p/(m/60) for p,m in zip(P,M)]))
print('dollar per hour (avg): median of price/(avg_min/60) = $%.1f'%st.median([p/(a2/60) for p,a2 in zip(P,A)]))
# reviews vs playtime
print('corr(log reviews, log median) = %.2f'%np.corrcoef(np.log(Rv),np.log(M))[0,1])
