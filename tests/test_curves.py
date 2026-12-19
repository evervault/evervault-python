import base64
import struct
import unittest

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from parameterized import parameterized

from evervault.crypto.client import Client
from evervault.errors.evervault_errors import EvervaultError

# The DER encoding of a SubjectPublicKeyInfo with explicit curve parameters, up to the public key bytes, from
# `openssl ec -pubout -param_enc explicit -outform DER`. These tests decrypt with these prefixes, not with the SDK's
# encoders, so that they check the SDK's KDF input against OpenSSL.
EXPLICIT_SPKI_PREFIXES = {
    "SECP256R1": bytes.fromhex(
        "3082014b3082010306072a8648ce3d02013081f7020101302c06072a8648ce3d0101022100ffffff"
        "ff00000001000000000000000000000000ffffffffffffffffffffffff305b0420ffffffff000000"
        "01000000000000000000000000fffffffffffffffffffffffc04205ac635d8aa3a93e7b3ebbd5576"
        "9886bc651d06b0cc53b0f63bce3c3e27d2604b031500c49d360886e704936a6678e1139d26b7819f"
        "7e900441046b17d1f2e12c4247f8bce6e563a440f277037d812deb33a0f4a13945d898c2964fe342"
        "e2fe1a7f9b8ee7eb4a7c0f9e162bce33576b315ececbb6406837bf51f5022100ffffffff00000000"
        "ffffffffffffffffbce6faada7179e84f3b9cac2fc632551020101034200"
    ),
    "SECP384R1": bytes.fromhex(
        "308201cc3082016406072a8648ce3d020130820157020101303c06072a8648ce3d0101023100ffff"
        "fffffffffffffffffffffffffffffffffffffffffffffffffffffffffffeffffffff000000000000"
        "0000ffffffff307b0430ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff"
        "fffeffffffff0000000000000000fffffffc0430b3312fa7e23ee7e4988e056be3f82d19181d9c6e"
        "fe8141120314088f5013875ac656398d8a2ed19d2a85c8edd3ec2aef031500a335926aa319a27a1d"
        "00896a6773a4827acdac73046104aa87ca22be8b05378eb1c71ef320ad746e1d3b628ba79b9859f7"
        "41e082542a385502f25dbf55296c3a545e3872760ab73617de4a96262c6f5d9e98bf9292dc29f8f4"
        "1dbd289a147ce9da3113b5f0b8c00a60b1ce1d7e819d7a431d7c90ea0e5f023100ffffffffffffff"
        "ffffffffffffffffffffffffffffffffffc7634d81f4372ddf581a0db248b0a77aecec196accc529"
        "73020101036200"
    ),
}
# TODO(P-384): "TODOP384", 2 and 0x04 are placeholders. Keep them the same as in evervault/crypto/version.py.
VERSIONS = {"SECP256R1": "QkTC", "SECP384R1": "TODOP384"}
AAD_VERSION_NUMBERS = {"SECP256R1": 1, "SECP384R1": 2}
FILE_VERSION_NUMBERS = {"SECP256R1": 0x03, "SECP384R1": 0x04}
EC_CURVES = {"SECP256R1": ec.SECP256R1, "SECP384R1": ec.SECP384R1}
KEY_FIELDS = {"SECP256R1": "ecdhP256Key", "SECP384R1": "ecdhP384Key"}


class FakeFetch:
    def __init__(self, keys):
        self.keys = keys

    def get(self, path):
        assert path == "cages/key"
        return self.keys


def compressed(key):
    return key.public_key().public_bytes(
        serialization.Encoding.X962, serialization.PublicFormat.CompressedPoint
    )


def b64decode_stripped(value):
    return base64.b64decode(value + "=" * (-len(value) % 4))


def aes_key(curve, app_key, ephemeral_compressed):
    ephemeral = ec.EllipticCurvePublicKey.from_encoded_point(
        EC_CURVES[curve](), ephemeral_compressed
    )
    shared = app_key.exchange(ec.ECDH(), ephemeral)
    uncompressed = ephemeral.public_bytes(
        serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint
    )
    digest = hashes.Hash(hashes.SHA256())
    digest.update(
        shared + b"\x00\x00\x00\x01" + EXPLICIT_SPKI_PREFIXES[curve] + uncompressed
    )
    return digest.finalize()


def decrypt_string(curve, app_key, encrypted):
    """Decrypts a string value (datatype 0) that was encrypted with metadata."""
    parts = encrypted.split(":")
    assert len(parts) == 6 and parts[-1] == "$", encrypted
    assert parts[1] == VERSIONS[curve]
    iv, ephemeral, payload = (b64decode_stripped(part) for part in parts[2:5])
    aad = bytes([AAD_VERSION_NUMBERS[curve]]) + ephemeral + compressed(app_key)
    plaintext = AESGCM(aes_key(curve, app_key, ephemeral)).decrypt(iv, payload, aad)
    (metadata_length,) = struct.unpack("<H", plaintext[:2])
    start = 2 + metadata_length
    return plaintext[start:].decode("utf8")


def decrypt_file(curve, app_key, encrypted):
    assert encrypted[:6] == b"%EVENC"
    assert encrypted[6] == FILE_VERSION_NUMBERS[curve]
    (offset,) = struct.unpack("<H", encrypted[7:9])
    key_length = len(compressed(app_key))
    assert offset == 6 + 1 + 2 + key_length + 12 + 1
    iv_start = 9 + key_length
    ephemeral = encrypted[9:iv_start]
    iv_end = iv_start + 12
    iv = encrypted[iv_start:iv_end]
    ciphertext = encrypted[offset:-4]
    return AESGCM(aes_key(curve, app_key, ephemeral)).decrypt(
        iv, ciphertext, compressed(app_key)
    )


class TestCurves(unittest.TestCase):
    def setUp(self):
        self.app_keys = {
            curve: ec.generate_private_key(ec_curve())
            for curve, ec_curve in EC_CURVES.items()
        }
        self.fetch = FakeFetch(
            {
                KEY_FIELDS[curve]: base64.b64encode(compressed(key)).decode("utf8")
                for curve, key in self.app_keys.items()
            }
        )

    def test_encrypts_with_p384_by_default(self):
        encrypted = Client().encrypt_data(self.fetch, "Big Secret", None)
        assert (
            decrypt_string("SECP384R1", self.app_keys["SECP384R1"], encrypted)
            == "Big Secret"
        )

    @parameterized.expand(
        [("SECP256R1", "role"), ("SECP384R1", "role"), ("SECP384R1", None)]
    )
    def test_encrypts_strings_with_the_curve(self, curve, role):
        encrypted = Client(curve=curve).encrypt_data(self.fetch, "Big Secret", role)
        assert decrypt_string(curve, self.app_keys[curve], encrypted) == "Big Secret"

    @parameterized.expand(EC_CURVES.keys())
    def test_encrypts_files_with_the_curve(self, curve):
        encrypted = Client(curve=curve).encrypt_data(self.fetch, b"\x00\x01\x03", None)
        assert decrypt_file(curve, self.app_keys[curve], encrypted) == b"\x00\x01\x03"

    def test_fails_when_the_app_has_no_key_for_the_curve(self):
        del self.fetch.keys["ecdhP384Key"]
        with self.assertRaisesRegex(EvervaultError, "do not include a SECP384R1 key"):
            Client().encrypt_data(self.fetch, "Big Secret", None)

    def test_rejects_an_unsupported_curve(self):
        with self.assertRaisesRegex(EvervaultError, "not supported"):
            Client(curve="SECP521R1")
