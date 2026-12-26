"""Independent second CPU pass with the same input pins and fresh trackers."""
from measure50 import WORK, check_inputs, run, read, verify, save, pin, write, torch, cv2, check

def main():
    gt = check_inputs()
    verify(read(WORK/'new/hashes.json'))
    out = WORK/'repeat'
    out.mkdir()
    cv2.setNumThreads(1)
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    data = []
    for key, src in gt['video_sources'].items():
        row = run(key, src['path'], src['roi_path'], src['total_frames'], out)
        first, second = [read(WORK/sub/(key+'.json')) for sub in ('new', 'repeat')]
        row['same_alerts'] = first['diag']['alerts'] == second['diag']['alerts']
        for field in ('tracks','inference_times','configuration'):
            row['same_'+field] = first['result'][field] == second['result'][field]
        data.append(row)
        print(row,flush=True)
    check_inputs()
    save(out/'runs.csv', data)
    write(out/'hashes.json', pin(out.glob('*.json')))
    check(all(v for row in data for k,v in row.items() if k.startswith('same_')), 'repeat discrepancy')

if __name__=='__main__':
    main()
