# src/spyhack/tools/ciphers.py
"""Classical cipher / encoding toolkit with English scoring and auto-detect.

Standard library only. Main entry points:
    auto_solve(text)            -> ranked list of Candidate (tries everything, up to 3 layers deep)
    caesar_bruteforce(text)     -> all 26 shifts, best first
    vigenere_crack(text)        -> (key, plaintext)
    xor_single_byte_crack(data) -> ranked (key, plaintext)

Self-test:  python -m src.spyhack.tools.ciphers
"""
from __future__ import annotations

import base64
import binascii
import math
import re
import string
import urllib.parse
from dataclasses import dataclass, field

# ---------------------------------------------------------------- English scoring
# Relative letter frequencies of English (percent).
ENGLISH_FREQ = {
    "a": 8.17, "b": 1.49, "c": 2.78, "d": 4.25, "e": 12.70, "f": 2.23, "g": 2.02, "h": 6.09,
    "i": 6.97, "j": 0.15, "k": 0.77, "l": 4.03, "m": 2.41, "n": 6.75, "o": 7.51, "p": 1.93,
    "q": 0.10, "r": 5.99, "s": 6.33, "t": 9.06, "u": 2.76, "v": 0.98, "w": 2.36, "x": 0.15,
    "y": 1.97, "z": 0.07,
}
COMMON_WORDS = {
    "the", "and", "to", "of", "a", "in", "is", "it", "you", "that", "he", "was", "for", "on",
    "are", "with", "as", "i", "his", "they", "be", "at", "one", "have", "this", "from", "or",
    "had", "by", "not", "but", "what", "all", "were", "we", "when", "your", "can", "there",
    "an", "which", "their", "if", "will", "each", "about", "how", "up", "out", "them", "then",
    "she", "many", "some", "so", "these", "would", "into", "has", "more", "her", "two", "see",
    "no", "my", "than", "been", "who", "its", "now", "our", "flag", "secret", "agent", "meet",
    "at", "dawn", "attack", "message", "key", "password", "code", "spy", "intelligence",
}
_PRINTABLE = set(string.printable)


def chi_squared(text: str) -> float:
    """Chi-squared distance of letter counts from English. Lower = more English-like."""
    letters = [c for c in text.lower() if c in ENGLISH_FREQ]
    n = len(letters)
    if n == 0:
        return float("inf")
    counts = {c: 0 for c in ENGLISH_FREQ}
    for c in letters:
        counts[c] += 1
    return sum((counts[c] - n * f / 100) ** 2 / (n * f / 100) for c, f in ENGLISH_FREQ.items())


def english_score(text: str) -> float:
    """0..100, higher = more likely readable English. Combines printability, letters, words, freq."""
    if not text:
        return 0.0
    printable = sum(c in _PRINTABLE for c in text) / len(text)
    if printable < 0.85:
        return round(printable * 10, 2)
    letters = sum(c.isalpha() for c in text)
    letter_ratio = letters / len(text)
    words = re.findall(r"[a-z]+", text.lower())
    word_hits = sum(w in COMMON_WORDS for w in words) / max(len(words), 1)
    chi = chi_squared(text) / max(letters, 1)  # normalised, ~0.5–1.5 for English
    freq_score = max(0.0, 1 - min(chi, 4) / 4)
    spaces = text.count(" ") / len(text)
    space_score = 1 - min(abs(spaces - 0.17), 0.17) / 0.17
    score = 30 * freq_score + 35 * word_hits + 15 * letter_ratio + 10 * space_score + 10 * printable
    return round(min(score, 100), 2)


# ---------------------------------------------------------------- substitution ciphers
def _shift_char(c: str, k: int) -> str:
    if "a" <= c <= "z":
        return chr((ord(c) - 97 + k) % 26 + 97)
    if "A" <= c <= "Z":
        return chr((ord(c) - 65 + k) % 26 + 65)
    return c


def caesar(text: str, shift: int) -> str:
    """Encrypt with +shift (decrypt with -shift)."""
    return "".join(_shift_char(c, shift) for c in text)


def rot13(text: str) -> str:
    return caesar(text, 13)


def atbash(text: str) -> str:
    out = []
    for c in text:
        if "a" <= c <= "z":
            out.append(chr(219 - ord(c)))
        elif "A" <= c <= "Z":
            out.append(chr(155 - ord(c)))
        else:
            out.append(c)
    return "".join(out)


def caesar_bruteforce(text: str) -> list[tuple[int, str, float]]:
    """All 26 decryptions as (shift_used_to_encrypt, plaintext, score), best first."""
    results = []
    for k in range(26):
        plain = caesar(text, -k)
        results.append((k, plain, english_score(plain)))
    return sorted(results, key=lambda r: -r[2])


def vigenere(text: str, key: str, decrypt: bool = False) -> str:
    key = [ord(k) - 97 for k in key.lower() if k.isalpha()]
    if not key:
        return text
    out, i = [], 0
    for c in text:
        if c.isalpha():
            k = key[i % len(key)]
            out.append(_shift_char(c, -k if decrypt else k))
            i += 1
        else:
            out.append(c)
    return "".join(out)


def _ioc(letters: str) -> float:
    n = len(letters)
    if n < 2:
        return 0.0
    return sum(letters.count(c) * (letters.count(c) - 1) for c in set(letters)) / (n * (n - 1))


def vigenere_key_lengths(text: str, max_len: int = 20) -> list[tuple[int, float]]:
    """Rank key lengths by average index of coincidence (English ≈ 0.066, random ≈ 0.038)."""
    letters = "".join(c for c in text.lower() if c.isalpha())
    scores = []
    for L in range(1, min(max_len, max(1, len(letters) // 2)) + 1):
        cols = [letters[i::L] for i in range(L)]
        scores.append((L, sum(_ioc(c) for c in cols) / L))
    # Prefer the shortest length that is close to the best (multiples of the true length also score high).
    best = max(s for _, s in scores) if scores else 0
    return sorted(scores, key=lambda x: (-(x[1] >= best * 0.9), x[0]))


def vigenere_crack(text: str, max_len: int = 20) -> tuple[str, str]:
    """Guess key via index of coincidence + per-column chi-squared. Needs ~100+ letters to be reliable."""
    letters = "".join(c for c in text.lower() if c.isalpha())
    if not letters:
        return "", text
    best = None
    for L, _ in vigenere_key_lengths(text, max_len)[:4]:
        key = ""
        for i in range(L):
            col = letters[i::L]
            shift = min(range(26), key=lambda k: chi_squared(caesar(col, -k)))
            key += chr(97 + shift)
        # Collapse repeated keys like "keykey" -> "key"
        for p in range(1, len(key) + 1):
            if len(key) % p == 0 and key[:p] * (len(key) // p) == key:
                key = key[:p]
                break
        plain = vigenere(text, key, decrypt=True)
        s = english_score(plain)
        if best is None or s > best[2]:
            best = (key, plain, s)
    return best[0], best[1]


# ---------------------------------------------------------------- XOR
def xor_bytes(data: bytes, key: bytes) -> bytes:
    if not key:
        return data
    return bytes(b ^ key[i % len(key)] for i, b in enumerate(data))


def xor_single_byte_crack(data: bytes, top: int = 5) -> list[tuple[int, str, float]]:
    """Try all 256 single-byte keys. Returns (key, plaintext, score), best first."""
    results = []
    for k in range(256):
        plain = xor_bytes(data, bytes([k])).decode("latin-1")
        results.append((k, plain, english_score(plain)))
    return sorted(results, key=lambda r: -r[2])[:top]


def parse_bytes(text: str) -> bytes:
    """Interpret input as hex if it looks like hex, else base64 if valid, else raw UTF-8."""
    t = re.sub(r"[\s:]|0x", "", text.strip())
    if t and len(t) % 2 == 0 and re.fullmatch(r"[0-9a-fA-F]+", t):
        return bytes.fromhex(t)
    try:
        if re.fullmatch(r"[A-Za-z0-9+/=\s]+", text.strip()) and len(text.strip()) % 4 == 0:
            return base64.b64decode(text.strip(), validate=False)
    except (binascii.Error, ValueError):
        pass
    return text.encode()


# ---------------------------------------------------------------- encodings
MORSE = {
    "A": ".-", "B": "-...", "C": "-.-.", "D": "-..", "E": ".", "F": "..-.", "G": "--.", "H": "....",
    "I": "..", "J": ".---", "K": "-.-", "L": ".-..", "M": "--", "N": "-.", "O": "---", "P": ".--.",
    "Q": "--.-", "R": ".-.", "S": "...", "T": "-", "U": "..-", "V": "...-", "W": ".--", "X": "-..-",
    "Y": "-.--", "Z": "--..", "0": "-----", "1": ".----", "2": "..---", "3": "...--", "4": "....-",
    "5": ".....", "6": "-....", "7": "--...", "8": "---..", "9": "----.", ".": ".-.-.-", ",": "--..--",
    "?": "..--..", "'": ".----.", "!": "-.-.--", "/": "-..-.", "(": "-.--.", ")": "-.--.-", "&": ".-...",
    ":": "---...", ";": "-.-.-.", "=": "-...-", "+": ".-.-.", "-": "-....-", "_": "..--.-", '"': ".-..-.",
    "@": ".--.-.",
}
MORSE_REV = {v: k for k, v in MORSE.items()}


def morse_encode(text: str) -> str:
    return " / ".join(" ".join(MORSE.get(c, "?") for c in w) for w in text.upper().split())


def morse_decode(code: str) -> str:
    code = code.replace("_", "-").replace("·", ".").replace("−", "-").replace("—", "-")
    words = re.split(r"\s*[/|]\s*|\s{3,}|\n", code.strip())
    return " ".join("".join(MORSE_REV.get(sym, "?") for sym in w.split()) for w in words if w)


def _b(s: str) -> bytes:
    return s.strip().encode()


def _txt(b: bytes) -> str:
    try:
        return b.decode("utf-8")
    except UnicodeDecodeError:
        return b.decode("latin-1")


def decode_base64(s: str) -> str:
    t = re.sub(r"\s", "", s)
    t += "=" * (-len(t) % 4)
    if "-" in t or "_" in t:
        return _txt(base64.urlsafe_b64decode(t))
    return _txt(base64.b64decode(t, validate=True))


def decode_base32(s: str) -> str:
    t = re.sub(r"\s", "", s).upper()
    t += "=" * (-len(t) % 8)
    return _txt(base64.b32decode(t))


def decode_base85(s: str) -> str:
    t = s.strip()
    if t.startswith("<~") and t.endswith("~>"):
        return _txt(base64.a85decode(t, adobe=True))
    return _txt(base64.b85decode(t))


def decode_hex(s: str) -> str:
    t = re.sub(r"[\s:,]|0x|\\x", "", s, flags=re.I)
    return _txt(bytes.fromhex(t))


def decode_binary(s: str) -> str:
    bits = re.sub(r"\s", "", s)
    if len(bits) % 8 or not re.fullmatch(r"[01]+", bits):
        raise ValueError("not 8-bit binary")
    return _txt(bytes(int(bits[i:i + 8], 2) for i in range(0, len(bits), 8)))


def decode_decimal(s: str) -> str:
    nums = [int(n) for n in re.findall(r"\d+", s)]
    if not nums or any(n > 255 for n in nums):
        raise ValueError("not byte decimals")
    return _txt(bytes(nums))


def decode_url(s: str) -> str:
    return urllib.parse.unquote_plus(s)


# Each detector: (name, looks_like(text) -> bool, decode(text) -> str)
_DECODERS = [
    ("Morse", lambda s: bool(re.fullmatch(r"[.\-_·−—/|\s]+", s.strip())) and any(c in s for c in ".-"), morse_decode),
    ("Binary", lambda s: bool(re.fullmatch(r"[01\s]+", s.strip())) and len(re.sub(r"\s", "", s)) % 8 == 0, decode_binary),
    ("Hex", lambda s: bool(re.fullmatch(r"(?:0x|\\x)?[0-9a-fA-F\s:,x\\]+", s.strip()))
        and len(re.sub(r"[\s:,]|0x|\\x", "", s, flags=re.I)) % 2 == 0, decode_hex),
    ("Decimal bytes", lambda s: bool(re.fullmatch(r"[\d\s,]+", s.strip())) and len(s.split()) > 2, decode_decimal),
    ("Base32", lambda s: bool(re.fullmatch(r"[A-Z2-7=\s]+", s.strip())) and len(s.strip()) >= 8, decode_base32),
    ("Base64", lambda s: bool(re.fullmatch(r"[A-Za-z0-9+/=_\-\s]+", s.strip())) and len(s.strip()) >= 4, decode_base64),
    ("Base85", lambda s: len(s.strip()) >= 5 and not re.search(r"\s", s.strip()), decode_base85),
    ("URL decode", lambda s: "%" in s, decode_url),
]


@dataclass
class Candidate:
    plaintext: str
    score: float
    steps: list[str] = field(default_factory=list)

    @property
    def recipe(self) -> str:
        return " → ".join(self.steps) if self.steps else "(as is)"


def _one_layer(text: str) -> list[tuple[str, str]]:
    """All single-step transformations of text: (step_name, output)."""
    outs = []
    for name, looks, dec in _DECODERS:
        try:
            if looks(text):
                out = dec(text)
                if out and out != text:
                    outs.append((name, out))
        except Exception:  # noqa: BLE001 — a failed decoder just means "not this encoding"
            pass
    if any(c.isalpha() for c in text):
        k, plain, _ = caesar_bruteforce(text)[0]
        if k:
            outs.append((f"ROT13" if k == 13 else f"Caesar shift {k}", plain))
        outs.append(("Atbash", atbash(text)))
        letters = sum(c.isalpha() for c in text)
        if letters >= 40:
            key, plain = vigenere_crack(text)
            if len(key) > 1:
                outs.append((f"Vigenère key '{key}'", plain))
    if not all(c in _PRINTABLE for c in text) or re.fullmatch(r"[0-9a-fA-F\s]+", text.strip()):
        data = parse_bytes(text) if re.fullmatch(r"[0-9a-fA-F\s]+", text.strip()) else text.encode("latin-1", "ignore")
        if data:
            k, plain, _ = xor_single_byte_crack(data, top=1)[0]
            outs.append((f"XOR key 0x{k:02x}", plain))
    return outs


def auto_solve(text: str, depth: int = 3, top: int = 10) -> list[Candidate]:
    """CyberChef 'Magic'-style search: try every decoder, up to `depth` layers, rank by English score."""
    text = text.strip()
    seen = {text}
    results = [Candidate(text, english_score(text), [])]
    frontier = [results[0]]
    for _ in range(depth):
        nxt = []
        for cand in frontier:
            for step, out in _one_layer(cand.plaintext):
                if out in seen or not out.strip():
                    continue
                seen.add(out)
                c = Candidate(out, english_score(out), cand.steps + [step])
                results.append(c)
                nxt.append(c)
        # Keep the search small: expand only the most promising outputs.
        frontier = sorted(nxt, key=lambda c: -c.score)[:12]
    # Prefer higher score; break ties with fewer steps.
    results.sort(key=lambda c: (-c.score, len(c.steps)))
    return results[:top]


def entropy(text: str) -> float:
    """Shannon entropy in bits per character (English ≈ 4.0–4.5, random bytes ≈ 8)."""
    if not text:
        return 0.0
    counts = {c: text.count(c) for c in set(text)}
    n = len(text)
    return -sum(v / n * math.log2(v / n) for v in counts.values())


if __name__ == "__main__":
    secret = base64.b64encode(rot13("Meet the agent at dawn by the old bridge").encode()).decode()
    print("input:", secret)
    best = auto_solve(secret)[0]
    print(f"best: {best.plaintext!r}  score={best.score}  recipe={best.recipe}")
    # expected: 'Meet the agent at dawn by the old bridge'  recipe=Base64 → ROT13
