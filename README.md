# GHOSTMESSAGE

GHOSTMESSAGE is a local-first educational secure-communication project. It encrypts a text message with authenticated encryption, then embeds the ciphertext envelope in an image or PCM WAV carrier using least-significant-bit (LSB) steganography.

## Features

- AES-256-GCM and ChaCha20-Poly1305 authenticated encryption
- Argon2id password-based key derivation with a fresh random salt per message
- Fresh 96-bit nonce per encryption operation
- Authenticated envelope header (associated authenticated data)
- PNG/BMP image carriers (output is PNG)
- 16-bit PCM WAV audio carriers
- SHA-256 and SHA3-256 file hashing and byte-level integrity comparison
- Image PSNR and PCM WAV sample-quality analysis endpoints\n- Privacy-conscious audit logs that omit filenames, passwords, and plaintext
- FastAPI API, React/TypeScript UI, Typer CLI, SQLite operation metadata
- Request rate limiting (in-memory, per process), security headers, upload/message/password limits
- Alembic migration baseline and automated unit/API tests

## Requirements

- Python 3.12+
- Node.js 20+

## Backend (PowerShell)

```powershell
cd backend
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
$env:PYTHONPATH = "."
alembic upgrade head
python run.py
```

API docs: http://127.0.0.1:8000/docs

For an existing local database created by an earlier version, the initial migration detects the existing `operations` table and records the migration without recreating it.

## Frontend (second terminal)

```powershell
cd frontend
npm install
npm run dev
```

Frontend: http://localhost:5173

Production build:

```powershell
npm run build
```

## CLI

Run from `backend` with its virtual environment active:

```powershell
python -m ghostmessage_cli hide-image --input cover.png --output hidden.png --message "Hello" --password "a-long-password"
python -m ghostmessage_cli extract-image --input hidden.png --password "a-long-password"
python -m ghostmessage_cli hide-audio --input cover.wav --output hidden.wav --message "Hello" --password "a-long-password"
python -m ghostmessage_cli extract-audio --input hidden.wav --password "a-long-password"
python -m ghostmessage_cli hash --input hidden.png --algorithm sha256
```

Avoid putting real passwords directly in shell history or command-line arguments. The CLI currently accepts a password argument for convenience; use it only in a trusted local environment.

## Tests

From `backend`:

```powershell
$env:PYTHONPATH = "."
pytest -q
```

## API endpoints

- `GET /api/health`
- `GET /api/dashboard`
- `POST /api/hide/image`
- `POST /api/hide/audio`
- `POST /api/extract/{image|audio}`
- `POST /api/hash`
- `POST /api/integrity/compare`
- `POST /api/integrity/psnr`\n- `POST /api/integrity/audio-quality`
- `POST /api/capacity/image`
- `POST /api/capacity/audio`

## Security limitations

- Passwords are not stored. A fresh Argon2id salt and AEAD nonce are generated per message.
- Authentication failure intentionally does not distinguish an incorrect password from ciphertext tampering.
- LSB steganography conceals data but is not robust: resizing, recompression, editing, metadata transformations, or lossy audio conversion can destroy the payload.
- The rate limiter is in-memory and per process. It is not suitable as a distributed production rate limiter.
- This project has no user authentication or account authorization. Do not expose the development API directly to the public internet.
- Before deployment, add HTTPS/TLS termination, authentication/authorization, a shared rate limiter, hardened reverse-proxy limits, monitoring, backups, dependency scanning, and a threat-model review.
- Do not claim that steganography makes communication undetectable or that this application is production-ready.

## Repository hygiene

Do not commit `.venv`, `node_modules`, `dist`, database files, `.env`, secrets, or generated stego files. `.env.example` is safe to commit.
