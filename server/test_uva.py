import torch
from vllm.utils.platform_utils import is_uva_available
print('UVA available:', is_uva_available())
print('CUDA available:', torch.cuda.is_available())
if torch.cuda.is_available():
    print('Device:', torch.cuda.get_device_name(0))
try:
    t = torch.zeros(10).pin_memory()
    result = torch.ops._C.get_cuda_view_from_cpu_tensor(t)
    print('get_cuda_view works! result device:', result.device)
except Exception as e:
    print('get_cuda_view FAILED:', e)
