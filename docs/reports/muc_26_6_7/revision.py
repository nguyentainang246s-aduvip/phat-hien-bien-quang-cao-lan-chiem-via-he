"""Check the exact change relative to the preregistered source, without rewriting the 26.3 lock."""
from measure import D, META, TRACKER, inputs, ROOT, load, require, save, sha
from pathlib import Path
import subprocess,hashlib,difflib,sys

BASE="fc57e79cbc7efca57cf950fd50a9641d1a2e7506"
def check_version():
    delta=load(D/"revision.json")
    lock=D.parent/"muc_26_3/lock.json"
    require(sha(lock)==delta["lock_sha256"],"modified 26.3 lock")
    for name,h in load(lock)["sha256"].items():
        if name==TRACKER:
            require(h==delta["original"] and sha(name)==delta["updated"],name)
        else:
            require(sha(name)==h,name)
    require(inputs()==delta["inputs"],"different source or evaluation inputs")
def save_revision():
    old=subprocess.check_output(["git","show",BASE+":"+TRACKER],cwd=ROOT)
    require(hashlib.sha256(old).hexdigest()==META["files"][TRACKER],"base does not match 26.3")
    diff="".join(difflib.unified_diff(old.decode("utf8").splitlines(True),
            Path(TRACKER).read_bytes().decode("utf8").splitlines(True),"a/"+TRACKER,"b/"+TRACKER))
    require(diff and not (D/"revision.json").exists(),"empty or already recorded")
    (D/"tracker.patch").write_bytes(diff.encode("utf8"))
    save(D/"revision.json",dict(base_commit=BASE,original=META["files"][TRACKER],updated=sha(TRACKER),
         lock_sha256=sha(D.parent/"muc_26_3/lock.json"),inputs=inputs()))
if __name__=="__main__":
    if sys.argv[1:]==["--record"]:
        save_revision()
    check_version()
    print("OK 26.3 + 26.6.7")
