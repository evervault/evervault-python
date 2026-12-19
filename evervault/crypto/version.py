EV_VERSION = "DUB"

VERSION = {"SECP256R1": "Tk9D", "SECP256K1": "RFVC"}
# TODO(P-384): "TODOP384" is a placeholder. The backend has not defined the P-384 ciphertext format yet. Replace it,
# and the P-384 entries in AAD_VERSION_NUMBERS and FILE_VERSION_NUMBERS, with the values the backend uses.
VERSION_WITH_METADATA = {
    "SECP256R1": "QkTC",
    "SECP256K1": "S0lS",
    "SECP384R1": "TODOP384",
}
# The low 4 bits of the first byte of the AAD for values encrypted with metadata.
AAD_VERSION_NUMBERS = {"SECP256K1": 0, "SECP256R1": 1, "SECP384R1": 2}
# The version byte of an encrypted file.
FILE_VERSION_NUMBERS = {"SECP256K1": 0x02, "SECP256R1": 0x03, "SECP384R1": 0x04}
