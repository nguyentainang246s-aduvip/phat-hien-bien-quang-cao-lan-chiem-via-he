"""Vector chart for insertion into the thesis. No external plotting stack required."""
from summarize_cpu import D, csvrows, M
import math
def fmt(x):
    return ("%.1f"%x).replace(".",",")
def name(key):
    return "YOLO"+key[2:]
def chart():
    data=csvrows(D/"detector.csv")
    limit=max(float(x["total_ms_p95"]) for x in data)
    tick=max(5,math.ceil(limit/5/5)*5)
    end=tick*5
    svg=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1100 630" width="1100" height="630" role="img" aria-labelledby="title desc">',
         '<title id="title">Độ trễ phát hiện biển trên CPU</title>',
         '<desc id="desc">Độ trễ trung vị và phân vị 95 của bốn mô hình trên 137 ảnh validation ở hai cỡ đầu vào. Thấp hơn là nhanh hơn.</desc>',
         '<rect width="100%" height="100%" fill="#fff"/>','<g font-family="Arial, sans-serif" fill="#142f39">']
    def label(x,y,s,size=17,weight=400,anchor="start",color="#142f39"):
        svg.append(f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" font-weight="{weight}" fill="{color}">{s}</text>')
    def line(x,y,u,v,c,width=1):
        svg.append(f'<path stroke="{c}" stroke-width="{width}" d="M{x} {y} L{u} {v}"/>')
    label(32,43,"Độ trễ phát hiện biển trên CPU",29,700)
    label(32,77,"Thời gian mỗi ảnh (ms)  ·  Gồm tiền xử lý, suy luận ONNX và hậu xử lý",18)
    line(785,42,821,42,"#13675f",13)
    label(834,48,"P50",18,700)
    line(934,30,934,54,"#152e3b",4)
    label(950,48,"P95",18,700)
    bar=lambda v:182+650*v/end
    for i in range(6):
        x=bar(tick*i)
        label(x,119,str(tick*i),16,400,"middle")
        for t,b in [(158,322),(370,536)]:
            line(x,t,x,b,"#d5dfe1")
    label(930,119,"P50",17,700,"end")
    label(1042,119,"P95",17,700,"end")
    for j,size in enumerate((640,960)):
        y=149+j*214
        label(32,y,f"{size} × {size}",18,700)
        for i,row in enumerate(sorted([x for x in data if int(x["size"])==size],key=lambda x:float(x["total_ms_p50"]))):
            cy=y+31+i*40
            a,b=float(row["total_ms_p50"]),float(row["total_ms_p95"])
            label(32,cy+6,name(row["run"]),18)
            line(bar(0),cy,bar(a),cy,"#13675f",15)
            line(bar(a),cy,bar(b),cy,"#152e3b",2)
            line(bar(b),cy-10,bar(b),cy+10,"#152e3b",4)
            label(930,cy+6,fmt(a),18,700,"end")
            label(1042,cy+6,fmt(b),18,400,"end")
    line(32,551,1060,551,"#b8c9ca")
    label(32,581,M["cpu"]+"  ·  ONNX Runtime "+M["packages"]["onnxruntime"]+"  ·  4 luồng  ·  Batch 1",16)
    label(32,609,"Mỗi cấu hình đo 3 vòng × 137 ảnh validation sau 20 lượt làm nóng. Thời gian đọc ảnh được loại khỏi độ trễ.",16)
    svg.extend(["</g>","</svg>"])
    (D/"latency.svg").write_text("\n".join(svg),"utf8")
if __name__=="__main__":
    chart()
