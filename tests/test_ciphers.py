# tests/test_ciphers.py — run with:  python -m pytest -q
import base64

from src.spyhack.tools import ciphers as c

PLAIN = "Meet the agent at dawn by the old bridge"
LONG = ("The intelligence officer met the source near the station at midnight and passed the "
        "message about the shipment arriving on the northern coast before the end of the week")


def test_english_score_ranks_plaintext_high():
    assert c.english_score(PLAIN) > 60
    assert c.english_score(c.caesar(PLAIN, 7)) < c.english_score(PLAIN)


def test_caesar_and_rot13():
    assert c.rot13(c.rot13(PLAIN)) == PLAIN
    k, plain, _ = c.caesar_bruteforce(c.caesar(PLAIN, 7))[0]
    assert (k, plain) == (7, PLAIN)


def test_atbash():
    assert c.atbash("Hello") == "Svool"


def test_vigenere_roundtrip_and_crack():
    enc = c.vigenere(LONG, "spy")
    assert c.vigenere(enc, "spy", decrypt=True) == LONG
    key, plain = c.vigenere_crack(enc)
    assert key == "spy" and plain == LONG


def test_xor_single_byte():
    data = c.xor_bytes(PLAIN.encode(), b"\x5a")
    k, plain, _ = c.xor_single_byte_crack(data)[0]
    assert k == 0x5A and plain == PLAIN
    assert c.xor_bytes(c.xor_bytes(b"abc", b"key"), b"key") == b"abc"


def test_encodings():
    assert c.decode_base64(base64.b64encode(b"flag{x}").decode()) == "flag{x}"
    assert c.decode_base32(base64.b32encode(b"flag").decode()) == "flag"
    assert c.decode_hex("66 6c 61 67") == "flag"
    assert c.decode_binary("01100110 01101100") == "fl"
    assert c.morse_decode(c.morse_encode("SOS HELP")) == "SOS HELP"
    assert c.morse_decode("... --- ...") == "SOS"


def test_auto_solve_layers():
    layered = base64.b64encode(c.rot13(PLAIN).encode()).decode()
    best = c.auto_solve(layered)[0]
    assert best.plaintext == PLAIN and best.steps == ["Base64", "ROT13"]


def test_auto_solve_hex_and_morse_and_xor():
    assert c.auto_solve(PLAIN.encode().hex())[0].plaintext == PLAIN
    assert c.auto_solve(c.morse_encode("meet at dawn"))[0].plaintext == "MEET AT DAWN"
    xored = c.xor_bytes(PLAIN.encode(), b"\x13").hex()
    assert c.auto_solve(xored)[0].plaintext == PLAIN


def test_auto_solve_vigenere():
    best = c.auto_solve(c.vigenere(LONG, "spy"))[0]
    assert best.plaintext == LONG
