# -*- coding: utf-8 -*-
"""
ARIYAN SUITE + JXE BR RANK GLORY Bridge (guest_generator.py)
- Name Format: Jɪʜᴀᴅ + superscript numbers
- Auto Homer Equip (_do_c_bundle) after GetLoginData
- Compatible with app.py (AccountGenerator & build_login_and_data_payloads)
"""

import hmac
import hashlib
import requests
import string
import random
import json
import os
import sys
import base64
import re
import uuid
import time
import threading
import socket
from datetime import datetime, timezone, timedelta
from typing import Dict, Optional, List, Any, Tuple
from concurrent.futures import ThreadPoolExecutor, as_completed

from Crypto.Cipher import AES
from Crypto.Util.Padding import pad
import urllib3

urllib3.disable_warnings()
try:
    import urllib3.util.connection as _u3_conn
    _u3_conn.allowed_gai_family = lambda: socket.AF_INET
except Exception:
    pass

try:
    from google_play_scraper import app as play_scraper
except Exception:
    play_scraper = None

# ═══════════════════════════════════════════════════════════════
#  PATHS & CONFIG
# ═══════════════════════════════════════════════════════════════
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ACCOUNT_JSON_PATH = os.path.join(BASE_DIR, "accounts.json")
ACCOUNT_TXT_PATH = os.path.join(BASE_DIR, "accounts.txt")
DEVICES_FILE = os.path.join(BASE_DIR, "devices.json")

REGION_LANG_MAP = {"BD": "bn", "IND": "hi", "IN": "hi"}
REGION_ALIASES = {"BD": ["BD"], "IND": ["IND", "IN"]}

_SUP = {
    '0': '\u2070', '1': '\u00B9', '2': '\u00B2', '3': '\u00B3',
    '4': '\u2074', '5': '\u2075', '6': '\u2076', '7': '\u2077',
    '8': '\u2078', '9': '\u2079'
}
_ARIYAN_STYLIZED = "Jɪʜᴀᴅ"
PASSWORD_PREFIX = "JIHAD_BHAI_TOP"

AES_KEY = bytes([89, 103, 38, 116, 99, 37, 68, 69, 117, 104, 54, 37, 90, 99, 94, 56])
AES_IV = bytes([54, 111, 121, 90, 68, 114, 50, 50, 69, 51, 121, 99, 104, 106, 77, 37])

FALLBACK_APP_VERSION = "1.134.14"
FALLBACK_RELEASE_VERSION = "OB55"
FALLBACK_API_BASE = "https://100067.connect.garena.com"
FALLBACK_MAJOR_BASE = "https://loginbp.ppmainecoonghj.com"
API_HEX_KEY = "2ee44819e9b4598845141067b281621874d0d5d7af9d8f7e00c1e54715b7d1e3"

# Homer Equip & Profile Bundle Constants
SKILL_HOMOR = 5506
CLAIM_AVATAR_DATA = bytes.fromhex("27 D2 78 C5 57 91 4A 29 99 12 90 FC 2D C8 F6 D2")
CHOOSE_HEADPIC_DATA = bytes.fromhex("9B B7 A3 17 CD 23 52 54 FE D7 1E C2 EB A1 E7 18")

REG_HEADERS = {
    "Connection": "Keep-Alive",
    "Accept": "application/json",
    "Accept-Encoding": "gzip",
    "Content-Type": "application/json; charset=utf-8",
    "Host": "100067.connect.garena.com",
}
COOKIE = (
    "datadome=y23Z3X17pgkMHEt5zY8dqxC6BIf7WJMgC0RXNbqifHT7t9zajKe_hegFb1Ie9_7Jix"
    "Xpz7FRGVodOn~mWPk_NrqIIhUOXDYqKOahzoRQcyEy77GWEMcdA9_MqPJeM5qv"
)
MAJOR_HEADERS = {
    "User-Agent": "UnityPlayer/2018.4.12f1 (UnityWebRequest/1.0, libcurl/8.5.0-DEV)",
    "Accept-Encoding": "deflate, gzip",
    "X-GA-SV": "1789535859",
    "Authorization": "Bearer",
    "X-GA": "v1 1",
    "ReleaseVersion": FALLBACK_RELEASE_VERSION,
    "Content-Type": "application/octet-stream",
    "X-Unity-Version": "2018.4.12f1",
}

_XOR_KEYSTREAM = bytes([
    0x30, 0x30, 0x30, 0x32, 0x30, 0x31, 0x37, 0x30, 0x30, 0x30, 0x30, 0x30, 0x32, 0x30, 0x31, 0x37,
    0x30, 0x30, 0x30, 0x30, 0x30, 0x32, 0x30, 0x31, 0x37, 0x30, 0x30, 0x30, 0x30, 0x30, 0x32, 0x30,
])

FIELD_22 = bytes.fromhex(
    "4747524501010100620200001052aa0d669c6a368f08338060d2ee0690053af84a41edcd3558556ec10f24f4"
    "6c93ac64ca41a16732c46a2cb071246a79b8929032f9e1b6f4ef331bd53cabf29b09b97349a46e9863c0314e"
    "1a0d80819fef8aabf03876b3d037db354a7ccb5c1bce96411fb3753f6f50e44c69c4ed617fa30efb8ffc0517"
    "ff2f636739be1f304d999cfd6fd48bf69454199794c3dc88f55a4bdbd66534d5a061359cdfd1fb680cd37918"
    "df9fdb3cf7d80067b0a3506c90063cf62b2ccec11e23913a2fd7c4ef091331967bb518a5ad1e551146b90821"
    "be800883abadde39d6c80a5d798611466c748f075481806c5842ce45e6bd4e3368ec08fe2ec41ceb880cd862"
    "49eb71693f79f0bccf9e590c3fae12519fe08c7a1905d0927690109e0df28574bb14847225db1a59230e6662"
    "ed7730e15ff9a6c815cb41b420edeada735a4b03e181037c37c2c850257311df2f07b0a56e759372cbd0268e"
    "3f13a292ee4373e38ab5096e0342a5e0d7fec6da2bbc265d74baadd2b24ee4f74862f82c21d6694bac53f8ce"
    "80312a30068a6276a641c19b11d0305c6fe2f531ac7de578b29f543697f5c73663e6f23aa15277b6122dcd4d"
    "4171e38f9ac0b173f39c58416a16c5c1f4a35acd065ce78f449cf538a249339e763272d458e4ed86c976591a"
    "9c066b3a37111e44091eb6b5a795249f3e5145db022a6055f2cc675936391312f688f89627845df222a91156"
    "555225be36f9714a0ba50246d0f003bda3c9c1292ab73b4f79635ddd023218eda93a302d79e023404c143965"
    "44a930b98ed54771aca7fec10d095587685b473e81a9619764fad9256529dcd6e911f4f4629612287d4ee3ec"
    "5389f6ec4ec020b0e2aac017232a9197be9e46239ce690fe5d4872b2e98e651510c971667f3aca8b59f3e9d5"
    "0e43"
)

_VC_CACHE: Dict[str, Tuple[str, str, str, str, str]] = {}
_VC_LOCK = threading.Lock()
_FILE_LOCK = threading.Lock()


class Config:
    ACCOUNTS_FILE = ACCOUNT_JSON_PATH
    AES_KEY = AES_KEY
    AES_IV = AES_IV
    CLIENT_SECRET = API_HEX_KEY
    API_SECRET_KEY = API_HEX_KEY
    APP_ID = 100067
    RELEASE_VER = FALLBACK_RELEASE_VERSION
    GAME_VERSION = FALLBACK_APP_VERSION
    REGION_LANG = REGION_LANG_MAP


# ═══════════════════════════════════════════════════════════════
#  CORE HELPERS
# ═══════════════════════════════════════════════════════════════
def _make_ariyan_name() -> str:
    d = "".join(random.choice(string.digits) for _ in range(6))
    return _ARIYAN_STYLIZED + "".join(_SUP[c] for c in d)


def generate_random_name(prefix: str = "") -> str:
    return _make_ariyan_name()


def generate_password() -> str:
    s = "".join(random.choice(string.ascii_letters + string.digits) for _ in range(8))
    return f"{PASSWORD_PREFIX}{s}"


def gen_signature(payload: str) -> str:
    return hmac.new(API_HEX_KEY.encode(), payload.encode(), hashlib.sha256).hexdigest()


def encrypt_bytes(raw_bytes: bytes) -> bytes:
    return AES.new(AES_KEY, AES.MODE_CBC, AES_IV).encrypt(pad(raw_bytes, AES.block_size))


def encode_varint(n: int) -> bytes:
    if n < 0:
        return b""
    out = bytearray()
    while True:
        b = n & 0x7F
        n >>= 7
        if n:
            b |= 0x80
        out.append(b)
        if not n:
            break
    return bytes(out)


def create_field(fn, v) -> bytes:
    fn = int(fn)
    if isinstance(v, bool):
        return encode_varint((fn << 3) | 0) + encode_varint(1 if v else 0)
    if isinstance(v, int):
        return encode_varint((fn << 3) | 0) + encode_varint(v)
    if isinstance(v, (str, bytes, bytearray)):
        ev = v.encode() if isinstance(v, str) else bytes(v)
        return encode_varint((fn << 3) | 2) + encode_varint(len(ev)) + ev
    if isinstance(v, dict):
        nested = build_proto(v)
        return encode_varint((fn << 3) | 2) + encode_varint(len(nested)) + nested
    if isinstance(v, list):
        out = bytearray()
        for item in v:
            if isinstance(item, dict):
                nested = build_proto(item)
                out.extend(encode_varint((fn << 3) | 2) + encode_varint(len(nested)) + nested)
        return bytes(out)
    return b""


def build_proto(d: dict) -> bytes:
    return b"".join(create_field(k, v) for k, v in d.items())


def dec_varint(data: bytes, off: int):
    r = 0
    s = 0
    while off < len(data):
        b = data[off]
        r |= (b & 0x7F) << s
        off += 1
        if not (b & 0x80):
            return r, off
        s += 7
    return None, off


def extract_raw_fields(data: bytes) -> dict:
    r = {}
    off = 0
    n = len(data)
    while off < n:
        h, off = dec_varint(data, off)
        if h is None:
            break
        fn, wt = h >> 3, h & 7
        if wt == 0:
            v, off = dec_varint(data, off)
            if v is not None:
                r[fn] = v
        elif wt == 2:
            ln, off = dec_varint(data, off)
            if ln is None or off + ln > n:
                break
            r[fn] = bytes(data[off:off + ln])
            off += ln
        elif wt == 1:
            off += 8
        elif wt == 5:
            off += 4
        else:
            break
    return r


def dec_proto(data: bytes) -> dict:
    out = {}
    off = 0
    while off < len(data):
        h, off = dec_varint(data, off)
        if h is None:
            break
        fn, wt = h >> 3, h & 7
        if wt == 0:
            v, off = dec_varint(data, off)
            if v is not None:
                out[fn] = v
        elif wt == 2:
            ln, off = dec_varint(data, off)
            if ln is None or off + ln > len(data):
                break
            val = data[off:off + ln]
            off += ln
            try:
                s = val.decode("utf-8")
                out[fn] = s if s else val.hex()
            except UnicodeDecodeError:
                n = dec_proto(val)
                out[fn] = n if n else val.hex()
        elif wt == 1:
            off += 8
        elif wt == 5:
            off += 4
        else:
            break
    return out


def extract_major_login(ml_resp: bytes) -> Optional[dict]:
    if not ml_resp or len(ml_resp) <= 32:
        return None
    cands = [ml_resp[64:], ml_resp] if (len(ml_resp) > 64 and ml_resp[0] != 0x0A) else [ml_resp, ml_resp[64:]]
    for cand in cands:
        if not cand:
            continue
        rf = extract_raw_fields(cand)
        jb = rf.get(8)
        if isinstance(jb, bytes) and len(jb) > 50:
            ub = rf.get(10)
            return {
                "account_id": rf.get(1) if isinstance(rf.get(1), int) else None,
                "jwt": jb.decode("utf-8", "ignore"),
                "url": ub.decode("utf-8", "ignore") if isinstance(ub, bytes) else None,
                "server_time": rf.get(21) if isinstance(rf.get(21), int) else None,
                "key": rf.get(22),
                "iv": rf.get(23),
            }
    return None


def build_field_14(open_id: str) -> bytes:
    ob = open_id.encode("utf-8")
    return bytes([ob[i] ^ _XOR_KEYSTREAM[i % 32] for i in range(len(ob))])


def make_session() -> requests.Session:
    s = requests.Session()
    s.verify = False
    from requests.adapters import HTTPAdapter
    from urllib3.util.retry import Retry
    r = Retry(total=0, connect=0, read=0, redirect=0, status=0, backoff_factor=0.0, status_forcelist=[], allowed_methods=None)
    ad = HTTPAdapter(max_retries=r, pool_connections=20, pool_maxsize=40)
    s.mount("https://", ad)
    s.mount("http://", ad)
    return s


def check_version(region: str = "BD") -> Tuple[str, str, str, str, str]:
    region_up = str(region or "BD").upper()
    with _VC_LOCK:
        if region_up in _VC_CACHE:
            return _VC_CACHE[region_up]

    appv = FALLBACK_APP_VERSION
    if play_scraper:
        try:
            av = play_scraper("com.dts.freefireth").get("version")
            if av:
                appv = av
        except Exception:
            pass

    res = (FALLBACK_RELEASE_VERSION, FALLBACK_APP_VERSION, FALLBACK_MAJOR_BASE, FALLBACK_API_BASE, FALLBACK_APP_VERSION)
    aliases = REGION_ALIASES.get(region_up, [region_up])
    found = False
    for reg_code in aliases:
        lang = REGION_LANG_MAP.get(reg_code, "en")
        urls = [
            f"https://version.ggwhitehawk.com/live/ver.php?version={appv}&lang={lang}"
            f"&device=android&channel=android&appstore=googleplay&region={reg_code}"
            f"&whitelist_version=1.3.0&whitelist_sp_version=1.0.0",
            f"https://version.ggwhitehawk.com/live/ver.php?version={appv}&lang=en"
            f"&device=android&channel=android&appstore=googleplay&region=ID"
            f"&whitelist_version=1.3.0&whitelist_sp_version=1.0.0",
        ]
        for url in urls:
            try:
                r = requests.get(url, timeout=6, verify=False)
                if r.status_code != 200:
                    continue
                j = r.json()
                su = (j.get("server_url") or "").strip().rstrip("/")
                if not su:
                    continue
                rel = j.get("latest_release_version") or FALLBACK_RELEASE_VERSION
                rv = j.get("remote_version") or appv
                gops = [u.strip().rstrip("/") for u in j.get("gop_url", "").split(";") if u.strip()]
                gop1 = gops[0] if gops else FALLBACK_API_BASE
                res = (rel, rv, su, gop1, appv)
                found = True
                break
            except Exception:
                pass
        if found:
            break

    with _VC_LOCK:
        _VC_CACHE[region_up] = res
    return res


def random_ua(region: str = "BD", appv: str = FALLBACK_APP_VERSION) -> str:
    reg = str(region or "BD").upper()
    if reg in ("IND", "IN"):
        dev = random.choice(["SM-A155F", "SM-S918B", "OnePlus 11", "Xiaomi 13 Pro"])
        return f"GarenaMSDK/4.0.44({dev} ;Android 14;hi;IND;app {appv} 2019118525;)"
    return f"GarenaMSDK/4.0.44(HONOR LGN-LX2 ;Android 15;bn;BD;app {appv} 2019118525;)"


def get_fast_time_str() -> str:
    tz_bd = timezone(timedelta(hours=6))
    return datetime.now(tz_bd).strftime("%Y-%m-%d %H:%M:%S")


def _random_ip(region: str = "BD") -> str:
    if str(region).upper() in ("IND", "IN"):
        a, b = random.choice([
            (27, 56), (27, 61), (49, 36), (106, 200),
            (157, 48), (223, 178), (103, 21), (117, 198),
        ])
    else:
        a, b = random.choice([
            (42, 0), (59, 152), (103, 108), (103, 230),
            (118, 179), (27, 147), (103, 78), (116, 204),
        ])
    return f"{a}.{b}.{random.randint(1, 254)}.{random.randint(2, 253)}"


def _random_device_id() -> str:
    return f"02-{uuid.uuid4()}"


def build_majorlogin_payload(
    open_id: str,
    access_token: str,
    region: str = "BD",
    client_ver: Optional[str] = None,
    device_id: Optional[str] = None,
    client_ip: Optional[str] = None,
    lang_code: str = "en",
) -> Tuple[bytes, str]:
    ts_str = get_fast_time_str()
    reg = str(region or "BD").upper()
    rand_ip = client_ip if (client_ip and client_ip != "direct") else _random_ip(reg)
    rand_ad_id = device_id or f"Google|{uuid.uuid4()}"

    ARIYAN_A9X: Dict[int, Any] = {}

    if reg in ("IND", "IN"):
        ver = client_ver or FALLBACK_APP_VERSION
        ARIYAN_A9X[3] = ts_str
        ARIYAN_A9X[4] = "free fire"
        ARIYAN_A9X[5] = 1
        ARIYAN_A9X[7] = ver
        ARIYAN_A9X[8] = "Android OS 14 / API-34 (UP1A.231005.007/E156BXXS6AYD4)"
        ARIYAN_A9X[9] = "Handheld"
        ARIYAN_A9X[10] = "airtel"
        ARIYAN_A9X[11] = "CarrierDataNetwork"
        ARIYAN_A9X[12] = 2340
        ARIYAN_A9X[13] = 1080
        ARIYAN_A9X[14] = "295"
        ARIYAN_A9X[15] = "ARM64 FP ASIMD AES | 2200 | 8"
        ARIYAN_A9X[16] = 5586
        ARIYAN_A9X[17] = "Mali-G57 MC2"
        ARIYAN_A9X[18] = "OpenGL ES 3.2 v1.r38p1"
        ARIYAN_A9X[19] = rand_ad_id
        ARIYAN_A9X[20] = rand_ip
        ARIYAN_A9X[21] = lang_code or "en"
        ARIYAN_A9X[22] = str(open_id)
        ARIYAN_A9X[23] = "4"
        ARIYAN_A9X[24] = "Handheld"
        ARIYAN_A9X[25] = "samsung SM-A155F"
        ARIYAN_A9X[26] = "IND"
        ARIYAN_A9X[29] = str(access_token)
        ARIYAN_A9X[30] = 1
        ARIYAN_A9X[41] = "airtel"
        ARIYAN_A9X[42] = "4G"
        ARIYAN_A9X[57] = "7428b253defc164018c604a1ebbfebdf"
        ARIYAN_A9X[60] = 108009
        ARIYAN_A9X[61] = 3859
        ARIYAN_A9X[62] = 5023
        ARIYAN_A9X[64] = 3987
        ARIYAN_A9X[65] = 108009
        ARIYAN_A9X[66] = 3987
        ARIYAN_A9X[67] = 108009
        ARIYAN_A9X[70] = 4
        ARIYAN_A9X[73] = 3
        ARIYAN_A9X[74] = "/data/app/~~OlJmIW-Yzl-44x2WnJP4Nw==/com.garena.game.ffi-_eDk_pQQMiFk1YUeqwJBvQ==/lib/arm64"
        ARIYAN_A9X[76] = 3
        ARIYAN_A9X[77] = "dd9d4c174e0472d34b7fd34bd5924bc9|/data/app/~~OlJmIW-Yzl-44x2WnJP4Nw==/com.garena.game.ffi-_eDk_pQQMiFk1YUeqwJBvQ==/base.apk"
        ARIYAN_A9X[78] = 3
        ARIYAN_A9X[79] = 2
        ARIYAN_A9X[81] = "64"
        ARIYAN_A9X[83] = "2019121269"
        ARIYAN_A9X[85] = 3
        ARIYAN_A9X[86] = "OpenGLES2"
        ARIYAN_A9X[87] = 8191
        ARIYAN_A9X[88] = 4
        ARIYAN_A9X[90] = "Coimbatore"
        ARIYAN_A9X[91] = "TN"
        ARIYAN_A9X[92] = 9570
        ARIYAN_A9X[93] = "android"
        ARIYAN_A9X[94] = "KqsHT54jON6bxITmlrRyOrXWBqKqZ4BoqPzT/mhtriAfRt2dt7gC8pnAJfj11alcEUA5sD8BshSYQhxXT9RFmU6YzcI1FKK4MwxJcF4+kvelPD1H"
        ARIYAN_A9X[95] = 111207
        ARIYAN_A9X[96] = '{"cur_rate":null,"support_etc2":false}'
        ARIYAN_A9X[97] = 1
        ARIYAN_A9X[99] = "4"
        ARIYAN_A9X[100] = "4"
        ARIYAN_A9X[104] = 11921
        ARIYAN_A9X[105] = 1
        ARIYAN_A9X[106] = "https://dl-tata.freefireind.in/live/ABHotUpdates/|https://core-tata.freefireind.in/live/ABHotUpdates/|dff941d41e6e3a9e76f05ed71fdc8d87"
        ARIYAN_A9X[107] = "1.6168622e0868ddbd"
    else:
        ver = client_ver or FALLBACK_APP_VERSION
        ARIYAN_A9X[3] = ts_str
        ARIYAN_A9X[4] = "free fire"
        ARIYAN_A9X[5] = 1
        ARIYAN_A9X[7] = ver
        ARIYAN_A9X[8] = "Android OS 15 / API-35 (HONORLGN-L42/9.0.0.226C636E10R2P2)"
        ARIYAN_A9X[9] = "Handheld"
        ARIYAN_A9X[10] = "airtel"
        ARIYAN_A9X[11] = "CarrierDataNetwork"
        ARIYAN_A9X[12] = 1610
        ARIYAN_A9X[13] = 720
        ARIYAN_A9X[14] = "272"
        ARIYAN_A9X[15] = "ARM64 FP ASIMD AES | 5606 | 8"
        ARIYAN_A9X[16] = 7659
        ARIYAN_A9X[17] = "Adreno (TM) 610"
        ARIYAN_A9X[18] = "OpenGL ES 3.2 V@0615.98 (GIT@0c393b63cf, I94e2bd5684, 1746191168) (Date:05/02/25)"
        ARIYAN_A9X[19] = rand_ad_id
        ARIYAN_A9X[20] = rand_ip
        ARIYAN_A9X[21] = lang_code or "en"
        ARIYAN_A9X[22] = str(open_id)
        ARIYAN_A9X[23] = "8"
        ARIYAN_A9X[24] = "Handheld"
        ARIYAN_A9X[25] = "HONOR LGN-LX2"
        ARIYAN_A9X[26] = "BD" if reg == "BD" else reg
        ARIYAN_A9X[29] = str(access_token)
        ARIYAN_A9X[30] = 1
        ARIYAN_A9X[41] = "airtel"
        ARIYAN_A9X[42] = "2G"
        ARIYAN_A9X[57] = "7428b253defc164018c604a1ebbfebdf"
        ARIYAN_A9X[60] = 105308
        ARIYAN_A9X[61] = 77339
        ARIYAN_A9X[62] = 2425
        ARIYAN_A9X[64] = 77467
        ARIYAN_A9X[65] = 105308
        ARIYAN_A9X[66] = 77467
        ARIYAN_A9X[67] = 105308
        ARIYAN_A9X[73] = 2
        ARIYAN_A9X[74] = "/data/app/~~vedwAbbHwtiShSYZg7WYSg==/com.dts.freefireth-wUl0d9zHDdl9ByuesHW2xQ==/lib/arm64"
        ARIYAN_A9X[76] = 1
        ARIYAN_A9X[77] = "b8e0cd5e295eee42f5860d3c86e483dd|/data/app/~~vedwAbbHwtiShSYZg7WYSg==/com.dts.freefireth-wUl0d9zHDdl9ByuesHW2xQ==/base.apk"
        ARIYAN_A9X[78] = 3
        ARIYAN_A9X[79] = 2
        ARIYAN_A9X[81] = "64"
        ARIYAN_A9X[83] = "2019121229"
        ARIYAN_A9X[85] = 3
        ARIYAN_A9X[86] = "OpenGLES2"
        ARIYAN_A9X[87] = 4095
        ARIYAN_A9X[88] = 8
        ARIYAN_A9X[90] = "Dhaka"
        ARIYAN_A9X[91] = "C"
        ARIYAN_A9X[92] = 8275
        ARIYAN_A9X[93] = "android"
        ARIYAN_A9X[94] = "KqsHTykz1XBsfccARJSxYfdKw6dK6AInm/WiC1b9HlKGY07MKTY1Ox4IlqPSh0HL7zhh8rOXQaA5iQO8RQnaFYqWqVMogItwQCHAtpYtwIyhWJzQ"
        ARIYAN_A9X[95] = 111207
        ARIYAN_A9X[96] = '{"cur_rate":[60,90,120],"support_etc2":false}'
        ARIYAN_A9X[97] = 1
        ARIYAN_A9X[99] = "4"
        ARIYAN_A9X[100] = "4"
        ARIYAN_A9X[102] = bytes.fromhex("4a00124f025c0f0231")
        ARIYAN_A9X[103] = 1
        ARIYAN_A9X[104] = 44246
        ARIYAN_A9X[105] = 1
        ARIYAN_A9X[106] = "https://dl-bs.ggpolarbear.com/live/ABHotUpdates/|https://core-bs.ggpolarbear.com/live/ABHotUpdates/|ac2c27398b1d5d95a4b6b6e04fa94066"
        ARIYAN_A9X[107] = "1.7808b26c4b1c200c"

    raw = build_proto(ARIYAN_A9X)
    try:
        return encrypt_bytes(raw), rand_ip
    except Exception:
        return raw, rand_ip


def build_login_and_data_payloads(
    access_token: str,
    open_id: str,
    platform: Any,
    game_version: str,
    lang_code: str = "en",
    region: str = "BD",
    client_ip: Optional[str] = None,
    device_id: Optional[str] = None,
    device_profile: Optional[Dict[str, Any]] = None,
) -> Tuple[bytes, bytes]:
    enc_login, _ = build_majorlogin_payload(
        open_id=open_id,
        access_token=access_token,
        region=region,
        client_ver=str(game_version or FALLBACK_APP_VERSION),
        device_id=device_id,
        client_ip=client_ip,
        lang_code=lang_code,
    )
    return enc_login, enc_login


# ═══════════════════════════════════════════════════════════════
#  IN-GAME HOMER EQUIP & PROFILE BUNDLE (_do_c_bundle)
# ═══════════════════════════════════════════════════════════════
def _client_headers(jwt: str, surl: str, rel_ver: str) -> dict:
    host = surl.replace("https://", "").replace("http://", "").split("/")[0]
    return {
        "authorization": f"Bearer {jwt}",
        "x-ga": "v1 1",
        "content-type": "application/x-www-form-urlencoded",
        "accept-encoding": "deflate, gzip",
        "releaseversion": str(rel_ver),
        "user-agent": "UnityPlayer/2022.3.47f1 (UnityWebRequest/1.0, libcurl/8.5.0-DEV)",
        "accept": "*/*",
        "x-unity-version": "2022.3.47f1",
        "host": host,
    }


def _do_c_bundle(session: requests.Session, jwt: str, surl: str, rel_ver: str) -> bool:
    """Homer Equip + ClaimAvatar + ChooseHeadPic"""
    try:
        hdrs = _client_headers(jwt, surl, rel_ver)
        # 1) GiveAccountNewbieRoles + SelectPresetLoadout (Homer 5506)
        p1 = encrypt_bytes(build_proto({1: 1}))
        r1 = session.post(f"{surl}/GiveAccountNewbieRoles", headers=hdrs, data=p1, timeout=12, verify=False)
        time.sleep(0.3)
        homer_fields = {
            1: {1: 102000037},
            2: {1: 102000037, 2: 50462976, 3: 414929892933512066, 4: 0},
            6: {1: {1: 1, 2: 102000037, 3: {1: 3, 2: SKILL_HOMOR}, 6: "PRESET 1", 7: 1}},
            11: 1,
        }
        p2 = encrypt_bytes(build_proto(homer_fields))
        r2 = session.post(f"{surl}/SelectPresetLoadout", headers=hdrs, data=p2, timeout=12, verify=False)
        # 2) ClaimAvatarProficiencyAward
        r3 = session.post(f"{surl}/ClaimAvatarProficiencyAward", headers=hdrs, data=CLAIM_AVATAR_DATA, timeout=12, verify=False)
        # 3) ChooseHeadPic
        r4 = session.post(f"{surl}/ChooseHeadPic", headers=hdrs, data=CHOOSE_HEADPIC_DATA, timeout=12, verify=False)
        return (
            r1.status_code == 200
            and r2.status_code == 200
            and r3.status_code == 200
            and r4.status_code == 200
        )
    except Exception:
        return False


def _save_device_entry(uid_key: str, google_ad_id: str, client_ip: str, region: str = "BD") -> None:
    reg = str(region or "BD").upper()
    with _FILE_LOCK:
        try:
            devs = {}
            if os.path.exists(DEVICES_FILE):
                with open(DEVICES_FILE, "r", encoding="utf-8") as f:
                    d = json.load(f)
                    if isinstance(d, dict):
                        devs = d
            if reg in ("IND", "IN"):
                entry = {
                    "unique_device_id": google_ad_id,
                    "client_ip": client_ip,
                    "brand": "samsung",
                    "model": "samsung SM-A155F",
                    "gpu_renderer": "Mali-G57 MC2",
                    "gpu_version": "OpenGL ES 3.2 v1.r38p1",
                    "system_software": "Android OS 14 / API-34 (UP1A.231005.007/E156BXXS6AYD4)",
                }
            else:
                entry = {
                    "unique_device_id": google_ad_id,
                    "client_ip": client_ip,
                    "brand": "HONOR",
                    "model": "HONOR LGN-LX2",
                    "gpu_renderer": "Adreno (TM) 610",
                    "gpu_version": "OpenGL ES 3.2 V@0615.98 (GIT@0c393b63cf, I94e2bd5684, 1746191168) (Date:05/02/25)",
                    "system_software": "Android OS 15 / API-35 (HONORLGN-L42/9.0.0.226C636E10R2P2)",
                }
            devs[str(uid_key)] = entry
            tmp = DEVICES_FILE + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(devs, f, indent=2)
            os.replace(tmp, DEVICES_FILE)
        except Exception:
            pass


def save_accounts(accounts: List[Dict[str, Any]]) -> Tuple[int, int, int, int]:
    with _FILE_LOCK:
        existing = []
        if os.path.exists(ACCOUNT_JSON_PATH):
            try:
                with open(ACCOUNT_JSON_PATH, "r", encoding="utf-8") as f:
                    existing = json.load(f) or []
            except Exception:
                existing = []

        have_json = {str(a.get("uid")) for a in existing if isinstance(a, dict)}
        json_added = 0
        for a in accounts:
            if str(a["uid"]) in have_json:
                continue
            clean_entry = {k: v for k, v in a.items() if k != "actions"}
            existing.append(clean_entry)
            have_json.add(str(a["uid"]))
            json_added += 1

        tmp_json = ACCOUNT_JSON_PATH + ".tmp"
        with open(tmp_json, "w", encoding="utf-8") as f:
            json.dump(existing, f, indent=2, ensure_ascii=False)
        os.replace(tmp_json, ACCOUNT_JSON_PATH)

        have_txt = set()
        if os.path.exists(ACCOUNT_TXT_PATH):
            try:
                with open(ACCOUNT_TXT_PATH, "r", encoding="utf-8") as f:
                    for line in f:
                        if ":" in line:
                            have_txt.add(line.strip().split(":", 1)[0])
            except Exception:
                pass

        txt_added = 0
        with open(ACCOUNT_TXT_PATH, "a", encoding="utf-8") as f:
            for a in accounts:
                u = str(a["uid"])
                if u in have_txt:
                    continue
                f.write(f"{u}:{a['password']}\n")
                have_txt.add(u)
                txt_added += 1

        return json_added, len(existing), txt_added, len(have_txt)


# ═══════════════════════════════════════════════════════════════
#  REGISTER ONE (Jɪʜᴀᴅ Name + Verify + Homer Equip)
# ═══════════════════════════════════════════════════════════════
def register_one(region="BD", vc=None, opts=None, active_mode: bool = True):
    opts = opts if opts is not None else {"c_bundle": True}
    reg = str(region or "BD").upper()
    lang_reg = REGION_LANG_MAP.get(reg, "bn")
    aliases = REGION_ALIASES.get(reg, [reg])
    server_name = "INDIA" if reg in ("IND", "IN") else "BANGLADESH"

    if vc:
        rel_ver, remote_v, major_base, api_base, appv = vc
    else:
        rel_ver, remote_v, major_base, api_base, appv = check_version(reg)
    client_ver = remote_v or appv

    session = make_session()
    try:
        name = _make_ariyan_name()
        password = generate_password()
        ua = random_ua(reg, appv)
        dev_id = _random_device_id()

        # ── Step 1: guest:register ──
        reg_payload = '{"app_id":100067,"client_type":2,"password":"%s","source":2}' % password
        rh = dict(REG_HEADERS)
        rh["Host"] = api_base.replace("https://", "").replace("http://", "").split("/")[0]
        rh["User-Agent"] = ua
        rh["Cookie"] = COOKIE
        rh["Authorization"] = f"Signature {gen_signature(reg_payload)}"
        r = session.post(f"{api_base}/api/v2/oauth/guest:register", headers=rh, data=reg_payload, timeout=15, verify=False)
        if r.status_code in (429, 503):
            return "RATE_LIMIT"
        if r.status_code != 200:
            return None
        j = r.json()
        if j.get("code") != 0:
            return None
        uid = j["data"]["uid"]

        # ── Step 2: token:grant ──
        tok_payload = (
            '{"client_id":100067,"client_secret":"%s","client_type":2,'
            '"device_id":"%s","password":"%s","response_type":"token","uid":%s}'
        ) % (API_HEX_KEY, dev_id, password, uid)
        th = dict(rh)
        th["Authorization"] = f"Signature {gen_signature(tok_payload)}"
        r = session.post(f"{api_base}/api/v2/oauth/guest/token:grant", headers=th, data=tok_payload, timeout=15, verify=False)
        if r.status_code in (429, 503):
            return "RATE_LIMIT"
        if r.status_code != 200:
            return None
        j = r.json()
        if j.get("code") != 0:
            return None
        access_token = j["data"]["access_token"]
        open_id = j["data"]["open_id"]

        # ── Step 3: MajorRegister (Jɪʜᴀᴅ + superscript number) ──
        mh = dict(MAJOR_HEADERS)
        mh["User-Agent"] = ua
        mh["ReleaseVersion"] = str(rel_ver)
        mh["X-GA-SV"] = str(int(time.time()))
        mh["Authorization"] = f"Bearer {access_token}"

        registered_name = None
        for cand_name in (name, _make_ariyan_name(), _make_ariyan_name()):
            proto = build_proto({
                1: cand_name, 2: access_token, 3: open_id, 5: 102000007, 6: 4, 7: 1, 13: 1,
                14: build_field_14(open_id), 15: lang_reg, 16: 1, 22: FIELD_22,
            })
            enc_reg = encrypt_bytes(proto)
            mr = session.post(f"{major_base}/MajorRegister", headers=mh, data=enc_reg, timeout=15, verify=False)
            if mr.status_code == 200:
                registered_name = cand_name
                break
        if not registered_name:
            return None
        name = registered_name

        # ── Step 4: MajorLogin ──
        google_ad_id = f"Google|{uuid.uuid4()}"
        enc_login, used_ip = build_majorlogin_payload(
            open_id, access_token, region=reg, client_ver=client_ver, device_id=google_ad_id
        )
        if not enc_login:
            return None
        _save_device_entry(uid, google_ad_id, used_ip, region=reg)
        _save_device_entry(open_id, google_ad_id, used_ip, region=reg)

        r = session.post(f"{major_base}/MajorLogin", headers=mh, data=enc_login, timeout=15, verify=False)
        if r.status_code != 200:
            return None

        parsed = extract_major_login(r.content)
        if parsed and parsed.get("jwt"):
            token = parsed["jwt"]
            surl = parsed.get("url")
            acc_id = parsed.get("account_id")
        else:
            m = re.search(rb"eyJ[A-Za-z0-9_\-]+\.[A-Za-z0-9_\-]+\.[A-Za-z0-9_\-]+", r.content)
            if not m:
                return None
            token = m.group(0).decode("utf-8", errors="ignore")
            surl = None
            acc_id = None

        # ── ChooseRegion ──
        if not surl:
            chosen = None
            ch_hdr = dict(MAJOR_HEADERS)
            ch_hdr["User-Agent"] = ua
            ch_hdr["ReleaseVersion"] = str(rel_ver)
            ch_hdr["X-GA-SV"] = str(int(time.time()))
            ch_hdr["Authorization"] = f"Bearer {token}"
            for reg_try in aliases:
                cr_enc = encrypt_bytes(build_proto({1: reg_try}))
                cr = session.post(f"{major_base}/ChooseRegion", headers=ch_hdr, data=cr_enc, timeout=15, verify=False)
                if cr.status_code == 200:
                    chosen = reg_try
                    break
            if not chosen:
                return None
            time.sleep(0.3)
            r2 = session.post(f"{major_base}/MajorLogin", headers=mh, data=enc_login, timeout=15, verify=False)
            p2 = extract_major_login(r2.content) if r2.status_code == 200 else None
            if p2 and p2.get("url"):
                token = p2.get("jwt") or token
                surl = p2["url"]
                acc_id = p2.get("account_id") or acc_id
                parsed = p2
            else:
                return None

        if not surl.startswith(("http://", "https://")):
            surl = "https://" + surl
        surl = surl.rstrip("/")

        # ── Step 5: GetLoginData (In-Game Verify) ──
        gld_hdr = dict(MAJOR_HEADERS)
        gld_hdr["User-Agent"] = ua
        gld_hdr["ReleaseVersion"] = str(rel_ver)
        gld_hdr["X-GA-SV"] = str(int(time.time()))
        gld_hdr["Authorization"] = f"Bearer {token}"

        gr = session.post(f"{surl}/GetLoginData", headers=gld_hdr, data=enc_login, timeout=15, verify=False)
        if (gr.status_code != 200 or not gr.content) and reg in ("IND", "IN") and "clientbp.freefireind.in" not in surl:
            gr = session.post("https://clientbp.freefireind.in/GetLoginData", headers=gld_hdr, data=enc_login, timeout=15, verify=False)
            if gr.status_code == 200 and gr.content:
                surl = "https://clientbp.freefireind.in"
        if gr.status_code != 200 or not gr.content:
            return None

        ld = None
        for off in [0, 64, 48, 32, 80, 16, 128, 8, 96]:
            if off >= len(gr.content):
                continue
            c = dec_proto(gr.content[off:])
            if c and len(c) >= 3:
                ld = c
                break
        if not ld:
            return None

        try:
            level = int(ld.get(6, 1) or 1)
        except Exception:
            level = 1
        try:
            exp = int(ld.get(7, 0) or 0)
        except Exception:
            exp = 0

        acc_id = acc_id or ld.get(1) or ld.get(5)
        if not acc_id:
            try:
                pb = token.split(".")[1]
                pad_ = "=" * (4 - len(pb) % 4)
                dj = json.loads(base64.urlsafe_b64decode(pb + pad_))
                acc_id = dj.get("account_id") or dj.get("external_id") or dj.get("uid")
            except Exception:
                acc_id = None
        if not acc_id:
            return None

        func_addrs = ld.get(14) if isinstance(ld.get(14), str) else ("" if reg in ("IND", "IN") else "202.81.106.94:39699")
        info_addrs = ld.get(32) if isinstance(ld.get(32), str) else ("" if reg in ("IND", "IN") else "202.81.106.13:39801")

        aes_ak_raw = (parsed or {}).get("key")
        iv_i_raw = (parsed or {}).get("iv")
        ak_hex = aes_ak_raw.hex() if isinstance(aes_ak_raw, (bytes, bytearray)) and len(aes_ak_raw) == 16 else ""
        iv_hex = iv_i_raw.hex() if isinstance(iv_i_raw, (bytes, bytearray)) and len(iv_i_raw) == 16 else ""
        st_val = int((parsed or {}).get("server_time") or time.time())

        # ── Step 6: Homer Equip (_do_c_bundle) ──
        homer_ok = False
        if opts.get("c_bundle", True):
            homer_ok = _do_c_bundle(session, token, surl, rel_ver)

        return {
            "uid": str(uid),
            "password": password,
            "account_id": str(acc_id),
            "name": name,
            "region": reg,
            "server": server_name,
            "level": level,
            "exp": exp,
            "ip": used_ip,
            "device_id": dev_id,
            "jwt_token": token,
            "access_token": access_token,
            "server_url": surl,
            "functional_addrs": func_addrs,
            "informational_addrs": info_addrs,
            "server_time": st_val,
            "aes_ak": ak_hex,
            "iv_i": iv_hex,
            "homer_equipped": homer_ok,
            "activation": bool(active_mode),
            "activated": bool(active_mode),
            "status": "ACTIVE" if active_mode else "NON-ACTIVE",
            "date_created": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }
    except Exception:
        return None
    finally:
        try:
            session.close()
        except Exception:
            pass


# ═══════════════════════════════════════════════════════════════
#  app.py ADAPTER CLASS (AccountGenerator)
# ═══════════════════════════════════════════════════════════════
class AccountGenerator:
    @classmethod
    def create_one(
        cls,
        region: str = "BD",
        prefix: str = "JXE",
        session: Optional[requests.Session] = None,
        custom_password: Optional[str] = None,
        output_filename: Optional[str] = None,
        active_mode: bool = True,
        callback=None,
    ) -> Optional[Dict[str, Any]]:
        vc = check_version(region)
        for _ in range(3):
            res = register_one(region=region, vc=vc, opts={"c_bundle": True}, active_mode=active_mode)
            if isinstance(res, dict):
                save_accounts([res])
                return res
            if res == "RATE_LIMIT":
                if callback:
                    callback("[429 RATE LIMIT] Backing off 15s...")
                time.sleep(15.0)
            else:
                time.sleep(0.3)
        return None

    @classmethod
    def generate_batch(
        cls,
        count: int = 4,
        region: str = "BD",
        prefix: str = "JXE",
        active_mode: bool = True,
        callback=None,
    ) -> List[Dict[str, Any]]:
        results: List[Dict[str, Any]] = []
        cb_lock = threading.Lock()
        lock = threading.Lock()
        stop = threading.Event()
        state_ctl = {"fails": 0, "rl_rounds": 0, "cooldown_until": 0.0}

        def _emit(msg: str):
            if callback:
                with cb_lock:
                    callback(msg)

        vc = check_version(region)
        _emit(f"Initializing Jɪʜᴀᴅ Active Guest Generation ({count} accounts, Region: {region})...")

        def _worker():
            while not stop.is_set():
                with lock:
                    if len(results) >= count:
                        stop.set()
                        return
                    wait_sec = state_ctl["cooldown_until"] - time.time()
                if wait_sec > 0:
                    time.sleep(min(wait_sec, 1.0))
                    continue

                res = register_one(region=region, vc=vc, opts={"c_bundle": True}, active_mode=active_mode)
                if isinstance(res, dict):
                    with lock:
                        state_ctl["fails"] = 0
                        state_ctl["rl_rounds"] = 0
                        if len(results) >= count:
                            stop.set()
                            return
                        results.append(res)
                        n = len(results)
                    h_tag = " | Homer:OK" if res.get("homer_equipped") else ""
                    _emit(f"[OK] [Account {n}/{count}] Created: {res['name']} | UID: {res['uid']} | Lv.{res['level']}{h_tag}")
                elif res == "RATE_LIMIT":
                    with lock:
                        now = time.time()
                        if now >= state_ctl["cooldown_until"]:
                            state_ctl["rl_rounds"] += 1
                            if state_ctl["rl_rounds"] > 4:
                                stop.set()
                                return
                            cd = min(15 * state_ctl["rl_rounds"], 45)
                            state_ctl["cooldown_until"] = now + cd
                            _emit(f"[429 RATE LIMIT] Cooldown {cd}s...")
                    time.sleep(1.0)
                else:
                    with lock:
                        state_ctl["fails"] += 1
                        if state_ctl["fails"] >= 20:
                            stop.set()
                            return
                    time.sleep(0.3)

        num_threads = min(3, max(1, count))
        threads = [threading.Thread(target=_worker, daemon=True) for _ in range(num_threads)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        if results:
            save_accounts(results)

        _emit(f"Generated {len(results)}/{count} accounts successfully.")
        return results[:count]


if __name__ == "__main__":
    def _cb(m):
        print(f"[*] {m}")
    accs = AccountGenerator.generate_batch(count=4, region="BD", callback=_cb)
    print(f"Done: {len(accs)} accounts")
