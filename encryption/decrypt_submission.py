# decrypt_submission.py

import sys
from cryptography.fernet import Fernet, InvalidToken
from cryptography.hazmat.primitives import serialization, hashes
from cryptography.hazmat.primitives.asymmetric import padding


def fail(message):
    print(f"Error: {message}", file=sys.stderr)
    sys.exit(1)


def read_bytes(path, description):
    try:
        with open(path, "rb") as f:
            return f.read()
    except OSError as exc:
        fail(f"could not read {description} '{path}': {exc}")


def decrypt_submission(enc_file, key_file, output_csv, private_key_path):

    # Load private key
    private_key_data = read_bytes(private_key_path, "private key")
    try:
        private_key = serialization.load_pem_private_key(
            private_key_data,
            password=None
        )
    except (ValueError, TypeError) as exc:
        fail(f"'{private_key_path}' is not a usable PEM private key: {exc}")

    # Load encrypted symmetric key
    encrypted_key = read_bytes(key_file, "encrypted key")

    # Decrypt symmetric key
    try:
        symmetric_key = private_key.decrypt(
            encrypted_key,
            padding.OAEP(
                mgf=padding.MGF1(algorithm=hashes.SHA256()),
                algorithm=hashes.SHA256(),
                label=None
            )
        )
    except ValueError as exc:
        fail(
            f"could not decrypt the symmetric key in '{key_file}'; it was probably "
            f"encrypted with a different public key ({exc})"
        )

    try:
        fernet = Fernet(symmetric_key)
    except (ValueError, TypeError) as exc:
        fail(f"the key recovered from '{key_file}' is not a valid Fernet key: {exc}")

    # Decrypt data
    encrypted_data = read_bytes(enc_file, "encrypted submission")

    try:
        decrypted_data = fernet.decrypt(encrypted_data)
    except InvalidToken:
        fail(
            f"could not decrypt '{enc_file}'; the file is corrupt or does not match "
            f"'{key_file}'"
        )

    try:
        with open(output_csv, "wb") as f:
            f.write(decrypted_data)
    except OSError as exc:
        fail(f"could not write '{output_csv}': {exc}")

    print("✅ Decryption complete:", output_csv)


if __name__ == "__main__":
    if len(sys.argv) != 5:
        print(
            "Usage: python decrypt_submission.py <enc_file> <key_file> <output_csv> "
            "<private_key_pem>"
        )
        sys.exit(1)

    decrypt_submission(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4])
