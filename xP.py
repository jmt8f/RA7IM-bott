# xP.py - Complete fixed version (مع xLogin + REGION + ACCOUNTS)
# ============================================================
# @KiraDevX | @zox_z7
# ============================================================

import requests, json, binascii, time, urllib3, base64, datetime, re, socket, threading, random, os, sys, uuid
from protobuf_decoder.protobuf_decoder import Parser
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad, unpad
from datetime import datetime
try:
    from google.protobuf.timestamp_pb2 import Timestamp
except Exception:
    Timestamp = None

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# ================== CONFIG ==================
REGION = 'ME'
LOGIN = 'https://loginbp.ppmainecoonghj.com'
CLIENT = 'https://clientbp.ppmainecoonghj.com'
OB = 'OB56'
VER = '1.135.3'

# ================== KEYS ==================
Key, Iv = (
    bytes([89, 103, 38, 116, 99, 37, 68, 69, 117, 104, 54, 37, 90, 99, 94, 56]),
    bytes([54, 111, 121, 90, 68, 114, 50, 50, 69, 51, 121, 99, 104, 106, 77, 37]),
)

LOGIN_KEY = bytes([52, 62, 33, 63, 68, 77, 70, 42, 52, 85, 43, 58, 84, 36, 46, 52])
LOGIN_IV  = bytes([116, 114, 117, 49, 42, 101, 78, 33, 116, 73, 67, 46, 98, 125, 106, 126])

# ================== ACCOUNTS ==================
ACCOUNTS = [
    {'id': '4681502454', 'password': 'BY_D5M-NDS86MCSW-BOT'},
    {'id': '8581770264', 'password': 'FFGLORY-MoImwxAfKa9OPQkjtd5i'},
    {'id': '8581770846', 'password': 'FFGLORY-hUqg1skjJASdIuu1qIGK'},
    {'id': '8581771466', 'password': 'FFGLORY-VPrBwsptsBH3ERF8Jd7r'},
]

# ================== AES ==================
def EnC_AEs(HeX):
    return AES.new(Key, AES.MODE_CBC, Iv).encrypt(pad(bytes.fromhex(HeX), AES.block_size)).hex()

def DEc_AEs(HeX):
    return unpad(AES.new(Key, AES.MODE_CBC, Iv).decrypt(bytes.fromhex(HeX)), AES.block_size).hex()

def EnC_PacKeT(HeX, K, V):
    return AES.new(K, AES.MODE_CBC, V).encrypt(pad(bytes.fromhex(HeX), 16)).hex()

def DEc_PacKeT(HeX, K, V):
    return unpad(AES.new(K, AES.MODE_CBC, V).decrypt(bytes.fromhex(HeX)), 16).hex()

def encrypt_aes_cbc(d, k, iv):
    return AES.new(k, AES.MODE_CBC, iv).encrypt(pad(d, 16))

def decrypt_aes_cbc(d, k, iv):
    try:
        return unpad(AES.new(k, AES.MODE_CBC, iv).decrypt(d), 16)
    except Exception:
        return None

# ================== UID / VARINT ==================
def EnC_Uid(H, Tp):
    e, H = [], int(H)
    while H:
        e.append((H & 0x7F) | (0x80 if H > 0x7F else 0))
        H >>= 7
    return bytes(e).hex() if Tp == 'Uid' else None

def EnC_Vr(N):
    if N < 0:
        return b''
    H = []
    while True:
        BesTo = N & 0x7F
        N >>= 7
        if N:
            BesTo |= 0x80
        H.append(BesTo)
        if not N:
            break
    return bytes(H)

def DEc_Uid(H):
    n = s = 0
    for b in bytes.fromhex(H):
        n |= (b & 0x7F) << s
        if not b & 0x80:
            break
        s += 7
    return n

# ================== PROTOBUF ==================
def CrEaTe_VarianT(field_number, value):
    return EnC_Vr((field_number << 3) | 0) + EnC_Vr(value)

def CrEaTe_LenGTh(field_number, value):
    enc = value.encode() if isinstance(value, str) else value
    return EnC_Vr((field_number << 3) | 2) + EnC_Vr(len(enc)) + enc

def CrEaTe_ProTo(fields):
    packet = bytearray()
    for field, value in fields.items():
        if isinstance(value, dict):
            packet.extend(CrEaTe_LenGTh(field, CrEaTe_ProTo(value)))
        elif isinstance(value, bool):
            packet.extend(CrEaTe_VarianT(field, int(value)))
        elif isinstance(value, int):
            packet.extend(CrEaTe_VarianT(field, value))
        elif isinstance(value, (str, bytes)):
            packet.extend(CrEaTe_LenGTh(field, value))
    return packet

# ================== DECODING ==================
def DecodE_HeX(H):
    F = str(hex(H))[2:]
    return "0" + F if len(F) == 1 else F

def Fix_PackEt(parsed_results):
    result_dict = {}
    for result in parsed_results:
        field_data = {'wire_type': result.wire_type}
        if result.wire_type in ("varint", "string", "bytes"):
            field_data['data'] = result.data
        elif result.wire_type == 'length_delimited':
            field_data["data"] = Fix_PackEt(result.data.results)
        result_dict[result.field] = field_data
    return result_dict

def _DeCode_PackEt_Raw(input_text):
    try:
        return json.dumps(Fix_PackEt(Parser().parse(input_text)))
    except Exception as e:
        print(f"error {e}")
        return None

def _V(b, i):
    r = s = 0
    while True:
        c = b[i]; i += 1
        r |= (c & 0x7F) << s
        if c < 0x80:
            break
        s += 7
    return r, i

def PrOtO(hx):
    b, i, R = bytes.fromhex(hx), 0, {}
    while i < len(b):
        H, i = _V(b, i)
        F, T = H >> 3, H & 7
        if T == 0:
            R[F], i = _V(b, i)
        elif T == 2:
            L, i = _V(b, i)
            S = b[i:i + L]; i += L
            try:
                R[F] = S.decode()
            except Exception:
                try:
                    R[F] = PrOtO(S.hex())
                except Exception:
                    R[F] = S
        elif T == 5:
            R[F] = int.from_bytes(b[i:i + 4], 'little'); i += 4
        else:
            raise ValueError(f'Unknown wire type: {T}')
    return R

def DeCode_PackEt_Safe(input_text):
    try:
        res = _DeCode_PackEt_Raw(input_text)
        if res:
            return res
    except Exception:
        pass
    try:
        raw = bytes.fromhex(input_text)
        d = PrOtO(raw.hex())
        def _conv(o):
            if isinstance(o, dict):
                return {str(k): {'data': _conv(v)} for k, v in o.items()}
            if isinstance(o, bytes):
                return o.hex()
            return o
        return json.dumps(_conv(d))
    except Exception:
        return '{}'

DeCode_PackEt = DeCode_PackEt_Safe

# ================== UTILS ==================
def xMsGFixinG(n):
    return '🗿'.join(str(n)[i:i + 3] for i in range(0, len(str(n)), 3))

def GeT_KEy(obj, target):
    values = []
    def collect(o):
        if isinstance(o, dict):
            for k, v in o.items():
                if k == target:
                    values.append(v)
                collect(v)
        elif isinstance(o, list):
            for v in o:
                collect(v)
    collect(obj)
    return values[-1] if values else None

def GeneRaTePk(Pk, N, K, V):
    PkEnc = EnC_PacKeT(Pk, K, V)
    _ = DecodE_HeX(int(len(PkEnc) // 2))
    if len(_) == 2:
        HeadEr = N + "000000"
    elif len(_) == 3:
        HeadEr = N + "00000"
    elif len(_) == 4:
        HeadEr = N + "0000"
    elif len(_) == 5:
        HeadEr = N + "000"
    else:
        HeadEr = N + "0000"
    return bytes.fromhex(HeadEr + _ + PkEnc)

def GuiLd_AccEss(Tg, Nm, Uid, BLk, OwN, AprV):
    return Tg in Nm and Uid not in BLk and Uid in (OwN | AprV)

def ChEck_Commande(id):
    return "<" not in id and ">" not in id and "[" not in id and "]" not in id

def ChEck_TeamCode(team_code):
    if team_code and len(str(team_code)) >= 4:
        return True
    return False

def ResTarT_BoT():
    print('\nError In Src! ')
    try:
        p = psutil.Process(os.getpid())
        for handler in p.open_files():
            try:
                os.close(handler.fd)
            except Exception:
                pass
        for conn in p.net_connections():
            try:
                conn.close()
            except Exception:
                pass
    except Exception:
        pass
    sys.path.append(os.path.dirname(os.path.abspath(sys.argv[0])))
    python = sys.executable
    os.execl(python, python, *sys.argv)

def GeT_Time(timestamp):
    last_login = datetime.fromtimestamp(timestamp)
    now = datetime.now()
    diff = now - last_login
    d = diff.days
    h, rem = divmod(diff.seconds, 3600)
    m, s = divmod(rem, 60)
    return d, h, m, s

def Device():
    versions = ['4.0.18P6','4.0.19P7','4.0.20P1','4.1.0P3','4.1.5P2','4.2.1P8','4.2.3P1','5.0.1B2','5.0.2P4','5.1.0P1','5.2.0B1','5.2.5P3','5.3.0B1','5.3.2P2','5.4.0P1','5.4.3B2','5.5.0P1','5.5.2P3']
    models = ['SM-A125F','SM-A225F','SM-A325M','SM-A515F','SM-A725F','SM-M215F','SM-M325FV','Redmi 9A','Redmi 9C','POCO M3','POCO M4 Pro','RMX2185','RMX3085','moto g(9) play','CPH2239','V2027','OnePlus Nord','ASUS_Z01QD']
    android_versions = ['9','10','11','12','13','14']
    languages = ['en-US','es-MX','pt-BR','id-ID','ru-RU','hi-IN']
    countries = ['USA','MEX','BRA','IDN','RUS','IND']
    return (random.choice(versions), random.choice(models), random.choice(android_versions), random.choice(languages), random.choice(countries))

def generate_random_color():
    color_list = [
        "[00FF00][b][c]", "[FFDD00][b][c]", "[3813F3][b][c]", "[FF0000][b][c]",
        "[0000FF][b][c]", "[FFA500][b][c]", "[DF07F8][b][c]", "[11EAFD][b][c]",
        "[DCE775][b][c]", "[A8E6CF][b][c]", "[7CB342][b][c]", "[FF0000][b][c]",
        "[FFB300][b][c]", "[90EE90][b][c]", "[FF4500][b][c]", "[FFD700][b][c]",
        "[32CD32][b][c]", "[87CEEB][b][c]", "[9370DB][b][c]", "[FF69B4][b][c]",
        "[8A2BE2][b][c]", "[00BFFF][b][c]", "[1E90FF][b][c]", "[20B2AA][b][c]",
        "[00FA9A][b][c]", "[008000][b][c]", "[FFFF00][b][c]", "[FF8C00][b][c]",
        "[DC143C][b][c]", "[FF6347][b][c]", "[FFA07A][b][c]", "[FFDAB9][b][c]",
        "[CD853F][b][c]", "[D2691E][b][c]", "[BC8F8F][b][c]", "[F0E68C][b][c]",
        "[556B2F][b][c]", "[808000][b][c]", "[4682B4][b][c]", "[6A5ACD][b][c]",
        "[7B68EE][b][c]", "[8B4513][b][c]", "[C71585][b][c]", "[4B0082][b][c]",
        "[B22222][b][c]", "[228B22][b][c]", "[8B008B][b][c]", "[483D8B][b][c]",
        "[556B2F][b][c]", "[800000][b][c]", "[008080][b][c]", "[000080][b][c]",
        "[800080][b][c]", "[808080][b][c]", "[A9A9A9][b][c]", "[D3D3D3][b][c]", "[F0F0F0][b][c]",
    ]
    return random.choice(color_list)

def xBunnEr():
    return random.choice([902000306,902000305,902000017,902000011,902000091,902000207,902050001,902050002,902050003,902050004,902050005,902050006])

def ArA_CoLor():
    return random.choice(["FF9999","99FF99","99CCFF","FFD700","FFB6C1","FFA07A","98FB98","E6E6FA","AFEEEE","F0E68C","FFE4B5","D8BFD8","FFFACD","87CEFA","FFDEAD","B0E0E6","FFDAB9","E0FFFF","F5DEB3","FFC0CB","FFF0F5","ADD8E6"])

# ================== xMsgPr (النسخة الصحيحة من xMaSrY_BoT.py) ==================
def xMsgPr(Msg, Tp, Tp2, id, K, V):
    feilds = {
        1: id,
        2: Tp2,
        3: Tp,
        4: Msg,
        5: 1735129800,
        7: 2,
        9: {
            1: "xMaSrY_BoT­",
            2: xBunnEr(),
            3: 901048018,
            4: 330,
            5: 801042506,
            8: "xMaSrY_BoT­",
            10: 1,
            13: {1: 2, 2: 1},
            14: {
                1: 1158053040, 2: 8,
                3: "\u0010\u0015\b\n\u000b\u0015\f\u000f\u0011\u0004\u0007\u0002\u0003\r\u000e\u0012\u0001\u0005\u0006"
            }
        },
        10: "en",
        13: {2: 1, 3: 1},
        14: {}
    }
    Pk = str(CrEaTe_ProTo(feilds).hex())
    Pk = "080112" + EnC_Uid(len(Pk) // 2, Tp='Uid') + Pk
    return GeneRaTePk(str(Pk), '1215', K, V)

# ================== MsqSq (النسخة الصحيحة) ==================
def MsqSq(Msg, id, K, V):
    fields = {
        1: id, 2: id, 4: Msg, 5: 1756580149, 7: 2, 8: 904990072,
        9: {
            2: xBunnEr(), 4: 330, 5: 827001005, 8: "xMaSrY_BoT",
            10: 1, 11: 1, 13: {1: 2},
            14: {1: 1158053040, 2: 8, 3: "\u0010\u0015\b\n\u000b\u0015\f\u000f\u0011\u0004\u0007\u0002\u0003\r\u000e\u0012\u0001\u0005\u0006"}
        },
        10: "en", 13: {2: 2, 3: 1}
    }
    Pk = (CrEaTe_ProTo(fields)).hex()
    Pk = "080112" + EnC_Uid(len(Pk) // 2, Tp='Uid') + Pk
    return GeneRaTePk(Pk, '1215', K, V)

# ================== PACKETS ==================
def GeT_Status(PLayer_Uid, K, V):
    PLayer_Uid = EnC_Uid(PLayer_Uid, Tp='Uid')
    if len(PLayer_Uid) == 8:
        Pk = f'080112080a04{PLayer_Uid}1005'
    elif len(PLayer_Uid) == 10:
        Pk = f"080112090a05{PLayer_Uid}1005"
    else:
        Pk = f'080112080a04{PLayer_Uid}1005'
    return GeneRaTePk(Pk, '0f15', K, V)

def GeTSQDaTa(dT):
    try:
        OwNer_UiD = dT['5']['data']['1']['data']
        SQuAD_CoDe = dT["5"]["data"]["31"]["data"]
        ChaT_CoDe = dT["5"]["data"]["17"]["data"]
        return OwNer_UiD, SQuAD_CoDe, ChaT_CoDe
    except KeyError:
        return None, None, None

def xSpAM(Uid, K, V):
    fields = {
        1: 33,
        2: {1: int(Uid), 2: 'ME', 3: 1, 4: 1, 7: 330, 8: 19459, 9: 100,
            12: 1, 16: 1, 17: {2: 94, 6: 11, 8: '1.111.5', 9: 3, 10: 2},
            18: 201, 23: {2: 1, 3: 1}, 24: xBunnEr(), 26: {}, 28: {}}
    }
    return GeneRaTePk(str(CrEaTe_ProTo(fields).hex()), '0515', K, V)

def Acpt(uid, code, K, V):
    fields = {
        1: 4,
        2: {
            1: uid, 3: uid, 4: "\u0001\u0007\t\n\u000b\u0012\u0019 '", 8: 1,
            9: {
                1: "08FFF3BCBDD6586C02031A0111110000007B000200790026B1DC135F0D45079A4676251411010409dfe9e8b5ca3ca4f96a3119c00000004f08080501cacfa16d",
                2: 268,
                3: "qYZT\u001a\u0001\u0005L\u0006\u000fV\u0007\u0006\u000e\t\t\u0003\u0004\u0004P\b\u0001R\tT\u0006\u0001SS\u0004\u0005\fVR\u0003WS\r\u0006\u0001\u0013\u0002\bLr]FE@\u0018\u0005\u001c\u0002\u0010\u0013\u0006\u0002J\u001aK`\\TItv^PHlsE\u001bZVH\u0002RABc\\da\u000e\u001a\u0001K\u001b\u0003^~\u001fg\u0001Ap\u0005TgAc{\u001fXUALJ@Re\u0001\b\u0004\b\u0013\u0002\nLfjwcOyWSb\n{Sb]@XYbwa_\u0006d^QPN\r\u0016\bOVHo\tyG\u0000r\u0007ebRV_\u0007sXIY_JBqJb[E\f\u001a\u0002IG}LQF\bcPMzBT[IqaRZzvqdT^\txD\r\u0015\bEftwgs\u0002O\u0003f|PE\u0003_ZvF^Rf\thd\u0001Xrl\r\u0014\u0001\u000eMstCvaoIof\u0006TQ[XtWp\u0002\u000eW_gT\bp`z\u0004\u0013\u0004Lu\u001euVHxvxC\\wi}wTIvhd_qwg|uR\r\u0010\rL\u0006|\u0019gR`JNdf^Wu}C\u001b@\u000br\u0007i\u0019hV\r\u0016\u0002\u0003E\u0004e\u0000\u000eplgre@xtcsxJ\u0000tFapJ\u0003Z_x\u0004\u0013\u0000LQ\bESquJYdd\u0004~]bIZ\u0001mFxsFl\u0000\u0002u\u000b",
                4: "~X^S", 6: 11,
                7: "\u001d|cq\u0005jc\u0001\u0014\u0012",
                8: "1.126.8", 9: 3, 10: 2,
                11: "\u0003bbSQ66GERDIIAdV2KyoVldmgm5/UnPMGwGj0Vr7GwY49IRjP0IM+1q3Y5AyOiif+Rs98s9QpOWDJL4T9qExvuJHeUAoxyFnLSn+KH59VmLJyutzN/5KWvwI2X3zQGRnGS/kkAVUgY28tEU4+8pqqKCHRhtheWGiKM560uRb8vbxygPrZZaxE+b0HJLYEkUhqxlYhDfEk6i3cI13BOABib3ixB4B8BbBGXGDEhfEy9gvpBTd4A/WeV6ARGKlDAd5WCr/mIdydGPj0kXEVo4qv59vXfU4kse4oEQDpJctVPPMiJih3L/YK49DN3vHf6CUJlMaKDALFJ3g6fhWALzbX/LwV2/zPQPm408WW3Vr+Qj5ytR7Sj+cQZ7yiCTQDDXdO0SRKg96ZZYXFOC7xJCsHteqdoxqQOlK/v5xxJJtlZIjst0dKvbeC4920TWTW7n2omIgm8IS2eecaKEST5SG9NmlQgvSCHIK4KwuDg7Cu0XyEt13hZz1WjhtyNvvpRL5AjKZ5UAxYybLYjf1kBIi/7pOLp2HGhU9bDD2CHJ5X79hgfS+APvBerIXk/XSwPG+isJpz29QI6qqHZpT2G8ciYrkaQraHIWeLV+BR+3vvs3dytN7969S68EEPL58="
            },
            10: str(code),
            11: {1: "IDC4", 2: 257, 3: "ME"},
            13: "fr", 16: "7OR\u0019", 20: "\b\u0015",
            27: "\b\u0002\u0010\u0004"
        }
    }
    return GeneRaTePk(str(CrEaTe_ProTo(fields).hex()), '0515', K, V)

def spmroom(K, V, player_id):
    fields = {1: 22, 2: {1: int(player_id)}}
    return GeneRaTePk(str(CrEaTe_ProTo(fields).hex()), '0E15', K, V)

def OpenCh(idT, code, K, V):
    fields = {1: 3, 2: {1: idT, 3: "en", 4: str(code)}}
    return GeneRaTePk(str(CrEaTe_ProTo(fields).hex()), '1215', K, V)

def OpenSq(K, V):
    fields = {
        1: 1,
        2: {
            2: '011d', 3: 1, 4: 3, 5: 'ar',
            8: {1: 'IDC4', 2: 145, 3: "ME"},
            9: 1, 10: '01030407090a0b12191a201d2729',
            11: 1, 13: 1,
            14: {
                1: {6: 56}, 2: 731,
                3: '745d59541601024c01015f02020d0905030304570608570d57060d53540402025f5707545301060613050645775945454c18021c051e1a0306491a4760785c53477d735a53486073421b5d5841075642426f5c63610914084e1f005e721f6001467e0c51634263771f5f554642434556660104040f13050445636e74634379505365047256665e405459657766510f615a5250420d11084858416a0d7a470c720065655c5f5a0370584559584a457f43675f460c16024e477a4258430c6050417a45545c47786456597a7a7163545907714109160849667377607d0b4a07657c5c45045f5d784f5b5665096464065875620411050d4d7f7444766661406a6205545d5b5f74507e0b0b535c67580877607d0a1a0148761e795678487f7871465874697177534971666d5a7574677075550d17034503781a675e60787f4d406d7a625d57797d441b47057b026d1a685a0d1102044b0d60040d706067756547767d66777b7f46007346667e43065e5c780813074c5606764057727546596364037054674d590161467f73416209077108',
                4: 'w]ZP', 6: 11, 7: '140b7d71715b751011',
                8: '1.126.8', 9: 3, 10: 2,
                11: '0362625351363559382b505637416456324b796f566c6364724541566d46795954394b384445494d7a4b646d4b4231562f2b5a727775754a307847426c36712b38683863796b56447967524f4e3676493259347a646974684371364b73464d33724e534a4c4274594f3256565a5465786235484c324c39544a7652514c55374a525663696154544d46776e594e4b4c35353150336c5831475150635668615a77396251674b4d30395a4b6a2f4d675a38656d66757a6e4b356f5a6734367841626a7761363273366235636469637867386a6d4e4944594c383638686e756c3044316a4e445636444a4a69614758456154782b5450696c6f69476f58333638497234563266697a63783934436f5562735039765855683438356a626233356a717a5577504365554c55776374534574456d68426c3957453943524873422b76504a39704863323479517a70446c74644779536f6a6a4f573166433343413733374e617255546d734a70355431686b35635853307134557a6f7a6b75684b6d42423067354f4563634b627a68506c585943712f666a59767531624174504d766437486f4e6e39696e53767679796c6156386e315837636b7978384575626b5868414734565069425961556a75667a2b75675a474164356872324c3156615434613143485745702f6b446142364849434b756f705770706c703151373265463252744f62544957487775305a6753474659514266396f6e48744e7a5035336e72457072366f6c5349455354393839414f494858313471384d4a5763546d514267486d6c3456454c617354426d6f2b36764149525752783664617256692f345147566f4c785944593359477a366e513d3d'
            },
            19: 329, 21: '374f5219', 24: {1: 21}
        }
    }
    return GeneRaTePk((CrEaTe_ProTo(fields)).hex(), '0515', K, V)

def ChSq(Nu, Uid, K, V):
    fields = {1: 17, 2: {1: int(Uid), 2: 1, 3: int(Nu - 1), 4: 1, 5: '011d', 8: 1}}
    return GeneRaTePk((CrEaTe_ProTo(fields)).hex(), '0515', K, V)

def SendSq(Nu, Uid, K, V):
    fields = {1: 2, 2: {1: int(Uid), 2: "ME", 4: int(Nu)}}
    return GeneRaTePk((CrEaTe_ProTo(fields)).hex(), '0515', K, V)

def Exit(idT, K, V):
    fields = {1: 7, 2: {1: idT}}
    return GeneRaTePk((CrEaTe_ProTo(fields)).hex(), '0515', K, V)

def ChRm(key, iv):
    fields = {
        1: 2384933356, 2: 14, 4: 21,
        5: {
            1: 67157368, 2: "MeRoToP1", 3: 2384933356, 4: 1, 5: 15, 6: 3,
            7: 8, 8: 30, 11: {3: ''}, 13: 1, 14: 1, 15: 1,
            18: 36981056, 19: 2368584, 27: '', 29: 1, 30: 1,
            31: 1998725011064391680, 32: {0: 1}, 35: 1006652200,
            36: '1765368151809712632_fgj6z84mru',
            40: '1765368151809717932_iavlzgse2i', 43: 1
        }
    }
    return GeneRaTePk(str(CrEaTe_ProTo(fields).hex()), '0e00', key, iv)

def MuTe(id, secret_code, K, V):
    fields = {1: 3, 2: {1: int(secret_code), 3: "en" "secret_code"}}
    return GeneRaTePk((CrEaTe_ProTo(fields)).hex(), '1205', K, V)

def STaTuSx(key, iv):
    fields = {1: 14022029755, 2: 15, 4: 3, 5: {1: 1}}
    return GeneRaTePk(str(CrEaTe_ProTo(fields).hex()), '0F00', key, iv)

def EquiPe(T):
    Hrr = {"Expect":"100-continue","X-Unity-Version":"2018.4.11f1","X-GA":"v1 1","ReleaseVersion":"OB54","Authorization":"Bearer "+T,"Host":"clientbp.ggpolarbear.com"}
    ReQ = requests.post("https://clientbp.ggpolarbear.com/ChooseEmote", headers=Hrr, data=bytes.fromhex("CA F6 83 22 2A 25 C7 BE FE B5 1F 59 54 4D B3 13"), verify=False)
    return ReQ.status_code == 200

def xSTaRT(key, iv):
    fields = {1: 9, 2: {1: 14022029755}}
    return GeneRaTePk((CrEaTe_ProTo(fields)).hex(), '0515', key, iv)

def JoinSq(code, key, iv):
    fields = {
        1: 4,
        2: {
            4: "\u0001\u0007\t\n\u000b\u0012\u0019 '",
            5: str(code), 6: 6, 8: 1,
            9: {
                1: "088B823A900F2FEF020101000000000A0013000100080002F53C79700F000000467625141100000165a0d8d0ca3ca4f96a478e430000004f00000100cacfa16d",
                2: 77,
                3: "tY_S\u0013\b\u0001MQ\u0005\u0003\b\u0005\u0003RX\bR\u0006\u0002S\u0005RP\u0000\b\u0000\u0005\u0001\u0007\n\u0000QP\u0005\b\t\u0001\u000f\u0001\u0011\u0001\u0002JuTAEN\u001e\u0002\u001c\u0002\u001f\u0013\b\u0003M\u001cDbz_Q@}p_QOgsC\u001dYVI\u0004UAAj_ga\u0004\u0012\u0000K\u001d\u0007_t\u0019b\bCx\u0002UeGat\u001fTTCBLER\u0006\u0001\r\f\u0012\u0006\u0005NxfQH~CrF\u000fBdPGYarQ~aDI_Tt\u0005h\n\u0015\nL\\Nh\u0000~G\u000et\u0000eb]VQ\u0006t^F[ZIGxCdZD\u000b\u0011\u0002Onc}eCF\u0019_JW\u000faU\u0003pp\u0000FZf\u0002\u0005CApD\u007f\u000f\u0013\nJ\u0003\u000e\t\u0000\u0000T\u0006\u0003DwB\u000fp\t{\u000f|UF^XzepVzA\r\u0010\u0007\bEy\u001a|nxg\u0000DekW\u0002eD\u0003vCw\u007fT\u0002\\E\u0003\u0004zz\u000b\u0013\nMr\u0018zTzK}\u007fqE]vnvwROuheYvwduvQ\r\u001a\u0005M\u0006z\u001dfXfzvHFc~dXUz}O\u001aB\u0005t\u0002i\u001co_\u0004\u0012\u0003\u0007J\u0006b\u0003\u000eqlfvbEstgu~wB\u0001v@`yI\u0002ZPx\f\u0014\u0003NR\u0002yBZvuD_cd\u0004q]lH]\u0007bD}pCe\t\u0004t\n",
                4: "w^_R", 6: 11, 7: "\u0014va\u0004\u0000\u0002\u0015\u0013",
                8: "1.129.16", 9: 3, 10: 2,
                11: "\u0003bbSQ60VfcVdcAdV2KyoVlXldIqkFbt7UeoZLc5GGPZVwVdQA55QxQylclAjnmQWmvEo/lYSmNehvt0c3aVaQQajSPDSnrI2wYQVjGeqgEs4wegZVft9OIPvzBI/VhJa2vi25uFnMeEc9cGXNfIPlr7Q0c9GaIQ2kHX13T7KYd8qj2GeUnYcJtC15Rg9SOo8MMb3flfcS4Dl56r2eC4Bpe5cubXBFRPVTn/VcWLd9TKFe6gOrOs6wHF20yXB+4JxYhX8KPIHA7ZGmFl23xYebI59megwtWqTdSpH5xUF6lniSU4fnzw9CGrxr2P5eR4OxQOzK0njwGv6gzxHxldoSZwaKDGdRFGCyGRucPAHa4tyP9ixvU/IUQ48lSSVw0B06fkg2I29p+w75UOWEO04NY5JXEM/XSf5MHDjh6mItKRtL8V9HD/fDWGTDhk4NaZbtJBXg9xaNKpczP3QU09ubT60uNnKlJASTg15CF8NmKeJPI3Jxc1wMf7C9LTGsgaJtuq9yvE57SkfOL9ovlv4JFPARmYdS6uqfk7blC7ngCGXY/0meOvzSOQ=="
            },
            11: {1: "IDC4", 2: 209, 3: "ME"},
            13: "pt-br", 16: "7OR\u0019",
            20: "\b\u0015", 27: "\bH\u0010\u0003"
        }
    }
    return GeneRaTePk(str(CrEaTe_ProTo(fields).hex()), '0515', key, iv)

def LaGx(K, V):
    fields = {1: 15, 2: {1: 804266360, 2: 1}}
    return GeneRaTePk((CrEaTe_ProTo(fields)).hex(), '0515', K, V)

def GhostSq(player_id, nm, secret_code, key, iv):
    fields = {
        1: 61,
        2: {
            1: int(player_id),
            2: {1: int(player_id), 2: 1159, 3: f"[b][c][{ArA_CoLor()}]{nm}",
                5: 12, 6: 999, 7: 1, 8: {2: 1, 3: 1}, 9: 3},
            3: secret_code,
        },
    }
    return GeneRaTePk(str(CrEaTe_ProTo(fields).hex()), '0515', key, iv)

def SPamSq(Uid, K, V):
    same_value = random.choice([4096, 16384, 8192])
    fields = {
        1: 33,
        2: {
            1: int(Uid), 2: "ME", 3: 1, 4: 1,
            5: bytes([1, 7, 9, 10, 11, 18, 25, 26, 32]),
            6: "iG:[C][B][FF0000] @CH9AYFAX1",
            7: 330, 8: 1000, 10: "ME",
            11: bytes([49, 97, 99, 52, 98, 56, 48, 101, 99, 102, 48, 52, 55, 56,
                       97, 52, 52, 50, 48, 51, 98, 102, 56, 102, 97, 99, 54, 49,
                       50, 48, 102, 53]),
            12: 1, 13: int(Uid),
            14: {1: 2203434355, 2: 8, 3: "\u0010\u0015\b\n\u000b\u0013\f\u000f\u0011\u0004\u0007\u0002\u0003\r\u000e\u0012\u0001\u0005\u0006"},
            16: 1, 17: 1, 18: 312, 19: 46,
            23: bytes([16, 1, 24, 1]), 24: xBunnEr(), 26: "", 28: "",
            31: {1: 1, 2: same_value}, 32: same_value,
            34: {1: int(Uid), 2: 8, 3: bytes([15, 6, 21, 8, 10, 11, 19, 12, 17, 4, 14, 20, 7, 2, 1, 5, 16, 3, 13, 18])}
        },
        10: "en", 13: {2: 1, 3: 1}
    }
    return GeneRaTePk(str(CrEaTe_ProTo(fields).hex()), '0515', K, V)

def SPam_Room(Uid, Rm, K, V):
    fields = {
        1: 78,
        2: {
            1: int(Rm), 2: "[FF0000]CH9AYFA", 4: 330, 5: 6000, 6: 201,
            10: xBunnEr(), 11: int(Uid), 12: 1,
            13: {1: 11, 2: 13502539260, 3: 9999},
            15: {1: 1, 2: 32768}, 16: 32768,
            18: {1: 13502539260, 2: 8, 3: "\u0010\u0015\b\n\u000b\u0013\f\u000f\u0011\u0004\u0007\u0002\u0003\r\u000e\u0012\u0001\u0005\u0006"},
        }
    }
    return GeneRaTePk(str(CrEaTe_ProTo(fields).hex()), '0e15', K, V)

# ================== xLogin CLASS ==================
class xLogin:
    def __init__(self, uid, password, region='ME'):
        self.uid = str(uid)
        self.password = str(password)
        self.region = region
        self.access_token = None
        self.open_id = None
        self.jwt = None
        self.account_id = None
        self.key = Key
        self.iv = Iv
        self.ts = int(time.time()) * 1000000000
        self.chat_host = self.chat_port = None
        self.online_host = self.online_port = None
        self.name = None
        self._payload = None
        self.login_data_raw = None

    def guest_login(self):
        url = "https://100067.connect.garena.com/oauth/guest/token/grant"
        headers = {
            "Host": "100067.connect.garena.com",
            "User-Agent": "GarenaMSDK/4.0.42(Redmi 2404ARN45A ;Android 13;en;IN;app 2.132.0 2019118721;)",
            "Accept": "application/json", "Accept-Encoding": "gzip", "Connection": "Keep-Alive",
        }
        data = {
            "uid": self.uid, "password": self.password, "response_type": "token",
            "client_type": "2",
            "client_secret": "2ee44819e9b4598845141067b281621874d0d5d7af9d8f7e00c1e54715b7d1e3",
            "client_id": "100067",
        }
        try:
            r = requests.post(url, headers=headers, data=data, timeout=15, verify=False)
            if r.status_code != 200:
                print(f"[login:{self.uid}] GuestLogin HTTP {r.status_code}")
                return False
            j = r.json()
            j = j.get('data', j)
            self.access_token = j.get('access_token')
            self.open_id = j.get('open_id')
            if not self.access_token or not self.open_id:
                print(f"[login:{self.uid}] GuestLogin missing token/open_id")
                return False
            return True
        except Exception as e:
            print(f"[login:{self.uid}] GuestLogin error: {e}")
            return False

    def _build_full_payload(self, gld=False):
        device_id = f'Google|{uuid.uuid4()}'
        client_ip = f'{random.randint(103, 223)}.{random.randint(10, 250)}.{random.randint(10, 250)}.{random.randint(10, 250)}'
        f = {
            3: time.strftime('%Y-%m-%d %H:%M:%S'), 4: 'free fire', 5: 1, 7: VER,
            8: 'Android OS 9 / API-28 (PQ3A.190605.09022056/3793265)',
            9: 'Handheld', 10: 'Verizon', 11: 'WIFI',
            12: 1280, 13: 720, 14: '240',
            15: 'x86-64 SSE3 SSE4.1 SSE4.2 AVX | 2865 | 4',
            16: 7971, 17: 'Adreno (TM) 750', 18: 'OpenGL ES 3.1 v1',
            19: device_id, 20: client_ip, 21: 'en', 22: self.open_id,
            23: '4', 24: 'Handheld', 25: 'Xiaomi 2210132C',
            26: self.region, 29: self.access_token, 30: 1,
            41: 'Verizon', 42: 'WIFI',
            57: '7428b253defc164018c604a1ebbfebdf',
            60: 51606, 61: 48000, 62: 2519, 63: 726,
            64: 24030, 65: 28234, 66: 50282, 67: 51606,
            73: 2,
            74: '/data/app/com.dts.freefireth-IvlePL3CBy1rVOMJGfd-wA==/lib/arm64',
            76: 1,
            77: '2005116b63d621a3d42d55a46afff998|/data/app/com.dts.freefireth-IvlePL3CBy1rVOMJGfd-wA==/base.apk',
            78: 3, 79: 2, 81: '64', 83: '2019121489',
            85: 3, 86: 'OpenGLES2', 87: 4095, 88: 4,
            92: 7210, 93: 'android',
            94: 'KqsHT60SZJ2vbUIUIKXlL1vAhOPCowY+c96F3FQ1xVV6FLAULrqvG8rcurMU2tygUYH9ae+rcUYyH9rNoJ/pdHo7KP0=',
            95: 21111207,
            96: '{"cur_rate":null,"support_etc2":false}',
            97: 1, 99: '0' if gld else '4', 100: '4',
            102: bytes.fromhex('42501612005d5e004a570f445e07160e4a6e0f020f5d0f7d5c0f7c0b535d6d0f0262'),
            104: 43321, 105: 1,
            106: 'https://dl.ak.freefiremobile.com/live/ABHotUpdates/|https://core-ak.freefiremobile.com/live/ABHotUpdates/|6a424c8e961f5b2ca2bb70259b5a2685',
            107: '1.108e74e66cea27d2',
            108: bytes.fromhex('47475245010101007a020000cff8833a5bee5906e5491c638e6fa114a744e3e5e131eac82310a768847fb8358a817489c1945625a1344568c754ead36f88f25313b5749eecaaaa3a81f91d6bf2efab57aec61f459261933d46ac0835f156906845d2bf0a36bc2dcbfaecd52f398451f027a960103c56929296c279bb428a2fb877d51a453853da6dae08a5cf7177ff990b78adcf8e13e4ec37ba9d6573f3fcbb33f24c455cdf062fec3ff9c2f920dbec40bd27f1703dbf258c6a335cfcc6a1da0ea6d8f1398c3c30cb71664fda515b81ea574bd5e9d17e0f4893a1fcbc9ad0397476ae29c6181d6bdaaef5139dda6120f23ba15654edbbf9b656ad8892debe8e2ca14be60c59ef8e02af8521c3fc7b6ca72be69a0124992a6149ce372031053a0de911d0b69fdab5eb3111e7bca4214ec70c770dce025496730de0e0674e3a9574872596193b399aa4ac78a77ba91499bb9eddd50d5bb76b74ed9bb34ffddfad145caa8c627e09b1b9845c71a38bc4b8551d706a8bcb7906a1db46a8e28b93110e64aafe19c65fca22871b347a1bb1274ef34aa3dca5a13538039969970023565968470f021627f84062e8d6a86a527fd61e8bf0e5fe6a76a06bf338f4369ab0ebe1f1968d814ced7504ccc7fe6af86bb1eb3a2e243ededc38d72b41b414c398500d3132147b991c589cd1096b1d3d777c2cfae8076f044e1812cdfc645af4eeacaa57ebc8636ae5390c52b7206754ed5674b94cdf124878f56682cfc10b4c9c2695a74afb63a47b106ad76688cf936554d9dca3bcf20da3c5f52842dc7449c32c4323bb748753eb5839303c482e3b25471ab4f75c507354a478f1f0c6cab601d4e63653c5bc756dd5cd687d47b0825bda0b728faef36a9db60cd2e8e2dfe001a94fc5f7773117c13ca7d97ea3578ef3933ce6db8f5394665aebebd4ea34b7e009744519255da18e0e8c11cd3e54'),
        }
        if gld:
            f[90] = 'Cairo'; f[91] = 'C'; f[103] = 1
        return encrypt_aes_cbc(CrEaTe_ProTo(f), LOGIN_KEY, LOGIN_IV)

    def major_login(self):
        url = f"{LOGIN}/MajorLogin"
        headers = {
            "User-Agent": "UnityPlayer/2018.4.12f1 (UnityWebRequest/1.0, libcurl/8.5.0-DEV)",
            "Connection": "Keep-Alive", "Accept-Encoding": "gzip",
            "Content-Type": "application/x-www-form-urlencoded",
            "X-Unity-Version": "2018.4.12f1",
            "X-GA-SV": str(int(time.time())),
            "X-GA": "v1 1", "ReleaseVersion": OB,
        }
        payload = self._build_full_payload(gld=False)
        try:
            r = requests.post(url, headers=headers, data=payload, timeout=20, verify=False)
            if r.status_code != 200 or not r.content:
                print(f"[login:{self.uid}] MajorLogin HTTP {r.status_code}")
                return False
            jt = None; f_parsed = None
            for off in range(0, min(200, max(0, len(r.content) - 32))):
                try:
                    d = PrOtO(r.content[off:].hex())
                except Exception:
                    continue
                if 8 in d and isinstance(d[8], str) and len(d[8]) > 100 and d[8][:3] == 'eyJ':
                    jt = d[8]; f_parsed = d; break
            if not jt:
                print(f"[login:{self.uid}] MajorLogin no JWT")
                return False
            self.jwt = jt
            import jwt as _jwt
            dj = _jwt.decode(jt, options={'verify_signature': False})
            self.account_id = int(dj.get('account_id'))
            self.ts = int(f_parsed.get(21, int(time.time()) * 1000000000))
            try:
                k = f_parsed.get(22); iv = f_parsed.get(23)
                if isinstance(k, str): k = bytes.fromhex(k)
                if isinstance(iv, str): iv = bytes.fromhex(iv)
                if k and iv and len(k) == 16 and len(iv) == 16:
                    self.key, self.iv = k, iv
            except Exception:
                pass
            self._payload = payload
            return True
        except Exception as e:
            print(f"[login:{self.uid}] MajorLogin error: {e}")
            return False

    def data_login(self):
        url = f"{CLIENT}/GetLoginData"
        headers = {
            'Authorization': f'Bearer {self.jwt}',
            'X-Unity-Version': '2018.4.12f1', 'X-GA': 'v1 1',
            'X-GA-SV': str(int(time.time())),
            'ReleaseVersion': OB,
            'Content-Type': 'application/x-www-form-urlencoded',
            'User-Agent': 'UnityPlayer/2018.4.12f1 (UnityWebRequest/1.0, libcurl/8.5.0-DEV)',
            'Host': 'clientbp.ppmainecoonghj.com',
        }
        try:
            try:
                EquiPe(self.jwt)
            except Exception:
                pass
            payload = self._build_full_payload(gld=True)
            r = requests.post(url, headers=headers, data=payload, timeout=25, verify=False)
            if r.status_code != 200 or not r.content:
                print(f"[login:{self.uid}] DataLogin HTTP {r.status_code}")
                return False
            g = None
            login_data_raw = None
            for off in range(0, min(64, max(0, len(r.content) - 16))):
                try:
                    d = decrypt_aes_cbc(r.content[off:], self.key, self.iv)
                    if d:
                        f = PrOtO(d.hex())
                        if f and (14 in f or 32 in f or 4 in f):
                            g = f
                            login_data_raw = d
                            break
                except Exception:
                    continue
            if not g:
                for off in range(0, min(64, max(0, len(r.content) - 16))):
                    try:
                        f = PrOtO(r.content[off:].hex())
                        if f and (14 in f or 32 in f or 4 in f):
                            g = f
                            login_data_raw = r.content[off:]
                            break
                    except Exception:
                        continue
            if not g:
                print(f"[login:{self.uid}] DataLogin parse failed")
                return False
            self.login_data_raw = login_data_raw

            def _hp(v):
                if isinstance(v, (bytes, bytearray)):
                    v = v.decode('utf-8', 'ignore')
                s = str(v).strip()
                if ':' in s:
                    h, p = s.rsplit(':', 1)
                    try:
                        return h.strip(), int(p)
                    except ValueError:
                        return None, None
                return None, None

            if 32 in g:
                self.chat_host, self.chat_port = _hp(g[32])
            if 14 in g:
                self.online_host, self.online_port = _hp(g[14])
            if not self.online_host:
                self.online_host, self.online_port = self.chat_host, self.chat_port
            if 4 in g:
                try:
                    self.name = g[4] if isinstance(g[4], str) else g[4].decode('utf-8', 'ignore')
                except Exception:
                    pass
            return bool(self.chat_host and self.chat_port)
        except Exception as e:
            print(f"[login:{self.uid}] DataLogin error: {e}")
            return False

    def run(self):
        if not self.guest_login(): return False
        if not self.major_login(): return False
        if not self.data_login(): return False
        return True

    def chat_token(self):
        uh = f'{int(self.account_id):016x}'
        th = f'{int(self.ts):08x}'
        e = EnC_PacKeT(self.jwt.encode().hex(), self.key, self.iv)
        ln = f'{len(e) // 2:08x}'
        cmd = random.randint(101, 149)
        return f'{cmd:02x}15{uh}{th}{ln}{e}'

    def online_token(self):
        uh = f'{int(self.account_id):016x}'
        th = f'{int(self.ts):08x}'
        e = EnC_PacKeT(self.jwt.encode().hex(), self.key, self.iv)
        ln = f'{len(e) // 2:08x}'
        cmd = random.randint(101, 149)
        ts2 = int(time.time())
        return f'{cmd:02x}15{uh}{th}00000000{ts2:08x}{ln}{e}'

# ================== ALIASES ==================
generate_packet = GeneRaTePk
create_proto = CrEaTe_ProTo