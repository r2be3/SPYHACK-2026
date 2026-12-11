# pages/2_Cipher_Solver.py — opens from the sidebar of:  streamlit run app.py
"""Classical cipher & encoding solver with auto-detect (CyberChef 'Magic'-style)."""
import base64
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402

from src.spyhack.tools import ciphers as c  # noqa: E402

st.set_page_config(page_title="Cipher Solver", page_icon="🔐", layout="wide")
st.title("🔐 Cipher & Encoding Solver")
st.caption("Auto-detects Base64/32/85, hex, binary, decimal, Morse, URL-encoding, Caesar/ROT13, "
           "Atbash, Vigenère and single-byte XOR — including layered encodings — and ranks results "
           "by how English they look.")

EXAMPLES = {  # all synthetic
    "Base64 → ROT13 (layered)": base64.b64encode(c.rot13("Meet the agent at dawn by the old bridge").encode()).decode(),
    "Morse": c.morse_encode("THE DROP IS AT NOON"),
    "Caesar shift 5": c.caesar("The package is under the third bench in the park", 5),
    "Vigenère (key: spy)": c.vigenere("The intelligence officer met the source near the station at midnight "
                                      "and passed the message about the shipment arriving on the northern "
                                      "coast before the end of the week", "spy"),
    "XOR 0x42 (hex)": c.xor_bytes(b"flag{xor_is_not_encryption}", b"\x42").hex(),
}

tab_auto, tab_manual = st.tabs(["✨ Auto-solve", "🛠️ Manual tools"])

with tab_auto:
    ex = st.selectbox("Try a synthetic example", ["(none)"] + list(EXAMPLES))
    if ex != "(none)":
        st.session_state["cipher_text"] = EXAMPLES[ex]
    text = st.text_area("Ciphertext / encoded text", key="cipher_text", height=140)
    depth = st.slider("Max layers to unwrap", 1, 4, 3)
    if text.strip():
        results = c.auto_solve(text, depth=depth)
        best = results[0]
        st.success(f"**Best guess** (score {best.score}/100) — recipe: `{best.recipe}`")
        st.code(best.plaintext, language=None)
        st.dataframe(pd.DataFrame([{"score": r.score, "recipe": r.recipe, "output": r.plaintext[:200]}
                                   for r in results]), width="stretch", hide_index=True)
        st.caption(f"Input entropy: {c.entropy(text):.2f} bits/char (English ≈ 4.0–4.5; random ≈ 6–8). "
                   "Scores are heuristics — always sanity-check the output.")

with tab_manual:
    tool = st.selectbox("Tool", ["Caesar brute force", "Vigenère", "XOR", "Morse", "Encode / decode"])
    mtext = st.text_area("Input", key="manual_text", height=120)
    if tool == "Caesar brute force" and mtext:
        st.dataframe(pd.DataFrame(c.caesar_bruteforce(mtext), columns=["shift", "plaintext", "score"]),
                     width="stretch", hide_index=True)
    elif tool == "Vigenère" and mtext:
        key = st.text_input("Key (leave blank to crack automatically)")
        mode = st.radio("Mode", ["Decrypt", "Encrypt"], horizontal=True)
        if key:
            st.code(c.vigenere(mtext, key, decrypt=(mode == "Decrypt")), language=None)
        else:
            k, plain = c.vigenere_crack(mtext)
            st.write(f"Guessed key: **{k}**  · top key lengths (IoC):",
                     c.vigenere_key_lengths(mtext)[:3])
            st.code(plain, language=None)
    elif tool == "XOR" and mtext:
        key = st.text_input("Key as text or hex like 0x42 (blank = brute-force single byte)")
        data = c.parse_bytes(mtext)
        if key:
            kb = bytes.fromhex(key[2:]) if key.lower().startswith("0x") else key.encode()
            out = c.xor_bytes(data, kb)
            st.code(out.decode("latin-1"), language=None)
            st.caption(f"hex: {out.hex()}")
        else:
            st.dataframe(pd.DataFrame([(f"0x{k:02x}", p, s) for k, p, s in c.xor_single_byte_crack(data, 10)],
                                      columns=["key", "plaintext", "score"]), width="stretch", hide_index=True)
    elif tool == "Morse" and mtext:
        is_code = set(mtext.strip()) <= set(".-/ |_\n")
        st.code(c.morse_decode(mtext) if is_code else c.morse_encode(mtext), language=None)
    elif tool == "Encode / decode" and mtext:
        enc = mtext.encode()
        out = {
            "Base64 encode": base64.b64encode(enc).decode(),
            "Base32 encode": base64.b32encode(enc).decode(),
            "Hex encode": enc.hex(),
            "Binary encode": " ".join(f"{b:08b}" for b in enc),
            "ROT13": c.rot13(mtext),
            "Atbash": c.atbash(mtext),
        }
        for name, fn in [("Base64 decode", c.decode_base64), ("Base32 decode", c.decode_base32),
                         ("Hex decode", c.decode_hex), ("Binary decode", c.decode_binary),
                         ("URL decode", c.decode_url)]:
            try:
                out[name] = fn(mtext)
            except Exception:  # noqa: BLE001
                out[name] = "— not valid —"
        st.dataframe(pd.DataFrame(out.items(), columns=["operation", "result"]), width="stretch", hide_index=True)
