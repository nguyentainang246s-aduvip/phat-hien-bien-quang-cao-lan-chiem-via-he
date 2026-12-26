"""Create the two-page Word insert from the verified count tables."""
from pathlib import Path
from csv import DictReader
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.oxml import OxmlElement as X
from docx.oxml.ns import qn
from docx.enum.text import WD_ALIGN_PARAGRAPH as Align
from docx.enum.table import WD_TABLE_ALIGNMENT

base = Path(__file__).resolve().parent
def data(name):
    with (base/'results'/(name+'.csv')).open(encoding='utf8') as f:
        return list(DictReader(f))

scores = {(x['scene'],x['gate']):x for x in data('scores')}
obs = [x for x in data('objects') if x['gate']=='v3']
strict_fp = {(e['scene'],e['track_id']) for e in data('alerts')
             if e['gate']=='0.5' and e['outcome']=='FP'}
changed = [o for o in obs if (o['scene'],o['track_id']) in strict_fp]
assert [o['object_id'] for o in changed]==['H03_08','H04_06','H06_07','H06_09']
assert [scores['TOTAL','v3'][key] for key in ('tp','fp','fn','tn')]==['43','0','8','11']
doc = Document()
sec = doc.sections[0]
sec.page_width,sec.page_height = Inches(8.5), Inches(11)
sec.top_margin = sec.bottom_margin = sec.left_margin = sec.right_margin = Inches(1)
for style, size in [('Normal',12),('Heading 1',18),('Heading 2',14),('Caption',11)]:
    s = doc.styles[style]
    s.font.name = 'Times New Roman'
    s.font.size = Pt(size)
    s.font.color.rgb = RGBColor.from_string('111111')
    s.font.bold = style.startswith('Heading')
    s.font.italic = style=='Caption'
    s.paragraph_format.space_before = Pt(6 if style in ('Heading 2','Caption') else 0)
    s.paragraph_format.space_after = Pt(5)
    s.paragraph_format.line_spacing = 1.08
    for prop in s.element.xpath('./w:rPr/w:rFonts'):
        for k in ('asciiTheme','hAnsiTheme'):
            prop.attrib.pop(qn('w:'+k),None)
def small(p,t):
    r=p.add_run(t)
    r.font.name='Times New Roman'
    r.font.size=Pt(10.5)
    r.font.color.rgb=RGBColor.from_string('404040')
small(sec.header.paragraphs[0],'DATN20224083     /     YOLO11n     •     v15_1_final')
foot=sec.footer.paragraphs[0]
foot.alignment=Align.RIGHT
small(foot,'Kết quả thực nghiệm trên video mô phỏng      /      ')
field=X('w:fldSimple')
field.set(qn('w:instr'),'PAGE')
foot._p.append(field)

def table(caption, head, body, widths):
    cap=doc.add_paragraph(caption,'Caption')
    cap.alignment=Align.CENTER
    t=doc.add_table(rows=0,cols=len(head))
    t.alignment=WD_TABLE_ALIGNMENT.CENTER
    t.autofit=False
    borders=X('w:tblBorders')
    for edge in ('top','bottom','insideH','insideV','left','right'):
        border=X('w:'+edge)
        for k,v in dict(val='single',sz='6' if edge in ('top','bottom') else '4',color='888888').items():
            border.set(qn('w:'+k),v)
        borders.append(border)
    t._tbl.tblPr.append(borders)
    for c,w in zip(t.columns,widths,strict=True):
        c.width=Inches(w)
    for i,vals in enumerate([head]+body):
        row=t.add_row()
        if i==0:
            row._tr.get_or_add_trPr().append(X('w:tblHeader'))
        for j,(c,val) in enumerate(zip(row.cells,vals,strict=True)):
            c.width=Inches(widths[j])
            p=c.paragraphs[0]
            p.alignment=Align.CENTER
            p.paragraph_format.space_after=p.paragraph_format.space_before=Pt(2)
            p.paragraph_format.line_spacing=1
            run=p.add_run(str(val))
            run.font.size=Pt(11)
            run.bold=i==0 or str(vals[0]).startswith('Gộp')
            if i==0:
                sh=X('w:shd')
                sh.set(qn('w:fill'),'EEEEEE')
                c._tc.get_or_add_tcPr().append(sh)

def fmt(v):
    return ('%.2f'%(float(v)*100)).replace('.',',') if v else '–'
def counts(r):
    return [r[k] for k in ('tp','fp','fn','tn')]
def note(t):
    p=doc.add_paragraph()
    p.paragraph_format.space_before=Pt(5)
    small(p,t)

doc.add_heading('Kết quả cảnh báo trên 11 video mô phỏng',1)
doc.add_paragraph('Hệ thống cảnh báo đúng 43 trong 51 biển được gán nhãn vi phạm và bỏ sót 8 biển. Theo quy tắc ghép chính, cả 43 cảnh báo đều khớp với nhãn vi phạm. Có 11 biển hợp lệ và hai cảnh trống đã được duyệt.')
body=[]
for i in range(1,12):
    key='H%02d'%i
    r=scores[key,'v3']
    body.append([key,'A' if i<=6 else 'B',int(r['tp'])+int(r['fn']),r['events'],*counts(r),fmt(r['recall'])])
body.append(['Gộp','A+B',51,43,*counts(scores['TOTAL','v3']),'84,31'])
table('Bảng 1. Đối chiếu từng cảnh theo quy tắc ghép chính (v3)',
      ['Cảnh','Đợt','GT (+)','Báo','TP','FP','FN','TN','Recall (%)'],body,
      [.72,.57,.78,.65,.59,.59,.59,.59,1.38])
note('GT (+) là số biển vi phạm theo nhãn đã duyệt. TP là cảnh báo đúng, FP là báo nhầm, FN là bỏ sót, TN là biển hợp lệ không bị cảnh báo. Dấu gạch ngang chỉ cảnh không có biển vi phạm để tính Recall. H01 và H11 không cộng thêm TN.')
doc.add_heading('Điều kiện đo',2)
doc.add_paragraph('Mỗi video dài 10 giây, 1.280 × 720 pixel, 24 khung hình/giây. YOLO11n chạy bằng ONNX Runtime trên CPU, kết hợp ByteTrack và đa giác ROI riêng cho từng cảnh. Hệ thống xử lý một trong 12 khung hình và yêu cầu 3 giây để xác nhận.')
doc.add_paragraph('Trong 220 lượt suy luận chính, 216 lượt dùng kích thước 640 và 4 lượt dùng 960. Hệ thống gọi thêm 8 lượt xác minh ROI. Hai lượt chạy đợt B cho cùng đường bám và cảnh báo trên cả 5 video.')
note('Nguồn dữ liệu  ·  results/scores.csv, sources.csv, repeat_B.csv và các bản ghi trong results/proof.')
doc.add_page_break()
doc.add_heading('Ảnh hưởng của quy tắc ghép cảnh báo',1)
doc.add_paragraph('Đợt A gồm 6 cảnh được duyệt sau khi có kết quả sơ bộ. Đợt B gồm 5 cảnh được duyệt trước khi chạy mô hình. Cấu hình giữ nguyên giữa hai đợt. Các chỉ số gộp được tính từ tổng số trường hợp của từng loại.')
body=[]
for gate,name in [('v3','v3'),('0.5','IoU ≥ 0,50')]:
    for key in ('A','B','TOTAL'):
        r=scores[key,gate]
        body.append(['Gộp' if key=='TOTAL' else key,name,*counts(r),*[fmt(r[k]) for k in ('precision','recall','f1')]])
table('Bảng 2. Kết quả theo đợt và độ nhạy với điều kiện ghép',
    ['Đợt','Quy tắc','TP','FP','FN','TN','Precision','Recall','F1'],body,
    [.58,1.13,.48,.48,.48,.48,1,.92,.85])
note('Precision, Recall và F1 tính theo %. Cả hai quy tắc dùng cùng dự đoán và ghép một đối một. IoU là diện tích giao chia cho diện tích hợp giữa hai hộp.')
doc.add_paragraph('Quy tắc v3 xét IoU trung vị từ 0,05 hoặc tâm trung vị nằm trong hộp chuẩn và cách tâm hộp tối đa 150 pixel. Cả hai cách yêu cầu điểm ghép tổng hợp từ 0,20. Cách chặt hơn bắt buộc IoU trung vị từ 0,50.')
table('Bảng 3. Bốn cảnh báo mất cặp ghép khi tăng ngưỡng IoU',
    ['Mã biển','ID bám','IoU trung vị','Theo v3','IoU ≥ 0,50'],
    [[o['object_id'],o['track_id'],('%.3f'%float(o['median_iou'])).replace('.',','),'TP','1 FP và 1 FN'] for o in changed],
    [1.2,.9,1.45,1.05,1.9])
note('Mỗi cảnh báo mất cặp ghép được tính là một FP và biển tương ứng là một FN. Số cảnh báo hệ thống phát ra vẫn là 43.')
doc.add_heading('Giới hạn khi diễn giải',2)
doc.add_paragraph('Trong 8 biển bị bỏ sót theo v3, có 5 biển ở H02 cao dưới 48 pixel. Hai biển hợp lệ H08_01 và H10_01 không có đường bám ghép được. Chúng được tính TN vì không bị cảnh báo, chưa đủ căn cứ để kết luận đã nhận diện được chúng.')
doc.add_paragraph('Tổng thời lượng chỉ 110 giây. Kết quả chưa cho phép ước lượng báo nhầm mỗi camera mỗi ngày hoặc hiệu năng Raspberry Pi 4 ngoài thực địa.')
note('Nguồn dữ liệu  ·  results/objects.csv, alerts.csv và scores.csv. Mỗi bảng sử dụng cùng bộ nhãn đã duyệt.')
doc.core_properties.title='YOLO11n v15 | Kết quả cảnh báo trên 11 video mô phỏng'
doc.save(base/'Bang_thuc_nghiem_11_video_v15.docx')
