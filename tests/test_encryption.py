import sys
from pathlib import Path

import pytest
from cryptography.hazmat.primitives import serialization

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "encryption"))

from decrypt_submission import decrypt_submission  # noqa: E402
from encrypt_submission import encrypt_submission  # noqa: E402
from generateKeys import generate_keys  # noqa: E402

CSV = b"id,label\nimg_1.JPG,0\nimg_2.JPG,1\n"


def test_generate_keys_writes_usable_pem_pair(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    generate_keys()

    private_key = serialization.load_pem_private_key(
        (tmp_path / "private_key.pem").read_bytes(), password=None
    )
    public_key = serialization.load_pem_public_key((tmp_path / "public_key.pem").read_bytes())
    assert private_key.key_size == 2048
    assert public_key.public_numbers() == private_key.public_key().public_numbers()


def test_encrypt_submission_writes_enc_and_key(tmp_path, rsa_keypair):
    _, public_key_path = rsa_keypair
    csv_path = tmp_path / "submission.csv"
    csv_path.write_bytes(CSV)
    enc_path = tmp_path / "submission.enc"
    key_path = tmp_path / "submission.enc.key"

    encrypt_submission(csv_path, enc_path, key_path, public_key_path)

    assert enc_path.read_bytes() not in (b"", CSV)
    assert len(key_path.read_bytes()) == 256  # RSA-2048 ciphertext


def test_encrypt_then_decrypt_round_trip(tmp_path, rsa_keypair):
    private_key_path, public_key_path = rsa_keypair
    csv_path = tmp_path / "submission.csv"
    csv_path.write_bytes(CSV)
    enc_path = tmp_path / "submission.enc"
    key_path = tmp_path / "submission.enc.key"
    out_path = tmp_path / "decrypted.csv"

    encrypt_submission(csv_path, enc_path, key_path, public_key_path)
    decrypt_submission(enc_path, key_path, out_path, private_key_path)

    assert out_path.read_bytes() == CSV


def test_encrypt_uses_a_fresh_symmetric_key_per_run(tmp_path, rsa_keypair):
    _, public_key_path = rsa_keypair
    csv_path = tmp_path / "submission.csv"
    csv_path.write_bytes(CSV)

    outputs = []
    for i in range(2):
        enc_path = tmp_path / f"s{i}.enc"
        key_path = tmp_path / f"s{i}.enc.key"
        encrypt_submission(csv_path, enc_path, key_path, public_key_path)
        outputs.append((enc_path.read_bytes(), key_path.read_bytes()))

    assert outputs[0][0] != outputs[1][0]
    assert outputs[0][1] != outputs[1][1]


def test_decrypt_rejects_wrong_private_key(tmp_path, rsa_keypair, script_runner):
    _, public_key_path = rsa_keypair
    other_dir = tmp_path / "other"
    other_dir.mkdir()
    script_runner("encryption/generateKeys.py", cwd=other_dir)

    csv_path = tmp_path / "submission.csv"
    csv_path.write_bytes(CSV)
    enc_path = tmp_path / "submission.enc"
    key_path = tmp_path / "submission.enc.key"
    encrypt_submission(csv_path, enc_path, key_path, public_key_path)

    with pytest.raises(ValueError):
        decrypt_submission(
            enc_path, key_path, tmp_path / "out.csv", other_dir / "private_key.pem"
        )


def test_decrypt_rejects_tampered_ciphertext(tmp_path, rsa_keypair):
    private_key_path, public_key_path = rsa_keypair
    csv_path = tmp_path / "submission.csv"
    csv_path.write_bytes(CSV)
    enc_path = tmp_path / "submission.enc"
    key_path = tmp_path / "submission.enc.key"
    encrypt_submission(csv_path, enc_path, key_path, public_key_path)

    tampered = bytearray(enc_path.read_bytes())
    tampered[-1] ^= 0xFF
    enc_path.write_bytes(bytes(tampered))

    from cryptography.fernet import InvalidToken

    with pytest.raises(InvalidToken):
        decrypt_submission(enc_path, key_path, tmp_path / "out.csv", private_key_path)


def test_encryption_scripts_are_runnable_as_cli(tmp_path, rsa_keypair, script_runner):
    private_key_path, public_key_path = rsa_keypair
    csv_path = tmp_path / "submission.csv"
    csv_path.write_bytes(CSV)
    enc_path = tmp_path / "submission.enc"
    key_path = tmp_path / "submission.enc.key"
    out_path = tmp_path / "decrypted.csv"

    assert (
        script_runner(
            "encryption/encrypt_submission.py",
            argv=[csv_path, enc_path, key_path, public_key_path],
        )
        == 0
    )
    assert (
        script_runner(
            "encryption/decrypt_submission.py",
            argv=[enc_path, key_path, out_path, private_key_path],
        )
        == 0
    )
    assert out_path.read_bytes() == CSV


def test_repo_public_key_is_a_valid_2048_bit_rsa_key():
    public_key = serialization.load_pem_public_key(
        (REPO_ROOT / "encryption" / "public_key.pem").read_bytes()
    )
    assert public_key.key_size == 2048
