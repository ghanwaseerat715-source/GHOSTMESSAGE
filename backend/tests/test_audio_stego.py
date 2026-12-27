from io import BytesIO
import numpy as np
import soundfile as sf
import pytest
from app.steganography.audio_stego import embed_message, extract_message, AudioStegoError


def cover():
    stream = BytesIO()
    samples = np.zeros((44100 * 5, 2), dtype=np.int16)
    sf.write(stream, samples, 44100, format="WAV", subtype="PCM_16")
    return stream.getvalue()


def test_audio_round_trip():
    result = embed_message(cover(), b"hidden audio")
    assert extract_message(result) == b"hidden audio"


def test_no_payload():
    with pytest.raises(AudioStegoError):
        extract_message(cover())


def test_too_large():
    with pytest.raises(AudioStegoError):
        embed_message(cover(), b"x" * 1000000)