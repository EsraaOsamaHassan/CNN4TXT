# encrypt_submission.py

import os
import sys
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import serialization, hashes
from cryptography.hazmat.primitives.asymmetric import padding, rsa


def fail(message):
    print(f"Error: {message}", file=sys.stderr)
    sys.exit(1)


def encrypt_submission(input_csv, output_enc, output_key, public_key_path):

    # Generate symmetric key
    symmetric_key = Fernet.generate_key()
    fernet = Fernet(symmetric_key)

    # Encrypt CSV
    try:
        with open(input_csv, "rb") as f:
            data = f.read()
    except OSError as exc:
        fail(f"could not read submission '{input_csv}': {exc}")

    if not data:
        fail(f"submission '{input_csv}' is empty")

    encrypted_data = fernet.encrypt(data)

    # Load public key
    try:
        with open(public_key_path, "rb") as f:
            public_key = serialization.load_pem_public_key(f.read())
    except OSError as exc:
        fail(f"could not read public key '{public_key_path}': {exc}")
    except ValueError as exc:
        fail(f"'{public_key_path}' is not a valid PEM public key: {exc}")

    if not isinstance(public_key, rsa.RSAPublicKey):
        fail(f"'{public_key_path}' is not an RSA public key")

    # Encrypt symmetric key with RSA
    encrypted_key = public_key.encrypt(
        symmetric_key,
        padding.OAEP(
            mgf=padding.MGF1(algorithm=hashes.SHA256()),
            algorithm=hashes.SHA256(),
            label=None
        )
    )

    # Both outputs are written only once encryption fully succeeded, so a failure
    # never leaves an unusable half of the submission pair behind.
    try:
        with open(output_enc, "wb") as f:
            f.write(encrypted_data)
    except OSError as exc:
        fail(f"could not write '{output_enc}': {exc}")

    try:
        with open(output_key, "wb") as f:
            f.write(encrypted_key)
    except OSError as exc:
        _remove(output_enc)
        fail(f"could not write '{output_key}': {exc}")

    print("✅ Encrypted successfully")
    print(f"Generated: {output_enc}, {output_key}")


def _remove(path):
    try:
        os.remove(path)
    except OSError:
        pass


if __name__ == "__main__":
    if len(sys.argv) != 5:
        print(
            "Usage: python encrypt_submission.py <submission_csv> <output_enc> "
            "<output_key> <public_key_pem>"
        )
        sys.exit(1)

    encrypt_submission(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4])
