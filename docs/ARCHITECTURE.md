# Architecture

1. The React/TypeScript frontend submits a carrier file and form fields to FastAPI.
2. The backend validates file size and form constraints.
3. Argon2id derives a 256-bit key from the password and per-message random salt.
4. AES-256-GCM or ChaCha20-Poly1305 encrypts the UTF-8 message using a fresh 96-bit nonce and authenticates the envelope header as associated data.
5. The binary envelope is embedded into RGB image samples (PNG/BMP input, PNG output) or 16-bit PCM WAV samples using LSB encoding.
6. Extraction reads the envelope and the AEAD implementation authenticates it before plaintext is returned.
7. SQLite stores operation metadata only. Plaintext and passwords are not stored in operation history.

The in-memory rate limiter is process-local and intended only as a basic development safeguard. It must be replaced by shared storage for multi-worker or distributed deployments.
