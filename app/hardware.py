from typing import Dict, Optional
import psutil


def detect_hardware() -> Dict:
    gpu_available = False
    gpu_name: Optional[str] = None
    try:
        import torch

        if torch.cuda.is_available():
            gpu_available = True
            try:
                gpu_name = torch.cuda.get_device_name(0)
            except Exception:
                gpu_name = "CUDA GPU"
    except Exception:
        gpu_available = False
        gpu_name = None
    try:
        cpu_cores = psutil.cpu_count(logical=True) or 1
    except Exception:
        cpu_cores = 1
    try:
        ram_gb = int(psutil.virtual_memory().total / (1024**3))
    except Exception:
        ram_gb = 0
    if gpu_available and ram_gb >= 16:
        mode = "high"
        chunk_low, chunk_high = 8, 12
        parallel = True
        context = "full"
    elif (not gpu_available and ram_gb >= 12) or (gpu_available and ram_gb >= 12):
        mode = "medium"
        chunk_low, chunk_high = 4, 6
        parallel = True
        context = "moderate"
    else:
        mode = "low"
        chunk_low, chunk_high = 2, 3
        parallel = False
        context = "light"
    return {
        "gpu": gpu_name or "",
        "cpu_cores": int(cpu_cores),
        "ram_gb": int(ram_gb),
        "mode": mode,
        "chunk_range": (chunk_low, chunk_high),
        "parallel": parallel,
        "context": context,
    }
