# generate_keys.py

import sys

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa


def fail(message):
    print(f"Error: {message}", file=sys.stderr)
    sys.exit(1)


def generate_keys():
    # Generate private key
    private_key = rsa.generate_private_key(
        public_exponent=65537,
        key_size=2048
    )

    # Save private key
    try:
        with open("private_key.pem", "wb") as f:
            f.write(
                private_key.private_bytes(
                    encoding=serialization.Encoding.PEM,
                    format=serialization.PrivateFormat.PKCS8,
                    encryption_algorithm=serialization.NoEncryption()
                )
            )
    except OSError as exc:
        fail(f"could not write private_key.pem: {exc}")

    # Generate public key
    public_key = private_key.public_key()

    # Save public key
    try:
        with open("public_key.pem", "wb") as f:
            f.write(
                public_key.public_bytes(
                    encoding=serialization.Encoding.PEM,
                    format=serialization.PublicFormat.SubjectPublicKeyInfo
                )
            )
    except OSError as exc:
        fail(f"could not write public_key.pem: {exc}")

    print("✅ Keys generated: private_key.pem & public_key.pem")

if __name__ == "__main__":
    generate_keys()
