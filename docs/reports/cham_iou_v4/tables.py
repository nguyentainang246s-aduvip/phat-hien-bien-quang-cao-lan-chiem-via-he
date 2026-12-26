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
    with (base/'results'/(name+'.csv')).open(encoding='utf-8-sig') as f:
        return list(DictReader(f))

scores = {row['scene']:row for row in data('scores')}
assert len(scores) == 14
objects = data('objects')
assert sum(bool(row['match_score']) for row in objects)==47
assert sum(row['row_type']=='unmatched_alert' for row in objects)==4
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


doc.add_heading('Đánh giá cảnh báo trên 11 video mô phỏng',1)
doc.add_paragraph('Trong 51 biển được gán nhãn vi phạm, hệ thống cảnh báo đúng 39 biển và bỏ sót 12 biển. Có 4 cảnh báo không ghép được với nhãn theo ngưỡng IoU trung vị 0,50. Cả 11 biển hợp lệ đều không bị ghép với cảnh báo.')
body=[]
for key in [f'H{i:02d}' for i in range(1,12)]+['TOTAL']:
    r=scores[key]
    name='Gộp' if key=='TOTAL' else key
    group='A+B' if key=='TOTAL' else ('A' if key<='H06' else 'B')
    body.append([name,group,int(r['tp'])+int(r['fn']),int(r['tp'])+int(r['fp']),
                 *counts(r),fmt(r['recall'])])
table('Bảng 1. Đối chiếu cảnh báo với nhãn đã duyệt theo từng video',
    ['Cảnh','Đợt','GT (+)','Báo','TP','FP','FN','TN','Recall (%)'],body,
    [.72,.57,.78,.65,.59,.59,.59,.59,1.38])
note('GT (+) là số biển vi phạm theo nhãn. TP là cảnh báo đúng, FP là báo nhầm theo quy tắc ghép, FN là bỏ sót và TN là biển hợp lệ không bị cảnh báo. Dấu gạch ngang chỉ cảnh không có biển vi phạm để tính Recall. Hai cảnh trống H01 và H11 không đóng góp TN.')
body=[]
for key in ('A','B','TOTAL'):
    r=scores[key]
    body.append([key if key!='TOTAL' else 'Gộp',r['clips'],*counts(r),
                 *[fmt(r[m]) for m in ('precision','recall','f1')]])
table('Bảng 2. Kết quả hai đợt theo IoU trung vị ≥ 0,50',
      ['Đợt','Clip','TP','FP','FN','TN','Precision','Recall','F1'],body,
      [.62,.6,.52,.52,.52,.52,1.16,1.06,.88])
note('Precision, Recall và F1 tính theo %. Dòng gộp dùng tổng số đếm của 11 clip trước khi tính tỷ lệ.')
doc.add_heading('Cách tính kết quả gộp',2)
doc.add_paragraph('Precision = 39/43 = 90,70%. Recall = 39/51 = 76,47%. F1 = 78/94 = 82,98%. Các chỉ số phản ánh cảnh báo theo từng biển trong video, không đo mAP của bộ phát hiện ảnh.')
note('Nguồn dữ liệu  ·  results/scores.csv và results/objects.csv. Giao thức object_alert_v4.')
doc.add_page_break()
doc.add_heading('Quy tắc ghép và giới hạn thực nghiệm',1)
doc.add_paragraph('Mỗi nhãn gồm một hộp tham chiếu và khoảng thời gian xuất hiện. IoU là tỷ lệ giữa diện tích giao và diện tích hợp của hộp tham chiếu với hộp mà hệ thống quan sát được.')
for msg in [
    'Lấy các hộp quan sát thực trong khoảng nhãn, kể cả hai đầu. Loại các hộp chỉ được dự đoán trong lúc mất dấu.',
    'Tính IoU từng lượt và lấy trung vị, kể cả giá trị 0. Chỉ giữ các cặp có trung vị đạt ít nhất 0,50 trước khi làm tròn.',
    'Ghép mỗi nhãn với tối đa một đường bám và ngược lại. Ưu tiên số cặp hợp lệ lớn nhất, sau đó tối đa tổng IoU trung vị.',
    'Đối chiếu trạng thái CONFIRMED sau khi ghép. Mỗi đường bám đã xác nhận nhưng không có cặp ghép được tính là một FP.'
]:
    doc.add_paragraph(msg,'List Number')
doc.add_heading('Bốn cảnh báo không đạt ngưỡng ghép',2)
old=base.parent/'muc_26_6_50/results/objects.csv'
with old.open(encoding='utf-8-sig') as file:
    prior={(r['scene'],r['track_id']):r for r in DictReader(file) if r['gate']=='v3' and r['outcome']=='TP'}
body=[]
for event in objects:
    if event['row_type']!='unmatched_alert': continue
    old_pair=prior[event['video_id'],event['matched_track_id']]
    body.append([event['video_id'],event['matched_track_id'],old_pair['object_id'],
                 ('%.3f'%float(old_pair['median_iou'])).replace('.',','),'1 FP và 1 FN'])
table('Bảng 3. Các cặp từng được chấp nhận trong phép chấm trước',
      ['Cảnh','ID bám','Mã nhãn cũ','IoU trung vị','Hệ quả'],body,[.8,.85,1.5,1.55,1.8])
note('Các mã nhãn cũ chỉ dùng để truy vết. Bốn cảnh báo trên bị tính FP và bốn nhãn tương ứng bị tính FN. Cùng 43 cảnh báo được chấm lại. Không có cảnh báo mới phát sinh.')
doc.add_heading('Phạm vi diễn giải',2)
doc.add_paragraph('Dữ liệu gồm 110 giây video mô phỏng ở 1.280 × 720 pixel, 24 khung hình/giây. Mô hình YOLO11n xử lý 2 lượt chính trên mỗi giây video. Đợt A được duyệt sau kết quả sơ bộ. Đợt B được duyệt trước khi suy luận.')
doc.add_paragraph('Ngưỡng 0,50 đã được dùng trong phép kiểm tra bổ sung trước đây. Nhóm chuyển tiêu chí này thành cách chấm chính sau khi xem kết quả. Cần kiểm chứng trên cảnh mới trước khi suy rộng sang CCTV thực địa.')
note('Nguồn dữ liệu  ·  Bản ghi đã khóa của 11 cảnh tại mục 26.6.50. Lệnh chấm lại nằm trong README.md.')
doc.core_properties.title='YOLO11n v15 | Chấm 11 video theo IoU trung vị'
doc.save(base/'Ket_qua_11_video_IoU_050.docx')
