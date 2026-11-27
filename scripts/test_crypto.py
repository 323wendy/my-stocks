#!/usr/bin/env python3
"""암호화 왕복 시험. 비밀번호를 파일에 쓰지 않고 무작위로 만들어 씁니다.

  python3 scripts/test_crypto.py
"""
from __future__ import annotations

import json
import pathlib
import secrets
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import crypto  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent


class CryptoTests(unittest.TestCase):
    def setUp(self):
        self.password = secrets.token_urlsafe(8)
        self.payload = crypto.normalize(json.loads((ROOT / "scripts" / "sample_data.json").read_text(encoding="utf-8")))

    def test_round_trip(self):
        env = crypto.encrypt_payload(self.payload, self.password, 100_000)
        self.assertEqual(env["kdf"], "PBKDF2-SHA256")
        self.assertEqual(env["alg"], "AES-GCM")
        self.assertEqual(env["iter"], 100_000)
        self.assertEqual(len(crypto.b64d(env["salt"])), 16)
        self.assertEqual(len(crypto.b64d(env["iv"])), 12)
        self.assertEqual(env["count"], 19)
        back = crypto.decrypt_envelope(env, self.password)
        self.assertEqual(back["accounts"], self.payload["accounts"])
        self.assertEqual(len(back["trades"]), 10)
        self.assertEqual(len(back["cashflows"]), 6)
        self.assertEqual(len(back["snapshots"]), 3)
        self.assertEqual(back["snapshots"][-1]["accounts"]["메리츠"]["value"], 204000000)

    def test_wrong_password(self):
        env = crypto.encrypt_payload(self.payload, self.password, 100_000)
        with self.assertRaises(Exception):
            crypto.decrypt_envelope(env, self.password + "x")

    def test_tamper_detected(self):
        env = crypto.encrypt_payload(self.payload, self.password, 100_000)
        raw = bytearray(crypto.b64d(env["data"]))
        raw[0] ^= 1
        import base64

        env["data"] = base64.b64encode(bytes(raw)).decode()
        with self.assertRaises(Exception):
            crypto.decrypt_envelope(env, self.password)

    def test_keep_salt_when_editing(self):
        first = crypto.encrypt_payload(self.payload, self.password, 100_000)
        salt = crypto.envelope_salt(first)
        second = crypto.encrypt_payload(self.payload, self.password, 100_000, salt)
        self.assertEqual(first["salt"], second["salt"])
        self.assertNotEqual(first["iv"], second["iv"])
        self.assertEqual(crypto.decrypt_envelope(first, self.password)["accounts"], self.payload["accounts"])
        self.assertEqual(crypto.decrypt_envelope(second, self.password)["accounts"], self.payload["accounts"])

    def test_unique_salt_and_iv(self):
        a = crypto.encrypt_payload(self.payload, self.password, 100_000)
        b = crypto.encrypt_payload(self.payload, self.password, 100_000)
        self.assertNotEqual(a["salt"], b["salt"])
        self.assertNotEqual(a["iv"], b["iv"])
        self.assertNotEqual(a["data"], b["data"])

    def test_normalize_minimum(self):
        empty = crypto.normalize({})
        self.assertEqual(len(empty["accounts"]), 6)
        self.assertEqual(empty["accounts"][0], "메리츠")
        self.assertEqual(empty["settings"]["usdRate"], 1380)
        self.assertEqual(empty["trades"], [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
