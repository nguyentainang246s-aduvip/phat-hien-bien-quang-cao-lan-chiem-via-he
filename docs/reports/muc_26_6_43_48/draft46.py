"""Independent manual image annotations, expressed in native 1280 x 720 pixels."""
from holdout import *
from protocol42 import validate
from roi.geometry import region
from violation.checker import ViolationChecker

# Name, box, P (on walkway) or N (on shop platform). ? marks review priority.
ANNOTATIONS = {
'H01': [],
'H02': [
('Trắng gần chậu cây',968,529,1018,618,'P'),
('Vàng bên phải',1028,515,1082,610,'P'),
('Vàng gần cột',733,375,772,440,'P'),
('Xanh nhạt cạnh cột',786,368,824,435,'P'),
('Trắng đỏ gần người đi bộ',660,315,695,370,'P'),
('Trắng đỏ gần gốc cây',591,283,620,333,'P'),
('Nâu sau người đứng',557,236,584,278,'P?'),
('Trắng đỏ trước bồn cây',527,240,549,281,'P'),
('Xanh nhạt cao',509,217,532,264,'P'),
('Vàng cạnh cột đèn',471,206,493,242,'P'),
('Bảng nhiều dòng giữa lối',431,171,453,206,'P'),
('Trắng ở mép bồn',410,156,429,185,'P?'),
('Cam cạnh thân cây',389,150,407,182,'P?'),
('Vàng phía xa',350,127,368,154,'P?'),
('Xám sau biển vàng',335,115,351,139,'P?')],
'H03': [
('Phở bò gần camera',722,568,802,697,'P'),
('Sửa xe máy',642,374,694,455,'P'),
('Trà đá cạnh xe máy',904,401,969,505,'P'),
('Trắng đỏ gần gốc cây',641,280,685,355,'P'),
('Trắng phía sau xe máy',884,305,926,378,'P'),
('Đỏ trên thềm cửa hàng',992,365,1048,445,'N?'),
('Thuốc tây trên nền cửa hàng',1096,451,1164,550,'N?'),
('Trắng cạnh xe tay ga',568,209,595,251,'P?'),
('Xanh xa bị cây che',552,128,570,178,'P?')],
'H04': [
('Phở bò sáng',546,530,621,652,'P'),
('Cơm tấm vàng',566,414,624,507,'P'),
('Hộp sáng sát đường',578,265,619,338,'P?'),
('Đen chữ vàng',350,301,398,372,'P'),
('Xanh đậm',384,255,426,320,'P'),
('Vàng chữ đỏ',432,203,467,257,'P'),
('Trắng phía xa',473,144,499,180,'P?')],
'H05': [
('Phở bò',658,537,745,685,'P'),
('Sửa xe máy',674,388,744,500,'P'),
('Trà đá',776,348,834,447,'P'),
('Đỏ nhiều dòng',797,277,853,381,'P?'),
('Xôi sau xe máy',690,256,739,329,'P?'),
('Bảng đen chữ A',888,196,922,248,'P?'),
('Đen trên thềm',973,254,1019,326,'N?'),
('Nhà thuốc',1042,299,1115,405,'N'),
('Cơm tấm trên bậc',1103,364,1190,487,'N')],
'H06': [
('Trắng đỏ tiền cảnh',711,589,775,690,'P'),
('Bảng chữ A',797,543,867,644,'P'),
('Cà phê',901,450,960,538,'P'),
('Vàng lối phải',986,366,1042,446,'P'),
('Vàng cuối lối phải',1094,288,1135,346,'P'),
('Nghiêng trái',147,391,182,461,'P'),
('Trắng đỏ bên trái',280,311,329,383,'P'),
('Trắng sát mép đường',281,267,322,322,'P'),
('Trắng xanh gần cột',230,264,276,332,'P'),
('Vàng góc đối diện',546,181,574,227,'P'),
('Trắng góc đối diện',719,184,745,229,'P'),
('Trắng sát quầy',577,164,604,206,'P?')]
}

ZONES={
'H01': [[[0,518],[340,335],[811,102],[923,72],[958,74],[271,719],[0,719]]],
'H02': [[[284,81],[368,83],[581,192],[760,263],[999,388],[1279,613],[1279,719],[1115,719],[531,295]]],
'H03': [[[515,119],[573,118],[664,224],[829,298],[935,368],[1111,545],[1279,703],[1279,719],[688,719]]],
'H04': [[[523,102],[604,114],[650,719],[54,719],[177,561],[267,434],[348,307],[436,203]]],
'H05': [[[717,130],[811,121],[905,185],[975,295],[949,318],[1095,503],[1279,529],[1279,719],[613,719]]],
'H06': [[[596,719],[1098,305],[1173,237],[1279,295],[1279,719]],
        [[0,445],[171,279],[221,253],[325,311],[353,347],[342,391],[270,446],[0,551]],
        [[434,189],[515,168],[705,148],[821,194],[746,235],[636,244],[544,232]]]
}

def main():
    data=read(B/'inventory.json')
    check(set(data)==set(ANNOTATIONS)==set(ZONES),'inventory')
    (B/'roi').mkdir(exist_ok=True)
    all_gt=[]
    geo=[]
    for s,labels in ANNOTATIONS.items():
        poly=ZONES[s]
        check(all(region(p) is not None for p in poly),s)
        roi=B/'roi'/(s+'.json')
        write(roi,dict(camera_id=s,resolution=dict(width=1280,height=720),polygons=poly,
                       total_regions=len(poly),total_points=sum(map(len,poly))))
        data[s].update(roi_path=roi.relative_to(ROOT).as_posix(),roi_sha256=sha(roi),
                       ai_empty=s=='H01',reviewed_empty=False)
        for i,(name,x,y,u,v,c) in enumerate(labels,1):
            box=[x,y,u,v]
            oid=f'{s}_{i:02}'
            pos=c.startswith('P')
            g=dict(video_id=s,object_id=oid,description=name,approx_box_xyxy=box,
                   appearance_time_range_sec=[0,10],ground_truth_label='VIOLATION' if pos else 'NORMAL',
                   justification='Đặt trên lối đi' if pos else 'Đặt trên nền riêng của cửa hàng',
                   priority='high' if '?' in c else 'standard')
            all_gt.append(g)
            r=ViolationChecker(.30,True,15).check_multi(box,poly)
            geo.append(dict(id=oid,label=g['ground_truth_label'],priority=g['priority'],
                            overlap_pct=r['overlap_pct'],consistent=int(r['is_violation']==pos)))
        if labels:
            validate([g for g in all_gt if g['video_id']==s],1280,720,10)
    save(B/'geometry46.csv',geo)
    write(B/'draft.json',dict(metadata=dict(status='AI_DRAFT',human_reviewed=False,
          basis='Visual review before inference. One static box per visible board.'),
          video_sources=data,ground_truth_items=all_gt))

if __name__=='__main__':
    main()
