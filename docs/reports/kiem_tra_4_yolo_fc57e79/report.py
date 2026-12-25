from pathlib import Path
import json,csv,hashlib,math,statistics,zipfile,re,collections,sys
import numpy as np
m=Path('artifacts/experiments/model_comparison')
ds=Path('data/datasets')
runs=[m/'results'/n for n in ['yolov8n_retrain_960','yolo11n_960','yolo12n_960','yolo26n_960']]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def info(r):
 with (r/'results.csv').open(encoding='utf-8-sig') as file:
  rr=csv.reader(file);keys=[k.strip() for k in next(rr)];x=np.array([[float(k) for k in row] for row in rr if row])
 return keys,x
import os,tempfile,shutil
out=Path(__file__).resolve().parent
work=Path(tempfile.gettempdir())/'audit4yolodatn_fc57e79_9121'
work.mkdir(exist_ok=True)
os.environ.update(YOLO_CONFIG_DIR=str(work/'yolo'),YOLO_OFFLINE='true',YOLO_AUTOINSTALL='false',OMP_NUM_THREADS='3',MKL_NUM_THREADS='3',OPENBLAS_NUM_THREADS='1',MPLCONFIGDIR=str(work/'mpl'),YOLO_VERBOSE='False')
import base64
def load(n):return json.loads((out/n).read_text())
def val(x):return ('%.2f'%(0 if abs(x)<0.005 else x)).replace('.',',')
def pct(x):return val(100*x)
def tab(head,rows):
 def r(c,tag):return '<tr>'+''.join(f'<{tag}>{v}</{tag}>' for v in c)+'</tr>'
 return '<div class="table"><table><thead>'+r(head.split('|'),'th')+'</thead><tbody>'+''.join(r(row,'td')for row in rows)+'</tbody></table></div>'
def im(n):return '<img alt="'+n+'" src="data:image/jpeg;base64,'+base64.b64encode((out/n).read_bytes()).decode()+'">'
def chart(x,c,e,title,lo,hi,second=None):
 def xy(a,b):return (43+(a-1)*392/99,155-129*(b-lo)/(hi-lo))
 def path(y,off,color,width):
  return '<polyline fill="none" stroke="'+color+'" stroke-width="'+str(width)+'" points="'+' '.join('%.1f,%.1f'%xy(j+1+off,v) for j,v in enumerate(y))+'"/>'
 t='<svg viewBox="0 0 458 186"><text x="9" y="15" font-weight="bold">'+title+'</text>'
 for b in np.linspace(lo,hi,4):
  y=xy(0,b)[1]
  t+=f'<path d="M43 {y}H435" stroke="#dee5ea"/><text x="3" y="{y+4}">{val(b)}</text>'
 for k in [1,20,40,60,80,100]:t+=f'<text text-anchor="middle" x="{xy(k,1)[0]}" y="172">{k}</text>'
 t+=f'<path d="M{xy(e,1)[0]} 24V155" stroke="#a4631a" stroke-dasharray="4 3"/>'
 if second is None:
  t+=path(x[:,c],0,'#adbdca',1.1)+path(np.convolve(x[:,c],np.ones(10)/10,'valid'),9,'#116782',2.4)
 else:t+=path(x[:,c],0,'#087b70',1.65)+path(x[:,second],0,'#c6552c',1.65)
 return t+'</svg>'
a=load('epoch_audit.json')
b=load('comparison.json')
gg=load('gaps.json')
assert len(gg)==4 and len(b)==12
names=['YOLOv8n','YOLO11n','YOLO12n','YOLO26n']
d=[{v['split']:v for v in b if v['model']==r.name} for r in runs]
h="""<!doctype html><html lang="vi"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Kiểm tra bốn mô hình YOLO · CCTV</title>
<style>body{margin:0;background:#edf2f4;color:#1d3445;font:16px/1.55 "Segoe UI",Arial,sans-serif}main{max-width:1100px;margin:auto;background:white;padding:4vw}h1{font-size:clamp(27px,4vw,43px);line-height:1.16;margin:.3em 0}h2{font-size:24px;border-top:1px solid #cfdbdf;padding-top:24px;margin-top:36px}h3{margin:0}small{font-size:14px;color:#425a6a}.note{padding:16px 20px;background:#e6f4ef;border-left:4px solid #087b70}.table{overflow:auto}table{border-collapse:collapse;width:100%;font-size:15px}td,th{text-align:right;padding:8px 10px;border-bottom:1px solid #dce5e8;font-variant-numeric:tabular-nums}th{background:#153d50;color:white;font-size:14px}tr:nth-child(even){background:#f1f6f7}td:first-child,th:first-child{text-align:left;white-space:nowrap}.charts{display:grid;grid-template-columns:1fr 1fr;gap:12px}svg{width:100%;font-size:11px;fill:#203e50}article{padding:14px 0;border-bottom:1px solid #b9cbd3;break-inside:avoid}summary{cursor:pointer;padding:10px;background:#edf5f8;margin:12px 0}img{max-width:100%;display:block;margin:auto}code{font-size:14px}a{color:#055c72}@media(max-width:700px){.charts{grid-template-columns:1fr}}@media print{body,main{background:white;font-size:11pt;padding:0}h2{break-after:avoid}th{color:black}table{font-size:10pt}}</style>
<main><small>ĐATN CCTV &nbsp; / &nbsp; fc57e79 &nbsp; / &nbsp; v13_clean &nbsp; / &nbsp; 960 px</small>
<h1>Kiểm tra quá khớp của bốn mô hình YOLO</h1>
<p class="note"><b>Kết luận.</b> Bốn mô hình đều dự đoán tốt hơn trên ảnh đã học. Các đường validation chủ yếu chững lại, chưa cho thấy suy giảm kéo dài ở mức nghiêm trọng. Giữ checkpoint tốt nhất. Ưu tiên kiểm tra sự độc lập giữa các cảnh và chất lượng nhãn trước khi huấn luyện thêm.</p>
<h2>1. Đánh giá lại các checkpoint tốt nhất</h2>
<p>Mỗi cột đo mAP50–95 (%) trên 267 ảnh. Tập huấn luyện lấy mẫu cố định từ 2.140 ảnh, seed 42. Dùng trọn tập validation và test. Cột chênh lệch tính bằng điểm phần trăm, dương khi mô hình đạt kết quả cao hơn trên mẫu train.</p>"""
def gap(i):
 v=gg[runs[i].name]['train_val']
 return val(v[0])+' &nbsp; ['+val(v[1])+' – '+val(v[2])+']'
h+=tab('Mô hình|Train • 828 hộp|Val • 724 hộp|Test • 718 hộp|Train − val [95%]|Train − test',[[names[i]]+[pct(x[t]['map'])for t in ['train','val','test']]+[gap(i),pct(x['train']['map']-x['test']['map'])] for i,x in enumerate(d)])
h+='<p>Khoảng 95% mô tả biến thiên do lấy mẫu. Dùng 500 lần bootstrap theo nhóm tên trước <code>.rf.</code> (235 nhóm train, 139 val, 146 test), tính lại AP trên các dự đoán lưu sẵn. Tên gốc chỉ là đại diện gần đúng cho một cảnh. Các khoảng này chưa bao gồm sai khác giữa nhiều lần huấn luyện. Khoảng cách có thể do học thuộc, độ khó hoặc phân bố ảnh khác nhau.</p>'
h+='<h2>2. Diễn biến huấn luyện</h2><p>Đỉnh và cuối là mAP50–95 trên validation tại từng epoch. So sánh thêm cửa sổ 10 epoch liên tiếp tốt nhất với 10 epoch cuối để tránh kết luận từ một lần dao động. Các cột giảm tính theo điểm phần trăm.</p>'
h+=tab('Mô hình|Epoch tốt / chạy|Đỉnh|Cuối|Giảm|TB 10 tốt nhất|TB 10 cuối|Giảm TB',[[n,f"{j['best']} / {j['epochs']}",pct(j['peak'][8]),pct(j['last'][8]),val(-j['delta']),pct(j['best_smooth10']),pct(j['last10'][8]),pct(j['best_smooth10']-j['last10'][8])]for n,j in zip(names,a)])
h+='<p><small>Trục ngang là epoch. Bên trái là mAP50–95 dạng tỷ lệ, đường đậm là trung bình trượt 10 epoch. Bên phải là box loss của <b style="color:#087b70">train</b> và <b style="color:#c6552c">validation</b>. Nét đứt đánh dấu epoch tốt nhất. Các đường dừng tại epoch cuối thực tế.</small></p>'
desc=['Chững nhẹ. Từ epoch 91 theo lịch tắt mosaic, loss train giảm nhanh hơn. mAP trung bình cuối chỉ thấp hơn cửa sổ tốt nhất khoảng 0,40 điểm.','Khoảng cách train và validation đáng lưu ý, song 10 epoch cuối cho mAP trung bình cao nhất. Không thấy xu thế giảm liên tục.','Chênh đỉnh và cuối lớn nhất. Riêng mAP50 giảm rõ hơn mAP50–95 khi lấy trung bình. Sau epoch 57, lợi ích của việc tiếp tục train hạn chế.','Mức giảm trung bình 10 epoch rõ nhất trong bốn mô hình. Loss phân loại validation tăng nhẹ về cuối. Giữ epoch 57. Tệp models/best.pt trùng với bản này.']
for n,j,r,txt in zip(names,a,runs,desc):
 x=info(r)[1]
 h+='<article><h3>'+n+'</h3><div class="charts">'+chart(x,8,j['best'],'Validation · mAP50–95',.40,.64)+chart(x,2,j['best'],'Box loss · train và validation',.4,1.45,9)+'</div>'+txt+'</article>'
h+='<h2>3. Ảnh và nhãn cần kiểm tra</h2><p>Đã đối chiếu ảnh và nhãn với v13_clean.zip. Cả 2.674 ảnh đều đọc được. Kiểm tra nhãn theo lớp 0, năm trường, tọa độ và kích thước hộp. Không có tệp nhãn bị thiếu hoặc hộp không hợp lệ theo phép kiểm tra với dung sai biên 0,001. Nhãn rỗng được thống kê riêng, chưa kiểm tra thủ công toàn bộ ảnh nền.</p>'
h+=tab('Tập|Ảnh|Hộp|Nhãn rỗng|Tệp lặp dư theo SHA-256|Nhóm tên gốc',[['Train',2140,6655,164,20,1042],['Validation',267,724,17,1,139],['Test',267,718,20,3,146]])
h+='<p>Không có ảnh trùng từng byte hay trùng tên gốc giữa các tập. Tuy nhiên, đối chiếu tương quan ảnh xám 48 × 48 có xét lật ngang và xem bằng mắt phát hiện 3 ảnh val và 4 ảnh test rất giống ảnh train. Ngưỡng sàng lọc 0,98 chỉ dùng để điều tra. Có thể còn cảnh trùng ở mức tương đồng thấp hơn. Hai ảnh train cùng nguồn có hộp thứ 2 và 3 chồng nhau với IoU 0,98765.</p>'
h+='<details><summary>7 cặp ảnh cần đối chiếu • bên trái train, bên phải val hoặc test</summary>'+im('near.jpg')+'</details><details><summary>Hai biến thể có nhãn chồng khít</summary>'+im('high_iou.jpg')+'</details>'
h+=tab('Mô hình|Val 267|Val còn 264|Test 267|Test còn 263|Test 144 nhóm × 1 ảnh',[[names[i],pct(x['val']['map']),pct(x['val']['remove_flagged'][1]),pct(x['test']['map']),pct(x['test']['remove_flagged'][1]),pct(x['test']['one_per_base'][1])]for i,x in enumerate(d)])
h+='<p>Chấm lại trên dự đoán cũ sau khi loại đúng các ảnh nghi vấn. Cột cuối còn giữ một ảnh đầu theo thứ tự tên cho mỗi nhóm gốc sau lọc. Đây là phân tích độ nhạy, không thay thế tập kiểm thử mới. Không xóa hoặc sửa ảnh nào.</p>'
h+='<h2>4. Ma trận nhầm lẫn và điểm bất thường của v8n</h2><p>Trên biểu đồ gốc của v8n có 678 TP, 2.061 FP và 46 FN. Khi chấm riêng v8n trên đủ 267 ảnh validation với cùng IoU ghép 0,45 và chỉ đổi ngưỡng tin cậy, số FP biến động rất mạnh.</p>'
h+=tab('Ngưỡng tin cậy|TP|FP|FN',[[str(k).replace('.',','),int(v[0][0]),int(v[0][1]),int(v[1][0])]for k,v in load('v8matrix.json').items()])
h+='<p>Kết quả tại ngưỡng 0,001 gần với biểu đồ gốc. Đây là giải thích khả dĩ. Không có nhật ký ghi rõ ngưỡng lúc vẽ ma trận cũ. Không dùng số 2.061 để kết luận mô hình lỗi. So sánh dưới đây cố định ngưỡng 0,25 và IoU ghép 0,50 cho cả bốn mô hình. Đếm trên dự đoán đã ghép sẵn của bộ đánh giá, sau đó lọc điểm tin cậy. Số đếm theo hộp, chưa đi qua quy tắc cảnh báo video.</p>'
h+=tab('Mô hình|TP val|FP val|FN val|TP test|FP test|FN test',[[names[i]]+x['val']['fixed']['0.25']+x['test']['fixed']['0.25']for i,x in enumerate(d)])
h+='<details><summary>Xem mẫu augment và ma trận gốc theo thứ tự v8n, 11n, 12n, 26n</summary>'+im('training_samples.jpg')+'</details>'
h+='<h2>5. Khả năng so sánh và tái lập</h2>'
h+=tab('Mô hình|Ultralytics khi train|Optimizer khai báo|lr0 khai báo|Loss thứ ba|SHA-256 best.pt (12 ký tự)',[[n,i['best_pt']['version'],i['params']['optimizer'],i['params']['lr0'],i['cols'][4].split('/')[1],i['best_pt']['sha256'][:12]]for n,i in zip(names,a)])
h+='<p>Cả bốn lượt dùng batch 8, ảnh 960 px, seed 42, 100 epoch dự kiến, patience 25. Lịch lr/pg0 và pg1 trùng nhau ở các epoch chung. Nhóm pg2 khác trong ba epoch đầu, sau đó trùng nhau. Không suy ra optimizer thực tế của hai lượt auto chỉ từ lr0. Kịch bản colab_train_compare.py hiện ghi AdamW, nên dùng args.yaml theo từng lượt làm bằng chứng. YOLO26n ghi l1_loss, không đối chiếu trị số trực tiếp với dfl_loss.</p>'
h+='<p>364 dòng epoch liên tục, không thấy NaN/Inf, thời gian tích lũy tăng. Đã đối chiếu args.yaml, results.csv, best.pt, last.pt với 4 ZIP gốc trong Downloads. Chỉ số trong 8 checkpoint khớp các dòng epoch tương ứng. Hai lượt kết thúc ở 82 có lịch sử, tệp trọng số và chỉ số khác nhau, phù hợp dừng sớm 25 epoch sau đỉnh 57. Chỉ chạy suy luận mới với best.pt. Không có log console đầy đủ để loại trừ mọi cảnh báo lúc train.</p>'
h+='<p>Chấm lại bằng PyTorch CPU, Ultralytics 8.4.152, FP32, batch 1, rect=True, imgsz=960, conf=0,001, iou=0,70, nms=None. Mốc iou này thuộc hậu xử lý, khác IoU ghép dùng tính mAP. Đánh giá YOLO26n theo chế độ mặc định của lần chấm PT. Chưa đo lại ONNX, luồng CCTV hay Pi 4. Kết quả kiểm tra dùng batch khác lần chấm cũ, do đó có thể chênh nhẹ do hình dạng ảnh đệm và điều kiện chạy.</p>'
ori=json.loads((m/'results/all_models_test_direct.json').read_text(encoding='utf8'))['imgsz_960']
h+=tab('Test 960 px|Bảng 1 • batch 16|Chạy lại • batch 1|Chênh lệch (điểm %)',[[n,pct(ori[r.name]['map50_95']),pct(x['test']['map']),pct(x['test']['map']-ori[r.name]['map50_95'])]for r,n,x in zip(runs,names,d)])
h+='<h2>6. Có nên đổi mô hình?</h2><p>YOLO26n dẫn đầu trên test. Khi lấy mẫu lại theo cùng nhóm tên gốc trên test cho từng cặp mô hình, một số chênh lệch vẫn có thể đổi dấu. Kết quả phụ thuộc tập ảnh, mẫu bootstrap và phiên huấn luyện hiện có.</p>'
diffs=[]
for r,n in zip(runs[:3],names):
 diff=(np.load(out/(runs[-1].name+'_test_resamples.npy'))-np.load(out/(r.name+'_test_resamples.npy')))*100
 diffs.append(['26n so với '+n,val(diff[0]),val(np.percentile(diff[1:],2.5)),val(np.percentile(diff[1:],97.5))])
h+=tab('Mô hình|Chênh mAP50–95|Phân vị 2,5%|Phân vị 97,5%',diffs)
h+='<p class="note">Giữ YOLO26n best.pt cho phiên bản hiện tại. Nếu muốn khẳng định ưu thế kiến trúc, cần lặp lại với cùng phiên bản thư viện, optimizer, lịch warmup và nhiều seed, chọn bằng validation trước khi chấm trên tập ảnh mới chưa dùng. Tách theo cảnh và camera trước khi tăng cường dữ liệu. Đối chiếu hộp chồng và trường hợp một biển bị chia thành nhiều hộp ở ảnh minh họa.</p>'
h+='<small>Bằng chứng cùng thư mục · epoch_audit.json · comparison.json · gaps.json · split_manifest.csv · near_pairs.csv · anomalies.json · v8matrix.json · reval.log · 12 gói NPZ. Mở trang này trực tiếp, kể cả khi ngoại tuyến.</small></main></html>'
(out/'Kiem_tra_4_mo_hinh.html').write_text(h,encoding='utf8')
print('HTML bytes',len(h.encode()),'tables',h.count('<table>'),'diagrams',h.count('<svg'))
