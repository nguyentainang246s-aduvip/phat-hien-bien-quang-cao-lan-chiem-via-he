"""Tables for the Vietnamese synthesis. All ratios are rounded only for presentation."""
def f(x,n=2):return f'{float(x):.{n}f}'.replace('.',',')
def pct(x):return f(100*float(x))
def name(k):return 'SSDLite' if k=='A_ssdlite' else 'YOLO'+k[2:]
def join(*args):return ' / '.join(map(str,args))
def build(s):
    tabs=[]
    def add(title,head,rows,widths):
        tabs.append(('Bảng '+str(len(tabs)+1)+'. '+title,head.split('|'),[[str(y) for y in row] for row in rows],widths))
    runs=s['runs']
    a,b=[[r['run'] for r in runs if r['run'][0]==g] for g in 'AB']
    im={(r['run'],int(r['size'])):r for r in s['images']}
    cpu=s['cpu']
    def image(k,sz):return im[k,sz]
    add('Sáu lượt huấn luyện trên Tesla T4, batch 8','Nhóm|Mô hình|Cỡ ảnh (px)|Epoch cuối|Tốt nhất|Bước tối ưu',
        [[r['run'][0],name(r['run']),next(v["train_size"] for v in s["images"] if v["run"]==r["run"]),r['epoch'],r['best_epoch'],r['steps']] for r in runs],
        [.78,1.25,1.25,1.15,1,1.23])
    add('Đối chứng nhóm A trên ảnh 320 × 320','Mô hình|mAP50–95|F1 (%)|TP / FP / FN|TP nhỏ|P50 (ms)',
        [[name(k),pct(r['ap']),pct(r['f1']),join(r['tp'],r['fp'],r['fn']),r['small_tp']+'/89',f(s['host_a'][k]['median_ms'])] for k in a for r in [image(k,320)]],
        [1.04,1.12,.8,1.45,.85,1])
    for sz in (640,960):
        add(f'Chất lượng phát hiện ở cỡ {sz} px trên 137 ảnh xác thực','Mô hình|mAP50–95|mAP50|P|R|F1|TP nhỏ|Ảnh âm¹',
            [[name(k),*[pct(r[h]) for h in ('ap','ap50','precision','recall','f1')],r['small_tp']+'/89',r['negative_fp_images']+'/9'] for k in b for r in [image(k,sz)]],
            [1.14,1.19,.94,.74,.74,.74,.84,.94])
    add('Chênh lệch mAP50–95 ở 640 px theo cặp mô hình','Mô hình trước trừ mô hình sau|Hiệu|Cận dưới 95%|Cận trên 95%',
        [[name(r['left'])+' − '+name(r['right']),*[f(r[h]) for h in ('delta_pp','lower95_pp','upper95_pp')]] for r in s['group_b_ci'] if r['metric']=='ap'],
        [2.74,.8,1.36,1.36])
    for mode,title in [('full','Toàn khung, vẫn kiểm tra đa giác vỉa hè'),('crop','Cắt vùng bao ROI có đệm 8%')]:
        add(title,'Mô hình|TP / FP / FN|P (%)|R (%)|F1 (%)|TP nhỏ|640 / 960',
            [[name(r['run']),join(r['tp'],r['fp'],r['fn']),*[pct(r[h]) for h in ('precision','recall','f1')],str(r['small_tp'])+'/9',join(r['size640'],r['size960'])] for r in s['video'] if r['mode']==mode],
            [1.15,1.28,.83,.83,.87,.85,1.03])
    omitted=s['primary_omissions']
    clips=list(dict.fromkeys(r['omitted'] for r in omitted))
    add('F1 toàn khung (%) trên năm clip còn lại sau mỗi lần bỏ một clip','Clip bỏ ra|'+'|'.join(name(k) for k in b),
        [[str(i),*[pct(r['f1']) for r in omitted if r['omitted']==v]] for i,v in enumerate(clips,1)],[1,1.18,1.18,1.18,1.18])
    video={(r['run'],r['mode']):r for r in s['video']}
    add('Thay đổi khi chuyển từ toàn khung sang cắt ROI trên sáu clip','Mô hình|Tìm lại|Mất đi|Chênh TP|FP trước → sau|Δ F1 (điểm %)',
        [[name(k),len(r['recovered'].split()),len(r['lost'].split()),y['tp']-x['tp'],str(x['fp'])+' → '+str(y['fp']),pct(y['f1']-x['f1'])] for r in s['changes'] for k in [r['run']] for x,y in [(video[k,'full'],video[k,'crop'])]],
        [1.13,.81,.82,1.08,1.6,1.47])
    add('Bảy cảnh hồi quy và tình huống xe tải che biển','Mô hình|Đúng toàn khung|Đúng cắt ROI|Hộp trên xe¹|Xác nhận xe¹',
        [[name(k),x['inside_hit']+'/16',y['inside_hit']+'/16',join(x['truck_boxes'],y['truck_boxes']),join(x['truck_confirmed'],y['truck_confirmed'])] for k in b for x,y in [(video[k,'full'],video[k,'crop'])]],
        [1.18,1.7,1.48,1.37,1.37])
    add('Độ trễ phát hiện trên ảnh, gồm tiền xử lý, suy luận và hậu xử lý','Mô hình|MiB|640 (ms)¹|960 (ms)¹|Ảnh/s 640|Ảnh/s 960',
        [[name(k),f(x['onnx_mib']),*[join(f(t['total_ms_p50']),f(t['total_ms_p95'])) for t in (x,y)],f(x['detector_fps']),f(y['detector_fps'])] for k in b for x,y in [(cpu[k]['detector']['640'],cpu[k]['detector']['960'])]],
        [1.13,.72,1.55,1.68,1.04,1.04])
    add('Video toàn khung trước bản vá và phép đo khởi động riêng','Mô hình|P50 (ms)|P95 (ms)|RSS (MiB)|Trước (ms)|Sau (ms)',
        [[name(k),f(r['p50_ms']),f(r['p95_ms']),f(r['rss_max_mib']),f(t['before']),f(t['after'])] for k in b for r,t in [(cpu[k]['pipeline']['full'],cpu[k]['startup_ms'])]],
        [1.19,1.05,1.05,1.2,1.23,1.08])
    return tabs
