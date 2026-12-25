from plots import *
t=rows(HERE/'inner.csv')
for i in range(0,len(t),10):
    plot([byfile[r[k]] for r in t[i:i+10] for k in ('left','right')],f'geo{i}',4,312,196,False)
risk=[r for r in A if r['subset']!='test' and any(y+h/2<.32 and w>.06 for x,y,w,h in labels(r))]
risk.sort(key=lambda r:-max(w*h for x,y,w,h in labels(r) if y+h/2<.32))
for i in range(0,min(36,len(risk)),12):
    plot(risk[i:i+12],f'high{i}',3,399,254)
save(HERE/'screen_top.csv',risk)
print('risk',len(risk))
siblings=[r for r in A if r['group']=='1569']
plot(siblings,'siblings',2,588,354)
