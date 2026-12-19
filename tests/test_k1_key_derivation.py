import base64
import importlib
import struct
import unittest

import requests_mock
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

import evervault
from evervault.crypto.curves.koblitz import KoblitzPublicKey


def b64decode(value):
    return base64.b64decode(value + "=" * (-len(value) % 4))


class TestK1KeyDerivation(unittest.TestCase):
    """The backend decrypts RFVC values (secp256k1, no metadata) with the raw ECDH secret, and S0lS values
    (secp256k1 with metadata) with the KDF output. Both must hold whatever order the values are encrypted in.
    """

    def setUp(self):
        self.app_key = ec.generate_private_key(ec.SECP256K1())
        self.compressed_app_key = self.app_key.public_key().public_bytes(
            serialization.Encoding.X962, serialization.PublicFormat.CompressedPoint
        )
        importlib.reload(evervault)
        evervault.init("testAppUuid", "testing", curve=evervault.Curves.SECP256K1)

    def tearDown(self):
        evervault.ev_client = None

    def decrypt(self, encrypted):
        parts = encrypted.split(":")
        version, iv, ephemeral, ciphertext = parts[1], *map(b64decode, parts[-4:-1])
        ephemeral_key = ec.EllipticCurvePublicKey.from_encoded_point(
            ec.SECP256K1(), ephemeral
        )
        secret = self.app_key.exchange(ec.ECDH(), ephemeral_key)
        if version == "RFVC":
            return AESGCM(secret).decrypt(iv, ciphertext, None).decode()

        self.assertEqual(version, "S0lS")
        uncompressed = ephemeral_key.public_bytes(
            serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint
        )
        digest = hashes.Hash(hashes.SHA256())
        digest.update(
            secret + b"\x00\x00\x00\x01" + KoblitzPublicKey(uncompressed.hex()).encode()
        )
        # The v2 AAD: string data type (0) and AAD version 0, the ephemeral key, then the app key.
        aad = bytes([0]) + ephemeral + self.compressed_app_key
        plaintext = AESGCM(digest.finalize()).decrypt(iv, ciphertext, aad)
        start = 2 + struct.unpack("<H", plaintext[:2])[0]
        return plaintext[start:].decode()

    def encrypt_in_order(self, mock_request, with_role_first):
        mock_request.get(
            "https://api.evervault.com/cages/key",
            json={"ecdhKey": base64.b64encode(self.compressed_app_key).decode()},
        )
        values = [("with role", "a-role"), ("without role", None)]
        if not with_role_first:
            values.reverse()
        for value, role in values:
            self.assertEqual(self.decrypt(evervault.encrypt(value, role)), value)

    @requests_mock.Mocker()
    def test_a_value_with_a_role_after_one_without(self, mock_request):
        self.encrypt_in_order(mock_request, with_role_first=False)

    @requests_mock.Mocker()
    def test_a_value_without_a_role_after_one_with(self, mock_request):
        self.encrypt_in_order(mock_request, with_role_first=True)
