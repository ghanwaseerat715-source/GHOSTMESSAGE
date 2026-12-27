# Security considerations and threat boundaries

## Cryptography

- Encryption uses the `cryptography` package's AES-GCM and ChaCha20-Poly1305 AEAD implementations.
- Argon2id derives a 256-bit key from the user's password and a fresh random 16-byte salt.
- Each encryption uses a fresh random 12-byte nonce.
- The fixed envelope header is authenticated as AEAD associated data.
- A failed authentication may indicate a wrong password or modified payload; the application does not claim to distinguish these cases.

## Input and API controls

- Uploads are size-limited before processing.
- Secret messages and passwords have configured upper bounds.
- Image dimensions are capped to reduce decompression-bomb risk.
- API POST requests have a per-process in-memory rate limit.
- Responses include basic security headers.
- Uploaded filenames are reduced to a basename before operation metadata is stored.
- No password or plaintext message is written to the operation-history table.

## Steganography limitations

LSB embedding is a concealment technique, not a robust watermark or covert-channel guarantee. Image resizing, recompression, editing, conversion, or lossy audio processing can destroy embedded bits. A carrier file may also statistically reveal the presence of LSB modification.

## Deployment boundary

The application does not implement user authentication, authorization, multi-tenant isolation, or distributed rate limiting. Do not expose it directly to the public internet. A public deployment requires a threat model, HTTPS, authentication, shared rate limiting, hardened reverse-proxy configuration, monitoring, backups, dependency auditing, and security review.
