# decrypt_submission.py

import sys
from cryptography.fernet import Fernet

from crypto_utils import load_private_key, read_bytes, rsa_oaep_padding, write_bytes


def decrypt_submission(enc_file, key_file, output_csv, private_key_path):

    private_key = load_private_key(private_key_path)

    # Decrypt symmetric key
    symmetric_key = private_key.decrypt(read_bytes(key_file), rsa_oaep_padding())
    fernet = Fernet(symmetric_key)

    # Decrypt data
    decrypted_data = fernet.decrypt(read_bytes(enc_file))
    write_bytes(output_csv, decrypted_data)

    print("✅ Decryption complete:", output_csv)


if __name__ == "__main__":
    decrypt_submission(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4])
