def tables(data,sensitivity,fixed,events):
    def pct(x):return fmt(100*x)
    def fmt(x):return f'{x:.2f}'.replace('.',',')
    def label(k):return 'Demo' if k=='demo' else 'B_26n'
    def mode(k):return 'Toàn khung' if k=='full' else 'Cắt ROI'
    def counts(r):return f"{r['tp']} / {r['fp']} / {r['fn']}"
    tabs=[]
    def add(caption,head,rows,widths):
        tabs.append(('Bảng '+str(len(tabs)+1)+'. '+caption,head.split('|'),[[str(v) for v in line] for line in rows],widths))
    add('Cảnh báo trên 6 clip, lấy một khung trong ba khung',
        'Bản|Xử lý|TP / FP / FN|P (%)|R (%)|F1 (%)|TP nhỏ',
        [[label(r['model']),mode(r['mode']),counts(r),pct(r['precision']),pct(r['recall']),pct(r['f1']),str(r['small_tp'])+'/9'] for r in data['video'] if r['profile']=='skip2'],
        [.86,1.25,1.35,.85,.85,.85,.86])
    add('Số biển đúng trên 16 mục tiêu trong 7 cảnh hồi quy',
        'Bản|Xử lý|8 Hz, 640/960|2 Hz, 640/960|8 Hz, chỉ 640',
        [[label(r['model']),mode(r['mode']),r['inside_hit'],next(t['inside_hit'] for t in data['stress'] if t['profile']=='skip11' and t['mode']==r['mode'] and t['model']==r['model']),
          fixed['summary']['inside_hit'] if r['model']=='demo' and r['mode']=='full' else '—'] for r in data['stress'] if r['profile']=='skip2'],
        [.88,1.24,1.44,1.44,1.42])
    add('Hai tệp ONNX trên 137 ảnh xác thực của v14_final',
        'Bản|Cỡ ảnh|mAP50–95|F1 (%)|TP / FP / FN|TP nhỏ|P50 (ms)',
        [[label(r['model']),r['size'],pct(r['ap']),pct(r['f1']),counts(r),str(r['small_tp'])+'/89',fmt(r['p50_ms'])] for r in data['images']],
        [.82,.85,1.18,.8,1.58,.86,1.05])
    add('Phân tích bổ sung trên 103 ảnh sau khi loại các nhóm có liên hệ',
        'Bản|Cỡ ảnh|mAP50–95|F1 (%)|TP / FP / FN|TP nhỏ',
        [[label(r['model']),r['size'],pct(r['ap']),pct(r['f1']),counts(r),str(r['small_tp'])+'/75'] for r in sensitivity['results']],
        [.9,.9,1.18,.9,1.46,.9])
    add('Bốn lần chạy riêng trên cảnh xe tải che biển Sửa xe',
        'Bản|Xử lý|Khung xác nhận|Thời điểm (s)|Hồ sơ|Ảnh',
        [[label(s['model']),mode(s['mode']),e['frame'],fmt(float(e['time'])),len(s['records']),3*len(s['records'])] for s in data['monitor']
        for e in events if e['profile']=='skip2' and e['mode']==s['mode'] and e['model']==s['model'] and e['ref']=='03.1'],
        [.85,1.26,1.62,1.47,.85,.64])
    return tabs
