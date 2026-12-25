"""Paired ONNX runs. Execute from repository root with the 26.6.17 environment."""
from pathlib import Path
import sys
from contextlib import redirect_stdout
from importlib.metadata import version
import gc

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
WORK = ROOT/'artifacts/runs/report_26_6_19'
OLD = WORK.parent/'report_26_6_17/D_bd6a53f7067b'
sys.path.insert(0, str(HERE.parent/'muc_26_6_11'))
import paired as p
from paired import read, save, sha, check
import measure

MODELS = ('demo', 'D_26n')
SCENES = [f'S{i:02}' for i in range(1, 8)]
RATES = {8: 2, 2: 11}


def inputs():
    check(Path.cwd() == ROOT and __debug__, 'run from root without -O')
    done = read(OLD/'done.json')
    for name in ['inputs.json', 'demo/S03.json', 'D_26n/S03.json']:
        check(sha(OLD/name) == done[name], name)
    meta = read(OLD/'inputs.json')
    cases = {s: meta['cases'][s] for s in SCENES}
    models = {k: meta['models'][k] for k in MODELS}
    for k, m in models.items():
        check(sha(m['path']) == m['sha'], k)
    check(models['D_26n']['sha'] == read(HERE.parent/'muc_26_6_17_D/training.json')['onnx_sha256'], 'D')
    for s, c in cases.items():
        check(c['role']=='regression' and c['fps']==24 and (c['width'],c['height'])==((1920,1080) if s=='S07' else (1280,720)), s)
        check(sha(c['video'])==c['sha'] and sha(c['roi'])==c['roi_sha'], s)
    for f, h in meta['inputs'].items():
        if f.startswith(('src/', 'configs/', 'docs/reports/muc_13_')):
            check(sha(f)==h, f)
    for k, v in meta['versions'].items():
        check(version(k)==v, k)
    cfg = p.ev.load_settings()
    check(cfg['performance']['frame_skip']==2 and not cfg['enhancements']['roi_crop']['enabled'], 'profile')
    check(meta['settings_sha']==sha('configs/settings.yaml') and meta['driver']==sha(p.__file__), 'driver')
    return dict(cases=cases, models=models, versions=meta['versions'], settings=meta['settings_sha'],
                prior=sha(OLD/'inputs.json'), driver=sha(p.__file__), capture=sha(__file__),
                rules=sha(measure.__file__), tracks=sha('configs/bytetrack_custom.yaml'))


def main():
    p.cv2.setNumThreads(1)
    meta = inputs()
    WORK.mkdir(parents=True, exist_ok=True)
    save(WORK/'inputs.json', meta)
    index = {}
    with (WORK/'engine.log').open('w', encoding='utf8') as log:
        for hz, skip in RATES.items():
            for s, c in meta['cases'].items():
                for k, m in meta['models'].items():
                    with redirect_stdout(log):
                        x = p.clip(c, m['path'], False, skip)
                    name = f'{hz}/{k}/{s}.json'
                    save(WORK/name, x)
                    index[name] = sha(WORK/name)
                    if s == 'S03' and hz == 8:
                        check(read(WORK/name)['trace']==read(OLD/k/'S03.json')['trace'], k)
                    print(name, len(x['trace']), 'steps', sum(a['alert'] for t in x['trace']
                                                            for a in t['tracks']), 'alerts', flush=True)
                    gc.collect()
    check(inputs()==meta, 'changed during run')
    save(WORK/'index.json', index)


if __name__ == '__main__':
    main()
