const fs=require('fs'), path=require('path')
const {Document,Packer,Paragraph,TextRun,ImageRun,Header,Footer,AlignmentType:A,
       Table,TableRow,TableCell,WidthType:W,TableLayoutType,ShadingType,BorderStyle:B,
       PageNumber,HeadingLevel,VerticalAlign,TabStopType}=require('docx')
const dir=process.argv[2], data=JSON.parse(fs.readFileSync(path.join(dir,'tables.json'),'utf8'))
const ink="182F44", blue="176783", alt="EFF4F6", gray="435969", accent=data.trial?"964319":blue
const width=9350
const font="Times New Roman",sans="Arial"
const text=(value,style={})=>new TextRun({text:String(value),font,size:24,color:ink,...style})
const para=(value,opts={},style={})=>new Paragraph({spacing:{before:0,after:0,line:280},...opts,
 children:Array.isArray(value)?value:[text(value,style)]})
const rule=(color,size)=>({style:B.SINGLE,size,color})
const no={style:B.NONE,size:0,color:"FFFFFF"}
function makeTable(t){
 const widths=t.widths.map(v=>Math.floor(width*v/t.widths.reduce((a,b)=>a+b)))
 widths[0]+=width-widths.reduce((a,b)=>a+b)
 const compact=t.rows.length>6
 return new Table({width:{size:width,type:W.DXA},columnWidths:widths,layout:TableLayoutType.FIXED,
   alignment:A.CENTER,borders:{top:rule(ink,7),bottom:rule(ink,7),left:no,right:no,insideHorizontal:rule("CFDBE1",3),insideVertical:no},
   margins:{top:compact?36:data.trial?75:53,bottom:compact?36:data.trial?75:53,left:44,right:44},
   rows:[t.columns,...t.rows].map((row,i)=>new TableRow({cantSplit:true,tableHeader:i===0,
     children:row.map((v,j)=>new TableCell({width:{size:widths[j],type:W.DXA},
       verticalAlign:VerticalAlign.CENTER,
       shading:{type:ShadingType.CLEAR,fill:i===0?ink:i%2?"FFFFFF":alt},
       children:[para(v,{alignment:j===0?A.LEFT:A.CENTER,spacing:{line:compact?228:248,after:0,before:0}},
          {font:i?font:sans,size:i?21:18,bold:!i||j===0,color:i?ink:"FFFFFF"})]}))}))})
}
const pages=[]
for(const [idx,p] of data.pages.entries()){
 const dense=p.tables.reduce((n,t)=>n+t.rows.length,0)>=12
 pages.push(para(p.title,{pageBreakBefore:idx>0,heading:HeadingLevel.HEADING_1,
   spacing:{before:65,after:125,line:430}},{font:sans,bold:true,size:33}))
 pages.push(para(p.intro,{alignment:A.JUSTIFIED,spacing:{line:300,after:40}},{size:24}))
 for(const t of p.tables){
   pages.push(para("Bảng 4."+t.number+". "+t.title,{alignment:A.CENTER,keepNext:true,
     spacing:{before:dense?95:165,after:85,line:265}},{size:23,bold:true}))
   pages.push(makeTable(t))
 }
 let img=fs.readFileSync(path.join(dir,'png','Hinh_4_'+String(idx+1).padStart(2,'0')+'.png'))
 const w=dense?515:592
 pages.push(para([new ImageRun({data:img,type:'png',transformation:{width:w,height:Math.round(w*3.15/8.2)},
     altText:{name:'Hình 4.'+(idx+1),title:p.figure.title,description:p.figure.title}})],
   {alignment:A.CENTER,keepNext:true,spacing:{before:dense?65:170,after:0}}))
 pages.push(para("Hình 4."+(idx+1)+". "+p.figure.title,{alignment:A.CENTER,
     spacing:{before:15,after:125,line:260}},{italics:true,size:22}))
 if(p.finding)pages.push(para(p.finding,{alignment:A.JUSTIFIED,spacing:{line:300,after:135}},
   {size:24,color:ink}))
 pages.push(para(p.notes,{alignment:A.JUSTIFIED,spacing:{line:270,after:90}},{size:22}))
 pages.push(para("Nguồn số liệu · "+p.source,{spacing:{line:235,after:0}},{font:sans,color:gray,size:17}))
}
const tabs=[{type:TabStopType.RIGHT,position:width}]
const small={font:sans,bold:true,size:17}
const header=new Header({children:[para([text("DATN20224083     /     CHƯƠNG 4",small),text("\t"+data.label,{...small,color:accent})],
  {tabStops:tabs,border:{bottom:{...rule(blue,9),space:6}}})]})
const footer=new Footer({children:[para([text(data.trial?"KẾT QUẢ THỬ NGHIỆM   /   KHÔNG DÙNG XẾP HẠNG v15":"DỮ LIỆU PHÁT TRIỂN   /   CHƯA NGHIỆM THU PI 4",
  {...small,color:gray,size:15}),new TextRun({font:sans,size:18,children:["\t",PageNumber.CURRENT," / ",PageNumber.TOTAL_PAGES]})],
  {tabStops:tabs,border:{top:{...rule("BDCDD5",5),space:6}}})]})
const doc=new Document({creator:"DATN20224083",title:data.label,styles:{default:{document:{run:{font,size:24}}}},
 sections:[{properties:{page:{size:{width:11906,height:16838},
   margin:{top:1320,bottom:1190,left:1400,right:1156,header:690,footer:610}}},
   headers:{default:header},footers:{default:footer},children:pages}]})
Packer.toBuffer(doc).then(b=>fs.writeFileSync(path.join(dir,data.stem+".docx"),b,{flag:"wx"}))
  .catch(e=>{console.error(e);process.exitCode=1})
