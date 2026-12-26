"""Independent ImageNet descriptor. No use of trained project weights or network."""
from audit41 import *
import torch
from torchvision.models import mobilenet_v3_small

WEIGHTS=Path.home()/'.cache/torch/hub/checkpoints/mobilenet_v3_small-047dcff4.pth'


def crops(a, targets):
    for key,(x,y,r,b) in targets:
        z=a[y:b,x:r]
        check(z.size>0,key)
        yield key,z


def describe():
    torch.set_num_threads(2)
    check(sha(WEIGHTS).startswith('047dcff4'),WEIGHTS)
    net=mobilenet_v3_small(weights=None)
    net.load_state_dict(torch.load(WEIGHTS,map_location='cpu',weights_only=True))
    model=torch.nn.Sequential(net.features,net.avgpool,torch.nn.Flatten()).eval()
    keys,imgs,encoded=[],[],[]
    mean=torch.tensor([.485,.456,.406])[None,:,None,None]
    std=torch.tensor([.229,.224,.225])[None,:,None,None]

    @torch.inference_mode()
    def flush():
        if not imgs:
            return
        x=torch.tensor(np.stack(imgs),dtype=torch.float32).permute(0,3,1,2)/255
        encoded.append(torch.nn.functional.normalize(model((x-mean)/std)).numpy())
        imgs.clear()

    def add(name,a):
        keys.append(name)
        imgs.append(cv.cvtColor(cv.resize(a,(160,160),interpolation=cv.INTER_AREA),cv.COLOR_BGR2RGB))
        if len(imgs)>=48:
            flush()

    for i,r in enumerate(rows(REPORT/'manifest.csv')):
        a=cv.imread(str(image(r)))
        add(r['file'],a)
        for key,z in crops(a,enumerate(labels(r),1)):
            add(f"{r['file']}:{key}",z)
        if i%500==0:
            print('embedding',i,len(keys),flush=True)
    for scene,c in read(META)['cases'].items():
        cap=cv.VideoCapture(str(ROOT/c['video']))
        for f in range(1,c['frames']+1):
            ok,a=cap.read()
            check(ok,scene)
            if f not in (1,c['frames']//2,c['frames']):
                continue
            for flip in (0,1):
                prefix=f'{scene}:{f}:{flip}'
                add(prefix,cv.flip(a,1) if flip else a)
                for key,z in crops(a,refs(scene,f)):
                    add(prefix+':'+key,cv.flip(z,1) if flip else z)
        cap.release()
    flush()
    np.savez(CACHE/'embeddings.npz',keys=keys,x=np.vstack(encoded),weight=sha(WEIGHTS))
    print('Embedded',len(keys),flush=True)


if __name__=='__main__':
    describe()
