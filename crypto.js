/* ============================================================
   나만의 주식 기록 — 잠금 · 암호화

   · 비밀번호 → PBKDF2-SHA256(310,000회) → AES-GCM 256 열쇠
   · 금융 데이터는 통째로 암호화해 data/stocks.enc.json 에만 둡니다.
     (공개 저장소에 올라가도 계좌·종목·금액은 알아볼 수 없습니다)
   · 열쇠는 기본적으로 메모리에만 있습니다.
     '이 탭에서 기억'(sessionStorage) / '이 기기에서 30일 기억'(localStorage)은
     사용자가 직접 켤 때만 저장합니다.
   ============================================================ */
(function (root) {
  'use strict';

  var ITER = 310000;
  var ITER_MIN = 100000;
  var ENVELOPE_APP = '나만의 주식 기록';
  var BLOB_KEY = 'my-stocks:blob';
  var SESSION_KEY = 'my-stocks:session';
  var REMEMBER_KEY = 'my-stocks:remember';
  var REMEMBER_DAYS = 30;

  function subtle() {
    return (root.crypto && root.crypto.subtle) ? root.crypto.subtle : null;
  }

  function available() { return !!subtle(); }

  function randomBytes(n) {
    var a = new Uint8Array(n);
    root.crypto.getRandomValues(a);
    return a;
  }

  function toB64(bytes) {
    var arr = new Uint8Array(bytes);
    var bin = '';
    for (var i = 0; i < arr.length; i += 0x8000) {
      bin += String.fromCharCode.apply(null, arr.subarray(i, i + 0x8000));
    }
    return root.btoa(bin);
  }

  function fromB64(text) {
    var bin = root.atob(String(text || ''));
    var out = new Uint8Array(bin.length);
    for (var i = 0; i < bin.length; i++) out[i] = bin.charCodeAt(i);
    return out;
  }

  function enc(text) { return new TextEncoder().encode(String(text)); }
  function dec(bytes) { return new TextDecoder('utf-8').decode(new Uint8Array(bytes)); }

  function newSalt() { return toB64(randomBytes(16)); }

  function deriveKey(pin, saltB64, iter) {
    var s = subtle();
    if (!s) return Promise.reject(new Error('이 브라우저에서는 암호화를 쓸 수 없어요.'));
    var rounds = Math.max(ITER_MIN, Number(iter) || ITER);
    return s.importKey('raw', enc(pin), 'PBKDF2', false, ['deriveKey']).then(function (base) {
      return s.deriveKey(
        { name: 'PBKDF2', salt: fromB64(saltB64), iterations: rounds, hash: 'SHA-256' },
        base,
        { name: 'AES-GCM', length: 256 },
        true,                       /* 세션·기기 기억을 위해 내보낼 수 있게 */
        ['encrypt', 'decrypt']
      );
    });
  }

  function encryptPayload(key, payload) {
    var iv = randomBytes(12);
    return subtle().encrypt({ name: 'AES-GCM', iv: iv }, key, enc(JSON.stringify(payload)))
      .then(function (buf) {
        return { iv: toB64(iv), data: toB64(buf) };
      });
  }

  function decryptPayload(key, env) {
    if (!env || !env.iv || !env.data) return Promise.reject(new Error('암호문 형식이 아니에요.'));
    return subtle().decrypt({ name: 'AES-GCM', iv: fromB64(env.iv) }, key, fromB64(env.data))
      .then(function (buf) { return JSON.parse(dec(buf)); });
  }

  /* 저장소에 올릴 봉투. (비밀번호·열쇠는 절대 담지 않습니다) */
  function makeEnvelope(key, saltB64, iter, payload) {
    return encryptPayload(key, payload).then(function (body) {
      var count = 0;
      if (payload) {
        count = (payload.trades ? payload.trades.length : 0)
          + (payload.cashflows ? payload.cashflows.length : 0)
          + (payload.snapshots ? payload.snapshots.length : 0);
      }
      return {
        v: 1,
        app: ENVELOPE_APP,
        alg: 'AES-GCM',
        kdf: 'PBKDF2-SHA256',
        iter: Math.max(ITER_MIN, Number(iter) || ITER),
        salt: saltB64,
        iv: body.iv,
        data: body.data,
        count: count,
        updatedAt: new Date().toISOString()
      };
    });
  }

  function isEnvelope(env) {
    return !!(env && typeof env === 'object' && env.salt && env.iv && env.data);
  }

  function exportKey(key) {
    return subtle().exportKey('raw', key).then(function (buf) { return toB64(buf); });
  }

  function importKey(b64) {
    return subtle().importKey('raw', fromB64(b64), 'AES-GCM', true, ['encrypt', 'decrypt']);
  }

  /* ---------------- 이 기기에 남기는 암호문(오프라인용) ---------------- */

  function readBlob() {
    try {
      var d = JSON.parse(root.localStorage.getItem(BLOB_KEY) || 'null');
      if (!d || !d.text) return null;
      return { envelope: JSON.parse(d.text), text: d.text, savedAt: d.savedAt || '' };
    } catch (e) { return null; }
  }

  function writeBlob(envelope, text) {
    try {
      root.localStorage.setItem(BLOB_KEY, JSON.stringify({
        savedAt: new Date().toISOString(),
        text: text || JSON.stringify(envelope, null, 2)
      }));
      return true;
    } catch (e) { return false; }
  }

  function clearBlob() {
    try { root.localStorage.removeItem(BLOB_KEY); } catch (e) { /* noop */ }
  }

  /* ---------------- 세션(탭) · 기기 기억 ---------------- */

  function saveSession(key, salt, iter) {
    return exportKey(key).then(function (raw) {
      try {
        root.sessionStorage.setItem(SESSION_KEY, JSON.stringify({ key: raw, salt: salt, iter: iter, at: Date.now() }));
      } catch (e) { /* noop */ }
    }).catch(function () { /* noop */ });
  }

  function loadSession() {
    try {
      var d = JSON.parse(root.sessionStorage.getItem(SESSION_KEY) || 'null');
      if (!d || !d.key || !d.salt) return null;
      return d;
    } catch (e) { return null; }
  }

  function clearSession() {
    try { root.sessionStorage.removeItem(SESSION_KEY); } catch (e) { /* noop */ }
  }

  function saveRemember(key, salt, iter) {
    return exportKey(key).then(function (raw) {
      try {
        root.localStorage.setItem(REMEMBER_KEY, JSON.stringify({
          key: raw,
          salt: salt,
          iter: iter,
          until: Date.now() + REMEMBER_DAYS * 86400000
        }));
      } catch (e) { /* noop */ }
    }).catch(function () { /* noop */ });
  }

  function loadRemember() {
    try {
      var d = JSON.parse(root.localStorage.getItem(REMEMBER_KEY) || 'null');
      if (!d || !d.key || !d.salt) return null;
      if (d.until && Date.now() > d.until) { clearRemember(); return null; }
      return d;
    } catch (e) { return null; }
  }

  function clearRemember() {
    try { root.localStorage.removeItem(REMEMBER_KEY); } catch (e) { /* noop */ }
  }

  function rememberedUntil() {
    try {
      var d = JSON.parse(root.localStorage.getItem(REMEMBER_KEY) || 'null');
      return d && d.until ? new Date(d.until) : null;
    } catch (e) { return null; }
  }

  function keyFromRemember(rec) {
    return importKey(rec.key).then(function (key) { return { key: key, salt: rec.salt, iter: rec.iter }; });
  }

  root.StocksCrypto = {
    ITER: ITER,
    available: available,
    newSalt: newSalt,
    deriveKey: deriveKey,
    encryptPayload: encryptPayload,
    decryptPayload: decryptPayload,
    makeEnvelope: makeEnvelope,
    isEnvelope: isEnvelope,
    exportKey: exportKey,
    importKey: importKey,
    toB64: toB64,
    fromB64: fromB64,
    readBlob: readBlob,
    writeBlob: writeBlob,
    clearBlob: clearBlob,
    saveSession: saveSession,
    loadSession: loadSession,
    clearSession: clearSession,
    saveRemember: saveRemember,
    loadRemember: loadRemember,
    clearRemember: clearRemember,
    rememberedUntil: rememberedUntil,
    keyFromRemember: keyFromRemember
  };
})(typeof globalThis !== 'undefined' ? globalThis : this);
