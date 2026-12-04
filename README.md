# 나만의 주식 기록

내 주식 계좌의 **자본 · 매매 · 입출금**을 한곳에 남기는 개인용 웹앱입니다.
`나만의 기록`(my-library)과 같은 방식으로, 기록은 **비밀번호로 암호화해서** GitHub에 저장합니다.
공개 저장소에 올라가도 계좌·종목·금액은 알아볼 수 없습니다.

- 주소: https://323wendy.github.io/my-stocks/
- 계좌: 메리츠 · 키움 · 삼성 · ISA · IRP · 연금저축 (설정에서 추가 가능)
- 화면: 📊 자산 / 💹 매매·보유 / 💵 입출금 / 📈 실현손익 / 💱 환전 / 💰 배당

## 쓰는 법

1. 사이트를 열면 **비밀번호 잠금 화면**이 먼저 나옵니다. 정해 둔 비밀번호를 넣으면 열립니다.
2. **자산 탭**에서 `+ 스냅샷`을 눌러 그달 말의 자본(계좌별 평가금·현금 또는 총액)을 남깁니다.
   달마다 남기면 총자본과 누적 순입금을 겹친 그래프가 그려집니다.
3. **매매·보유 탭**에서 `+ 매매`로 매수·매도를 남기면 보유 종목과 평균 매수단가가 자동으로 계산됩니다.
4. **입출금 탭**에서 `+ 입출금`으로 그달 넣은 돈(+), 뺀 돈(−)을 남깁니다.
5. **환전 탭**에서 `+ 환전`으로 원화↔달러 환전을 남깁니다. 원화·달러·적용 환율 중 두 칸만 넣으면
   나머지가 자동으로 계산되고, 위에 순 환전 달러·순 투입 원화·평균 환전 환율이 나옵니다.
6. **배당 탭**에서 `+ 배당`으로 받은 배당·분배금을 남깁니다. 세전·세금·세후 중 둘만 넣으면 나머지가
   계산되고, 달러 배당은 적용 환율로 원화를 계산합니다. 배당은 인출하지 않고 예수금으로 들어오므로,
   **누적 순입금에는 넣지 않고** 예수금과 총자본에 더해 보여 줍니다. 위에는 총 누적·올해·이번 달
   세후 배당금이, 아래에는 달마다 배당금 막대와 배당 내역이 나옵니다.
7. 폰과 PC를 함께 쓰려면 `☁️` 버튼에서 GitHub 토큰을 한 번 연결합니다.
8. 탭 위의 **🔄 현재가 새로고침**을 누르면 보유 종목의 최신 시세와 달러 환율을 받아
   평가금액·평가손익·분야별 비중을 현재가 기준으로 다시 계산합니다(조회 시각이 함께 표시됩니다).

기록은 바뀔 때마다 암호화되어 `data/stocks.enc.json`에 저장되고, 토큰을 연결하면 GitHub에도 바로 올라갑니다.

## 파일

```
index.html               화면
styles.css               스타일 (모바일 우선)
core.js                  계산 (보유·평균단가·월별 자본·합계)
crypto.js                잠금 · PBKDF2/AES-GCM
sync.js                  GitHub Contents API 통신
quotes.js                현재가·환율 조회 (네이버·야후 · 공개 CORS 프록시)
app.js                   화면 조작 · 저장
sw.js                    오프라인 캐시
manifest.webmanifest     PWA
icon.svg, icons/         아이콘
data/stocks.enc.json     암호화된 기록 (공개되어도 내용은 안 보임)
scripts/                 데이터 암호화·복호화 도우미 (Python)
```

## 현재가 · 환율 조회

- **한국 종목·ETF**: 네이버 금융 시세(한 번에 여러 종목), 빠진 종목은 종목별 조회
- **미국 종목·ETF**: 야후 파이낸스 차트
- **환율(USD/KRW)**: open.er-api.com → frankfurter → currency-api 순서로 시도
- 네이버와 야후는 브라우저에서 바로 부르면 CORS에 막히므로, 키 없이 GET만 열어 주는
  공개 프록시(`proxy.cors.dev`, `cors.tools`)를 거쳐 부릅니다. 한 곳이 실패하면 다음 곳으로 넘어갑니다.
- 받아 온 시세는 이 기기의 `localStorage`(`my-stocks:quotes`)에만 저장합니다. 암호문 데이터는 건드리지 않습니다.
- 시세를 못 받은 종목과 조회 전 상태에서는 매수금액 기준으로 계산하고, 화면에 그 사실을 적습니다.
- 15분이 지난 시세는 '오래됨'으로 표시합니다.

## 암호화 방식

- 비밀번호 → **PBKDF2-SHA256 310,000회** → 256-bit 열쇠
- 데이터 → **AES-GCM 256** (매번 새 IV)
- 저장 형식: `{ v, app, alg, kdf, iter, salt, iv, data, count, updatedAt }`
- `salt`는 비밀번호를 바꿀 때만 새로 만들고, 같은 비밀번호로 내용만 고칠 때는 유지합니다.
  (다른 기기가 이미 열어 둔 열쇠가 그대로 맞도록)
- 브라우저에는 **암호문만** 남습니다. 열쇠는 기본적으로 메모리에만 있고,
  '이 탭에서 기억'(탭을 닫으면 사라짐)과 '이 기기에서 30일 기억'(선택)만 저장됩니다.
- 비밀번호는 어디에도 저장되지 않습니다. 잊으면 기록을 열 수 없습니다.
- 4자리보다 긴 비밀번호를 쓰면 훨씬 안전합니다. 설정에서 바꿀 수 있습니다.

## 캡처로 기록을 갱신하는 절차 (비서용)

사용자가 계좌 캡처를 보내면, 아래 순서로 평문을 잠깐 만들었다가 다시 암호화해 커밋합니다.
**평문은 반드시 저장소 밖(`/workspace/tmp/`)에 두고, 끝나면 지웁니다.**

```bash
cd /workspace/my-stocks

# 1) 현재 암호문을 평문으로 (저장소 밖)
MY_STOCKS_PIN=**** python3 scripts/decrypt_data.py --out /workspace/tmp/stocks.json

# 2) stocks.json 을 고칩니다 (trades / cashflows / exchanges / dividends / snapshots)
#    - 새 항목에는 id, createdAt, updatedAt 을 넣습니다.
#    - 지운 항목은 deleted.{trades|cashflows|exchanges|dividends|snapshots} 에 시각을 남깁니다.
#    - 배당을 손으로 예수금에 넣은 경우에는 dividends에 cashIncluded: true 를 넣어 이중 합산을 막습니다.

# 3) 같은 salt로 다시 암호화 (다른 기기의 열쇠를 깨지 않음)
MY_STOCKS_PIN=**** python3 scripts/encrypt_data.py \
  --in /workspace/tmp/stocks.json \
  --out data/stocks.enc.json \
  --salt-from data/stocks.enc.json

# 4) 확인 후 커밋·푸시
MY_STOCKS_PIN=**** python3 scripts/verify_data.py
git add data/stocks.enc.json && git commit -m "주식 기록 갱신" && git push

# 5) 평문 삭제
rm /workspace/tmp/stocks.json
```

처음 데이터를 만들 때는 `--salt-from` 없이 `scripts/initial_data.json`을 암호화합니다.

### 데이터 모양

```json
{
  "accounts": ["메리츠", "키움", "삼성", "ISA", "IRP", "연금저축"],
  "settings": { "usdRate": 1380 },
  "trades": [
    { "id": "...", "date": "2026-11-27", "account": "메리츠", "side": "buy",
      "symbol": "TQQQ", "name": "프로셰어즈 울트라프로 QQQ", "currency": "USD",
      "price": 92.4, "qty": 120, "fx": 1372, "memo": "" }
  ],
  "cashflows": [
    { "id": "...", "date": "2026-11-01", "account": "메리츠",
      "type": "deposit", "amount": 2000000, "memo": "11월 적립" }
  ],
  "exchanges": [
    { "id": "...", "date": "2026-12-01", "account": "메리츠",
      "direction": "krw_to_usd", "krwAmount": 1390000, "usdAmount": 1000,
      "rate": 1390, "memo": "12월 환전" }
  ],
  "dividends": [
    { "id": "...", "date": "2026-12-04", "account": "메리츠",
      "symbol": "JEPQ", "name": "JPMorgan Nasdaq Equity Premium Income ETF",
      "currency": "USD", "gross": 35.22, "tax": 5.28, "net": 29.94,
      "fx": 1319.4, "netKrw": 39503, "cashIncluded": false, "memo": "55주" }
  ],
  "snapshots": [
    { "month": "2026-11", "mode": "accounts",
      "accounts": { "메리츠": { "value": 204000000, "cash": 16000000 } },
      "total": 360700000, "cash": 23000000, "memo": "11월 말" }
  ],
  "deleted": { "trades": {}, "cashflows": {}, "exchanges": {}, "dividends": {}, "snapshots": {} }
}
```

- `side`: `buy` | `sell` · `type`: `deposit` | `withdraw`
- `direction`: `krw_to_usd`(원→달러) | `usd_to_krw`(달러→원) · 환전은 `krwAmount`·`usdAmount`·`rate` 중 둘만 있으면 나머지를 계산합니다.
- `currency`: `KRW` | `USD` (USD면 `fx` = 원/달러)
- 배당: `gross`(세전) · `tax`(세금) · `net`(세후)은 적은 통화 그대로입니다. 달러 배당은 `netKrw`에 원화 세후액을 함께 남깁니다.
  `cashIncluded: true`는 그 금액이 이미 스냅샷 예수금에 들어 있다는 표시로, 앱이 총자본에 또 더하지 않습니다
  (직접 스냅샷 숫자에 더해 넣은 배당에만 씁니다).
- `snapshot.mode`: `accounts`(계좌별) | `total`(총액만)
- `total`은 `평가금 + 현금`입니다.

## 배포

GitHub Pages: `main` 브랜치 루트. `.nojekyll` 포함.
`app.js`·`styles.css`를 고쳐 올릴 때는 `sw.js`의 `CACHE` 이름(지금은 `stocks-v23`)을 올려야
이미 설치된 폰이 새 파일을 받습니다.

## 알아 둘 점

- 저장소가 공개라 `data/stocks.enc.json` 파일 자체는 누구나 내려받을 수 있습니다.
  내용은 비밀번호 없이 열 수 없지만, 비밀번호가 짧으면 대입 공격에 약합니다.
- GitHub 토큰은 그 기기 브라우저(localStorage)에만 저장됩니다. 공용 기기에서는 연결하지 마세요.
- '이 기기에서 30일 기억'을 켜면 그 기기를 쓰는 사람은 비밀번호 없이 열 수 있습니다.
- 기록을 지우면 `deleted` 표시가 남아 다른 기기에서도 되살아나지 않습니다.
- 앱은 `data/stocks.enc.json`을 읽어 잠금을 풉니다. 파일을 지우면 새로 시작해야 합니다.
