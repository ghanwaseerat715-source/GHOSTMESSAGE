from io import BytesIO
import pytest
from PIL import Image
from app.steganography.image_stego import embed_message, extract_message, ImageStegoError


def cover():
    stream = BytesIO()
    Image.new("RGB", (300, 300), (100, 120, 140)).save(stream, "PNG")
    return stream.getvalue()


def test_image_round_trip():
    result = embed_message(cover(), b"hidden bytes")
    assert extract_message(result) == b"hidden bytes"


def test_no_payload():
    with pytest.raises(ImageStegoError):
        extract_message(cover())


def test_too_large():
    with pytest.raises(ImageStegoError):
        embed_message(cover(), b"x" * 100000)


def test_bad_file():
    with pytest.raises(ImageStegoError):
        extract_message(b"not image")