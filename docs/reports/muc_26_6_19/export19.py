"""Export local offline viewer data. Frames are for display only."""
from run19 import HERE, WORK, SCENES, MODELS, RATES, p, check, read, sha, inputs
import json


def main():
    meta = inputs()
    index = read(WORK/'index.json')
    scenes = {}
    for s in SCENES:
        c = meta['cases'][s]
        frames = {}
        for hz in RATES:
            frames[hz] = {}
            for model in MODELS:
                name = f'{hz}/{model}/{s}.json'
                check(sha(WORK/name)==index[name], name)
                trace = read(WORK/name)['trace']
                frames[hz][model] = [{k:f[k] for k in ['f','t','size','tracks','raw','clahe']} for f in trace]
        scenes[s] = dict(frames=frames, roi=read(c['roi'])['polygons'], video=c['video'])
        directory = WORK/'frames'/s
        directory.mkdir(exist_ok=True,parents=True)
        cap = p.cv2.VideoCapture(c['video'])
        try:
            for i in range(1,c['frames']+1):
                ok, im = cap.read()
                check(ok and im.shape[:2]==(c['height'],c['width']),(s,i))
                if (i-1)%3==0:
                    check(p.cv2.imwrite(str(directory/f'{i}.jpg'), im,[p.cv2.IMWRITE_JPEG_QUALITY,91]), i)
        finally:
            cap.release()
    (WORK/'data.js').write_text('const scenes='+json.dumps(scenes,ensure_ascii=False,allow_nan=False)+';\n',encoding='utf8')
    print('OK',sum(len(v['frames'][8]['demo']) for v in scenes.values()),'shared frames')


if __name__=='__main__':
    main()
