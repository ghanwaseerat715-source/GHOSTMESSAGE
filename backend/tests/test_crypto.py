import pytest
from app.crypto.encryption import encrypt_message, decrypt_message, InvalidPasswordOrTampering, InvalidEnvelope


@pytest.mark.parametrize("algorithm", ["AES-256-GCM", "CHACHA20-POLY1305"])
def test_round_trip(algorithm):
    text = "GhostMessage test"
    blob = encrypt_message(text, "correct horse battery staple", algorithm)
    assert decrypt_message(blob, "correct horse battery staple") == text


def test_wrong_password():
    blob = encrypt_message("secret", "correct horse battery staple")
    with pytest.raises(InvalidPasswordOrTampering):
        decrypt_message(blob, "wrong password")


def test_tampering():
    blob = bytearray(encrypt_message("secret", "correct horse battery staple"))
    blob[-1] ^= 1
    with pytest.raises(InvalidPasswordOrTampering):
        decrypt_message(bytes(blob), "correct horse battery staple")


def test_invalid_envelope():
    with pytest.raises(InvalidEnvelope):
        decrypt_message(b"bad", "correct horse battery staple")


def test_randomized_encryption():
    a = encrypt_message("same", "correct horse battery staple")
    b = encrypt_message("same", "correct horse battery staple")
    assert a != b