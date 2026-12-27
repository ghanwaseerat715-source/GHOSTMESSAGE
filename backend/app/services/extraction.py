from app.crypto.encryption import decrypt_message, InvalidEnvelope, InvalidPasswordOrTampering
from app.steganography.image_stego import extract_message as extract_image, ImageStegoError
from app.steganography.audio_stego import extract_message as extract_audio, AudioStegoError


class ExtractionError(Exception):
    pass


def extract_and_decrypt(file_bytes: bytes, password: str, media_type: str) -> dict:
    try:
        if media_type == "image":
            payload = extract_image(file_bytes)
        elif media_type == "audio":
            payload = extract_audio(file_bytes)
        else:
            raise ExtractionError("Unsupported media type.")
        plaintext = decrypt_message(payload, password)
        return {"success": True, "message": plaintext, "verified": True}
    except (ImageStegoError, AudioStegoError, InvalidEnvelope,
            InvalidPasswordOrTampering) as exc:
        raise ExtractionError(str(exc)) from exc