from pathlib import Path
import typer
from app.crypto.encryption import encrypt_message, decrypt_message
from app.steganography.image_stego import embed_message as embed_image, extract_message as extract_image
from app.steganography.audio_stego import embed_message as embed_audio, extract_message as extract_audio
from app.services.integrity import calculate_hash

app = typer.Typer(help="GHOSTMESSAGE secure steganography CLI")


@app.command("hide-image")
def hide_image(input: Path, output: Path, message: str, password: str,
               algorithm: str = "AES-256-GCM"):
    payload = encrypt_message(message, password, algorithm)
    output.write_bytes(embed_image(input.read_bytes(), payload))
    typer.echo(f"Stego image written to {output}")


@app.command("extract-image")
def extract_image_cmd(input: Path, password: str):
    typer.echo(decrypt_message(extract_image(input.read_bytes()), password))


@app.command("hide-audio")
def hide_audio(input: Path, output: Path, message: str, password: str,
               algorithm: str = "AES-256-GCM"):
    payload = encrypt_message(message, password, algorithm)
    output.write_bytes(embed_audio(input.read_bytes(), payload))
    typer.echo(f"Stego audio written to {output}")


@app.command("extract-audio")
def extract_audio_cmd(input: Path, password: str):
    typer.echo(decrypt_message(extract_audio(input.read_bytes()), password))


@app.command("hash")
def hash_cmd(input: Path, algorithm: str = "sha256"):
    typer.echo(calculate_hash(input.read_bytes(), algorithm))


if __name__ == "__main__":
    app()