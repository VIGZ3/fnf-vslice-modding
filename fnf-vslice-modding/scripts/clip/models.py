"""Downloads ONNX models from Hugging Face once and opens them with onnxruntime (no torch needed)."""
import os, subprocess, onnxruntime as ort
D = os.path.expanduser(os.environ.get('CLIP_MODELS', '~/.cache/fnf-clip-models')); W = 'onnx-community/whisper-small_timestamped/resolve/main/'
URL = {'ormbg.onnx': 'onnx-community/ormbg-ONNX/resolve/main/onnx/model.onnx', 'modnet.onnx': 'Xenova/modnet/resolve/main/onnx/model.onnx', 'enc.onnx': W + 'onnx/encoder_model.onnx', 'dec.onnx': W + 'onnx/decoder_model.onnx', 'tok.json': W + 'tokenizer.json', 'gen.json': W + 'generation_config.json'}
def path(n):
    p = f'{D}/{n}'; os.makedirs(D, exist_ok=True)
    if not os.path.exists(p): print('downloading', n, flush=True); subprocess.run(['curl', '-sSfL', '-o', p + '.part', 'https://huggingface.co/' + URL[n]], check=True); os.rename(p + '.part', p)
    return p
def session(n): o = ort.SessionOptions(); o.log_severity_level = 3; o.enable_cpu_mem_arena = False; return ort.InferenceSession(path(n), o, providers=['CPUExecutionProvider'])
