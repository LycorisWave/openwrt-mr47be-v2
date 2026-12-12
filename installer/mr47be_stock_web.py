import base64

import hashlib

import hmac

import http.client

import json

import os

from pathlib import Path

import random

import socket

import ssl

import time

import urllib.parse

import uuid


_SBOX = (

    0x63, 0x7C, 0x77, 0x7B, 0xF2, 0x6B, 0x6F, 0xC5, 0x30, 0x01, 0x67, 0x2B, 0xFE, 0xD7, 0xAB, 0x76,

    0xCA, 0x82, 0xC9, 0x7D, 0xFA, 0x59, 0x47, 0xF0, 0xAD, 0xD4, 0xA2, 0xAF, 0x9C, 0xA4, 0x72, 0xC0,

    0xB7, 0xFD, 0x93, 0x26, 0x36, 0x3F, 0xF7, 0xCC, 0x34, 0xA5, 0xE5, 0xF1, 0x71, 0xD8, 0x31, 0x15,

    0x04, 0xC7, 0x23, 0xC3, 0x18, 0x96, 0x05, 0x9A, 0x07, 0x12, 0x80, 0xE2, 0xEB, 0x27, 0xB2, 0x75,

    0x09, 0x83, 0x2C, 0x1A, 0x1B, 0x6E, 0x5A, 0xA0, 0x52, 0x3B, 0xD6, 0xB3, 0x29, 0xE3, 0x2F, 0x84,

    0x53, 0xD1, 0x00, 0xED, 0x20, 0xFC, 0xB1, 0x5B, 0x6A, 0xCB, 0xBE, 0x39, 0x4A, 0x4C, 0x58, 0xCF,

    0xD0, 0xEF, 0xAA, 0xFB, 0x43, 0x4D, 0x33, 0x85, 0x45, 0xF9, 0x02, 0x7F, 0x50, 0x3C, 0x9F, 0xA8,

    0x51, 0xA3, 0x40, 0x8F, 0x92, 0x9D, 0x38, 0xF5, 0xBC, 0xB6, 0xDA, 0x21, 0x10, 0xFF, 0xF3, 0xD2,

    0xCD, 0x0C, 0x13, 0xEC, 0x5F, 0x97, 0x44, 0x17, 0xC4, 0xA7, 0x7E, 0x3D, 0x64, 0x5D, 0x19, 0x73,

    0x60, 0x81, 0x4F, 0xDC, 0x22, 0x2A, 0x90, 0x88, 0x46, 0xEE, 0xB8, 0x14, 0xDE, 0x5E, 0x0B, 0xDB,

    0xE0, 0x32, 0x3A, 0x0A, 0x49, 0x06, 0x24, 0x5C, 0xC2, 0xD3, 0xAC, 0x62, 0x91, 0x95, 0xE4, 0x79,

    0xE7, 0xC8, 0x37, 0x6D, 0x8D, 0xD5, 0x4E, 0xA9, 0x6C, 0x56, 0xF4, 0xEA, 0x65, 0x7A, 0xAE, 0x08,

    0xBA, 0x78, 0x25, 0x2E, 0x1C, 0xA6, 0xB4, 0xC6, 0xE8, 0xDD, 0x74, 0x1F, 0x4B, 0xBD, 0x8B, 0x8A,

    0x70, 0x3E, 0xB5, 0x66, 0x48, 0x03, 0xF6, 0x0E, 0x61, 0x35, 0x57, 0xB9, 0x86, 0xC1, 0x1D, 0x9E,

    0xE1, 0xF8, 0x98, 0x11, 0x69, 0xD9, 0x8E, 0x94, 0x9B, 0x1E, 0x87, 0xE9, 0xCE, 0x55, 0x28, 0xDF,

    0x8C, 0xA1, 0x89, 0x0D, 0xBF, 0xE6, 0x42, 0x68, 0x41, 0x99, 0x2D, 0x0F, 0xB0, 0x54, 0xBB, 0x16,

)

_INV_SBOX = [0] * 256

for _i, _v in enumerate(_SBOX):

    _INV_SBOX[_v] = _i

_RCON = (0x00, 0x01, 0x02, 0x04, 0x08, 0x10, 0x20, 0x40, 0x80, 0x1B, 0x36)


def _xtime(a):

    return ((a << 1) ^ 0x1B) & 0xFF if a & 0x80 else (a << 1)


def _gmul(a, b):

    p = 0

    for _ in range(8):

        if b & 1:

            p ^= a

        a = _xtime(a)

        b >>= 1

    return p


def _aes128_expand_key(key):

    w = [list(key[i:i + 4]) for i in range(0, 16, 4)]

    for i in range(4, 44):

        temp = list(w[i - 1])

        if i % 4 == 0:

            temp = [_SBOX[b] for b in (temp[1:] + temp[:1])]

            temp[0] ^= _RCON[i // 4]

        w.append([w[i - 4][j] ^ temp[j] for j in range(4)])

    return [[w[r * 4 + c][row] for c in range(4) for row in range(4)] for r in range(11)]


def _aes128_encrypt_block(block, rkeys):

    s = [block[i] ^ rkeys[0][i] for i in range(16)]

    for rnd in range(1, 11):

        s = [_SBOX[b] for b in s]


        s = [

            s[0], s[5], s[10], s[15],

            s[4], s[9], s[14], s[3],

            s[8], s[13], s[2], s[7],

            s[12], s[1], s[6], s[11],

        ]

        if rnd < 10:

            ns = [0] * 16

            for c in range(4):

                o = c * 4

                a0, a1, a2, a3 = s[o], s[o + 1], s[o + 2], s[o + 3]

                t = a0 ^ a1 ^ a2 ^ a3

                ns[o] = a0 ^ t ^ _xtime(a0 ^ a1)

                ns[o + 1] = a1 ^ t ^ _xtime(a1 ^ a2)

                ns[o + 2] = a2 ^ t ^ _xtime(a2 ^ a3)

                ns[o + 3] = a3 ^ t ^ _xtime(a3 ^ a0)

            s = ns

        rk = rkeys[rnd]

        s = [s[i] ^ rk[i] for i in range(16)]

    return bytes(s)


def _aes128_decrypt_block(block, rkeys):

    s = [block[i] ^ rkeys[10][i] for i in range(16)]

    for rnd in range(9, -1, -1):


        s = [

            s[0], s[13], s[10], s[7],

            s[4], s[1], s[14], s[11],

            s[8], s[5], s[2], s[15],

            s[12], s[9], s[6], s[3],

        ]

        s = [_INV_SBOX[b] for b in s]

        rk = rkeys[rnd]

        s = [s[i] ^ rk[i] for i in range(16)]

        if rnd > 0:

            ns = [0] * 16

            for c in range(4):

                o = c * 4

                a0, a1, a2, a3 = s[o], s[o + 1], s[o + 2], s[o + 3]

                ns[o] = _gmul(a0, 14) ^ _gmul(a1, 11) ^ _gmul(a2, 13) ^ _gmul(a3, 9)

                ns[o + 1] = _gmul(a0, 9) ^ _gmul(a1, 14) ^ _gmul(a2, 11) ^ _gmul(a3, 13)

                ns[o + 2] = _gmul(a0, 13) ^ _gmul(a1, 9) ^ _gmul(a2, 14) ^ _gmul(a3, 11)

                ns[o + 3] = _gmul(a0, 11) ^ _gmul(a1, 13) ^ _gmul(a2, 9) ^ _gmul(a3, 14)

            s = ns

    return bytes(s)


def aes128_cbc_encrypt(plaintext, key, iv):

    rkeys = _aes128_expand_key(key)

    pad = 16 - (len(plaintext) % 16)

    data = plaintext + bytes([pad] * pad)

    out = bytearray()

    prev = iv

    for i in range(0, len(data), 16):

        xored = bytes(data[i + j] ^ prev[j] for j in range(16))

        prev = _aes128_encrypt_block(xored, rkeys)

        out.extend(prev)

    return bytes(out)


def aes128_cbc_decrypt(ciphertext, key, iv):

    if len(ciphertext) == 0 or len(ciphertext) % 16 != 0:

        raise ValueError("Invalid AES-CBC ciphertext length.")

    rkeys = _aes128_expand_key(key)

    out = bytearray()

    prev = iv

    for i in range(0, len(ciphertext), 16):

        blk = ciphertext[i:i + 16]

        dec = _aes128_decrypt_block(blk, rkeys)

        out.extend(dec[j] ^ prev[j] for j in range(16))

        prev = blk

    pad = out[-1]

    if not 1 <= pad <= 16 or any(b != pad for b in out[-pad:]):

        raise ValueError("Invalid PKCS#7 padding in AES-CBC response.")

    return bytes(out[:-pad])


def _rsa_pkcs1_v15_encrypt(message_bytes, n_hex, e_hex):

    n = int(n_hex, 16)

    e = int(e_hex, 16)

    k = (n.bit_length() + 7) // 8

    if len(message_bytes) > k - 11:

        raise ValueError("RSA plaintext block too long.")

    ps_len = k - len(message_bytes) - 3

    ps = bytearray()

    while len(ps) < ps_len:

        b = os.urandom(1)[0]

        if b:

            ps.append(b)

    em = b"\x00\x02" + bytes(ps) + b"\x00" + message_bytes

    c = pow(int.from_bytes(em, "big"), e, n)

    hex_out = format(c, "x")

    width = max(len(n_hex), k * 2)

    return hex_out.zfill(width)


def _mgf1_sha1(seed, mask_len):

    out = bytearray()

    counter = 0

    while len(out) < mask_len:

        out.extend(hashlib.sha1(seed + counter.to_bytes(4, "big")).digest())

        counter += 1

    return bytes(out[:mask_len])


def _rsa_oaep_sha1_encrypt(message_bytes, n_hex, e_hex):

    n = int(n_hex, 16)

    e = int(e_hex, 16)

    k = (n.bit_length() + 7) // 8

    hlen = 20

    if len(message_bytes) > k - 2 * hlen - 2:

        raise ValueError("RSA-OAEP plaintext block too long.")

    lhash = hashlib.sha1(b"").digest()

    ps = b"\x00" * (k - len(message_bytes) - 2 * hlen - 2)

    db = lhash + ps + b"\x01" + message_bytes

    seed = os.urandom(hlen)

    db_mask = _mgf1_sha1(seed, k - hlen - 1)

    masked_db = bytes(a ^ b for a, b in zip(db, db_mask))

    seed_mask = _mgf1_sha1(masked_db, hlen)

    masked_seed = bytes(a ^ b for a, b in zip(seed, seed_mask))

    em = b"\x00" + masked_seed + masked_db

    c = pow(int.from_bytes(em, "big"), e, n)

    return format(c, "x").zfill(max(len(n_hex), k * 2))


class StockWebError(RuntimeError):

    def __init__(self, code, message, details=None):

        self.code = code

        self.details = details or {}

        super().__init__(message)


class MercusysWebClient:


    def __init__(self, host="192.168.1.1", source_ip=None, trace=None):

        self.host = host

        self.source_ip = source_ip

        self.trace = trace

        self.use_https = False

        self.port = 80

        self.stok = ""

        self.cookies = {}

        self.features = set()


        self.aes_key = ""

        self.aes_iv = ""

        self.rsa_n = ""

        self.rsa_e = ""

        self.seq = 0

        self.pwd_hash = ""

        self.is_factory_default = False


    def _log(self, msg):

        if self.trace:

            self.trace.log(f"[StockWeb] {msg}")


    def _connect(self, timeout=15):

        src = (self.source_ip, 0) if self.source_ip else None

        if self.use_https:

            ctx = ssl._create_unverified_context()

            return http.client.HTTPSConnection(self.host, self.port, timeout=timeout, context=ctx, source_address=src)

        return http.client.HTTPConnection(self.host, self.port, timeout=timeout, source_address=src)


    def _raw_post(self, path, body_bytes, content_type="application/x-www-form-urlencoded", timeout=20):

        url = f"/cgi-bin/luci/;stok={self.stok}{path}"

        headers = {

            "Host": self.host,

            "Content-Type": content_type,

            "Content-Length": str(len(body_bytes)),

            "Cache-Control": "no-cache",

            "Referer": f"{'https' if self.use_https else 'http'}://{self.host}/webpages/index.html",

            "X-Requested-With": "XMLHttpRequest",

            "Connection": "close",

        }

        if self.cookies:

            headers["Cookie"] = "; ".join(f"{k}={v}" for k, v in self.cookies.items())

        conn = self._connect(timeout=timeout)

        try:

            conn.request("POST", url, body=body_bytes, headers=headers)

            resp = conn.getresponse()

            raw = resp.read()

            for hdr_name, hdr_val in resp.getheaders():

                if hdr_name.lower() == "set-cookie":

                    pair = hdr_val.split(";", 1)[0].strip()

                    if "=" in pair:

                        k, v = pair.split("=", 1)

                        self.cookies[k.strip()] = v.strip()

            self._log(f"POST {path} -> HTTP {resp.status} ({len(raw)} B)")

            return resp.status, raw

        finally:

            conn.close()


    def _encrypt_gdpr(self, form_str, with_aes_key=False):

        ct_b64 = base64.b64encode(

            aes128_cbc_encrypt(form_str.encode("utf-8"), self.aes_key.encode("ascii"), self.aes_iv.encode("ascii"))

        ).decode("ascii")

        if "replace_hash" in self.features and not with_aes_key and self.stok:

            self.pwd_hash = hashlib.sha256(ct_b64.encode("ascii")).hexdigest()

        seq_val = self.seq + len(ct_b64)

        sig_plain = f"h={self.pwd_hash}&s={seq_val}"

        if with_aes_key:

            sig_plain = f"k={self.aes_key}&i={self.aes_iv}&{sig_plain}"

        use_oaep = "rsa_pkcs1_oaep" in self.features

        aes_fmt = f"k={self.aes_key}&i={self.aes_iv}".encode("ascii")

        sig_out = []

        for pos in range(0, len(sig_plain), 53):

            chunk = sig_plain[pos:pos + 53].encode("ascii")

            if with_aes_key:

                if use_oaep:

                    sig_out.append(_rsa_oaep_sha1_encrypt(chunk, self.rsa_n, self.rsa_e))

                else:

                    sig_out.append(_rsa_pkcs1_v15_encrypt(chunk, self.rsa_n, self.rsa_e))

            else:

                sig_out.append(hmac.new(aes_fmt, chunk, hashlib.sha256).hexdigest())

        return urllib.parse.urlencode({"sign": "".join(sig_out), "data": ct_b64}).encode("ascii")


    def _api(self, path, params, encrypt=False, with_aes_key=False, timeout=20):

        encoded = urllib.parse.urlencode(params)

        need_enc = encrypt and (not self.use_https) and ("gdpr" in self.features or self.seq > 0)

        if need_enc:

            body = self._encrypt_gdpr(encoded, with_aes_key=with_aes_key)

        else:

            body = encoded.encode("utf-8")

        status, raw = self._raw_post(path, body, timeout=timeout)

        if status >= 400:

            raise StockWebError("http", f"HTTP {status} from {path}")

        try:

            payload = json.loads(raw.decode("utf-8", errors="replace"))

        except json.JSONDecodeError as err:

            raise StockWebError("parse", f"Unexpected non-JSON reply from {path}.") from err

        if isinstance(payload, dict) and isinstance(payload.get("data"), str) and self.aes_key and not self.use_https:

            try:

                dec = aes128_cbc_decrypt(

                    base64.b64decode(payload["data"]),

                    self.aes_key.encode("ascii"),

                    self.aes_iv.encode("ascii"),

                )

                payload = json.loads(dec.decode("utf-8", errors="replace"))

            except Exception as err:

                self._log(f"GDPR decrypt failed: {err}")

                raise StockWebError("decrypt", f"Failed to decrypt router response from {path}.") from err

        return payload


    def probe(self):

        for use_https, port in ((False, 80), (True, 443)):

            self.use_https = use_https

            self.port = port

            self.stok = ""

            self.cookies.clear()

            try:


                conn = self._connect(timeout=5)

                try:

                    conn.request("GET", "/webpages/index.html", headers={"Host": self.host, "Connection": "close"})

                    idx_resp = conn.getresponse()

                    idx_resp.read()

                    if idx_resp.status == 403:

                        self._log(f"Probe {'https' if use_https else 'http'}://{self.host}:{port} index.html -> HTTP 403 (disabled)")

                        continue

                finally:

                    conn.close()

                resp = self._api("/login?form=keys", {"operation": "read"}, encrypt=False, timeout=5)

            except (OSError, http.client.HTTPException, StockWebError) as err:

                self._log(f"Probe {'https' if use_https else 'http'}://{self.host}:{port} failed: {err}")

                continue

            if isinstance(resp, dict) and isinstance(resp.get("data"), dict) and "password" in resp["data"]:

                self._log(f"Detected Mercusys stock WebUI via {'HTTPS' if use_https else 'HTTP'} on {self.host}:{port}")

                self._read_device_features()

                return {

                    "scheme": "https" if use_https else "http",

                    "port": port,

                    "factory_default": self.is_factory_default,

                }

        raise StockWebError(

            "unreachable",

            f"Mercusys stock web interface not found on {self.host} (checked HTTP/80 and HTTPS/443).",

        )


    def _read_device_features(self):

        self.features = set()

        try:

            cfg = self._api("/device_config?form=config", {"operation": "read"}, encrypt=False, timeout=5)

            certs = set((cfg.get("data") or {}).get("certification") or [])

            self._log(f"Device certifications: {sorted(certs)}")

            if certs & {"IMDA TS RG-SEC", "SG CLS L1 STAGE2", "EU CE RED"}:

                self.features.add("sha256")

            if certs & {"SG CLS L1 STAGE2", "EU CE RED"}:

                self.features.add("gdpr")

            if "SG CLS L1 STAGE2" in certs:

                self.features.add("replace_hash")

                self.features.add("rsa_pkcs1_oaep")

            self._log(f"Enabled WebUI features: {sorted(self.features)}")

        except Exception as err:

            self._log(f"device_config read error: {err}")

            self.features.update({"gdpr", "sha256"})

        try:

            fd = self._api("/login?form=check_factory_default", {"operation": "read"}, encrypt=False, timeout=5)

            data = fd.get("data") or {}

            self.is_factory_default = bool(data.get("is_default") or data.get("factory_default"))

        except Exception:

            self.is_factory_default = False


    def login(self, password):

        keys_resp = self._api("/login?form=keys", {"operation": "read"}, encrypt=False)

        pwd_keys = (keys_resp.get("data") or {}).get("password") or []

        if len(pwd_keys) < 2:

            raise StockWebError("keys", "Router did not return RSA login key.")

        pwd_n, pwd_e = str(pwd_keys[0]), str(pwd_keys[1])


        auth_resp = self._api("/login?form=auth", {"operation": "read"}, encrypt=False)

        auth_data = auth_resp.get("data") or {}

        if "key" in auth_data and len(auth_data["key"]) >= 2:

            self.rsa_n = str(auth_data["key"][0])

            self.rsa_e = str(auth_data["key"][1])

            self.seq = int(auth_data.get("seq", 0))

            self.aes_key = "".join(str(random.randint(0, 9)) for _ in range(16))

            self.aes_iv = "".join(str(random.randint(0, 9)) for _ in range(16))

            raw_pwd = f"admin{password}".encode("utf-8")

            if "sha256" in self.features:

                self.pwd_hash = hashlib.sha256(raw_pwd).hexdigest()

            else:

                self.pwd_hash = hashlib.md5(raw_pwd).hexdigest()

            self.features.add("gdpr")


        enc_pwd = _rsa_pkcs1_v15_encrypt(password.encode("utf-8"), pwd_n, pwd_e)

        endpoint = "/login?form=initial_login" if self.is_factory_default else "/login?form=login"

        resp = self._api(

            endpoint,

            {"operation": "login", "password": enc_pwd, "confirm": "true"},

            encrypt=True,

            with_aes_key=True,

        )


        if not resp.get("success") and not self.use_https and self.seq > 0 and resp.get("errorcode") not in ("login failed", "no such callback"):

            alt_hash = (

                hashlib.md5(f"admin{password}".encode("utf-8")).hexdigest()

                if "sha256" in self.features

                else hashlib.sha256(f"admin{password}".encode("utf-8")).hexdigest()

            )

            self.pwd_hash = alt_hash

            resp = self._api(

                endpoint,

                {"operation": "login", "password": enc_pwd, "confirm": "true"},

                encrypt=True,

                with_aes_key=True,

            )


        if not resp.get("success") and resp.get("errorcode") == "no such callback":

            self._log("GDPR envelope returned 'no such callback'; retrying plain login.")

            self.features.discard("gdpr")

            self.seq = 0

            resp = self._api(

                endpoint,

                {"operation": "login", "password": enc_pwd, "confirm": "true"},

                encrypt=False,

            )


        if not resp.get("success"):

            err = str(resp.get("errorcode") or resp.get("errorCode") or "login failed")

            data = resp.get("data") or {}

            raise StockWebError("auth", f"Router rejected login: {err}", details=data)


        stok = (resp.get("data") or {}).get("stok")

        if not stok:

            raise StockWebError("stok", "Login succeeded but router did not return a session token.")

        self.stok = str(stok)

        self._log("Authenticated to Mercusys stock WebUI successfully.")

        return self.stok


    def get_firmware_info(self):

        resp = self._api("/admin/firmware?form=upgrade", {"operation": "read"}, encrypt=True, timeout=10)

        return resp.get("data") or {}


    def logout(self):

        if not self.stok:

            return

        try:

            self._api("/admin/system?form=logout", {"operation": "write"}, encrypt=True, timeout=5)

        except Exception:

            pass

        self.stok = ""


    def upload_firmware(self, image_path, progress_cb=None):

        path = Path(image_path)

        size = path.stat().st_size

        boundary = "----MR47BEBoundary" + uuid.uuid4().hex[:16]

        preamble = (

            f"--{boundary}\r\n"

            f'Content-Disposition: form-data; name="operation"\r\n\r\nfirmware\r\n'

            f"--{boundary}\r\n"

            f'Content-Disposition: form-data; name="keep"\r\n\r\non\r\n'

            f"--{boundary}\r\n"

            f'Content-Disposition: form-data; name="image"; filename="{path.name}"\r\n'

            f"Content-Type: application/octet-stream\r\n\r\n"

        ).encode("utf-8")

        epilogue = f"\r\n--{boundary}--\r\n".encode("utf-8")

        total_body = len(preamble) + size + len(epilogue)


        url = f"/cgi-bin/luci/;stok={self.stok}/admin/firmware?form=save_upgrade"

        headers = {

            "Host": self.host,

            "Content-Type": f"multipart/form-data; boundary={boundary}",

            "Content-Length": str(total_body),

            "Cache-Control": "no-cache",

            "Referer": f"{'https' if self.use_https else 'http'}://{self.host}/webpages/index.html",

            "Connection": "close",

        }

        if self.cookies:

            headers["Cookie"] = "; ".join(f"{k}={v}" for k, v in self.cookies.items())


        conn = self._connect(timeout=180)

        sent = 0

        try:

            conn.putrequest("POST", url)

            for k, v in headers.items():

                conn.putheader(k, v)

            conn.endheaders()

            conn.send(preamble)

            with path.open("rb") as fh:

                for chunk in iter(lambda: fh.read(65536), b""):

                    conn.send(chunk)

                    sent += len(chunk)

                    if progress_cb:

                        progress_cb(sent, size)

            conn.send(epilogue)

            self._log(f"Uploaded {sent} bytes to save_upgrade.")

            resp = conn.getresponse()

            raw = resp.read()

            self._log(f"save_upgrade reply: HTTP {resp.status} {raw[:300]!r}")

            if resp.status >= 400:

                raise StockWebError("upload-http", f"Upload rejected with HTTP {resp.status}.")

            try:

                payload = json.loads(raw.decode("utf-8", errors="replace"))

            except json.JSONDecodeError:

                return {"success": True, "raw": raw.decode("utf-8", errors="replace")}

            if payload.get("success") is False:

                err = payload.get("errorcode") or payload.get("errorCode") or payload

                raise StockWebError("rejected", f"Stock firmware rejected image: {err}", details=payload)

            return payload

        finally:

            conn.close()


    def poll_upgrade(self, timeout=180, progress_cb=None, cancel_event=None):

        deadline = time.monotonic() + timeout

        started_flashing = False

        while time.monotonic() < deadline:

            if cancel_event and cancel_event.is_set():

                return "cancelled"

            try:

                resp = self._api(

                    "/admin/firmware?form=upgrade",

                    {"operation": "fwup_check"},

                    encrypt=True,

                    timeout=6,

                )

            except (OSError, http.client.HTTPException, StockWebError):

                if started_flashing:

                    self._log("Router disconnected during flash — reboot in progress.")

                    return "rebooting"

                time.sleep(2)

                continue

            data = resp.get("data") or {}

            pct = data.get("percent")

            if isinstance(pct, (int, float)):

                started_flashing = True

                if progress_cb:

                    progress_cb(int(pct), 100)

                if int(pct) >= 100:

                    return "rebooting"

            if resp.get("success") is False and data.get("errorcode"):

                raise StockWebError("flash-failed", f"Router reported upgrade error: {data.get('errorcode')}", details=data)

            time.sleep(2)

        return "timeout"


def wait_for_reboot_and_openwrt(old_host, candidates=("192.168.1.1",), port=22, timeout=240, cancel_event=None, trace=None):

    deadline = time.monotonic() + timeout

    if trace:

        trace.activity("wait-reboot", limit=60)


    drop_deadline = min(deadline, time.monotonic() + 45)

    went_down = False

    time.sleep(4)

    while time.monotonic() < drop_deadline:

        if cancel_event and cancel_event.is_set():

            return None

        try:

            with socket.create_connection((old_host, 80), timeout=1.5):

                time.sleep(1.5)

        except OSError:

            went_down = True

            break


    if went_down:

        for _ in range(15):

            if cancel_event and cancel_event.is_set():

                return None

            time.sleep(1)


    ips = []

    for ip in (*candidates, old_host):

        if ip and ip not in ips:

            ips.append(ip)

    if trace:

        trace.activity("wait-openwrt", limit=max(30, int(deadline - time.monotonic())))

    while time.monotonic() < deadline:

        if cancel_event and cancel_event.is_set():

            return None

        for ip in ips:

            try:

                with socket.create_connection((ip, port), timeout=1.5) as sock:

                    sock.settimeout(2)

                    banner = sock.recv(64)

                    if b"SSH-" in banner:

                        return ip

            except OSError:

                pass

        time.sleep(2)

    return None


def wait_for_tcp_port(host, port=22, timeout=240, cancel_event=None, trace=None, phase="wait-openwrt"):

    return wait_for_reboot_and_openwrt(host, candidates=(host,), port=port, timeout=timeout, cancel_event=cancel_event, trace=trace) is not None
