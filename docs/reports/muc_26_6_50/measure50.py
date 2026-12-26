"""Run the preselected A configuration on reviewed B only. Do not write to app storage."""
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'muc_26_6_49'))
from batch49 import A, HERE as PRE, WORK_A, ROOT, verify, read, sha, check, validate_review, write, pin, save
from capture import run, torch, cv2, ort, ultralytics

WORK=WORK_A.parent/'holdout_26_6_50'

def check_inputs():
    check(Path.cwd()==ROOT,'project root required')
    for lock in (HERE/'lock50.json', A/'lock43.json', A/'lock46.json',PRE/'lock49.json',WORK_A/'new/hashes.json'):
        verify(read(lock))
    gt=read(HERE/'labels_B.json')
    validate_review(read(PRE/'draft.json'),gt,sha(PRE/'draft.json'))
    return gt

def main():
    gt=check_inputs()
    output=WORK/'new'
    output.mkdir(exist_ok=False)
    cv2.setNumThreads(1)
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    versions=dict(ort=ort.__version__,ultralytics=ultralytics.__version__,torch=torch.__version__,
                  opencv=cv2.__version__,python=sys.version)
    check(versions==read(WORK_A/'new/versions.json'),'changed environment')
    write(output/'versions.json',versions)
    data=[]
    for key,c in gt['video_sources'].items():
        data.append(run(key,c['path'],c['roi_path'],c['total_frames'],output))
        print(data[-1],flush=True)
    check_inputs()
    save(output/'runs.csv',data)
    write(output/'hashes.json',pin(output.glob('*.json')))

if __name__=='__main__':
    main()
