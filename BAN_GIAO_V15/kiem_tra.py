"""Đối chiếu tệp, số đếm, bảng báo cáo và P95. Python 3.11+, không cần cài thư viện."""
from pathlib import Path
from collections import Counter
import sys,csv,hashlib,json,zipfile,statistics,math
from xml.etree import ElementTree as ET
if not __debug__:
    raise SystemExit("Hãy chạy không có -O để bật kiểm tra.")
sys.dont_write_bytecode=True
G=Path(__file__).resolve().parent
C=G/'01_HE_THONG';E=G/'02_THUC_NGHIEM';B=G/'03_BAO_CAO';D=E/'du_lieu';S=E/'nguon'
def sha(f):
    with f.open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
def read(p):return json.loads(p.read_text('utf-8-sig'))
def rows(p):
    with p.open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def numeric(q):return [int(q[k]) for k in ['tp','fp','fn','tn']]
def counts(ls,col):
    c=Counter(v[col] for v in ls)
    return [c[k] for k in ['TP','FP','FN','TN']]
def pct95(v):
    v=sorted(v);pos=.95*(len(v)-1);a=math.floor(pos)
    return v[a]+(v[math.ceil(pos)]-v[a])*(pos-a)
def compare_documents(tables):
    prefix='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
    for file in ['14_bang','Do_an']:
        with zipfile.ZipFile(B/(file+'.docx')) as z:
            assert z.testzip() is None
            xml=ET.fromstring(z.read('word/document.xml'))
            words=list(xml.iter(prefix+'tbl'))
            assert len(words)==(15 if file=='Do_an' else 14),file
            body=list(xml.find(prefix+'body'))
            for j,table in enumerate(words[:14],1):
                caption=''.join(t.text or '' for t in body[body.index(table)-1].iter(prefix+'t'))
                assert caption==f"Bảng 4.{j}. "+tables[j]['title'],(file,caption)
                vals=[[''.join(t.text or '' for t in cell.iter(prefix+'t')) for cell in row.findall(prefix+'tc')] for row in table.findall(prefix+'tr')]
                expect=[list(map(str,r)) for r in [tables[j]['header'],*tables[j]['rows']]]
                assert vals==expect,(file,j)
            if file=='Do_an':
                instr=' '.join(n.text or '' for n in xml.iter(prefix+'instrText'))
                # Word có thể lưu số thứ tự ở w:fldSimple hoặc w:instrText.
                instr+=' '+' '.join(n.get(prefix+'instr','') for n in xml.iter(prefix+'fldSimple'))
                assert instr.count('SEQ Bang ')==15 and instr.count('SEQ Hinh ')==16
                assert instr.count('TOC ')==3 and 'REF F' in instr and 'REF B' in instr
                appendix=words[14]
                cap=''.join(t.text or '' for t in body[body.index(appendix)-1].iter(prefix+'t'))
                assert cap.startswith('Bảng A.1.')
                values=[[''.join(t.text or '' for t in cell.iter(prefix+'t')) for cell in row.findall(prefix+'tc')]
                        for row in appendix.findall(prefix+'tr')]
                with (D/'tinh_huong/tong_hop.csv').open(encoding='utf-8-sig',newline='') as f:
                    assert values==list(csv.reader(f))
        assert (B/(file+'.pdf')).read_bytes().startswith(b'%PDF-')
    for ext in ['drawio','svg']:
        paths=list((B/'So_do').glob('*.'+ext));assert len(paths)==8
        for p in paths:ET.parse(p)
def check_scenarios():
    path=D/'tinh_huong'
    data=read(path/'doi_chieu.json')
    cases=data['scenes']
    assert list(cases)==[f'S{i:02d}' for i in range(1,8)]
    assert data['model_sha256']==sha(C/'models/best.onnx')
    assert data['source_fps']==24 and data['step']==12
    with (path/'tong_hop.csv').open(encoding='utf-8-sig',newline='') as f:
        table=list(csv.reader(f))
    assert table==[data['header']]+[list(map(str,row)) for row in data['rows']]
    assert len(table)==9 and sum(s['source']['frames'] for s in cases.values())==1632
    events=rows(path/'canh_bao.csv')
    runs=rows(path/'chay_lai.csv')
    assert len(events)==46 and len(runs)==28
    for key,line in zip(cases,table[1:-1],strict=True):
        obj=cases[key]
        meta=obj['source']
        assert key==line[0] and meta['frames']==12*int(line[2])
        assert sha(C/meta['video'])==meta['sha'] and sha(C/meta['roi'])==meta['roi_sha']
        for mode in ('monitor','full','demo'):
            record=obj[mode]
            emitted=[v for v in record['objects'] if v['event']]
            assert len(emitted)==record['alerts']==len(record['images'])
            assert all(v['status']=='CONFIRMED' and not v['coast'] for v in emitted)
            detections=[r for r in events if r['scene']==key and r['mode']==mode]
            assert [(v['frame'],v['id']) for v in emitted]==[(int(r['frame']),int(r['track'])) for r in detections]
            assert all(float(r['iou_median'])>=.5 for r in detections)
            assert {i['id'] for i in record['images']}=={v['id'] for v in emitted}
        assert len(obj['web'])==int(line[2])
        for j,web in enumerate(obj['web']):
            real=[v for v in obj['monitor']['objects'] if v['frame']==1+12*j and not v['coast']]
            assert not web['saving_enabled'] and web['saved_new_count']==0
            assert web['active_confirmed_count']==sum(v['status']=='CONFIRMED' for v in real)
            assert sorted(v['id'] for v in real)==sorted(x['track_id'] for x in web['events'])
        alerts=obj['web'][-1]['violations_count']
        assert alerts==obj['monitor']['alerts']
        assert list(map(int,line[3:]))==[obj['demo']['alerts'],alerts,alerts,3*alerts,alerts]
        for mode in ('monitor','replay','demo','full'):
            row,=[r for r in runs if r['Cảnh']==key and r['Chế độ']==mode]
            assert row['Khớp vết']=='True' and int(row['Lỗi'])==0
            count=obj['monitor' if mode=='replay' else mode]['alerts']
            assert int(row['Cảnh báo'])==count and int(row['Ảnh khớp'])==3*count
            assert int(row['Mới'])==(0 if mode=='replay' else count)
            assert int(row['Trùng'])==(count if mode=='replay' else 0)
    assert [sum(int(line[i]) for line in table[1:-1]) for i in range(2,8)]==[136,15,16,16,48,16]
    assert list(map(int,table[-1][2:]))==[136,15,16,16,48,16]
    loop=data['repeat']
    assert [(s['playback_round'],s['round_alerts'],s['violations_count']) for s in loop
            if s['current_frame']==240]==[(1,4,4),(2,4,8)]
    assert any(s['playback_round']==2 and s['round_alerts']==0 and s['violations_count']==4 for s in loop)
    assert not any(s['saved_new_count'] for s in loop)
    def observations(scene,track):
        return [v for v in cases[scene]['monitor']['objects'] if v['id']==track and not v['coast']]
    assert [v['frame'] for v in observations('S02',2)]==[1,13,37,61,85,97]
    assert not any(v['event'] for v in observations('S02',2))
    assert [v['frame'] for v in observations('S03',1) if v['event']]==[73]
    assert [r['id'] for r in cases['S03']['monitor']['images'] if r['reference']]==[1]
    shelf=[v['overlap_pct'] for v in observations('S07',5)]
    assert (len(shelf),min(shelf),max(shelf))==(12,25.9,27.8)
    print('OK Bảng A.1 · 7 cảnh, 28 lượt Monitor, 48 ảnh và 16 lượt trùng ở chế độ cắt ROI.')

def check_gt14():
    a=D/'gt14'
    run=read(a/'run.json')
    gt=read(S/'GT_V15_14.json')
    sources=gt['video_sources']
    ids=[f'H{n:02d}' for n in range(1,12)]+['videotest4','videotest5','videotest6']
    alias={v:f'H{n:02d}' for n,v in enumerate(ids,1)}
    assert list(sources)==run['source_ids']==ids and len({m['sha256'] for m in sources.values()})==14
    assert not run['inference_replayed'] and run['device']=='cpu'
    assert run['protocol']=='object_alert_v4' and run['options']==read(E/'khoa.json')['options']
    for field,file in [('model',C/'models/best.onnx'),('ground_truth',S/'GT_V15_14.json'),
        ('runner',E/'chay_gt14.py'),('scorer',C/'src/evaluation/scoring.py'),
        ('helper',E/'video.py'),('traces',a/'traces.zip')]:
        assert run[field+'_sha256']==sha(file),field
    labels=gt['ground_truth_items']
    assert len(labels)==len({(i['video_id'],i['object_id']) for i in labels})==87
    assert Counter(i['ground_truth_label'] for i in labels)=={'VIOLATION':76,'NORMAL':11}
    assert set(ids)-{i['video_id'] for i in labels}=={'H01','H11'}
    for vid,meta in sources.items():
        roi=S/'gt/roi'/f'{vid}.json' if vid.startswith('H') else C/meta['roi_path']
        assert sha(roi)==meta['roi_sha256']
        if not vid.startswith('H'):assert sha(C/meta['path'])==meta['sha256']
    modes=list(run['variants'])+run['shared_controls']
    scores=rows(a/'metrics.csv')
    assert len(modes)==len(set(modes))==16 and modes==[r['mode'] for r in scores]
    detail=rows(a/'by_object.csv')
    video=rows(a/'by_video.csv')
    totals=rows(a/'scenes.csv')
    assert [r['video'] for r in totals]==ids and sum(float(r['seconds']) for r in totals)==140
    assert len(video)==run['video_mode_pairs']==224
    assert Counter(r['roi_group'] for r in totals)=={'left':3,'right':8,'multi':3}
    def sum_column(rs,k):return sum(int(x[k]) for x in rs)
    def sums(rs):return [sum_column(rs,k) for k in ['tp','fp','fn','tn']]
    for r in scores:
        mode=r['mode']
        current=[v for v in video if v['mode']==mode]
        assert [v['video'] for v in current]==ids
        tp,fp,fn,tn=numeric(r)
        assert tp+fn==76 and tp+fp==int(r['alerts']) and numeric(r)==sums(current)
        assert counts([q for q in detail if q['mode']==mode],'result')==numeric(r)
        for key,value in [('precision',tp/(tp+fp)),('recall',tp/(tp+fn)),('f1',2*tp/(2*tp+fp+fn))]:
            assert math.isclose(float(r[key]),value,abs_tol=1e-12),(mode,key)
        delay=[x for v in current for x in json.loads(v['delays'])]
        assert len(delay)==tp and statistics.median(delay)==float(r['delay'])
        for col in ['duplicates','n640','n960','rechecks']:
            assert sum_column(current,col)==int(r[col])
    with zipfile.ZipFile(a/'traces.zip') as z,zipfile.ZipFile(D/'traces.zip') as old,zipfile.ZipFile(a/'control26.zip') as ctrl:
        assert z.testzip() is None and ctrl.testzip() is None and len(z.namelist())==224
        assert set(z.namelist())=={f'{m}/{v}.json' for m in modes for v in ids}
        comparison=rows(a/'control26.csv')
        assert [r['video'] for r in comparison]==ids and len(ctrl.namelist())==14
        assert sums(comparison)==[60,5,16,11]
        for row in video:
            mode,vid=row['mode'],row['video']
            assert row['scene']==alias[vid]
            items=[q for q in detail if q['video']==vid and q['mode']==mode]
            assert counts(items,'result')==numeric(row)
            data=json.loads(z.read(f'{mode}/{vid}.json'))
            r=data.get('result',data)
            assert len(r['inference_times'])==20
            assert sum(t['final_status']=='CONFIRMED' for t in r['tracks'].values())==int(row['tp'])+int(row['fp'])
            if mode in run['shared_controls']:
                assert 'diag' not in data and int(row['n640'])==20 and int(row['n960'])==0
                continue
            d=data['diag']
            cfg=r['configuration']
            opt=run['variants'][mode]
            assert r['roi_sha256']==sources[vid]['roi_sha256'] and r['video_path']==sources[vid]['path']
            assert r['frames_processed']==r['total_frames']==240 and not d['roi_recheck_failed']
            assert cfg['frame_skip']==11 and cfg['imgsz']==640 and cfg['confirm_imgsz']==960
            assert not cfg['roi_crop_enabled'] and cfg['enable_multiscale_confirm']==(mode!='fixed')
            assert cfg['overlap_threshold']==opt.get('overlap',.3) and cfg['confirm_seconds']==opt.get('confirm_seconds',3)
            assert cfg['roi_recheck_enabled']==opt.get('roi_recheck',True)
            assert cfg['require_stationary']==opt.get('require_stationary',True)
            assert int(row['rechecks'])==d['roi_recheck_calls']
            for n in ['640','960']:assert int(row['n'+n])==d['tracker_imgsz_counts'].get(n,0)
            if mode!='full':continue
            i=ids.index(vid)
            assert numeric(totals[i])==numeric(row) and int(totals[i]['emitted'])==len(d['alerts'])
            before=read(S/'gt'/f'{vid}.json') if vid.startswith('H') else json.loads(old.read(f'full/{vid}.json'))
            assert before['diag']['alerts']==d['alerts']
            for key in ['configuration','inference_times','tracks','roi_sha256']:
                assert before['result'][key]==r[key],(vid,key)
            other=json.loads(ctrl.read(f'{vid}.json'))
            assert counts(other['rows'],'eval_result')==numeric(comparison[i])
            assert (other['result']['configuration']|{'model':None})==(cfg|{'model':None})
            assert other['result']['roi_sha256']==r['roi_sha256']
    obj=rows(a/'objects.csv')
    base=read(a/'summary.json')
    assert base['threshold']==.5 and base['video_count']==14 and base['seconds']==140
    assert base['protocol']==run['protocol'] and base['total_ground_truth_objects']==87
    assert len(obj)==91 and counts(obj,'eval_result')==sums(totals)==[63,4,13,11]
    assert [base[k] for k in ['true_positives','false_positives','false_negatives','true_negatives']]==sums(totals)
    assert [base[k] for k in ['precision','recall','f1_score']]==[float(scores[0][k]) for k in ['precision','recall','f1']]
    for r in totals:assert counts([q for q in obj if q['scene']==r['scene']],'eval_result')==numeric(r)
    coverage=rows(a/'coverage.csv')
    assert {(r['video'],r['id']) for r in coverage}=={(i['video_id'],i['object_id']) for i in labels if i['ground_truth_label']=='VIOLATION'}
    assert len(coverage)==76 and sum_column(coverage,'found')==63
    bins=rows(a/'bins.csv')
    assert len(bins)==4
    for i,r in enumerate(bins):
        group=[x for x in coverage if int(x['group'])==i]
        assert int(r['gt'])==len(group) and int(r['tp'])==sum_column(group,'found')
    misses=rows(a/'misses.csv')
    assert {(v['video'],v['object_id']) for v in misses}=={(x['video_id'],x['object_id']) for x in obj if x['eval_result']=='FN'}
    assert Counter(x['category'] for x in misses)=={'no_intersection':5,'weak':2,'borderline_fp':4,'matched_unconfirmed':2}
    print('OK 14 video, 16 phương án, 224 kết quả và đối chứng YOLO26n trên 14 video.')
    print('OK 63 TP, 4 FP, 13 FN, 11 TN. Precision 94,03%, Recall 82,89%, F1 88,11%.')

def check_ablation():
    """Đối chiếu bảng với từng video, lịch sử quan sát và quyết định xác minh."""
    a=D/'gt14'
    p=a/'ablation'
    run=read(p/'run.json')
    for field,f in [('origin',a/'run.json'),('traces',p/'traces.zip'),('model',C/'models/best.onnx'),
                    ('ground_truth',S/'GT_V15_14.json'),('helper',E/'video.py'),
                    ('scorer',C/'src/evaluation/scoring.py'),('runner',E/'chay_ablation.py')]:
        assert sha(f)==run[field+'_sha256'],field
    assert run['protocol']=='object_alert_v4' and run['device']=='cpu'
    ids=run['source_ids']
    assert ids==read(a/'run.json')['source_ids'] and len(ids)==14
    modes=list(run['variants'])
    assert len(modes)==16 and modes[0]=='full'
    assert run['variants']['no_roi_conf'][0]=='no_roi'
    totals=rows(p/'metrics.csv')
    clips=rows(p/'by_video.csv')
    entries=rows(p/'by_object.csv')
    md={r['mode']:r for r in totals}
    assert [r['mode'] for r in totals]==modes+['direct025','direct_any']
    assert len(clips)==252 and len(entries)==sum(sum(numeric(r)) for r in totals)
    assert numeric(md['full'])==[63,4,13,11] and numeric(md['direct025'])==[63,6,13,11]
    assert numeric(md['direct_any'])==[64,7,12,11]
    def by_id(m):
        return {(r['video'],r['id']):r for r in entries if r['mode']==m}
    def sumcol(data,key):return sum(int(t[key]) for t in data)
    with zipfile.ZipFile(p/'traces.zip') as z,zipfile.ZipFile(a/'traces.zip') as old:
        assert z.testzip() is None and len(z.namelist())==run['video_runs']==224
        assert set(z.namelist())=={f'{m}/{v}.json' for m in modes for v in ids}
        for mode,q in md.items():
            subset=[r for r in clips if r['mode']==mode]
            assert [r['video'] for r in subset]==ids
            assert numeric(q)==[sumcol(subset,k) for k in ('tp','fp','fn','tn')]
            assert q['parent']==(run['variants'][mode][0] if mode in modes else 'full')
            assert q['kind']==('inference' if mode in modes else 'replay')
            tp,fp,fn,tn=numeric(q)
            assert tp+fn==76 and tn<=11
            waits=[v for r in subset for v in json.loads(r['delays'])]
            assert len(waits)==tp and statistics.median(waits)==float(q['median_seconds'])
            for key,ref in [('precision',tp/(tp+fp)),('recall',tp/(tp+fn)),('f1',2*tp/(2*tp+fp+fn))]:
                assert math.isclose(float(q[key]),ref,abs_tol=1e-12)
            for col in ['tracks','same_input','checks','changed','coasts','n960','clahe','duplicates','emitted','rechecks']:
                if mode not in modes and col in ('emitted','rechecks'):assert not q[col]
                else:assert int(q[col])==sumcol(subset,col)
            if mode in ('no_time','no_density','no_motion'):assert int(q['checks'])>0
            for r in subset:
                vid=r['video']
                group=[v for v in entries if v['mode']==mode and v['video']==vid]
                assert counts(group,'result')==numeric(r)
                base=json.loads(z.read('full/'+vid+'.json'))['result']
                datum=json.loads(z.read((mode if mode in modes else 'full')+'/'+vid+'.json'))
                v=datum['result']
                def digest_tracks(t):
                    payload=[t['inference_times'],{k:[tr[col] for col in ('observed_steps','boxes',
                        'conf_list','overlap_list','is_spatial_viol_count')] for k,tr in t['tracks'].items()}]
                    return hashlib.sha256(json.dumps(payload,sort_keys=True).encode()).hexdigest()
                assert r['tracks_sha256']==digest_tracks(v)
                assert int(r['same_input'])==int(digest_tracks(base)==r['tracks_sha256'])
                assert int(r['tracks'])==len(v['tracks']) and len(v['inference_times'])==20
                if mode in modes:
                    d=datum['diag']
                    assert not d['roi_recheck_failed']
                    assert int(r['emitted'])==len(d['alerts']) and int(r['rechecks'])==d['roi_recheck_calls']
                    assert int(r['n960'])==d['tracker_imgsz_counts'].get('960',0)
                    assert int(r['clahe'])==d['clahe_count'] and int(r['coasts'])==v['coasted_boxes']
                    assert {x['track'] for x in group if x['result'] in ('TP','FP')}==set(d['first_confirmed_frame'])
                    assert v['configuration']['roi_recheck_enabled']==(mode not in ('no_roi','no_roi_conf'))
                    assert int(r['checks'])==datum['gate']['checks'] and int(r['changed'])==datum['gate']['changed']
                if mode in ('full','fixed640','no_roi'):
                    key={'full':'full','fixed640':'fixed','no_roi':'off'}[mode]
                    ref=json.loads(old.read(key+'/'+vid+'.json'))
                    assert v['tracks']==ref['result']['tracks'] and d['alerts']==ref['diag']['alerts']
    base=by_id('full')
    for mode in ['direct025','direct_any','no_time','no_motion','no_density','no_roi','no_roi_conf','no_cooldown']:
        assert int(md[mode]['same_input'])==14
        ref=by_id(mode)
        for key,x in base.items():
            if x['id'].startswith('UNMATCHED_'):continue
            assert (x['track'],x['iou'])==(ref[key]['track'],ref[key]['iou'])
    extra=set(by_id('direct025'))-set(base)
    assert extra=={('H02','UNMATCHED_H02_T10'),('videotest6','UNMATCHED_videotest6_T10')}
    delta=[]
    for m,r in md.items():
        parent=r['parent']
        if not parent:continue
        before,after=by_id(parent),by_id(m)
        for key in set(before)|set(after):
            x=before.get(key,{}).get('result','')
            y=after.get(key,{}).get('result','')
            if x!=y:delta.append((m,parent,key[1],x,y))
    assert sorted(delta)==sorted((r['mode'],r['parent'],r['id'],r['before'],r['after']) for r in rows(p/'changes.csv'))
    loc=rows(p/'localization.csv')
    assert {r['object_id'] for r in loc}=={'H03_08','H06_07'}
    assert all(float(r['bt_iou'])>=.5>float(r['full_iou']) and r['full_status']=='CONFIRMED' for r in loc)
    print('OK Bảng 4a và 4b. Đủ 224 lượt suy luận đối chứng và 28 lượt chấm lại trên cùng đường bám.')

def check():
    m=rows(G/'doi_chieu_tep.csv')
    assert len(m)==len(set(r['tep_ban_giao'] for r in m))
    for r in m:
        p=(G/r['tep_ban_giao']).resolve()
        assert p.is_relative_to(G) and p.is_file() and p.stat().st_size==int(r['bytes']) and sha(p)==r['sha256'],r['tep_ban_giao']
    print('OK',len(m),'tệp còn đúng SHA-256. Danh sách không tự băm.')
    lock=read(E/'khoa.json')['files']
    for key,h in lock.items():assert sha(C/key)==h,key
    assert sha(C/'models/best.onnx')==read(S/'training.json')['onnx_sha256']
    for key,h in read(S/'pi4/paced_on.json')['sha256'].items():assert lock[key]==h,key
    sys.path.insert(0,str(E))
    import bang as b
    assert len(b.tables)==14
    table_rows=rows(E/'14_bang.csv')
    assert len(table_rows)==14
    for n,r in enumerate(table_rows,1):
        t=b.tables[n]
        assert int(r['Bảng'])==n and r['Tên']==t['title']
        assert json.loads(r['Dữ liệu hiển thị (JSON)'])==[t['header']]+t['rows']
    compare_documents(b.tables)
    check_scenarios()
    print('OK 14 bảng khớp trong cả hai tệp Word. Đủ 8 cặp Draw.io và SVG.')
    manifest=rows(S/'manifest.csv')
    groups=[{r['group'] for r in manifest if r['subset']==k} for k in ('train','valid','test')]
    assert [len(g) for g in groups]==[480,108,105] and len(set.union(*groups))==693
    rot=rows(S/'rotation.csv');assert len(rot)==924
    assert all(sum(x[k].startswith('B') for x in rot)==262 for k in ['odd','even'])
    assert len({r[k] for r in rot for k in ('odd','even')})==1448
    with zipfile.ZipFile(D/'detector.zip') as z:
        assert z.testzip() is None
        gt=json.loads(z.read('test_gt.json'))
        assert len(gt['images'])==198 and len(gt['annotations'])==597
        assert sum(x['score']>=.25 for x in json.loads(z.read('pred.json')))==632
    print('OK 198 ảnh test, 597 hộp GT và 632 dự đoán ở điểm 0,25.')
    check_gt14()
    check_ablation()
    for n,row in enumerate(rows(D/'phong_thi.csv')):
        record=read(D/f'pc{n}.json');arr=[t['latency_ms'] for t in record['trace']]
        assert len(arr)==int(row['inference_count']) and abs(pct95(arr[1:])-float(row['infer_latency_p95_ms']))<.00051
    pi=read(S/'pi4/paced_on.json')['profiles'][0]
    assert pi['infer_latency_p95_ms']==619.678 and pi['inference_count']==600 and not pi['meets_file_rate']
    for model in ['B_11n','B_26n']:
        val=[int(r['total_ns'])/1e6 for r in rows(S/('pi4/'+model+'_640.csv'))]
        other=next(x for x in rows(S/'pi4/anh_C.csv') if x['model']==model and x['px']=='640')
        assert len(val)==594 and abs(pct95(val)-float(other['total_p95_ms']))<1e-6
    print('OK hồ sơ đo PC và Pi 4. Kết quả Pi 4 đã lưu vượt ngân sách 500 ms.')
    print('Kiểm tra tính nhất quán nội bộ. Không chạy lại mô hình hay xác thực chữ ký.')
if __name__=='__main__':check()
