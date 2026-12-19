---
"evervault-python": major
---

Encrypt with P-384 (`SECP384R1`) by default. Before, the default curve was `SECP256K1`. Values encrypted with P-384 always include metadata, have a different version segment, and have a longer ephemeral key (66 base64 characters, not 44). Encrypted files use file version 4. To keep the earlier output, set the curve: `evervault.init(app_id, api_key, curve=evervault.Curves.SECP256K1)`. Values that you encrypted before still decrypt. `encrypt()` now raises `EvervaultError` when the app's keys do not include a key for the curve.
