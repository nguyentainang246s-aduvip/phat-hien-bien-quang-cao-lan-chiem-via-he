import onnx
import onnxruntime as ort
from pathlib import Path

base = Path('artifacts/experiments/model_comparison/results')
models = ['yolov8n_retrain_960', 'yolo11n_960', 'yolo26n_960', 'yolo12n_960']

print(f"{'Model':<22} | {'File':<25} | {'Input Shape':<18} | {'Output Shape':<18} | {'Opset':<5} | {'Size MB':<7}")
print("-" * 105)

for m in models:
    w_dir = base / m / 'weights'
    if not w_dir.exists():
        continue
    for onnx_file in sorted(w_dir.glob('*.onnx')):
        size_mb = round(onnx_file.stat().st_size / 1e6, 2)
        model_proto = onnx.load(str(onnx_file))
        opset = model_proto.opset_import[0].version if model_proto.opset_import else 'N/A'
        
        sess = ort.InferenceSession(str(onnx_file), providers=['CPUExecutionProvider'])
        inp = sess.get_inputs()[0]
        out = sess.get_outputs()[0]
        
        inp_shape = str(inp.shape)
        out_shape = str(out.shape)
        
        print(f"{m:<22} | {onnx_file.name:<25} | {inp_shape:<18} | {out_shape:<18} | {opset:<5} | {size_mb:<7}")
