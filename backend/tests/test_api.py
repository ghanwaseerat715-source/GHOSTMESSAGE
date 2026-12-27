from fastapi.testclient import TestClient

from app.main import app


def test_health_endpoint_and_security_headers():
    with TestClient(app) as client:
        response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "online"
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"


def test_hash_endpoint_sha256():
    with TestClient(app) as client:
        response = client.post(
            "/api/hash",
            files={"file": ("sample.bin", b"abc", "application/octet-stream")},
            data={"algorithm": "sha256"},
        )
    assert response.status_code == 200
    assert response.json()["hash"] == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"


def test_hash_endpoint_rejects_unknown_algorithm():
    with TestClient(app) as client:
        response = client.post(
            "/api/hash",
            files={"file": ("sample.bin", b"abc", "application/octet-stream")},
            data={"algorithm": "md5"},
        )
    assert response.status_code == 400


def test_upload_endpoint_rejects_empty_file():
    with TestClient(app) as client:
        response = client.post(
            "/api/hash",
            files={"file": ("empty.bin", b"", "application/octet-stream")},
            data={"algorithm": "sha256"},
        )
    assert response.status_code == 400


def test_image_hide_extract_round_trip():
    from io import BytesIO
    from PIL import Image

    image_buffer = BytesIO()
    Image.new("RGB", (300, 300), (30, 60, 90)).save(image_buffer, format="PNG")
    cover_bytes = image_buffer.getvalue()
    password = "CorrectHorseBattery2026!"

    with TestClient(app) as client:
        hidden = client.post(
            "/api/hide/image",
            files={"file": ("cover.png", cover_bytes, "image/png")},
            data={"message": "API integration test", "password": password,
                  "algorithm": "AES-256-GCM"},
        )
        assert hidden.status_code == 200
        extracted = client.post(
            "/api/extract/image",
            files={"file": ("hidden.png", hidden.content, "image/png")},
            data={"password": password},
        )
    assert extracted.status_code == 200
    assert extracted.json()["message"] == "API integration test"
    assert extracted.json()["verified"] is True


def test_hide_endpoint_rejects_short_password():
    from io import BytesIO
    from PIL import Image

    image_buffer = BytesIO()
    Image.new("RGB", (300, 300), (30, 60, 90)).save(image_buffer, format="PNG")
    with TestClient(app) as client:
        response = client.post(
            "/api/hide/image",
            files={"file": ("cover.png", image_buffer.getvalue(), "image/png")},
            data={"message": "secret", "password": "short", "algorithm": "AES-256-GCM"},
        )
    assert response.status_code == 400
