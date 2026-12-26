"""Tính 14 bảng từ hồ sơ bàn giao. Chỉ cần Python >= 3.11."""
from pathlib import Path
import csv,json,hashlib,sys,zipfile,statistics
E=Path(__file__).resolve().parent
D=E/'du_lieu';S=E/'nguon'
def docs(p):
    with p.open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def read(p):return json.loads(p.read_text('utf-8-sig'))
def num(x,d=2):
    return '—' if x in ('',None) else f'{float(x):.{d}f}'.replace('.',',')
def pc(x):return '—' if x in ('',None) else num(float(x)*100)
def pct(a,b):return pc(a/b if b else None)
def counts(rows):return [sum(int(r[k]) for r in rows) for k in ('tp','fp','fn','tn')]
def metrics(c):
    t,f,n,*_=c
    return [pct(t,t+f),pct(t,t+n),pct(2*t,2*t+f+n)]
def fields(r):return [pc(r[f]) for f in ['precision','recall','f1','ap50','ap']]
tables={}
def add(i,title,headers,rows,question,fixed,note,source,level):
    h=headers.split('|')
    assert all(len(x)==len(h) for x in rows),i
    tables[i]=dict(title=title,header=h,rows=rows,question=question,fixed=fixed,note=note,source=source,level=level)
a=docs(D/'anh.csv');v=docs(S/'valid.csv');A=D/'gt14'
vid=docs(A/'scenes.csv')
dev={r['mode']:r for r in docs(A/'metrics.csv')}
def dm(name):return metrics(counts([dev[name]]))
def trow(r):return int(r['tp'])+int(r['fn'])
labels={'B_v8n':'YOLOv8n','B_11n':'YOLO11n','B_12n':'YOLO12n','B_26n':'YOLO26n'}
va=[r for r in v if r['eval_px']=='640' and r['format']=='onnx' and r['model'] in labels]
assert len(va)==4
assert len(vid)==14 and len({r['video'] for r in vid})==14 and counts(vid)==counts([dev['full']])
assert sum(float(r['seconds']) for r in vid)==140 and len(dev)==16
assert len(docs(A/'by_video.csv'))==224 and counts(vid)[2]+counts(vid)[0]==76
assert counts(vid)==[63,4,13,11]
assert trow(a[0])==597 and int(a[0]['images'])==198
assert all(trow(r)==598 for r in va)
for f in ('size','luma'):
    for k in ('tp','fp','fn'):assert sum(int(r[k]) for r in a if r['split']==f)==int(a[0][k])
for r in dev.values():
    assert trow(r)==76 and int(r['tp'])+int(r['fp'])==int(r['alerts'])
    assert metrics(counts([r]))==[pc(r[x]) for x in ('precision','recall','f1')]
add(1,'Chất lượng phát hiện biển trên ảnh','Mô hình|Tập|P|R|F1|AP50|AP50–95',
    [[labels[r['model']],'Valid',*fields(r)] for r in va]+[['YOLO11n','Test',*fields(a[0])]],
    'So sánh bốn mô hình đã huấn luyện, sau đó kiểm tra riêng mô hình đã chọn.',
    'ONNX 640 px, 198 ảnh mỗi tập. P, R và F1 dùng điểm ≥ 0,25 và IoU ≥ 0,50. AP dùng dải điểm từ 0,001.',
    'Valid có 598 hộp. Test có 597 hộp, gồm 528 TP, 104 FP và 69 FN ở điểm vận hành. Một lớp nên mAP bằng AP. Không dùng test để xếp hạng.',
    'nguon/valid.csv · du_lieu/anh.csv · du_lieu/detector.zip','Đã đo trên ảnh')
add(2,'Ảnh hưởng của kích thước biển','Cạnh ngắn|GT|TP|FP|FN|P|R|F1|AP50*',
    [[l,trow(r),r['tp'],r['fp'],r['fn'],*fields(r)[:4]] for l,r in zip(['< 16 px','16 đến < 32','≥ 32 px','Tất cả'],a[1:4]+[a[0]])],
    'Các biển nhỏ có bị bỏ sót thường xuyên hơn không?',
    'Ảnh test, YOLO11n. Quy cạnh ngắn về khung 640 theo hệ số 640 / max(rộng, cao). TP và FN theo cỡ nhãn, FP theo cỡ dự đoán.',
    'AP50* theo nhóm dùng ghép giảm dần theo điểm và nội suy 101 mốc Recall. Hàng tổng dùng COCOeval. Ba nhóm do nhóm đề tài quy ước, khác phân khoảng diện tích COCO.',
    'du_lieu/anh.csv · du_lieu/detector.zip · anh.py','Đã đo theo cỡ ảnh')
add(3,'Kết quả theo độ sáng trung bình của ảnh','Mức xám|Ảnh|GT|P|R|F1|AP50',
    [[l,r['images'],trow(r),*fields(r)[:4]] for l,r in zip(['Dưới 85','85 đến < 170','Từ 170'],a[4:])],
    'So sánh các nhóm có mức sáng khác nhau khi chưa có nhãn thời tiết.',
    'Cùng mô hình và tập test. Tính trung bình ảnh xám 8 bit gốc trước khi đổi kích thước. Chia miền 0–255 thành ba khoảng.',
    'Không có ảnh thuộc khoảng cao nhất. Mức xám không xác nhận ngày đêm, mưa, bóng đổ, mật độ giao thông hay che khuất. Chưa có số đo riêng cho các điều kiện đó.',
    'du_lieu/luma.csv · du_lieu/anh.csv','Đo thay thế bằng độ sáng')
protocol='14 video, 76 biển dương, 11 biển âm. Ghép một–một theo IoU trung vị ≥ 0,50 ở nhịp lấy mẫu 2 Hz.'
src='du_lieu/gt14/metrics.csv · by_video.csv · traces.zip'
abl=A/'ablation'
cases={r['mode']:r for r in docs(abl/'metrics.csv')}
assert len(cases)==18 and counts([cases['full']])==counts([dev['full']])
for k in ('full','direct025','direct_any','no_time','no_motion','no_density','no_roi','no_roi_conf'):
    r=cases[k]
    assert int(r['same_input'])==14 and trow(r)==76
    assert metrics(counts([r]))==[pc(r[x]) for x in ('precision','recall','f1')]
assert counts([cases['direct025']])==[63,6,13,11] and counts([cases['direct_any']])==[64,7,12,11]
assert cases['no_roi_conf']['parent']=='no_roi'
assert counts([cases['no_roi']])==counts([dev['off']])
assert counts([cases['fixed640']])==counts([dev['fixed']])
# Giữ cả hai phần trong một bảng. Mỗi tiêu đề phần chiếm đủ tám cột.
part_a=[['Phương án','Số báo','TP','FP','FN','P','R','F1']]
for label,m in [('Từng hộp','det'),('Thêm chân biển','foot'),('Thêm giao 30%','spatial'),
                ('Gom theo ID','bt'),('Hệ thống đầy đủ','full')]:
    part_a.append([label,dev[m]['alerts'],*counts([dev[m]])[:3],*dm(m)])
part_b=[['4b. Đối chứng xác minh trên cùng ID, khung bao và thời điểm quan sát'],
        ['Quy tắc xác minh','Trễ (s)','TP','FP','FN','P','R','F1']]
for label,mode in [('Báo ngay, điểm ≥ 0,25','direct025'),('Báo ngay, mọi mức điểm','direct_any'),
                   ('Bỏ mốc 3 giây','no_time'),('Bỏ tỷ lệ quan sát 75%','no_density'),
                   ('Bỏ lọc chuyển động','no_motion'),('Tắt xác minh ROI','no_roi'),
                   ('Bỏ thêm ngưỡng 0,40*','no_roi_conf'),('Xác minh đầy đủ','full')]:
    r=cases[mode]
    c=counts([r])
    part_b.append([label,num(r['median_seconds'],3),*c[:3],*metrics(c)])
assert all(len(row)==8 for row in part_a+part_b[1:])
tables[4]=dict(title='Các giai đoạn xử lý và vai trò của bước xác minh',
    header=['4a. Từ hộp phát hiện đến cảnh báo theo biển'],rows=part_a+part_b,
    question='Khi giữ nguyên các đường bám, xác minh có giảm báo sai không?',
    fixed='14 video, 76 biển dương, 11 biển âm. Ghép một–một theo IoU trung vị ≥ 0,50. Bốn dòng đầu của 4a xét hộp 640 px có điểm ≥ 0,25. Phần 4b giữ mọi hộp quan sát để ghép. Trễ là trung vị trên TP theo thời gian video.',
    note='Báo ngay vẫn cần đạt điều kiện không gian. So với báo ngay ở 0,25, xác minh giữ 63 TP và giảm FP từ 6 xuống 4. Dòng có dấu * bỏ thêm ngưỡng điểm trung bình 0,40 khi đã tắt xác minh ROI. So với cấu hình đầy đủ, cách này thêm 1 TP và 1 FP.',
    source='du_lieu/gt14/metrics.csv · du_lieu/gt14/ablation/metrics.csv',
    level='14 video mô phỏng, đối chứng theo giai đoạn và từng điều kiện')
add(5,'Độ nhạy với ngưỡng diện tích giao','Ngưỡng|P|R|F1|FP|FN',
    [[f'{n}%',*dm(m),dev[m]['fp'],dev[m]['fn']] for n,m in [(10,'roi10'),(20,'roi20'),(30,'full'),(40,'roi40'),(50,'roi50')]],
    'Ngưỡng phần diện tích hộp nằm trong vùng ảnh hưởng thế nào đến cảnh báo?',
    protocol+' Giữ điều kiện chân biển, thời gian 3 giây, lọc chuyển động và xác minh ROI. Chỉ thay ngưỡng giao của hộp dự đoán với vùng vỉa hè.',
    'Ở 10% và 20%, H03_05 chuyển từ FN thành TP nhưng H07_06 chuyển từ TN thành FP. Nâng từ 30% lên 50% mất bốn TP. Giữ mốc 30% đã định trước.',
    src,'Đối chứng trên 14 video')
add(6,'Thời gian xác nhận và độ trễ cảnh báo','Yêu cầu (s)|P|R|F1|FP|FN|Trễ (s)',
    [[n,*dm(m),dev[m]['fp'],dev[m]['fn'],num(dev[m]['delay'],3)] for n,m in [(1,'sec1'),(2,'sec2'),(3,'full'),(4,'sec4'),(5,'sec5')]],
    'Thời gian tích lũy làm thay đổi số cảnh báo và thời điểm xác nhận ra sao?',
    protocol+' Giữ ngưỡng giao 30%. Độ trễ là trung vị từ lúc bắt đầu nhãn đến lần đầu xác nhận của từng TP, tính theo thời gian nguồn video.',
    'Yêu cầu 1, 2 và 3 giây cho cùng số đếm. Bước kiểm tra đứng yên vẫn có hiệu lực. Tăng lên 5 giây làm FN tăng từ 13 lên 16, còn FP vẫn là 4. Mỗi mốc có thể có tập TP khác nhau.',
    src,'Đối chứng trên 14 video')
add(7,'Đóng góp của các bước xác minh','Cấu hình|Cỡ chính|Xác minh|Lọc động|P|R|F1',
    [[lab,sz,recheck,motion,*dm(m)] for lab,sz,recheck,motion,m in [('Gốc','640→960','Bật','Bật','full'),('Cố định','640','Bật','Bật','fixed'),('Tắt xác minh','640→960','Tắt','Bật','off'),('Tắt cả hai','640→960','Tắt','Tắt','off_motion')]],
    'Thành phần nào làm thay đổi kết quả trên cùng 14 video?',
    'Giữ ByteTrack, ngưỡng giao 30% và thời gian 3 giây. So dòng 1 với 2 để xét kích thước, 1 với 3 để xét xác minh ROI, 3 với 4 để xét lọc chuyển động khi đã tắt xác minh.',
    '640 cố định bỏ sót thêm H02_14. Tắt xác minh ROI giảm một FP nhưng mất hai TP. Tắt thêm lọc chuyển động cho cùng số đếm. Chưa suy ra được độ trễ trên Pi 4.',
    src,'Đối chứng trên 14 video')
bins=docs(A/'bins.csv')
assert sum(int(x['gt']) for x in bins)==76 and sum(int(x['tp']) for x in bins)==counts(vid)[0]
add(8,'Recall theo phần hộp nhãn nằm trong ROI','Tỷ lệ giao|GT dương|TP|FN|Recall',
    [[s,r['gt'],r['tp'],int(r['gt'])-int(r['tp']),pct(int(r['tp']),int(r['gt']))] for r,s in zip(bins,['Dưới 30%','30 đến < 50%','50 đến < 80%','Từ 80%'])],
    'Phần diện tích hộp nhãn nằm trong vùng liên hệ thế nào với Recall?',
    'Xét 76 biển dương trên 14 video với cấu hình gốc. Chia diện tích giao hộp nhãn với từng đa giác cho diện tích hộp nhãn rồi lấy tỷ lệ lớn nhất.',
    'Nhóm từ 80% có 66 trong 76 biển dương và 11 FN. Hai nhóm giữa chỉ có 5 biển mỗi nhóm. Tỷ lệ trên ảnh không cho biết diện tích mặt đất.',
    'du_lieu/gt14/coverage.csv · bins.csv · tong_hop_gt14.py','Đo hình học 2D')
def event(label,rows):
    c=counts(rows);return [label,c[0]+c[2],*c,*metrics(c)]
sh='Cảnh|GT+|TP|FP|FN|TN|P|R|F1'
add(9,'Cảnh báo theo đối tượng trên 14 video mô phỏng',sh,
    [event(r['scene'],[r]) for r in vid]+[event('Gộp',vid)],
    'Kết quả ghép một–một theo IoU trung vị ≥ 0,50.',
    '14 video × 10 giây, 76 biển dương và 11 biển âm. Cộng số đếm rồi tính tỷ lệ. H01 và H11 đã duyệt trống, không cộng TN. H12, H13, H14 lần lượt là videotest4, videotest5 và videotest6.',
    'Bốn đường bám đã xác nhận nhưng chưa ghép tạo thêm 4 FP ngoài 87 nhãn. Đây là đánh giá hồi cứu trên video mô phỏng.',
    'du_lieu/gt14/scenes.csv · objects.csv · summary.json','Suy luận mới trên CPU')
geo=[('Trái','left'),('Phải','right'),('Nhiều','multi')]
add(10,'Kết quả theo bố cục vùng vỉa hè','ROI|Clip|GT+|TP|FP|FN|P|R|F1',
    [[label,len(group),c[0]+c[2],*c[:3],*metrics(c)] for label,key in geo for group in [[r for r in vid if r['roi_group']==key]] for c in [counts(group)]],
    'Đối chiếu bố cục ROI trên cùng 14 video.',
    'Với một đa giác, phân trái hoặc phải theo vị trí trọng tâm so với trục giữa dọc. Tách riêng cảnh có nhiều đa giác.',
    'Hai video trống ở nhóm trái. Cỡ mẫu và số biển khác nhau giữa các nhóm. Chưa thể kết luận về góc lắp camera.',
    'du_lieu/gt14/scenes.csv · tong_hop_gt14.py','Phân tích bố cục')
add(11,'Ảnh hưởng của việc gom cảnh báo theo ByteTrack','Cách gom|Số báo|Trùng*|FP khác|Tổng FP|FN|F1',
    [[l,dev[m]['alerts'],dev[m]['duplicates'],int(dev[m]['fp'])-int(dev[m]['duplicates']),dev[m]['fp'],dev[m]['fn'],dm(m)[2]] for l,m in [('Theo từng hộp','spatial'),('Theo ID','bt')]],
    'Gom các hộp cùng ID làm giảm bao nhiêu thông báo thừa?',
    '14 video, cùng dự đoán 640 px, điểm ≥ 0,25, điều kiện chân biển và tỷ lệ giao 30%. Cả hai cách đều bỏ xác nhận theo thời gian. ByteTrack chỉ giữ hộp được cấp ID.',
    'Trùng* là dự đoán dư đủ ngưỡng ghép với ít nhất một nhãn dương đã có cảnh báo. Tổng FP gồm cả phần trùng. Số thông báo giả định khác số hồ sơ ghi vào SQLite.',
    'du_lieu/gt14/metrics.csv · by_object.csv · video.py','Đối chứng trên 14 video')
speed=docs(D/'phong_thi.csv')
pi=next(r for r in docs(S/'pi4/video_AB.csv') if r['job']=='paced_on')
assert len(speed)==3 and all(int(r['save_failures'])==0 for r in [pi,*speed])
assert {r['hashes']['models/best.onnx'] for r in (read(D/f'pc{n}.json')['meta'] for n in range(3))}=={read(S/'pi4/kiem_chung.json')['onnx_sha256']}
add(12,'Một tệp phát đúng lịch trong 300 giây trên CPU','Máy|FPS|Hz AI|P50|P95|CPU|RSS|Hồ sơ',
    [[l,num(r.get('fps',r.get('effective_throughput_fps'))),num(r['actual_infer_hz']),num(r['infer_latency_p50_ms'],3),num(r['infer_latency_p95_ms'],3),num(r['cpu_percent_mean']),num(r['rss_peak_mib']),r['verified_records']] for l,r in [('PC',speed[0]),('Pi 4',pi)]],
    'Máy xử lý có giữ được 2 lượt AI mỗi giây và ngân sách 500 ms/lượt không?',
    'Cùng video test.mp4, ROI B và YOLO11n ONNX, xác minh bật, 640→960. 600 lượt chính mỗi máy. P50 và P95 (ms) bỏ lượt đầu. CPU toàn máy (%), RSS đỉnh tiến trình (MiB).',
    'Pi 4 đạt trung bình 2 Hz nhưng P95 vượt 119,678 ms. Hai máy đều có 5 hồ sơ, 15 ảnh đã kiểm tra. Không có đồng hồ đo công suất. Bản Pi là phép đo ABC lưu trước.',
    'du_lieu/pc0.json · nguon/pi4/video_AB.csv · nguon/pi4/kiem_chung.json','PC mới và Pi 4 đã đo')
add(13,'Tải đồng thời trên máy tính phát triển','Tiến trình|Giây|FPS / luồng|Hz AI|P95 (ms)|CPU|RSS',
    [[l,r['duration_requested_sec'],num(r['effective_throughput_fps']),num(r['actual_infer_hz']),num(r['infer_latency_p95_ms'],3),num(r['cpu_percent_mean']),num(r['rss_peak_mib'])] for l,r in zip(['Đơn','Đôi · tệp 1','Đôi · tệp 2'],speed)],
    'Hai tiến trình độc lập trên PC có theo kịp lịch phát hai tệp cục bộ không?',
    'Một tệp 300 giây hoặc hai tệp đồng thời 60 giây. Tệp 1 là video test.mp4, tệp 2 là videotesst2.mp4. Mỗi tiến trình có kho tạm riêng.',
    'Hai tệp đạt khoảng 48 FPS nguồn gộp và 4 Hz AI. CPU là phần trăm toàn máy, không cộng hai hàng. RSS tính bằng MiB từng tiến trình. Chưa đo RTSP, 4–8 luồng hay đa luồng trên Pi.',
    'du_lieu/phong_thi.csv · du_lieu/pc0.json đến pc2.json','Thử tải hai tiến trình')
miss=docs(A/'misses.csv')
assert len(miss)==counts(vid)[2] and len({(r['scene'],r['object_id']) for r in miss})==len(miss)
rules=[('no_intersection','Không có hộp giao','Kiểm tra hộp bám'),
       ('weak','Giao yếu','Đối chiếu đúng biển'),
       ('borderline_fp','Đã báo, lệch hộp','Đối chiếu 4 FP'),
       ('matched_unconfirmed','Ghép, chưa xác nhận','Xem vùng và điểm')]
kind=[[r['object_id'] for r in miss if r['category']==key] for key,*_ in rules]
assert sum(map(len,kind))==len(miss)
add(14,f'Phân loại {len(miss)} biển bị bỏ sót và liên hệ với FP','Dấu hiệu quan sát|FN|Tỷ lệ|Ví dụ|Cách đối chiếu',
    [[label,len(k),pct(len(k),len(miss)),k[0] if k else '—',how] for (_,label,how),k in zip(rules,kind)],
    'Những dấu hiệu nào có thể kiểm tra lại ở từng biển bị bỏ sót?',
    'Mỗi FN thuộc một nhóm. Hai trường hợp giao yếu có IoU trung vị dưới 0,40 (0,331 và 0,042). Bốn cảnh báo dư có IoU trung vị 0,440–0,491 với các nhãn chưa ghép. Giữ nguyên 4 FP và 4 FN tương ứng.',
    'Hai biển ghép được nhưng chưa xác nhận là H03_05 (NORMAL) và V6_OBJ_14 (SUSPECTED). Các nhóm mô tả dấu vết quan sát. Chưa có đánh giá nghiệp vụ độc lập.',
    'du_lieu/gt14/misses.csv · objects.csv · traces.zip','Phân tích hồi cứu')
def export(path):
    with path.open('x',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f);w.writerow(['Bảng','Tên','Mục đích','Đầu vào và quy ước','Kết luận và giới hạn','Nguồn','Trạng thái','Dữ liệu hiển thị (JSON)'])
        for n,t in tables.items():w.writerow([n,t['title'],t['question'],t['fixed'],t['note'],t['source'],t['level'],json.dumps([t['header']]+t['rows'],ensure_ascii=False)])
if __name__=='__main__':
    if len(sys.argv)>1:export(Path(sys.argv[1]))
    print('Đã kiểm tra',len(tables),'bảng. Đối chiếu 14 video',counts(vid))
