"""Check the seven reference scenes for the current demo in fixed 640 full-frame mode."""
from fixed import fixed_clip,cv2,ev,read,save,sha,check,WORK,inputs,patch,redirect_stdout
from paired import D
from summarize import regression
from score import text_csv
import zipfile

def run():
    cv2.setNumThreads(1)
    meta=inputs()
    check(meta==read(WORK/'inputs.json'),'inputs')
    cfg=ev.load_settings()
    cfg['enhancements']['zero_retraining']['enable_multiscale_confirm']=False
    scenes={}
    for name,case in meta['cases'].items():
        if case['role']!='regression':continue
        with patch.object(ev,'load_settings',return_value=cfg),(WORK/'confirm.log').open('a',encoding='utf8') as log,redirect_stdout(log):
            x=fixed_clip(case,meta['models']['demo']['path'],False,2)
        check(all(t['size']==640 for t in x['trace']),name)
        scenes[name]=x
        save(WORK/'confirm'/f'{name}.json',x)
    row,signs,events=regression('full','demo',scenes)
    print(row)
    save(D/'fixed_scenes.json',dict(summary=row,signs=signs,events=events,driver=sha(__file__)))
    with zipfile.ZipFile(D/'fixed_scenes.zip','w',zipfile.ZIP_DEFLATED) as z:
        for name in scenes:z.write(WORK/'confirm'/f'{name}.json',f'{name}.json')
if __name__=='__main__':run()
