"""Probe small annotation shifts on a copy of each box, without editing the original."""
from audit42 import GT,read,save,load,replay,check


def main():
    gt=read(GT)
    data=[]
    for s,c in gt['video_sources'].items():
        result,_=load('roi640',2,s,c)
        items=[r for r in gt['ground_truth_items'] if r['video_id']==s]
        for gate in (None,.5):
            def solve(g):
                return replay(g,result['tracks'],result['inference_times'],gate)
            original=solve(items)
            for i,g in enumerate(items):
                oid=g['object_id']
                for dx,dy in ((-2,0),(2,0),(0,-2),(0,2)):
                    b=[u+d for u,d in zip(g['approx_box_xyxy'],(dx,dy,dx,dy))]
                    if not (0<=b[0]<b[2]<=c['width'] and 0<=b[1]<b[3]<=c['height']):
                        continue
                    modified=items.copy()
                    modified[i]=dict(g,approx_box_xyxy=b)
                    after=solve(modified)
                    before_links=original['matches']
                    after_links=after['matches']
                    changed=[k for k in original['outcomes'] if before_links.get(k)!=after_links.get(k)]
                    switches=[k for k in changed if k in before_links and k in after_links]
                    data.append(dict(gate=gate or 'v3',object_id=oid,dx=dx,dy=dy,
                           changed='|'.join(changed),switched='|'.join(switches),
                           delta_tp=after['counts'][0]-original['counts'][0],
                           delta_fp=after['counts'][1]-original['counts'][1]))
    check(gt==read(GT),'GT mutation')
    save('jitter.csv',data)
    for gate in ('v3',.5):
        subset=[r for r in data if r['gate']==gate]
        print(gate,len(subset),'changed',sum(bool(r['changed']) for r in subset),
              'switches',sum(bool(r['switched']) for r in subset),
              'TP changes',[(r['object_id'],r['dx'],r['dy'],r['delta_tp']) for r in subset if r['delta_tp']])


if __name__=='__main__':
    main()
