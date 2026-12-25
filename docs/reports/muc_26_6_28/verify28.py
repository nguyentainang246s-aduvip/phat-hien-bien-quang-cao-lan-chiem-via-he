"""Check the editable Word output against every table and embedded figure."""
import argparse
import json
from pathlib import Path
from zipfile import ZipFile
from xml.etree import ElementTree as ET


def check(ok, why):
    if not ok:
        raise ValueError(why)


def verify(folder):
    source=json.loads((folder/"tables.json").read_text("utf8"))
    pages=source["pages"]
    check(len(pages)==(5 if source["trial"] else 7),"Thiếu trang")
    with ZipFile(folder/(source["stem"]+".docx")) as doc:
        check(doc.testzip() is None,"ZIP")
        for name in doc.namelist():
            if name.endswith((".xml",".rels")):
                ET.fromstring(doc.read(name))
        root=ET.fromstring(doc.read("word/document.xml"))
        ns={"w":"http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
        actual=root.findall(".//w:tbl",ns)
        check(len(actual)==2*len(pages),"Số bảng")
        check(len(root.findall(".//w:drawing",ns))==len(pages),"Số hình")
        media={doc.read(k) for k in doc.namelist() if k.startswith("word/media/") and k.endswith(".png")}
        for i,p in enumerate(pages):
            for j,t in enumerate(p["tables"]):
                xml=actual[2*i+j]
                rows=[["".join(n.text or "" for n in c.findall(".//w:t",ns))
                       for c in r.findall("w:tc",ns)] for r in xml.findall("w:tr",ns)]
                check(rows==[list(map(str,r)) for r in [t["columns"],*t["rows"]]],t["title"])
            img=f"Hinh_4_{i+1:02}"
            check((folder/"png"/(img+".png")).read_bytes() in media,img)
            ET.parse(folder/"svg"/(img+".svg"))
    print("OK",len(actual),"tables",len(pages),"figures")


if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("folder",type=Path)
    verify(cli.parse_args().folder)
