# -*- coding: utf-8 -*-
# ==============================================================================
#  guest_generator.py — JXE Guest Generator (demogen.py powered, FIXED)
#  Provides: AccountGenerator.generate_batch(), build_login_and_data_payloads()
#  Compatible with app.py (JXE BR RANK GLORY)
#  FIX: server_time sync, fresh token, functional_addrs extraction
# ==============================================================================

import base64
import hashlib
import hmac
import json
import os
import random
import re
import string
import sys
import time
import uuid
from datetime import datetime, timezone, timedelta

import requests
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad
import urllib3
urllib3.disable_warnings()

try:
    from google_play_scraper import app as play_scraper
except Exception:
    play_scraper = None

REGION_LANG_MAP = {"BD": "bn", "IND": "hi", "ID": "id", "VN": "vi", "TH": "th",
                   "PK": "ur", "TW": "zh", "RU": "ru", "SAC": "es", "BR": "pt",
                   "NA": "en", "SG": "en", "US": "en", "ME": "ar"}
REGION_ALIASES = {"BD": ["BD"], "IND": ["IND", "IN"]}

_SUP = {'0': '\u2070', '1': '\u00b9', '2': '\u00b2', '3': '\u00b3',
        '4': '\u2074', '5': '\u2075', '6': '\u2076', '7': '\u2077',
        '8': '\u2078', '9': '\u2079'}
_STYLIZED = "Jɪʜᴀᴅ"
PASSWORD_PREFIX = "JIHAD_BHAI_TOP"


def _make_name():
    d = ''.join(random.choice(string.digits) for _ in range(6))
    return _STYLIZED + ''.join(_SUP[c] for c in d)


def generate_password():
    s = ''.join(random.choice(string.ascii_letters + string.digits) for _ in range(8))
    return f"{PASSWORD_PREFIX}{s}"


AES_KEY = bytes([89, 103, 38, 116, 99, 37, 68, 69, 117, 104, 54, 37, 90, 99, 94, 56])
AES_IV = bytes([54, 111, 121, 90, 68, 114, 50, 50, 69, 51, 121, 99, 104, 106, 77, 37])


def gen_signature(payload):
    return hmac.new(
        b"2ee44819e9b4598845141067b281621874d0d5d7af9d8f7e00c1e54715b7d1e3",
        payload.encode(), hashlib.sha256
    ).hexdigest()


def encrypt_bytes(raw_bytes):
    return AES.new(AES_KEY, AES.MODE_CBC, AES_IV).encrypt(pad(raw_bytes, AES.block_size))


def encode_varint(n):
    if n < 0:
        return b''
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


def create_field(fn, v):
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
    return b''


def build_proto(d):
    return b''.join(create_field(k, v) for k, v in d.items())


def dec_varint(data, off):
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


def extract_raw_fields(data):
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


def dec_proto(data):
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


_XOR_KEYSTREAM = bytes([
    0x30, 0x30, 0x30, 0x32, 0x30, 0x31, 0x37, 0x30, 0x30, 0x30, 0x30, 0x30, 0x32, 0x30, 0x31, 0x37,
    0x30, 0x30, 0x30, 0x30, 0x30, 0x32, 0x30, 0x31, 0x37, 0x30, 0x30, 0x30, 0x30, 0x30, 0x32, 0x30,
])


def build_field_14(open_id):
    ob = open_id.encode('utf-8')
    return bytes([ob[i] ^ _XOR_KEYSTREAM[i % 32] for i in range(len(ob))])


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

FALLBACK_APP_VERSION = "1.134.14"
FALLBACK_RELEASE_VERSION = "OB55"
FALLBACK_API_BASE = "https://100067.connect.garena.com"
FALLBACK_MAJOR_BASE = "https://loginbp.ppmainecoonghj.com"
API_HEX_KEY = "2ee44819e9b4598845141067b281621874d0d5d7af9d8f7e00c1e54715b7d1e3"

SKILL_HOMOR = 5506
CLAIM_AVATAR_DATA = bytes.fromhex("27D278C557914A29991290FC2DC8F6D2")
CHOOSE_HEADPIC_DATA = bytes.fromhex("9BB7A317CD235254FED71EC2EBA1E718")
EMOTE_DATA = bytes.fromhex("CAF683222A25C7BEFEB51F59544DB313")

REG_HEADERS = {
    "Connection": "Keep-Alive", "Accept": "application/json", "Accept-Encoding": "gzip",
    "Content-Type": "application/json; charset=utf-8", "Host": "100067.connect.garena.com",
}
COOKIE = ("datadome=y23Z3X17pgkMHEt5zY8dqxC6BIf7WJMgC0RXNbqifHT7t9zajKe_hegFb1Ie9_7Jix"
          "Xpz7FRGVodOn~mWPk_NrqIIhUOXDYqKOahzoRQcyEy77GWEMcdA9_MqPJeM5qv")
MAJOR_HEADERS = {
    "User-Agent": "UnityPlayer/2018.4.12f1 (UnityWebRequest/1.0, libcurl/8.5.0-DEV)",
    "Accept-Encoding": "deflate, gzip", "X-GA-SV": "1789535859", "Authorization": "Bearer",
    "X-GA": "v1 1", "ReleaseVersion": FALLBACK_RELEASE_VERSION,
    "Content-Type": "application/octet-stream",
    "X-Unity-Version": "2018.4.12f1",
}


def make_session():
    s = requests.Session()
    s.verify = False
    from requests.adapters import HTTPAdapter
    from urllib3.util.retry import Retry
    r = Retry(total=0, connect=0, read=0, redirect=0, status=0,
              backoff_factor=0.0, status_forcelist=[], allowed_methods=None)
    ad = HTTPAdapter(max_retries=r, pool_connections=20, pool_maxsize=40)
    s.mount('https://', ad)
    s.mount('http://', ad)
    return s


_VC_CACHE = {"ts": 0.0, "data": None}
_VC_TTL = 3600.0


def check_version(region="BD"):
    now = time.time()
    if _VC_CACHE["data"] and (now - _VC_CACHE["ts"]) < _VC_TTL:
        return _VC_CACHE["data"]

    region_up = str(region or "BD").upper()
    appv = FALLBACK_APP_VERSION
    if play_scraper:
        try:
            av = play_scraper('com.dts.freefireth').get('version')
            if av:
                appv = av
        except Exception:
            pass

    aliases = REGION_ALIASES.get(region_up, [region_up])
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
                _VC_CACHE["ts"] = now
                _VC_CACHE["data"] = res
                return res
            except Exception:
                pass

    res = (FALLBACK_RELEASE_VERSION, FALLBACK_APP_VERSION,
           FALLBACK_MAJOR_BASE, FALLBACK_API_BASE, FALLBACK_APP_VERSION)
    _VC_CACHE["ts"] = now
    _VC_CACHE["data"] = res
    return res


def random_ua(region="BD", appv=FALLBACK_APP_VERSION):
    reg = str(region or "BD").upper()
    if reg in ("IND", "IN"):
        dev = random.choice(["SM-A155F", "SM-S918B", "OnePlus 11", "Xiaomi 13 Pro"])
        return f"GarenaMSDK/4.0.44({dev} ;Android 14;hi;IND;app {appv} 2019118525;)"
    return f"GarenaMSDK/4.0.44(HONOR LGN-LX2 ;Android 15;bn;BD;app {appv} 2019118525;)"


def get_fast_time_str():
    tz_bd = timezone(timedelta(hours=6))
    return datetime.now(tz_bd).strftime("%Y-%m-%d %H:%M:%S")


def _random_ip(region="BD"):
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


def _random_device_id():
    return f"02-{uuid.uuid4()}"


def build_majorlogin_payload(open_id, access_token, region="BD", client_ver=None):
    ts_str = get_fast_time_str()
    reg = str(region or "BD").upper()
    rand_ip = _random_ip(reg)
    rand_ad_id = f"Google|{uuid.uuid4()}"

    P = {}

    if reg in ("IND", "IN"):
        ver = client_ver or FALLBACK_APP_VERSION
        P[3] = ts_str
        P[4] = "free fire"
        P[5] = 1
        P[7] = ver
        P[8] = "Android OS 14 / API-34 (UP1A.231005.007/E156BXXS6AYD4)"
        P[9] = "Handheld"
        P[10] = "airtel"
        P[11] = "CarrierDataNetwork"
        P[12] = 2340
        P[13] = 1080
        P[14] = "295"
        P[15] = "ARM64 FP ASIMD AES | 2200 | 8"
        P[16] = 5586
        P[17] = "Mali-G57 MC2"
        P[18] = "OpenGL ES 3.2 v1.r38p1"
        P[19] = rand_ad_id
        P[20] = rand_ip
        P[21] = "en"
        P[22] = str(open_id)
        P[23] = "4"
        P[24] = "Handheld"
        P[25] = "samsung SM-A155F"
        P[26] = "IND"
        P[29] = str(access_token)
        P[30] = 1
        P[41] = "airtel"
        P[42] = "4G"
        P[57] = "7428b253defc164018c604a1ebbfebdf"
        P[60] = 108009
        P[61] = 3859
        P[62] = 5023
        P[64] = 3987
        P[65] = 108009
        P[66] = 3987
        P[67] = 108009
        P[70] = 4
        P[73] = 3
        P[74] = "/data/app/~~OlJmIW-Yzl-44x2WnJP4Nw==/com.garena.game.ffi-_eDk_pQQMiFk1YUeqwJBvQ==/lib/arm64"
        P[76] = 3
        P[77] = "dd9d4c174e0472d34b7fd34bd5924bc9|/data/app/~~OlJmIW-Yzl-44x2WnJP4Nw==/com.garena.game.ffi-_eDk_pQQMiFk1YUeqwJBvQ==/base.apk"
        P[78] = 3
        P[79] = 2
        P[81] = "64"
        P[83] = "2019121269"
        P[85] = 3
        P[86] = "OpenGLES2"
        P[87] = 8191
        P[88] = 4
        P[90] = "Coimbatore"
        P[91] = "TN"
        P[92] = 9570
        P[93] = "android"
        P[94] = "KqsHT54jON6bxITmlrRyOrXWBqKqZ4BoqPzT/mhtriAfRt2dt7gC8pnAJfj11alcEUA5sD8BshSYQhxXT9RFmU6YzcI1FKK4MwxJcF4+kvelPD1H"
        P[95] = 111207
        P[96] = '{"cur_rate":null,"support_etc2":false}'
        P[97] = 1
        P[99] = "4"
        P[100] = "4"
        P[104] = 11921
        P[105] = 1
        P[106] = "https://dl-tata.freefireind.in/live/ABHotUpdates/|https://core-tata.freefireind.in/live/ABHotUpdates/|dff941d41e6e3a9e76f05ed71fdc8d87"
        P[107] = "1.6168622e0868ddbd"
    else:
        ver = client_ver or FALLBACK_APP_VERSION
        P[3] = ts_str
        P[4] = "free fire"
        P[5] = 1
        P[7] = ver
        P[8] = "Android OS 15 / API-35 (HONORLGN-L42/9.0.0.226C636E10R2P2)"
        P[9] = "Handheld"
        P[10] = "airtel"
        P[11] = "CarrierDataNetwork"
        P[12] = 1610
        P[13] = 720
        P[14] = "272"
        P[15] = "ARM64 FP ASIMD AES | 5606 | 8"
        P[16] = 7659
        P[17] = "Adreno (TM) 610"
        P[18] = "OpenGL ES 3.2 V@0615.98 (GIT@0c393b63cf, I94e2bd5684, 1746191168) (Date:05/02/25)"
        P[19] = rand_ad_id
        P[20] = rand_ip
        P[21] = "en"
        P[22] = str(open_id)
        P[23] = "8"
        P[24] = "Handheld"
        P[25] = "HONOR LGN-LX2"
        P[26] = "BD"
        P[29] = str(access_token)
        P[30] = 1
        P[41] = "airtel"
        P[42] = "2G"
        P[57] = "7428b253defc164018c604a1ebbfebdf"
        P[60] = 105308
        P[61] = 77339
        P[62] = 2425
        P[64] = 77467
        P[65] = 105308
        P[66] = 77467
        P[67] = 105308
        P[73] = 2
        P[74] = "/data/app/~~vedwAbbHwtiShSYZg7WYSg==/com.dts.freefireth-wUl0d9zHDdl9ByuesHW2xQ==/lib/arm64"
        P[76] = 1
        P[77] = "b8e0cd5e295eee42f5860d3c86e483dd|/data/app/~~vedwAbbHwtiShSYZg7WYSg==/com.dts.freefireth-wUl0d9zHDdl9ByuesHW2xQ==/base.apk"
        P[78] = 3
        P[79] = 2
        P[81] = "64"
        P[83] = "2019121229"
        P[85] = 3
        P[86] = "OpenGLES2"
        P[87] = 4095
        P[88] = 8
        P[90] = "Dhaka"
        P[91] = "C"
        P[92] = 8275
        P[93] = "android"
        P[94] = "KqsHTykz1XBsfccARJSxYfdKw6dK6AInm/WiC1b9HlKGY07MKTY1Ox4IlqPSh0HL7zhh8rOXQaA5iQO8RQnaFYqWqVMogItwQCHAtpYtwIyhWJzQ"
        P[95] = 111207
        P[96] = '{"cur_rate":[60,90,120],"support_etc2":false}'
        P[97] = 1
        P[99] = "4"
        P[100] = "4"
        P[102] = bytes.fromhex("4a00124f025c0f0231")
        P[103] = 1
        P[104] = 44246
        P[105] = 1
        P[106] = "https://dl-bs.ggpolarbear.com/live/ABHotUpdates/|https://core-bs.ggpolarbear.com/live/ABHotUpdates/|ac2c27398b1d5d95a4b6b6e04fa94066"
        P[107] = "1.7808b26c4b1c200c"

    raw = build_proto(P)
    try:
        return encrypt_bytes(raw), rand_ip
    except Exception:
        return raw, rand_ip


def extract_major_login(ml_resp):
    if not ml_resp or len(ml_resp) <= 32:
        return None
    cands = ([ml_resp[64:], ml_resp] if (len(ml_resp) > 64 and ml_resp[0] != 0x0a)
             else [ml_resp, ml_resp[64:]])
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
                "key": rf.get(22),
                "iv": rf.get(23),
                "server_time": rf.get(21) if isinstance(rf.get(21), int) else None,
            }
    return None


def _client_headers(jwt, surl, rel_ver):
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


def _do_c_bundle(session, jwt, surl, rel_ver):
    try:
        hdrs = _client_headers(jwt, surl, rel_ver)
        p1 = encrypt_bytes(build_proto({1: 1}))
        r1 = session.post(f"{surl}/GiveAccountNewbieRoles", headers=hdrs, data=p1, timeout=12, verify=False)
        time.sleep(0.25)
        homer_fields = {
            1: {1: 102000037},
            2: {1: 102000037, 2: 50462976, 3: 414929892933512066, 4: 0},
            6: {1: {1: 1, 2: 102000037, 3: {1: 3, 2: SKILL_HOMOR}, 6: "PRESET 1", 7: 1}},
            11: 1,
        }
        p2 = encrypt_bytes(build_proto(homer_fields))
        r2 = session.post(f"{surl}/SelectPresetLoadout", headers=hdrs, data=p2, timeout=12, verify=False)
        r3 = session.post(f"{surl}/ClaimAvatarProficiencyAward", headers=hdrs, data=CLAIM_AVATAR_DATA, timeout=12, verify=False)
        r4 = session.post(f"{surl}/ChooseHeadPic", headers=hdrs, data=CHOOSE_HEADPIC_DATA, timeout=12, verify=False)
        return (r1.status_code == 200 and r2.status_code == 200
                and r3.status_code == 200 and r4.status_code == 200)
    except Exception:
        return False


def _do_emote(session, jwt, surl, rel_ver):
    try:
        host = surl.replace("https://", "").replace("http://", "").split("/")[0]
        hdrs = {
            "Accept-Encoding": "gzip",
            "Authorization": f"Bearer {jwt}",
            "Connection": "Keep-Alive",
            "Content-Type": "application/x-www-form-urlencoded",
            "Expect": "100-continue",
            "ReleaseVersion": str(rel_ver),
            "User-Agent": "Dalvik/2.1.0 (Linux; U; Android 9; G011A Build/PI)",
            "X-GA": "v1 1",
            "X-Unity-Version": "2018.4.11f1",
            "Host": host,
        }
        r = session.post(f"{surl}/ChooseEmote", headers=hdrs, data=EMOTE_DATA, timeout=12, verify=False)
        return r.status_code == 200
    except Exception:
        return False


def _extract_addrs_from_login_data(ld):
    """GetLoginData-এর ডিক্ট থেকে functional/informational addrs আর server_time বের করা।"""
    def _as_str(v):
        if isinstance(v, str):
            return v.strip()
        if isinstance(v, bytes):
            try:
                return v.decode("utf-8", "ignore").strip()
            except Exception:
                return ""
        return ""

    func = _as_str(ld.get(14))
    info = _as_str(ld.get(32))
    st = None
    for k in (21, 2, 3, 9):
        v = ld.get(k)
        if isinstance(v, int) and v > 1000000000:
            st = v
            break
    return func or None, info or None, st


def register_one(region="BD", vc=None, opts=None):
    opts = opts or {}
    reg = str(region or "BD").upper()
    lang_reg = REGION_LANG_MAP.get(reg, "bn")
    aliases = REGION_ALIASES.get(reg, [reg])

    if vc:
        rel_ver, remote_v, major_base, api_base, appv = vc
    else:
        rel_ver, remote_v, major_base, api_base, appv = (
            FALLBACK_RELEASE_VERSION, FALLBACK_APP_VERSION,
            FALLBACK_MAJOR_BASE, FALLBACK_API_BASE, FALLBACK_APP_VERSION
        )
    client_ver = remote_v or appv

    session = make_session()
    try:
        name = _make_name()
        password = generate_password()
        ua = random_ua(reg, appv)
        dev_id = _random_device_id()

        reg_payload = '{"app_id":100067,"client_type":2,"password":"%s","source":2}' % password
        rh = dict(REG_HEADERS)
        rh["Host"] = api_base.replace("https://", "").replace("http://", "").split("/")[0]
        rh["User-Agent"] = ua
        rh["Cookie"] = COOKIE
        rh["Authorization"] = f"Signature {gen_signature(reg_payload)}"
        r = session.post(f"{api_base}/api/v2/oauth/guest:register",
                         headers=rh, data=reg_payload, timeout=15, verify=False)
        if r.status_code in (429, 503):
            return "RATE_LIMIT"
        if r.status_code != 200:
            return None
        j = r.json()
        if j.get("code") != 0:
            return None
        uid = j['data']['uid']

        tok_payload = ('{"client_id":100067,"client_secret":"%s","client_type":2,'
                       '"device_id":"%s","password":"%s","response_type":"token","uid":%s}'
                       ) % (API_HEX_KEY, dev_id, password, uid)
        th = dict(rh)
        th["Authorization"] = f"Signature {gen_signature(tok_payload)}"
        r = session.post(f"{api_base}/api/v2/oauth/guest/token:grant",
                         headers=th, data=tok_payload, timeout=15, verify=False)
        if r.status_code in (429, 503):
            return "RATE_LIMIT"
        if r.status_code != 200:
            return None
        j = r.json()
        if j.get("code") != 0:
            return None
        access_token = j['data']['access_token']
        open_id = j['data']['open_id']

        proto = build_proto({
            1: name, 2: access_token, 3: open_id, 5: 102000007, 6: 4, 7: 1, 13: 1,
            14: build_field_14(open_id), 15: lang_reg, 16: 1, 22: FIELD_22,
        })
        enc_reg = encrypt_bytes(proto)
        mh = dict(MAJOR_HEADERS)
        mh["User-Agent"] = ua
        mh["ReleaseVersion"] = str(rel_ver)
        mh["X-GA-SV"] = str(int(time.time()))
        mh["Authorization"] = f"Bearer {access_token}"
        r = session.post(f"{major_base}/MajorRegister",
                         headers=mh, data=enc_reg, timeout=15, verify=False)
        if r.status_code != 200:
            return None

        enc_login, used_ip = build_majorlogin_payload(open_id, access_token, region=reg, client_ver=client_ver)
        if not enc_login:
            return None
        r = session.post(f"{major_base}/MajorLogin",
                         headers=mh, data=enc_login, timeout=15, verify=False)
        if r.status_code != 200:
            return None

        parsed = extract_major_login(r.content)
        token = None
        surl = None
        acc_id = None
        server_time = int(time.time())

        if parsed and parsed.get("jwt"):
            token = parsed["jwt"]
            surl = parsed.get("url")
            acc_id = parsed.get("account_id")
            if parsed.get("server_time"):
                server_time = int(parsed["server_time"])
        else:
            m = re.search(rb"eyJ[A-Za-z0-9_\-]+\.[A-Za-z0-9_\-]+\.[A-Za-z0-9_\-]+", r.content)
            if not m:
                return None
            token = m.group(0).decode('utf-8', errors='ignore')

        if not surl:
            chosen = None
            ch_hdr = dict(MAJOR_HEADERS)
            ch_hdr["User-Agent"] = ua
            ch_hdr["ReleaseVersion"] = str(rel_ver)
            ch_hdr["X-GA-SV"] = str(int(time.time()))
            ch_hdr["Authorization"] = f"Bearer {token}"
            for reg_try in aliases:
                cr_enc = encrypt_bytes(build_proto({1: reg_try}))
                cr = session.post(f"{major_base}/ChooseRegion",
                                  headers=ch_hdr, data=cr_enc, timeout=15, verify=False)
                if cr.status_code == 200:
                    chosen = reg_try
                    break
            if not chosen:
                return None
            time.sleep(0.25)
            r2 = session.post(f"{major_base}/MajorLogin",
                              headers=mh, data=enc_login, timeout=15, verify=False)
            p2 = extract_major_login(r2.content) if r2.status_code == 200 else None
            if p2 and p2.get("url"):
                token = p2.get("jwt") or token
                surl = p2["url"]
                acc_id = p2.get("account_id") or acc_id
                if p2.get("server_time"):
                    server_time = int(p2["server_time"])
            else:
                return None

        if not surl.startswith(("http://", "https://")):
            surl = "https://" + surl
        surl = surl.rstrip("/")

        gld_hdr = dict(MAJOR_HEADERS)
        gld_hdr["User-Agent"] = ua
        gld_hdr["ReleaseVersion"] = str(rel_ver)
        gld_hdr["X-GA-SV"] = str(int(time.time()))
        gld_hdr["Authorization"] = f"Bearer {token}"
        gr = session.post(f"{surl}/GetLoginData",
                          headers=gld_hdr, data=enc_login, timeout=15, verify=False)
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
        try:
            likes = int(ld.get(8, 0) or 0)
        except Exception:
            likes = 0

        acc_id = acc_id or ld.get(1) or ld.get(5)
        if not acc_id:
            try:
                pb = token.split('.')[1]
                pad_ = '=' * (4 - len(pb) % 4)
                dj = json.loads(base64.urlsafe_b64decode(pb + pad_))
                acc_id = dj.get('account_id') or dj.get('external_id') or dj.get('uid')
            except Exception:
                acc_id = None
        if not acc_id:
            return None

        func_addrs, info_addrs, ld_st = _extract_addrs_from_login_data(ld)
        if ld_st and ld_st > 1000000000:
            server_time = ld_st

        if reg in ("IND", "IN"):
            func_addrs = func_addrs or "202.81.106.94:39699"
            info_addrs = info_addrs or "202.81.106.13:39801"
            if not (func_addrs and ":" in func_addrs):
                func_addrs = "202.81.106.94:39699"
        else:
            func_addrs = func_addrs or "202.81.106.94:39699"
            info_addrs = info_addrs or "202.81.106.13:39801"
            if not (func_addrs and ":" in func_addrs):
                func_addrs = "202.81.106.94:39699"

        if opts.get("c_bundle"):
            _do_c_bundle(session, token, surl, rel_ver)
        if opts.get("emote"):
            _do_emote(session, token, surl, rel_ver)

        return {
            "uid": str(uid),
            "password": password,
            "account_id": str(acc_id),
            "name": name,
            "nickname": name,
            "region": reg,
            "level": level,
            "exp": exp,
            "likes": likes,
            "ip": used_ip,
            "device_id": dev_id,
            "jwt_token": token,
            "token": token,
            "access_token": access_token,
            "server_url": surl,
            "functional_addrs": func_addrs,
            "informational_addrs": info_addrs,
            "server_time": server_time,
            "aes_ak": AES_KEY.hex(),
            "iv_i": AES_IV.hex(),
            "release_version": rel_ver,
            "client_version": client_ver,
            "date_created": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }
    except Exception:
        return None
    finally:
        try:
            session.close()
        except Exception:
            pass


class AccountGenerator:
    @staticmethod
    def generate_batch(count=4, region="BD", prefix="JXE",
                       active_mode=True, callback=None):
        def _cb(msg):
            if callback:
                try:
                    callback(str(msg))
                except Exception:
                    pass

        reg = str(region or "BD").upper()
        _cb(f"[GEN] Locking version for {reg}...")
        try:
            vc = check_version(reg)
        except Exception:
            vc = None

        opts = {}
        if active_mode:
            opts = {"c_bundle": True, "emote": True}

        accounts = []
        max_attempts = max(count * 6, 12)
        attempts = 0
        rate_limit_rounds = 0
        while len(accounts) < count and attempts < max_attempts:
            attempts += 1
            _cb(f"[GEN] Creating account {len(accounts) + 1}/{count} (attempt {attempts})...")
            try:
                res = register_one(region=reg, vc=vc, opts=opts)
            except Exception as e:
                _cb(f"[GEN] Error: {e}")
                res = None

            if isinstance(res, dict):
                accounts.append(res)
                rate_limit_rounds = 0
                _cb(f"[GEN] OK {len(accounts)}/{count} — UID {res['uid']} ({res['name']})")
            elif res == "RATE_LIMIT":
                rate_limit_rounds += 1
                if rate_limit_rounds > 5:
                    _cb("[GEN] Too many rate limits — stopping")
                    break
                cd = min(10 * rate_limit_rounds, 45)
                _cb(f"[GEN] Rate limited — cooling down {cd}s")
                time.sleep(cd)
            else:
                time.sleep(0.25)

        _cb(f"[GEN] Batch complete: {len(accounts)}/{count} accounts")
        return accounts


def build_login_and_data_payloads(access_token, open_id, platform, version,
                                  lang_code="en", region="BD",
                                  client_ip=None, device_id=None):
    enc_login, _ip = build_majorlogin_payload(
        open_id, access_token, region=region, client_ver=version
    )
    return enc_login, enc_login
