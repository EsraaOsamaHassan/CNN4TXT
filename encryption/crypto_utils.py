# crypto_utils.py
# Shared helpers used by encrypt_submission.py and decrypt_submission.py.

from cryptography.hazmat.primitives import serialization, hashes
from cryptography.hazmat.primitives.asymmetric import padding


def read_bytes(path):
    with open(path, "rb") as f:
        return f.read()


def write_bytes(path, data):
    with open(path, "wb") as f:
        f.write(data)


def rsa_oaep_padding():
    return padding.OAEP(
        mgf=padding.MGF1(algorithm=hashes.SHA256()),
        algorithm=hashes.SHA256(),
        label=None
    )


def load_public_key(path):
    return serialization.load_pem_public_key(read_bytes(path))


def load_private_key(path):
    return serialization.load_pem_private_key(read_bytes(path), password=None)
