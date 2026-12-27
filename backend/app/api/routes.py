from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import Response
from sqlalchemy.orm import Session
from sqlalchemy import func
from io import BytesIO
from PIL import Image
import soundfile as sf

from app.config import settings
from app.audit import record_security_event
from app.database import get_db
from app.models import Operation
from app.crypto.encryption import encrypt_message
from app.steganography.image_stego import embed_message as embed_image, image_capacity, ImageStegoError
from app.steganography.audio_stego import embed_message as embed_audio, audio_capacity, AudioStegoError
from app.services.extraction import extract_and_decrypt, ExtractionError
from app.services.integrity import calculate_hash, compare_hashes, calculate_psnr, compare_audio_quality

router = APIRouter(prefix="/api", tags=["GhostMessage"])


async def read_upload(file: UploadFile) -> bytes:
    data = await file.read(settings.max_upload_bytes + 1)
    if not data:
        raise HTTPException(400, "Uploaded file is empty.")
    if len(data) > settings.max_upload_bytes:
        raise HTTPException(413, "Upload exceeds configured size limit.")
    return data


def record(db: Session, op: str, media: str, filename: str, success: bool = True):
    safe_name = (filename or "upload").replace("\\\\", "/").split("/")[-1]
    safe_name = "".join(ch for ch in safe_name if ch.isprintable() and ch not in "\\r\\n")[:255] or "upload"
    db.add(Operation(operation_type=op, media_type=media, filename=safe_name, success=success))
    db.commit()
    record_security_event(op, media, success)


@router.get("/health")
def health():
    return {"status": "online", "application": "GHOSTMESSAGE"}


@router.post("/hide/image")
async def hide_image(file: UploadFile = File(...), message: str = Form(...),
                     password: str = Form(...), algorithm: str = Form("AES-256-GCM"),
                     db: Session = Depends(get_db)):
    try:
        data = await read_upload(file)
        if len(password) < 12:
            raise HTTPException(400, "Use a password of at least 12 characters.")
        encrypted = encrypt_message(message, password, algorithm)
        result = embed_image(data, encrypted)
        record(db, "hide", "image", file.filename or "image")
        return Response(result, media_type="image/png",
                        headers={"Content-Disposition": 'attachment; filename="ghostmessage.png"'})
    except (ValueError, ImageStegoError) as exc:
        record_security_event("hide", "image", False)
        raise HTTPException(400, str(exc)) from exc


@router.post("/hide/audio")
async def hide_audio(file: UploadFile = File(...), message: str = Form(...),
                     password: str = Form(...), algorithm: str = Form("AES-256-GCM"),
                     db: Session = Depends(get_db)):
    try:
        data = await read_upload(file)
        if len(password) < 12:
            raise HTTPException(400, "Use a password of at least 12 characters.")
        encrypted = encrypt_message(message, password, algorithm)
        result = embed_audio(data, encrypted)
        record(db, "hide", "audio", file.filename or "audio")
        return Response(result, media_type="audio/wav",
                        headers={"Content-Disposition": 'attachment; filename="ghostmessage.wav"'})
    except (ValueError, AudioStegoError) as exc:
        record_security_event("hide", "audio", False)
        raise HTTPException(400, str(exc)) from exc


@router.post("/extract/{media_type}")
async def extract(media_type: str, file: UploadFile = File(...), password: str = Form(...),
                  db: Session = Depends(get_db)):
    if media_type not in ("image", "audio"):
        raise HTTPException(400, "Media type must be image or audio.")
    data = await read_upload(file)
    try:
        result = extract_and_decrypt(data, password, media_type)
        record(db, "extract", media_type, file.filename or "unknown", True)
        return result
    except ExtractionError as exc:
        record(db, "extract", media_type, file.filename or "unknown", False)
        raise HTTPException(400, str(exc)) from exc


@router.post("/hash")
async def hash_file(file: UploadFile = File(...), algorithm: str = Form("sha256")):
    data = await read_upload(file)
    try:
        return {"filename": file.filename, "algorithm": algorithm,
                "hash": calculate_hash(data, algorithm), "size_bytes": len(data)}
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc


@router.post("/integrity/compare")
async def integrity_compare(original: UploadFile = File(...), modified: UploadFile = File(...)):
    return compare_hashes(await read_upload(original), await read_upload(modified))


@router.get("/dashboard")
def dashboard(db: Session = Depends(get_db)):
    count = lambda query: query.scalar() or 0
    total = count(db.query(func.count(Operation.id)))
    images = count(db.query(func.count(Operation.id)).filter(Operation.media_type == "image"))
    audio = count(db.query(func.count(Operation.id)).filter(Operation.media_type == "audio"))
    success = count(db.query(func.count(Operation.id)).filter(
        Operation.operation_type == "extract", Operation.success.is_(True)))
    failed = count(db.query(func.count(Operation.id)).filter(
        Operation.operation_type == "extract", Operation.success.is_(False)))
    return {"total_operations": total, "images_processed": images,
            "audio_processed": audio, "successful_extractions": success,
            "failed_extractions": failed}


@router.post("/capacity/image")
async def image_capacity_endpoint(file: UploadFile = File(...)):
    data = await read_upload(file)
    try:
        image = Image.open(BytesIO(data))
        image.load()
        if image.format not in ("PNG", "BMP"):
            raise ValueError("Only PNG and BMP are supported.")
        capacity = image_capacity(image.convert("RGB"))
        return {"width": image.width, "height": image.height, "capacity_bytes": capacity}
    except Exception as exc:
        raise HTTPException(400, str(exc)) from exc


@router.post("/capacity/audio")
async def audio_capacity_endpoint(file: UploadFile = File(...)):
    data = await read_upload(file)
    try:
        info = sf.info(BytesIO(data))
        if info.format != "WAV" or info.subtype != "PCM_16":
            raise ValueError("Only 16-bit PCM WAV is supported.")
        samples, rate = sf.read(BytesIO(data), dtype="int16", always_2d=True)
        return {"sample_rate": rate, "channels": samples.shape[1],
                "capacity_bytes": audio_capacity(samples)}
    except Exception as exc:
        raise HTTPException(400, str(exc)) from exc