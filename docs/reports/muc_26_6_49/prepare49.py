"""Provisional visual review on native frames. Never import detection or scoring."""
import json
from batch49 import *
from roi.geometry import region
from violation.checker import ViolationChecker

# Positives are standing in the pedestrian zone, negatives on private levels.
BOXES = {
 'H07': [
  ('Phở bò · cơm bình dân',[549,448,690,641],True,'Hai chân trên nền xám.',False),
  ('Sửa xe · thay dầu',[617,267,694,387],True,'Hai chân trước bồn cây.',False),
  ('Cà phê · trà đá',[906,307,1000,452],True,'Chân trái chạm lối đi, chân phải trên gạch đỏ. Cần xác nhận ranh giới.',True),
  ('Nhà thuốc GPP',[757,159,809,245],True,'Cạnh xe máy, chân trên phần lát xám.',False),
  ('Bảng vàng sát cây',[638,134,682,210],True,'Chân gần bồn cây, chữ bị biến dạng.',True),
  ('Bảng đỏ cạnh tủ kính',[731,96,772,155],True,'Kiểm tra chân sát mép bậc, có lúc bị người che.',True)],
 'H08': [
  ('Cà phê · sinh tố',[334,466,435,611],False,'Chân bảng chữ A trên nền gạch đỏ cạnh bàn ghế.',False),
  ('Sửa xe máy',[488,231,554,333],False,'Nằm trên gạch hồng sát mép dốc.',True),
  ('Bảng đỏ gần cột',[562,120,610,200],False,'Trên nền hồng trước quán.',False)],
 'H09': [
  ('Sửa xe máy · vá săm',[578,215,678,361],True,'Hai chân trên hè, xe tải đi ngang che một phần.',False),
  ('Cơm tấm · bún chả',[844,270,947,442],True,'Chân đặt trên hè trước bậc đỏ, xe tải đi qua.',False)],
 'H10': [
  ('Bảng nhỏ sát cửa nhà thuốc',[750,202,776,255],False,'Có vẻ là bảng đứng trên thềm cao. Xóa nếu là bảng gắn tường hoặc tủ hàng.',True)],
 'H11': []
}
ROI = {
 'H07': [[598,93],[709,57],[758,146],[847,288],[957,451],[1105,719],[505,719]],
 'H08': [[414,719],[520,423],[553,393],[637,145],[683,47],[776,47],[875,719]],
 'H09': [[0,79],[178,163],[384,220],[652,308],[1279,499],[1279,702],[0,172]],
 'H10': [[210,181],[288,150],[531,216],[881,362],[890,437],[1279,609],[1279,719],[1083,719]],
 'H11': [[0,643],[252,414],[446,232],[533,163],[596,155],[562,719],[0,719]]
}
NOTES={
 'H07':'Chú ý bảng cà phê xanh có hai chân ở hai phía mép bậc và bảng đỏ xa sát tủ kính.',
 'H08':'Ba biển được đặt trên nền riêng. Kiểm tra xem chân biển có vượt qua mép dốc không.',
 'H09':'Xem đoạn xe tải che hai biển. Giữ cùng một hộp cho mỗi biển đứng yên.',
 'H10':'Phóng to bảng trắng nhỏ ngay cửa nhà thuốc. Nếu là vật gắn tường hoặc tủ hàng, xóa hộp rồi xác nhận cảnh trống nếu phù hợp.',
 'H11':'Kiểm tra cả đoạn ô tô đi trên vỉa hè. Tủ điện, thùng rác và bảng gắn cao không thuộc phạm vi.'
}

def page():
    draft=read(HERE/'draft.json')
    zones={s:read(ROOT/c['roi_path'])['polygons'] for s,c in draft['video_sources'].items()}
    template=(A/'review.in').read_text('utf8')
    replacements={
      'Duyệt biển đặt đất · V15':'Duyệt đợt B · H07–H11',
      'DATN20224083 &nbsp; / &nbsp; V15':'DATN20224083 &nbsp; / &nbsp; V15 · ĐỢT B',
      'Duyệt hết 6 clip':'Duyệt hết 5 clip',
      '/6 đã duyệt':'/5 đã duyệt',
      'GT_V15_6_reviewed.json':'GT_V15_B_5_reviewed.json',
      'v15-review-/*HASH*/':'v15-review-B-'+sha(HERE/'draft.json'),
      '/*ZONES*/':json.dumps(zones),
      '/*DATA*/':json.dumps(draft,ensure_ascii=False).replace('<',r'\u003c'),
      '<p id="status">':'<p id="hint" style="background:#eff6fc;padding:10px;margin-top:10px"></p><p id="status">',
      'function render(){':"function render(){\n $('hint').textContent="+json.dumps(NOTES,ensure_ascii=False)+"[scene];",
      "source_draft:key":"source_draft:key,comments:state.comments||{}",
      '<button id="approve"':'<textarea id="comment" style="width:100%;margin-top:8px;font:inherit" placeholder="Ghi chú nếu thêm, xóa, sửa hoặc thấy ROI lệch"></textarea><button id="approve"',
      'function choose(s){':"""$('comment').oninput=()=>{state.comments=state.comments||{};state.comments[scene]=$('comment').value;persist()};
function choose(s){$('comment').value=state.comments?.[s]||'';""",
      'state.reviewer=who;sel=':"state.reviewer=who;$('comment').value=state.comments?.[scene]||'';sel=",
      "if(v.readyState<2)":"if(v.readyState<2||v.error)",
    }
    for pattern,value in replacements.items():
        check(template.count(pattern)==1,pattern)
        template=template.replace(pattern,value)
    (HERE/'DUYET_5_VIDEO_B.html').write_text(template,encoding='utf8')

def prepare():
    verify(read(A/'lock43.json'))
    data=read(HERE/'inventory.json')
    check(data.keys()==BOXES.keys()==ROI.keys(),'scenes')
    (HERE/'roi').mkdir(exist_ok=True)
    items=[]
    results=[]
    for s,c in data.items():
        check(sha(ROOT/c['path'])==c['sha256'],s)
        zone=ROI[s]
        check(region(zone) is not None,s)
        path=HERE/'roi'/(s+'.json')
        write(path,dict(camera_id=s,resolution=dict(width=1280,height=720),polygons=[zone],
                        total_regions=1,total_points=len(zone)))
        c.update(roi_path=path.relative_to(ROOT).as_posix(),roi_sha256=sha(path),ai_empty=not BOXES[s])
        for n,(name,box,pos,note,flag) in enumerate(BOXES[s],1):
            oid=f'{s}_{n:02}'
            label='VIOLATION' if pos else 'NORMAL'
            items.append(dict(video_id=s,object_id=oid,description=name,approx_box_xyxy=box,
                         appearance_time_range_sec=[0,10],ground_truth_label=label,justification=note,
                         priority='high' if flag else 'standard'))
            val=ViolationChecker(.30,True,15).check_multi(box,[zone])
            results.append(dict(id=oid,label=label,review=flag,overlap_pct=val['overlap_pct'],
                                feet=sum(val['points_inside'].values()),consistent=bool(val['is_violation']==pos)))
        if BOXES[s]:
            validate([r for r in items if r['video_id']==s],1280,720,10)
    save(HERE/'geometry_gt.csv',results)
    write(HERE/'draft.json',dict(metadata=dict(status='AI_DRAFT',human_reviewed=False,
          batch='B',approved=[],basis='Visual draft without predictions'),video_sources=data,
          ground_truth_items=items))
    page()

if __name__=='__main__':
    if sys.argv[1:]==['page']:
        page()
    else:
        prepare()
