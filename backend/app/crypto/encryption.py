import os
import struct
from enum import IntEnum

from argon2.low_level import Type, hash_secret_raw
from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM, ChaCha20Poly1305

from app.config import settings

MAGIC = b"GHST"
VERSION = 1
SALT_SIZE = 16
NONCE_SIZE = 12
KEY_SIZE = 32
HEADER = struct.Struct(">4sBB16s12sI")
MAX_CIPHERTEXT = 20 * 1024 * 1024


class Algorithm(IntEnum):
    AES_256_GCM = 1
    CHACHA20_POLY1305 = 2


class CryptoError(Exception):
    pass


class InvalidPasswordOrTampering(CryptoError):
    pass


class InvalidEnvelope(CryptoError):
    pass


def derive_key(password: str, salt: bytes) -> bytes:
    if not isinstance(password, str) or not password:
        raise ValueError("Password is required.")
    if len(salt) != SALT_SIZE:
        raise ValueError("Invalid salt.")
    return hash_secret_raw(
        secret=password.encode("utf-8"),
        salt=salt,
        time_cost=settings.argon2_time_cost,
        memory_cost=settings.argon2_memory_cost,
        parallelism=settings.argon2_parallelism,
        hash_len=KEY_SIZE,
        type=Type.ID,
    )


def encrypt_message(plaintext: str, password: str, algorithm: str = "AES-256-GCM") -> bytes:
    if not isinstance(plaintext, str) or not plaintext:
        raise ValueError("Message cannot be empty.")
    algorithms = {
        "AES-256-GCM": Algorithm.AES_256_GCM,
        "CHACHA20-POLY1305": Algorithm.CHACHA20_POLY1305,
    }
    try:
        algorithm_id = algorithms[algorithm.upper()]
    except (KeyError, AttributeError):
        raise ValueError("Unsupported algorithm. Choose AES-256-GCM or CHACHA20-POLY1305.")

    salt, nonce = os.urandom(SALT_SIZE), os.urandom(NONCE_SIZE)
    key = derive_key(password, salt)
    cipher = AESGCM(key) if algorithm_id == Algorithm.AES_256_GCM else ChaCha20Poly1305(key)
    plaintext_bytes = plaintext.encode("utf-8")
    ciphertext_length = len(plaintext_bytes) + 16
    header = HEADER.pack(MAGIC, VERSION, int(algorithm_id), salt, nonce, ciphertext_length)
    ciphertext = cipher.encrypt(nonce, plaintext_bytes, header)
    return header + ciphertext


def decrypt_message(envelope: bytes, password: str) -> str:
    if len(envelope) < HEADER.size + 16:
        raise InvalidEnvelope("Encrypted payload is incomplete.")
    try:
        magic, version, algorithm_id, salt, nonce, length = HEADER.unpack(envelope[:HEADER.size])
    except struct.error as exc:
        raise InvalidEnvelope("Invalid encrypted payload header.") from exc

    if magic != MAGIC or version != VERSION:
        raise InvalidEnvelope("Unknown GhostMessage envelope or version.")
    if length < 16 or length > MAX_CIPHERTEXT or len(envelope) != HEADER.size + length:
        raise InvalidEnvelope("Invalid encrypted payload length.")
    try:
        algorithm = Algorithm(algorithm_id)
    except ValueError as exc:
        raise InvalidEnvelope("Unsupported encryption algorithm.") from exc

    key = derive_key(password, salt)
    cipher = AESGCM(key) if algorithm == Algorithm.AES_256_GCM else ChaCha20Poly1305(key)
    try:
        plaintext = cipher.decrypt(nonce, envelope[HEADER.size:], envelope[:HEADER.size])
    except InvalidTag as exc:
        raise InvalidPasswordOrTampering("Incorrect password or payload authentication failed.") from exc
    try:
        return plaintext.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise InvalidEnvelope("Decrypted content is not valid UTF-8.") from exc