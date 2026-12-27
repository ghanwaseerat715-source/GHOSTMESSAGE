import hashlib
import numpy as np
from io import BytesIO
from PIL import Image
import soundfile as sf


def calculate_hash(data: bytes, algorithm: str = "sha256") -> str:
    choices = {"sha256": hashlib.sha256, "sha3_256": hashlib.sha3_256}
    if algorithm.lower() not in choices:
        raise ValueError("Algorithm must be sha256 or sha3_256.")
    return choices[algorithm.lower()](data).hexdigest()


def compare_hashes(original: bytes, modified: bytes) -> dict:
    return {
        "original_sha256": calculate_hash(original),
        "modified_sha256": calculate_hash(modified),
        "identical": calculate_hash(original) == calculate_hash(modified),
        "original_size": len(original),
        "modified_size": len(modified),
        "size_difference": len(modified) - len(original),
    }


def calculate_psnr(original_bytes: bytes, modified_bytes: bytes) -> float:
    original = np.asarray(Image.open(BytesIO(original_bytes)).convert("RGB"), dtype=np.float64)
    modified = np.asarray(Image.open(BytesIO(modified_bytes)).convert("RGB"), dtype=np.float64)
    if original.shape != modified.shape:
        raise ValueError("Image dimensions do not match.")
    mse = float(np.mean((original - modified) ** 2))
    return float("inf") if mse == 0 else float(10 * np.log10((255 ** 2) / mse))

def compare_audio_quality(original_bytes: bytes, modified_bytes: bytes) -> dict:
    try:
        original_info = sf.info(BytesIO(original_bytes))
        modified_info = sf.info(BytesIO(modified_bytes))
        if (original_info.format != "WAV" or modified_info.format != "WAV"
                or original_info.subtype != "PCM_16" or modified_info.subtype != "PCM_16"):
            raise ValueError("Both files must be 16-bit PCM WAV.")
        original, original_rate = sf.read(BytesIO(original_bytes), dtype="float64", always_2d=True)
        modified, modified_rate = sf.read(BytesIO(modified_bytes), dtype="float64", always_2d=True)
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError("Invalid or corrupted WAV audio.") from exc

    if original_rate != modified_rate or original.shape != modified.shape:
        raise ValueError("Audio sample rates, channel counts, and durations must match.")
    noise = original - modified
    mse = float(np.mean(noise ** 2)) if noise.size else 0.0
    signal_power = float(np.mean(original ** 2)) if original.size else 0.0
    snr_db = None if mse == 0 else (float("inf") if signal_power == 0 else float(10 * np.log10(signal_power / mse)))
    return {
        "identical_samples": bool(np.array_equal(original, modified)),
        "mse": mse,
        "snr_db": snr_db if snr_db is None or np.isfinite(snr_db) else None,
        "sample_rate": int(original_rate),
        "channels": int(original.shape[1]),
        "duration_seconds": float(original.shape[0] / original_rate),
    }
