from io import BytesIO
import numpy as np
import soundfile as sf

MAGIC = b"GHSTAUD1"
LENGTH_SIZE = 4
HEADER_SIZE = len(MAGIC) + LENGTH_SIZE


class AudioStegoError(Exception):
    pass


def _read_wav(data: bytes):
    try:
        info = sf.info(BytesIO(data))
        if info.format != "WAV" or info.subtype != "PCM_16":
            raise AudioStegoError("Only 16-bit PCM WAV audio is supported.")
        samples, sample_rate = sf.read(BytesIO(data), dtype="int16", always_2d=True)
        return samples, sample_rate
    except AudioStegoError:
        raise
    except Exception as exc:
        raise AudioStegoError("Invalid or corrupted WAV audio.") from exc


def audio_capacity(samples: np.ndarray) -> int:
    return max(0, samples.size // 8 - HEADER_SIZE)


def embed_message(audio_bytes: bytes, payload: bytes) -> bytes:
    samples, sample_rate = _read_wav(audio_bytes)
    capacity = audio_capacity(samples)
    if len(payload) > capacity:
        raise AudioStegoError(f"Payload too large. Maximum payload is {capacity} bytes.")
    header = MAGIC + len(payload).to_bytes(LENGTH_SIZE, "big")
    bits = np.unpackbits(np.frombuffer(header + payload, dtype=np.uint8))
    flat = samples.reshape(-1)
    flat[:len(bits)] = (flat[:len(bits)] & np.int16(-2)) | bits.astype(np.int16)
    output = BytesIO()
    sf.write(output, samples, sample_rate, format="WAV", subtype="PCM_16")
    return output.getvalue()


def extract_message(audio_bytes: bytes) -> bytes:
    samples, _ = _read_wav(audio_bytes)
    flat = samples.reshape(-1)

    def read_bytes(bit_offset: int, count: int) -> bytes:
        bits = flat[bit_offset:bit_offset + count * 8] & 1
        if len(bits) != count * 8:
            raise AudioStegoError("Hidden payload is incomplete.")
        return np.packbits(bits.astype(np.uint8)).tobytes()

    if read_bytes(0, len(MAGIC)) != MAGIC:
        raise AudioStegoError("No hidden GhostMessage payload found.")
    length = int.from_bytes(read_bytes(len(MAGIC) * 8, LENGTH_SIZE), "big")
    if length > audio_capacity(samples):
        raise AudioStegoError("Corrupted payload length.")
    return read_bytes(HEADER_SIZE * 8, length)