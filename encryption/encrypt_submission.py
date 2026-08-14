# encrypt_submission.py

import sys
from cryptography.fernet import Fernet

from crypto_utils import load_public_key, read_bytes, rsa_oaep_padding, write_bytes


def encrypt_submission(input_csv, output_enc, output_key, public_key_path):

    # Generate symmetric key
    symmetric_key = Fernet.generate_key()
    fernet = Fernet(symmetric_key)

    # Encrypt CSV
    encrypted_data = fernet.encrypt(read_bytes(input_csv))
    write_bytes(output_enc, encrypted_data)

    # Encrypt symmetric key with RSA
    public_key = load_public_key(public_key_path)
    encrypted_key = public_key.encrypt(symmetric_key, rsa_oaep_padding())
    write_bytes(output_key, encrypted_key)

    print("✅ Encrypted successfully")
    print(f"Generated: {output_enc}, {output_key}")


if __name__ == "__main__":
    encrypt_submission(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4])
