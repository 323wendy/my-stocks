#!/usr/bin/env python3
"""암호문이 정상인지 확인하고 요약만 출력합니다. (금액은 찍지 않습니다)

  MY_STOCKS_PIN=**** python3 scripts/verify_data.py
"""
from __future__ import annotations

import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import crypto  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent


def main() -> int:
    path = ROOT / "data" / "stocks.enc.json"
    if not path.is_file():
        print("암호문이 없어요:", path, file=sys.stderr)
        return 1
    envelope = json.loads(path.read_text(encoding="utf-8"))
    for key in ("v", "alg", "kdf", "iter", "salt", "iv", "data", "updatedAt"):
        if key not in envelope:
            print("형식이 빠졌어요:", key, file=sys.stderr)
            return 1
    try:
        payload = crypto.decrypt_envelope(envelope, crypto.read_password())
    except Exception:
        print("비밀번호가 맞지 않거나 파일이 손상됐어요.", file=sys.stderr)
        return 1

    snapshots = payload.get("snapshots") or []
    months = [s.get("month") for s in snapshots if s.get("month")]
    print("정상이에요.")
    print("·", crypto.summary(payload))
    print("· 스냅샷 범위:", (months[0] + " ~ " + months[-1]) if months else "없음")
    print("· 계좌:", ", ".join(payload.get("accounts") or []))
    print("· 갱신:", envelope.get("updatedAt"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
