#!/usr/bin/env python3
"""평문 JSON을 data/stocks.enc.json(암호문)으로 만듭니다.

사용 예:
  MY_STOCKS_PIN=**** python3 scripts/encrypt_data.py --in scripts/initial_data.json
  MY_STOCKS_PIN=**** python3 scripts/encrypt_data.py --in tmp/stocks.json --out data/stocks.enc.json

비밀번호가 없으면 입력을 받습니다. 비밀번호는 어디에도 저장하지 않습니다.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import crypto  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
DEFAULT_OUT = ROOT / "data" / "stocks.enc.json"


def main() -> int:
    ap = argparse.ArgumentParser(description="주식 기록 데이터를 암호화합니다.")
    ap.add_argument("--in", dest="src", default=str(ROOT / "scripts" / "initial_data.json"),
                    help="평문 JSON 경로 (기본: scripts/initial_data.json)")
    ap.add_argument("--out", dest="out", default=str(DEFAULT_OUT),
                    help="암호문 경로 (기본: data/stocks.enc.json)")
    ap.add_argument("--iter", type=int, default=crypto.ITER, help="PBKDF2 반복 횟수")
    ap.add_argument("--salt-from", dest="salt_from", default="",
                    help="기존 암호문 경로 — 그 파일의 salt와 반복 횟수를 그대로 씁니다(기존 데이터를 고칠 때)")
    args = ap.parse_args()

    src = pathlib.Path(args.src)
    out = pathlib.Path(args.out)
    if not src.is_file():
        print(f"평문 파일을 찾지 못했어요: {src}", file=sys.stderr)
        return 1
    try:
        payload = json.loads(src.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        print(f"JSON을 읽지 못했어요: {exc}", file=sys.stderr)
        return 1

    payload = crypto.normalize(payload)
    password = crypto.read_password()
    if len(password) < 4:
        print("비밀번호는 4자리 이상이어야 해요.", file=sys.stderr)
        return 1

    salt = None
    iterations = args.iter
    if args.salt_from:
        try:
            old = json.loads(pathlib.Path(args.salt_from).read_text(encoding="utf-8"))
            salt = crypto.envelope_salt(old)
            iterations = int(old.get("iter") or iterations)
            print("기존 파일의 salt를 그대로 써요:", args.salt_from)
        except (OSError, json.JSONDecodeError, KeyError, ValueError) as exc:
            print(f"기존 암호문을 읽지 못했어요: {exc}", file=sys.stderr)
            return 1

    envelope = crypto.encrypt_payload(payload, password, iterations, salt)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(envelope, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    try:
        out.chmod(0o644)
    except OSError:
        pass

    print("암호화했어요 →", out)
    print("·", crypto.summary(payload))
    print("· PBKDF2-SHA256", envelope["iter"], "회 · AES-GCM 256 · salt", len(crypto.b64d(envelope["salt"])), "bytes")
    print("· 이 파일에는 비밀번호가 들어 있지 않습니다.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
