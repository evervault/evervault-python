from evervault.crypto.curves.p256 import P256PublicKey
from evervault.crypto.curves.p384 import P384PublicKey

import unittest
import base64


class TestKeyEncoder(unittest.TestCase):
    def test_encoding_of_p256_public_key(self):
        public_key = P256PublicKey(
            "04b7556ac070c439ba914e6e2f3ba2e582304dc548524ffc8414abc07ab5a843ecb1f1d71d3a620e6a7c08b895a72d62e2250d248a31da2a5d59ba6ecd636726c4"
        )
        der_encoded = base64.b64encode(public_key.encode()).decode("utf-8")
        expected_der = "MIIBSzCCAQMGByqGSM49AgEwgfcCAQEwLAYHKoZIzj0BAQIhAP////8AAAABAAAAAAAAAAAAAAAA////////////////MFsEIP////8AAAABAAAAAAAAAAAAAAAA///////////////8BCBaxjXYqjqT57PrvVV2mIa8ZR0GsMxTsPY7zjw+J9JgSwMVAMSdNgiG5wSTamZ44ROdJreBn36QBEEEaxfR8uEsQkf4vOblY6RA8ncDfYEt6zOg9KE5RdiYwpZP40Li/hp/m47n60p8D54WK84zV2sxXs7LtkBoN79R9QIhAP////8AAAAA//////////+85vqtpxeehPO5ysL8YyVRAgEBA0IABLdVasBwxDm6kU5uLzui5YIwTcVIUk/8hBSrwHq1qEPssfHXHTpiDmp8CLiVpy1i4iUNJIox2ipdWbpuzWNnJsQ="
        assert der_encoded == expected_der

    def test_encoding_of_p384_public_key(self):
        # The expected value is from `openssl ec -pubout -param_enc explicit -outform DER`.
        public_key = P384PublicKey(
            "04d00f309e56e25603e70c9c6821d44b345f0d89eb601727aa9f0aba85c3152e9f13319129705fbff38a8f397db8c2cf702d3b841b22899849c8583dd30c1bc418f1f17ae2f3316e0d006244fa1b50af373f3c0789a88504c0697eeb5b185a3451"
        )
        der_encoded = base64.b64encode(public_key.encode()).decode("utf-8")
        expected_der = "MIIBzDCCAWQGByqGSM49AgEwggFXAgEBMDwGByqGSM49AQECMQD//////////////////////////////////////////v////8AAAAAAAAAAP////8wewQw//////////////////////////////////////////7/////AAAAAAAAAAD////8BDCzMS+n4j7n5JiOBWvj+C0ZGB2cbv6BQRIDFAiPUBOHWsZWOY2KLtGdKoXI7dPsKu8DFQCjNZJqoxmieh0AiWpnc6SCes2scwRhBKqHyiK+iwU3jrHHHvMgrXRuHTtii6ebmFn3QeCCVCo4VQLyXb9VKWw6VF44cnYKtzYX3kqWJixvXZ6Yv5KS3Cn49B29KJoUfOnaMRO18LjACmCxzh1+gZ16Qx18kOoOXwIxAP///////////////////////////////8djTYH0Ny3fWBoNskiwp3rs7BlqzMUpcwIBAQNiAATQDzCeVuJWA+cMnGgh1Es0Xw2J62AXJ6qfCrqFwxUunxMxkSlwX7/zio85fbjCz3AtO4QbIomYSchYPdMMG8QY8fF64vMxbg0AYkT6G1CvNz88B4mohQTAaX7rWxhaNFE="
        assert der_encoded == expected_der
