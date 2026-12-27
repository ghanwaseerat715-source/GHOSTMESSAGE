from app.services.integrity import calculate_hash, compare_hashes


def test_hashes():
    assert len(calculate_hash(b"abc", "sha256")) == 64
    assert len(calculate_hash(b"abc", "sha3_256")) == 64


def test_compare():
    assert compare_hashes(b"same", b"same")["identical"] is True
    assert compare_hashes(b"one", b"two")["identical"] is False

def test_audio_quality_identical_pcm_wav():
    from io import BytesIO
    import numpy as np
    import soundfile as sf
    from app.services.integrity import compare_audio_quality

    stream = BytesIO()
    samples = np.zeros((8000, 1), dtype=np.int16)
    sf.write(stream, samples, 8000, format="WAV", subtype="PCM_16")
    result = compare_audio_quality(stream.getvalue(), stream.getvalue())
    assert result["identical_samples"] is True
    assert result["mse"] == 0
    assert result["sample_rate"] == 8000
