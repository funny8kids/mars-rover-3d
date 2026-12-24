import math
D={'A':(16,-34),'B':(34,10),'C':(14,34),'D':(-26,0)}
order=['A','B','C','D']
idx={k:i for i,k in enumerate(order)}
dist=lambda a,b: math.hypot(D[a][0]-D[b][0],D[a][1]-D[b][1])
def run(policy, v=8.0, hold=0.85, T=120.0, verbose=False):
    at=0; prev=-1; visited=1; score=0; count=0; chain=0; extra=0; t=0.0
    score0=300
    while True:
        offers=[]
        for k in (1,2,3):
            to=(at+k)%4; p=order[to]; src=order[at]
            dd=round(dist(src,p)); kind=(count+k-1)%3
            base=dd+(20 if to==prev else 65)+(0 if visited&(1<<to) else 30)
            bonus=[85,60,110][kind]+min(5,chain)*25
            limit=math.ceil(7+dd/7)
            offers.append(dict(to=to,dd=dd,kind=kind,base=base,bonus=bonus,val=base+bonus,limit=limit))
        if policy=='nearest': pick=min(offers,key=lambda o:o['dd'])
        elif policy=='value': pick=max(offers,key=lambda o:o['val'])
        elif policy=='style': pick=max(offers,key=lambda o:(o['kind']==2, o['val']))
        elif policy=='fixed1': pick=offers[0]
        travel=pick['dd']/v + hold
        if t+travel > T+extra: break
        t+=travel
        chain+=1
        score+=pick['val']; count+=1
        newv=visited|(1<<pick['to'])
        if visited!=15 and newv==15: extra=8
        visited=newv; prev=at; at=pick['to']
    return count, score, extra, chain
for pol in ['nearest','value','style']:
    c,s,e,ch=run(pol)
    print(pol, 'orders',c,'score',s,'extra',e,'time',120+ (8 if e else 0),'PT/s',round(s/(120+(8 if e else 0)),1))
print('sensitivity v=10:')
for pol in ['nearest','value','style']:
    c,s,e,ch=run(pol,v=10)
    print(pol, 'orders',c,'score',s,'PT/s',round(s/(120+(8 if e else 0)),1))
# value of picking kind: bonus diffs
print('bonus diffs at chain5: style-rush', (110+125)-(85+125), 'style-fragile', (110+125)-(60+125))
print('one extra order worth ~', round(run('value')[1]/run('value')[0],1),'PT; at 30 PT/s =', round(run('value')[1]/run('value')[0]/30,2),'s of throughput')
