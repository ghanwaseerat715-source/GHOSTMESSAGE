from io import BytesIO
import numpy as np
from PIL import Image, UnidentifiedImageError

MAGIC = b"GHSTIMG1"
LENGTH_SIZE = 4
HEADER_SIZE = len(MAGIC) + LENGTH_SIZE


class ImageStegoError(Exception):
    pass


def _load_image(data: bytes) -> Image.Image:
    try:
        image = Image.open(BytesIO(data))
        image.load()
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise ImageStegoError("Unsupported or corrupted image.") from exc
    if image.format not in ("PNG", "BMP"):
        raise ImageStegoError("Only PNG and BMP cover images are supported.")
    return image.convert("RGB")


def image_capacity(image: Image.Image) -> int:
    return max(0, (image.width * image.height * 3 // 8) - HEADER_SIZE)


def embed_message(image_bytes: bytes, payload: bytes) -> bytes:
    image = _load_image(image_bytes)
    capacity = image_capacity(image)
    if len(payload) > capacity:
        raise ImageStegoError(f"Payload too large. Maximum payload is {capacity} bytes.")
    header = MAGIC + len(payload).to_bytes(LENGTH_SIZE, "big")
    bits = np.unpackbits(np.frombuffer(header + payload, dtype=np.uint8))
    array = np.array(image, dtype=np.uint8)
    flat = array.reshape(-1)
    flat[:len(bits)] = (flat[:len(bits)] & 0xFE) | bits
    output = BytesIO()
    Image.fromarray(array).save(output, format="PNG")
    return output.getvalue()


def extract_message(image_bytes: bytes) -> bytes:
    image = _load_image(image_bytes)
    flat = np.array(image, dtype=np.uint8).reshape(-1)

    def read_bytes(bit_offset: int, count: int) -> bytes:
        bits = flat[bit_offset:bit_offset + count * 8] & 1
        if len(bits) != count * 8:
            raise ImageStegoError("Hidden payload is incomplete.")
        return np.packbits(bits).tobytes()

    if read_bytes(0, len(MAGIC)) != MAGIC:
        raise ImageStegoError("No hidden GhostMessage payload found.")
    length = int.from_bytes(read_bytes(len(MAGIC) * 8, LENGTH_SIZE), "big")
    if length > image_capacity(image):
        raise ImageStegoError("Corrupted payload length.")
    return read_bytes(HEADER_SIZE * 8, length)