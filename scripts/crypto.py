#!/usr/bin/env python3
"""나만의 주식 기록 — 암호화 도우미 (웹앱 crypto.js와 같은 방식)

비밀번호 → PBKDF2-SHA256(310,000회) → AES-GCM 256
저장 형식(data/stocks.enc.json):
  { v, app, alg, kdf, iter, salt, iv, data, count, updatedAt }

비밀번호는 파일에 적지 않습니다. 환경변수 MY_STOCKS_PIN 또는 입력으로만 받습니다.
"""
from __future__ import annotations

import base64
import json
import os
import sys
from datetime import datetime, timezone

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

APP = "나만의 주식 기록"
ITER = 310_000
ITER_MIN = 100_000
ACCOUNTS = ["메리츠", "키움", "삼성", "ISA", "IRP", "연금저축"]
DEFAULT_FX = 1380


def b64e(raw: bytes) -> str:
    return base64.b64encode(raw).decode("ascii")


def b64d(text: str) -> bytes:
    return base64.b64decode(text)


def derive_key(password: str, salt: bytes, iterations: int = ITER) -> bytes:
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=max(ITER_MIN, int(iterations)),
    )
    return kdf.derive(password.encode("utf-8"))


def _count(payload: dict) -> int:
    return sum(len(payload.get(k) or []) for k in ("trades", "cashflows", "exchanges", "dividends", "snapshots"))


def encrypt_payload(payload: dict, password: str, iterations: int = ITER, salt: bytes | None = None) -> dict:
    """평문 dict → 저장소에 올릴 봉투 dict.

    salt를 넘기면 그 salt를 그대로 씁니다(기존 파일을 고칠 때).
    다른 기기가 이미 열어 둔 열쇠가 그대로 맞으려면 salt를 유지해야 해요.
    """
    salt = salt if salt else os.urandom(16)
    iv = os.urandom(12)
    key = derive_key(password, salt, iterations)
    body = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    ciphertext = AESGCM(key).encrypt(iv, body, None)
    return {
        "v": 1,
        "app": APP,
        "alg": "AES-GCM",
        "kdf": "PBKDF2-SHA256",
        "iter": max(ITER_MIN, int(iterations)),
        "salt": b64e(salt),
        "iv": b64e(iv),
        "data": b64e(ciphertext),
        "count": _count(payload),
        "updatedAt": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
    }


def envelope_salt(envelope: dict) -> bytes:
    return b64d(envelope["salt"])


def decrypt_envelope(envelope: dict, password: str) -> dict:
    """저장소의 봉투 dict → 평문 dict. 비밀번호가 틀리면 InvalidTag."""
    if not isinstance(envelope, dict) or not all(k in envelope for k in ("salt", "iv", "data")):
        raise ValueError("암호문 형식이 아니에요.")
    key = derive_key(password, b64d(envelope["salt"]), int(envelope.get("iter") or ITER))
    plain = AESGCM(key).decrypt(b64d(envelope["iv"]), b64d(envelope["data"]), None)
    return json.loads(plain.decode("utf-8"))


def normalize(payload: dict) -> dict:
    """웹앱이 읽을 수 있는 최소 모양으로 맞춥니다."""
    if not isinstance(payload, dict):
        raise ValueError("데이터는 JSON 객체여야 해요.")
    if isinstance(payload.get("data"), dict) and not any(
        k in payload for k in ("accounts", "trades", "cashflows", "snapshots")
    ):
        payload = payload["data"]

    accounts = []
    for name in ACCOUNTS + [str(a).strip() for a in (payload.get("accounts") or []) if str(a).strip()]:
        if name and name not in accounts:
            accounts.append(name)

    settings = payload.get("settings") if isinstance(payload.get("settings"), dict) else {}
    try:
        fx = float(settings.get("usdRate") or 0)
    except (TypeError, ValueError):
        fx = 0
    if fx <= 0:
        fx = DEFAULT_FX

    def list_of(key):
        value = payload.get(key)
        return value if isinstance(value, list) else []

    deleted = payload.get("deleted") if isinstance(payload.get("deleted"), dict) else {}
    realized_meta = payload.get("realizedMeta") if isinstance(payload.get("realizedMeta"), dict) else {}
    sectors = payload.get("sectors") if isinstance(payload.get("sectors"), dict) else {}

    def dict_of(key):
        value = payload.get(key)
        return value if isinstance(value, dict) else {}

    return {
        "app": APP,
        "version": 1,
        "updatedAt": payload.get("updatedAt")
        or datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "accounts": accounts,
        "settings": {"usdRate": fx},
        "trades": list_of("trades"),
        "cashflows": list_of("cashflows"),
        "exchanges": list_of("exchanges"),
        "dividends": list_of("dividends"),
        "snapshots": sorted(list_of("snapshots"), key=lambda s: str(s.get("month", ""))),
        "realizedPnl": sorted(list_of("realizedPnl"), key=lambda r: str(r.get("month", ""))),
        "realizedYears": sorted(list_of("realizedYears"), key=lambda y: str(y.get("year", ""))),
        "realizedMeta": realized_meta,
        "sectors": sectors,
        "deleted": {
            "trades": dict_of("deleted").get("trades") if isinstance(dict_of("deleted").get("trades"), dict) else {},
            "cashflows": dict_of("deleted").get("cashflows") if isinstance(dict_of("deleted").get("cashflows"), dict) else {},
            "exchanges": dict_of("deleted").get("exchanges") if isinstance(dict_of("deleted").get("exchanges"), dict) else {},
            "dividends": dict_of("deleted").get("dividends") if isinstance(dict_of("deleted").get("dividends"), dict) else {},
            "snapshots": dict_of("deleted").get("snapshots") if isinstance(dict_of("deleted").get("snapshots"), dict) else {},
            "realizedPnl": dict_of("deleted").get("realizedPnl") if isinstance(dict_of("deleted").get("realizedPnl"), dict) else {},
            "realizedYears": dict_of("deleted").get("realizedYears") if isinstance(dict_of("deleted").get("realizedYears"), dict) else {},
        },
    }


def read_password(env_name: str = "MY_STOCKS_PIN") -> str:
    value = os.environ.get(env_name, "")
    if value:
        return value
    import getpass

    return getpass.getpass("사이트 비밀번호: ")


def summary(payload: dict) -> str:
    return "계좌 {a}개 · 매매 {t}건 · 입출금 {c}건 · 환전 {x}건 · 배당 {d}건 · 스냅샷 {s}개 · 실현손익 {p}개월".format(
        a=len(payload.get("accounts") or []),
        t=len(payload.get("trades") or []),
        c=len(payload.get("cashflows") or []),
        x=len(payload.get("exchanges") or []),
        d=len(payload.get("dividends") or []),
        s=len(payload.get("snapshots") or []),
        p=len(payload.get("realizedPnl") or []),
    )


def main() -> int:  # pragma: no cover - 직접 실행 안내
    print("이 파일은 라이브러리예요. encrypt_data.py / decrypt_data.py / test_crypto.py에서 씁니다.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
