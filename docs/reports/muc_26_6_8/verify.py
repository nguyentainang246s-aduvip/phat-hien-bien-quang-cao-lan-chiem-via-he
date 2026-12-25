"""Read-only checks of source hashes, decision, editable report and its cross-references."""
from build import D,compile_results,load,read,sha,check,rows
import zipfile,sys,re,xml.etree.ElementTree as ET

def fmt(n,d=2):
    return f"{float(n):.{d}f}".replace(".",",")
def verify():
    for name,s in compile_results().items():
        check((D/name).read_bytes()==s.encode("utf8"),name)
    out=load(D/"selection.json")
    check(out["selected_for_deployment"] is None and len(out["eligible"])==5 and not any(out["eligible"].values()),"choice")
    r=load(D/"evidence.json")
    xml="{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    with zipfile.ZipFile(D/"Lua_chon_mo_hinh.docx") as z:
        check(z.testzip() is None,"docx zip")
        tree=ET.fromstring(z.read("word/document.xml"))
    tables=[[[ "".join(t.text or "" for t in c.iter(xml+"t")) for c in row.findall(xml+"tc")]
                for row in tab.findall(xml+"tr")][1:] for tab in tree.iter(xml+"tbl")]
    check(len(tables)==6 and all(len(t)==4 for t in tables),"6 tables")
    for i,(key,v) in enumerate(r["models"].items()):
        t=v["train"]
        a,b=(v["images"][k] for k in ("640","960"))
        x,y=(v["video"][k] for k in ("full","crop"))
        u,w=(v["detector"][k] for k in ("640","960"))
        q=v["pipeline"]["full"]
        start=v["startup_ms"]
        cells=[
            [t["epochs"],t["best"],fmt(t["minutes"]),fmt(t["peak_MiB"],0),fmt(u["onnx_mib"])],
            [fmt(float(a["ap"])*100),fmt(float(b["ap"])*100),a["small_tp"]+"/89",b["small_tp"]+"/89",fmt(float(b["f1"])*100)],
            [x["tp"],x["fp"],x["fn"]]+[fmt(float(x[k])*100) for k in ("precision","recall","f1")],
            [y["tp"],y["fp"],y["fn"],fmt(100*float(y["f1"])),fmt(100*(float(y["f1"])-float(x["f1"]))),
             v["regression"]["full"]["inside_hit"]+"/16",v["regression"]["crop"]["inside_hit"]+"/16"],
            [fmt(m[k]) for m in (u,w) for k in ("total_ms_p50","total_ms_p95","detector_fps")],
            [fmt(q["p50_ms"]),fmt(q["p95_ms"]),fmt(q["cpu_pc"],1),fmt(q["rss_max_mib"],1),
             fmt(start["before"]),fmt(start["after"])]]
        for j,expected in enumerate(cells):
            check(tables[j][i]==["YOLO"+key[2:]]+expected,(i,j,expected))
    pair=next(t for t in rows(D/"paired_video.csv") if t["left"]=="B_12n" and t["right"]=="B_26n")
    check((pair["both"],pair["only_left"],pair["only_right"],pair["neither"])==("35","V6_OBJ_5","","7"),pair)
    check((D/"Lua_chon_mo_hinh.pdf").read_bytes().startswith(b"%PDF-"),"PDF")
    for md in D.glob("*.md"):
        for url in re.findall(r'\]\(([^)]+)\)',read(md)):
            check((D/url.split("#")[0]).exists(),url)
    manifest=D/"SHA256SUMS"
    sums="".join(sha(p)+"  "+p.name+"\n" for p in sorted(D.iterdir()) if p.is_file() and p!=manifest)
    if sys.argv[1:]==["--seal"]:
        check(not manifest.exists(),"Already sealed")
        manifest.write_bytes(sums.encode("utf8"))
    check(read(manifest)==sums,"changed files")
    print("OK",len(load(D/"sources.json")),"source hashes, 6 tables, 24 data rows, 5 deployment rows, no deployment choice, links & files")
if __name__=="__main__":
    verify()
