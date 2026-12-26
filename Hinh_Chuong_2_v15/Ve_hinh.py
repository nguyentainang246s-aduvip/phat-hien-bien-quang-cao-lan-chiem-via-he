# -*- coding: utf-8 -*-
"""Hình nguyên lý của nhóm. Chạy với Python 3, ReportLab và pypdfium2. Đặt hai biến môi trường FONT_REG, FONT_BOLD nếu không dùng Windows. Các tệp SVG giữ nguyên chữ và nét riêng."""
import os,math
from pathlib import Path
from io import BytesIO
from xml.sax.saxutils import escape
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
import pypdfium2 as pdf
out=Path(__file__).parent
for name,path in [('R',os.getenv('FONT_REG','C:/Windows/Fonts/arial.ttf')),('B',os.getenv('FONT_BOLD','C:/Windows/Fonts/arialbd.ttf'))]:
 pdfmetrics.registerFont(TTFont(name,path))
def start(i,h):
 global s,c,H,mem,base
 H=h;base='Hinh_2_'+str(i)
 s=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 {H}" width="900" height="{H}" font-family="Arial" fill="#111"><rect width="900" height="{H}" fill="white"/>']
 mem=BytesIO();c=canvas.Canvas(mem,pagesize=(900,h));c.setLineJoin(1)
def finish():
 c.showPage();c.save()
 (out/(base+'.svg')).write_text('\n'.join(s+['</svg>']),encoding='utf-8')
 page=pdf.PdfDocument(mem.getvalue())[0];page.render(scale=3.3).to_pil().save(out/(base+'.png'),dpi=(500,500))
def line(*pts,w=2.3,d=False,arr=False,fill=None,gray=0):
 if fill!=None:pts=(*pts,pts[0])
 co=' '.join('%s,%s'%v for v in pts);col='none' if fill==None else f'rgb({int(fill*255)},{int(fill*255)},{int(fill*255)})';dash='stroke-dasharray="9 6"' if d else ''
 k=int(gray*255);s.append(f'<polyline points="{co}" stroke="rgb({k},{k},{k})" stroke-width="{w}" fill="{col}" {dash} stroke-linejoin="round"/>')
 c.saveState();c.setStrokeGray(gray);c.setLineWidth(w)
 if d:c.setDash([9,6])
 if fill!=None:c.setFillGray(fill)
 p=c.beginPath();p.moveTo(pts[0][0],H-pts[0][1])
 for x,y in pts[1:]:p.lineTo(x,H-y)
 c.drawPath(p,stroke=1,fill=int(fill!=None));c.restoreState()
 if arr:
  x,y=pts[-1];a,b=pts[-2];t=math.atan2(y-b,x-a)
  line((x,y),(x-11*math.cos(t-0.39),y-11*math.sin(t-0.39)),(x-11*math.cos(t+0.39),y-11*math.sin(t+0.39)),fill=0,w=1)
def arrow(*ps,**kw):line(*ps,arr=True,**kw)
def txt(x,y,t,z=21,b=0,m=0):
 font='B' if b else 'R';width=pdfmetrics.stringWidth(t,font,z)
 if m and width>m:z=round(z*m/width,2)
 if not m and min(x,900-x)<width/2:print(base,'edge',t)
 s.append(f'<text x="{x}" y="{y+z*.34}" text-anchor="middle" font-size="{z}" font-weight="{700 if b else 400}">{escape(t)}</text>')
 c.setFont(font,z);c.drawCentredString(x,H-y-z*.34,t)
def rect(x,y,width,h,**kw):line((x,y),(x+width,y),(x+width,y+h),(x,y+h),(x,y),**kw)
def dot(x,y,r=5,white=False):
 c.setFillGray(1 if white else 0);c.setLineWidth(2);c.circle(x,H-y,r,fill=1);c.setFillGray(0)
 col="white" if white else "black";s.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{col}" stroke="black" stroke-width="2"/>')
def box(x,y,w,h,t,z=21,b=0,g=1):
 rect(x,y,w,h,fill=g)
 parts=t.split('|')
 for i,k in enumerate(parts):txt(x+w/2,y+h/2+(i-(len(parts)-1)/2)*z*1.18,k,z,b,w-13)
start(1,174)
for x,w,t in [(5,890,'Trí tuệ nhân tạo'),(238,624,'Học máy'),(425,407,'Học sâu')]:
 y={5:6,238:24,425:43}[x];rect(x,y,w,174-2*y,fill=1)
txt(119,87,'Trí tuệ nhân tạo',22,1);txt(332,87,'Học máy',22,1);txt(628,70,'Học sâu',22,1);txt(628,105,'Mạng phát hiện YOLO11n',21)
finish()
start(3,231)
for x,y,k,n in [(20,31,20,7),(670,39,24,5)]:
 for i in range(n+1):
  line((x+i*k,y),(x+i*k,y+n*k),w=1.5)
  line((x,y+i*k),(x+n*k,y+i*k),w=1.5)
rect(40,51,60,60,fill=.88,w=3)
rect(694,63,24,24,fill=.76,w=3)
for i in range(3):
 for j in range(3):txt(50+20*i,61+20*j,str(1 if (i==j) else 0),15)
arrow((163,96),(285,96));arrow((575,96),(667,96))
box(288,35,284,123,'Nhân từng phần tử|với bộ lọc 3 × 3,|cộng lại và thêm độ lệch',22)
txt(94,205,'Vùng 3 × 3',21,1);txt(431,205,'Tích chập một kênh',21,1);txt(730,205,'Một giá trị đặc trưng',21,1)
finish()
start(4,440)
for x,t in [(136,'Trích xuất'),(432,'Kết hợp đa mức'),(775,'Phát hiện')]:txt(x,20,t,23,1)
box(9,51,248,51,'Ảnh 640 × 640',22,1,.95)
box(9,137,248,53,'P3   ·   Conv, C3k2')
box(9,237,248,53,'P4   ·   Conv, C3k2')
box(9,337,248,85,'P5   ·   Conv, C3k2|SPPF, C2PSA')
arrow((133,102),(133,137));arrow((133,190),(133,237));arrow((133,290),(133,337))
box(345,137,176,53,'Ghép + C3k2',21)
box(345,237,176,53,'Ghép + C3k2',21)
arrow((257,163),(345,163));arrow((257,263),(345,263))
arrow((257,378),(433,378),(433,290));arrow((433,237),(433,190))
txt(348,344,'Tăng 2 lần',18);txt(357,212,'Tăng 2 lần',18)
box(637,137,138,53,'80 × 80',22,1,.94)
box(637,237,138,53,'40 × 40',22,1,.94)
box(637,352,138,53,'20 × 20',22,1,.94)
arrow((521,163),(637,163));arrow((521,263),(637,263));arrow((433,378),(637,378))
dot(433,378,3)
arrow((555,163),(555,263));dot(555,163,3);dot(555,263,3)
arrow((555,263),(555,378));dot(555,263,3);dot(555,378,3)
txt(600,202,'Giảm 2',17);txt(600,221,'lần',17);txt(600,308,'Giảm 2',17);txt(600,327,'lần',17)
box(810,137,82,268,'Đầu|Detect',21,1)
for y in [163,263,378]:arrow((775,y),(810,y))
box(634,49,258,55,'Hộp và điểm lớp',21,1)
arrow((852,137),(852,104));txt(699,116,'Lưới đặc trưng',17)
txt(468,420,'Mỗi nút ghép qua khối C3k2',18)
finish()
start(5,279)
for j,t in enumerate(['(a) Hộp ứng viên','(b) Lọc theo điểm','(c) Sau NMS']):
 x=6+j*303;txt(x+140,21,t,22,1)
 rect(x,49,280,215,fill=.98,w=1.4)
 line((x+7,239),(x+273,239),gray=.4)
 for dx in [45,166]:
  rect(x+dx,100,67,112,fill=.89,w=1.6)
  for delta in [5,62]:line((x+dx+delta,212),(x+dx+delta,238),w=3)
  for y in [132,145,173]:line((x+dx+11,y),(x+dx+56,y),w=4,gray=.55)
  rect(x+dx-9,90,85,153,w=3)
  if j<2:rect(x+dx-15,97,84,148,w=2,d=True)
 if j==0:rect(x+106,56,50,90,w=2.5,d=True,gray=.35)
 txt(x+74,72,'A',19,1);txt(x+196,72,'B',19,1)
finish()
start(7,363)
for k,cut in [(0,64),(1,40)]:
 x=110+k*445
 rect(x-49,18,cut+49,248,fill=.94,w=2)
 rect(x,40,cut,200,fill=.82,w=1.2)
 for d in range(12,int(200+cut),12):
  line((x+min(cut,d),40+max(0,d-cut)),(x+max(0,d-200),40+min(200,d)),w=1.25,gray=.48)
 rect(x-69,1,cut+89,285,d=True,w=1.7)
 rect(x,40,200,200,w=3)
 txt(x-25,99,'P',22,1);txt(x+140,118,'B',23,1)
 for j in range(3):dot(x+100*j,240,6,j!=0)
 txt(x+100,318,('(a) R = 32 %   ·   Đạt' if not k else '(b) R = 20 %   ·   Chưa đạt'),22,1)
txt(450,351,'Nét đứt chỉ giới hạn dung sai. Chấm đen chỉ điểm đáy đạt điều kiện.',19)
finish()
start(8,341)
box(9,70,192,86,'NORMAL',21,1,.95)
box(357,70,192,86,'SUSPECTED',21,1,.95)
box(704,70,188,86,'CONFIRMED',21,1,.95)
arrow((201,99),(357,99));txt(279,53,'Đạt điều kiện',18);txt(279,76,'không gian',18)
arrow((549,99),(704,99));txt(627,53,'Đủ điều kiện',18);txt(627,76,'xác nhận',18)
arrow((357,139),(201,139));txt(278,166,'Đặt lại chuỗi',18)
arrow((417,70),(417,13),(488,13),(488,70));txt(454,42,'Chờ',18)
arrow((798,156),(798,218))
box(652,218,240,103,'Kiểm tra trùng|và thử lưu hồ sơ',21)
arrow((652,269),(493,269));txt(573,244,'Ghi thành công',18)
box(239,230,254,78,'Hồ sơ chờ duyệt',22,1)
arrow((704,133),(652,133),(652,193),(105,193),(105,156))
txt(331,211,'Kết thúc chuỗi theo dõi',18)
finish()
start(9,196)
for x,w,t in [(6,225,'Mô hình|YOLO11n'),(297,273,'Đồ thị ONNX|đầu vào động'),(638,254,'ONNX Runtime|thực thi trên CPU')]:box(x,12,w,81,t,22,1,1)
arrow((231,52),(297,52));arrow((570,52),(638,52))
box(638,133,254,54,'Dự đoán thô',21)
arrow((765,93),(765,133))
box(297,133,273,54,'Lọc điểm và NMS',21)
box(6,133,225,54,'Hộp cho bám vết',21)
arrow((638,160),(570,160));arrow((297,160),(231,160))
finish()
start(10,298)
rect(22,31,181,122,w=2.7)
rect(94,89,183,122,d=True)
rect(94,89,109,64,fill=.75,w=1.4)
txt(56,60,'B',24,1);txt(244,183,'G',24,1)
txt(150,121,'Giao',20)
txt(151,234,'Hợp gồm cả hai hộp',19)
txt(150,277,'(a) IoU của hai hộp',21,1)
arrow((445,222),(445,18));arrow((445,222),(866,222))
txt(347,28,'Precision',20,1);txt(830,244,'Recall',20,1)
txt(425,229,'0',18);txt(425,35,'1',18);txt(837,208,'1',18)
p=[(445,42),(525,42),(525,71),(620,71),(620,109),(709,109),(709,158),(786,158),(786,222)]
line(*p,(445,222),fill=.93,w=1.2)
for x in range(456,786,16):
 y=42 if x<525 else 71 if x<620 else 109 if x<709 else 158
 line((x,220),(x,y),gray=.55,w=1.25)
line(*p,w=3)
txt(584,167,'AP',22,1)
txt(620,277,'(b) Đường bao Precision–Recall minh họa',21,1)
finish()
