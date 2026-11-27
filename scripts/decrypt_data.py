#!/usr/bin/env python3
"""data/stocks.enc.json(암호문)을 평문 JSON으로 풀어 파일에 씁니다.

  MY_STOCKS_PIN=**** python3 scripts/decrypt_data.py --out /workspace/tmp/stocks.json

평문은 민감하므로 저장소 안에는 쓰지 않습니다(필요하면 --force).
풀어서 고친 뒤에는 encrypt_data.py로 다시 암호화해 주세요.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import crypto  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent


def main() -> int:
    ap = argparse.ArgumentParser(description="주식 기록 암호문을 풉니다.")
    ap.add_argument("--in", dest="src", default=str(ROOT / "data" / "stocks.enc.json"))
    ap.add_argument("--out", dest="out", required=True, help="평문을 쓸 경로 (저장소 밖 권장)")
    ap.add_argument("--force", action="store_true", help="저장소 안에 쓸 때")
    args = ap.parse_args()

    src = pathlib.Path(args.src).resolve()
    out = pathlib.Path(args.out).resolve()
    try:
        out.relative_to(ROOT)
        inside = True
    except ValueError:
        inside = False
    if inside and not args.force:
        print("저장소 안에는 평문을 쓰지 않아요. 저장소 밖 경로를 쓰거나 --force를 붙여 주세요.", file=sys.stderr)
        return 1

    try:
        envelope = json.loads(src.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"암호문을 읽지 못했어요: {exc}", file=sys.stderr)
        return 1

    password = crypto.read_password()
    try:
        payload = crypto.decrypt_envelope(envelope, password)
    except Exception:
        print("비밀번호가 맞지 않거나 파일이 손상됐어요.", file=sys.stderr)
        return 1

    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    try:
        out.chmod(0o600)
    except OSError:
        pass
    print("풀었어요 →", out)
    print("·", crypto.summary(payload))
    print("· 다 쓰면 지워 주세요: rm", out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
