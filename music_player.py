# Voice player ported from the supplied working OB56 music source.
import os, re, time, random, struct, shutil, asyncio, socket, subprocess, tempfile, hashlib, logging
_LOG = logging.getLogger("SK7-MUSIC")
def xMLoG(tag, message):
    print(f"[{tag}] {message}")
xCd = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cache", "music")
os.makedirs(xCd, exist_ok=True)
def xMEnCvArInT(n):
    if n < 0: return b''
    h = []
    while True:
        b = n & 127; n >>= 7
        if n: b |= 128
        h.append(b)
        if not n: break
    return bytes(h)

def xMDeCvArInT(dAtA, pOs):
    rEs, sHiFt = (0, 0)
    while pOs < len(dAtA):
        b = dAtA[pOs]; rEs |= (b & 127) << sHiFt; pOs += 1
        if not b & 128: return (rEs, pOs)
        sHiFt += 7
    return (0, pOs)

def _V(b, i):
    r = s = 0
    while True:
        c = b[i]; i += 1
        r |= (c & 0x7F) << s
        if c < 0x80: break
        s += 7
    return r, i

def xMDeCoDePrOtO(dAtA):
    rEsD, pOs = ({}, 0)
    while pOs < len(dAtA):
        try:
            tAg, pOs = xMDeCvArInT(dAtA, pOs)
            if tAg == 0: break
            fN, wT = (tAg >> 3, tAg & 7); kEy, vAl = (str(fN), None)
            if wT == 0: vAl, pOs = xMDeCvArInT(dAtA, pOs)
            elif wT == 1: vAl = dAtA[pOs:pOs + 8].hex(); pOs += 8
            elif wT == 2:
                lEnGtH, pOs = xMDeCvArInT(dAtA, pOs); cHuNk = dAtA[pOs:pOs + lEnGtH]; pOs += lEnGtH
                try:
                    s = cHuNk.decode('utf-8')
                    if all((32 <= ord(c) <= 126 or ord(c) > 160 for c in s)): vAl = s.strip()
                    else: raise Exception
                except Exception: iNnEr = xMDeCoDePrOtO(cHuNk); vAl = iNnEr if iNnEr else cHuNk.hex()
            elif wT == 5: vAl = dAtA[pOs:pOs + 4].hex(); pOs += 4
            else: pOs += 1; continue
            if vAl is not None:
                if kEy in rEsD:
                    if not isinstance(rEsD[kEy], list): rEsD[kEy] = [rEsD[kEy]]
                    rEsD[kEy].append(vAl)
                else: rEsD[kEy] = vAl
        except Exception: break
    return rEsD

def xMGeNeRaTePaCkEt(pRoToHeX, oPcOdE, kEy, iV):
    eP = xMEnCpAcKeT(pRoToHeX, kEy, iV); lH = hex(len(eP) // 2)[2:].zfill(2)
    if len(lH) == 2: hEaDeR = oPcOdE + '000000' + lH
    elif len(lH) == 3: hEaDeR = oPcOdE + '00000' + lH
    elif len(lH) == 4: hEaDeR = oPcOdE + '0000' + lH
    elif len(lH) == 5: hEaDeR = oPcOdE + '000' + lH
    else: hEaDeR = oPcOdE + lH
    return bytes.fromhex(hEaDeR + eP)

def pBvArInT(n):
    if n < 0: n = (1 << 64) + n
    oUt = bytearray()
    while True:
        b = n & 127; n >>= 7
        if n: b |= 128
        oUt.append(b)
        if not n: break
    return bytes(oUt)

def pBtAg(f, w): return pBvArInT(f << 3 | w)

def pBfIeLd(f, v):
    if isinstance(v, bool): v = int(v)
    if isinstance(v, int): return pBtAg(f, 0) + pBvArInT(v)
    if isinstance(v, str): d = v.encode('utf-8'); return pBtAg(f, 2) + pBvArInT(len(d)) + d
    if isinstance(v, (bytes, bytearray)): d = bytes(v); return pBtAg(f, 2) + pBvArInT(len(d)) + d
    return b''

def GeTpRoToFiElD(d, kEy, dEfAuLt=None):
    if not d or not isinstance(d, dict): return dEfAuLt
    if kEy in d: return d[kEy].get('data', dEfAuLt)
    if str(kEy) in d: return d[str(kEy)].get('data', dEfAuLt)
    return dEfAuLt

def vReAdVaRiNt(dAtA, pOs): return xMDeCvArInT(dAtA, pOs)

def vTrYrEaDsTrInGfIeLd(dAtA, pOs, eFn):
    if pOs >= len(dAtA): return (None, pOs)
    tB, p = vReAdVaRiNt(dAtA, pOs); fN, wT = (tB >> 3, tB & 7)
    if fN != eFn or wT != 2: return (None, pOs)
    if p >= len(dAtA): return (None, pOs)
    lEnGtH, p = vReAdVaRiNt(dAtA, p)
    if lEnGtH <= 0 or p + lEnGtH > len(dAtA): return (None, pOs)
    rAw = dAtA[p:p + lEnGtH]
    try: return (rAw.decode('utf-8'), p + lEnGtH)
    except Exception: return (None, pOs)

def vScAnIdCeNtRiEs(dAtA):
    eNtRiEs, sEeN, pOs = ([], set(), 0)
    while pOs < len(dAtA) - 6:
        if dAtA[pOs] != 10: pOs += 1; continue
        rEgIoN, p2 = vTrYrEaDsTrInGfIeLd(dAtA, pOs, 1)
        if rEgIoN is None or not rEgIoN.isalpha() or len(rEgIoN) < 2: pOs += 1; continue
        iDcNaMe, p3 = vTrYrEaDsTrInGfIeLd(dAtA, p2, 2)
        if iDcNaMe is None or len(iDcNaMe) < 2: pOs += 1; continue
        iPpOrT, p4 = vTrYrEaDsTrInGfIeLd(dAtA, p3, 3)
        if iPpOrT is None or ':' not in iPpOrT: pOs += 1; continue
        pArTs = iPpOrT.split(':')
        if len(pArTs) != 2 or not pArTs[1].isdigit(): pOs += 1; continue
        if iPpOrT not in sEeN: sEeN.add(iPpOrT); eNtRiEs.append({'region': rEgIoN, 'idc': iDcNaMe, 'ip_port': iPpOrT})
        pOs = p4
    return eNtRiEs

def vScAnFiElD10cHuNkS(dAtA, sEeNoFfSeTs=None):
    if sEeNoFfSeTs is None: sEeNoFfSeTs = set()
    rEsUlTs, pOs = ([], 0)
    while pOs < len(dAtA):
        if dAtA[pOs] != 82: pOs += 1; continue
        try: lEnGtH, dS = vReAdVaRiNt(dAtA, pOs + 1)
        except Exception: pOs += 1; continue
        if lEnGtH <= 0 or dS + lEnGtH > len(dAtA): pOs += 1; continue
        cHuNk, eP = (dAtA[dS:dS + lEnGtH], dS + lEnGtH); aK = (pOs, eP)
        if aK not in sEeNoFfSeTs: sEeNoFfSeTs.add(aK); rEsUlTs.append(cHuNk); rEsUlTs.extend(vScAnFiElD10cHuNkS(cHuNk, sEeNoFfSeTs))
        pOs = eP
    return rEsUlTs

def vDeCoDeIdCmEsSaGe(cHuNk):
    fIeLdS, pOs = ({}, 0)
    while pOs < len(cHuNk):
        try:
            tB, pOs = vReAdVaRiNt(cHuNk, pOs); fN, wT = (tB >> 3, tB & 7)
            if fN == 0 or wT not in (0, 1, 2, 5): break
            if wT == 0: vAl, pOs = vReAdVaRiNt(cHuNk, pOs); fIeLdS[fN] = vAl
            elif wT == 2:
                lEnGtH, pOs = vReAdVaRiNt(cHuNk, pOs); rV = cHuNk[pOs:pOs + lEnGtH]; pOs += lEnGtH
                try: fIeLdS[fN] = rV.decode('utf-8')
                except Exception: fIeLdS[fN] = rV
            elif wT == 1: pOs += 8
            elif wT == 5: pOs += 4
        except Exception: break
    if 1 in fIeLdS and 2 in fIeLdS and (3 in fIeLdS):
        r = fIeLdS[1] if isinstance(fIeLdS[1], str) else None; i = fIeLdS[2] if isinstance(fIeLdS[2], str) else None; p = fIeLdS[3] if isinstance(fIeLdS[3], str) else None
        if r and i and p and (':' in p): return {'region': r, 'idc': i, 'ip_port': p}
    return None

def vExTrAcTwEbRtCbLoCk(cHuNk):
    for m in (b'ff.sdk.grtc', b'ff.rtc.grtc', b'ff.dr.grtc'):
        iDx = cHuNk.find(m)
        if iDx != -1: break
    else:
        iDx = cHuNk.find(b'garenanow')
        if iDx == -1: return None
        while iDx > 0 and cHuNk[iDx - 1] in b'abcdefghijklmnopqrstuvwxyz0123456789.-': iDx -= 1
    aLlOwEd = set(b'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.:-;,_/'); eNd = iDx
    while eNd < len(cHuNk) and cHuNk[eNd] in aLlOwEd: eNd += 1
    bS = cHuNk[iDx:eNd].decode('utf-8', errors='ignore'); rP = []
    for sEg in bS.split(';'):
        for sUb in sEg.split(','):
            p = sUb.strip()
            if p: rP.append(p)
    dOmS = [p for p in rP if 'garenanow' in p or 'grtc' in p]
    def IsV(s): sG = s.split('.'); return len(sG) == 4 and all((x.isdigit() and 0 <= int(x) <= 255 for x in sG))
    iPs = [p for p in rP if p not in dOmS and IsV(p)]
    if not dOmS and (not iPs): return None
    return {'description': 'WebRTC Fallback', 'domains': dOmS, 'ips': iPs}

def xMExTrAcTgArEnAvOiCeDaTa(rAwByTeS):
    rEsUlT = {'idc_servers': [], 'webrtc': None}; sEeN, aDdEd = (set(), False)
    for cHuNk in vScAnFiElD10cHuNkS(rAwByTeS):
        iDc = vDeCoDeIdCmEsSaGe(cHuNk)
        if iDc is not None:
            if iDc['ip_port'] not in sEeN: sEeN.add(iDc['ip_port']); rEsUlT['idc_servers'].append(iDc)
            continue
        if not aDdEd and (b'ff.rtc.grtc' in cHuNk or b'garenanow' in cHuNk):
            w = vExTrAcTwEbRtCbLoCk(cHuNk)
            if w: rEsUlT['webrtc'] = w; aDdEd = True
    if not rEsUlT['idc_servers']:
        for e in vScAnIdCeNtRiEs(rAwByTeS):
            if e['ip_port'] not in sEeN: sEeN.add(e['ip_port']); rEsUlT['idc_servers'].append(e)
    return rEsUlT

xVb = '0a8e010811100b18012204534f4e592a013930cc80868c023a0b61726d656162692d76376142004a2438323934386166322d313737392d346438372d613864352d356237363962376365623934522a4646443538464234463736463634384332413545323145424346413341414538314234433942374439375a05766f696365620758512d424534326802720471636f6d100b'

def xMBuIlDvOiCeAuTh(uId, rEgIoNiD, vOiCePoRt, rEgIoNpReFiX='EUROPE'): bAsE = bytearray(bytes.fromhex(xVb)); bAsE[4] = 7; dEvIcEiD = 'FFD58FB4F76F648C2A5E21EBCFA3AAE81B4C9B7D97'; f2 = (dEvIcEiD + f'{rEgIoNpReFiX}_{rEgIoNiD}').encode(); uB = uId.encode(); fL = len(f2); fLv = bytes([fL]) if fL < 128 else bytes([128 | fL & 127, fL >> 7]); pAyLoAd = bytes(bAsE) + b'\x12' + fLv + f2 + bytes.fromhex('2005280130d008380040005001') + b'Z' + bytes([len(uB)]) + uB + bytes.fromhex('60007000800101'); return struct.pack('>I', len(pAyLoAd)) + pAyLoAd

def xMBuIlDvOiCePiNg(uId, rEgIoNiD, vOiCePoRt, sEsSiOnId=11): bAsE = bytearray(bytes.fromhex(xVb)); bAsE[4] = 9; pAyLoAd = bytes(bAsE[:-2]) + b'\x10' + xMEnCvArInT(sEsSiOnId); return struct.pack('>I', len(pAyLoAd)) + pAyLoAd

def xMBuIlDvOiCeCuStOm(uId, rEgIoNiD, uUiD='f687ba460e-9b6b8bc39', dEvIcEiD='F76F648CCFA3AAE897', mCuIp='0.0.0.0', rEgIoNpReFiX='EUROPE'): uIdLaSt3 = uId.zfill(11)[-3:].encode(); rEgIoNsTr = f'{rEgIoNpReFiX}_{rEgIoNiD}'.encode(); tS = int(time.time()) & 4294967295; pKt = bytearray(bytes.fromhex('feffffff04b50001')); pKt.extend(b'\x00$'); pKt.extend(uUiD.encode()); pKt.append(0); pKt.extend(b'\x00*'); pKt.extend(dEvIcEiD.encode()); pKt.append(0); pKt.extend(b'\x00\x1a'); pKt.extend(rEgIoNsTr); pKt.append(0); pKt.extend(b'\x00\x0b'); pKt.extend(uIdLaSt3); pKt.extend(b'\x00\x00\x00\x00'); pKt.extend(b'(.0\x00'); pKt.append(7); pKt.extend(b'0.0.0.0'); pKt.extend(b'\x00'); pKt.append(13); pKt.extend(mCuIp.encode()); pKt.extend(b'\x00'); pKt.extend(b'\x17v'); pKt.extend(struct.pack('>I', tS)); pKt.extend(b'\x00\x00\x00\x00'); return struct.pack('>I', len(pKt)) + bytes(pKt)

def xMBuIlDvOiCeReDiReCt(uId, rEgIoNiD, rEgIoNpReFiX='EUROPE', eXtReGiOn='de'): dEvIcEiD = 'FFD58FB4F76F648C2A5E21EBCFA3AAE81B4C9B7D97'; f1 = (dEvIcEiD + f'{rEgIoNpReFiX}_{rEgIoNiD}').encode(); bAsE = bytes.fromhex(xVb); iNnEr = bytearray(bAsE[3:3 + 142]); iNnEr[1] = 17; eB = eXtReGiOn.encode(); pAyLoAd = bytearray(); pAyLoAd.append(10); pAyLoAd.append(len(f1)); pAyLoAd.extend(f1); pAyLoAd.append(18); pAyLoAd.append(142); pAyLoAd.append(1); pAyLoAd.extend(iNnEr); pAyLoAd.append(24); pAyLoAd.append(2); pAyLoAd.append(34); pAyLoAd.append(len(eB)); pAyLoAd.extend(eB); return struct.pack('>I', len(pAyLoAd)) + bytes(pAyLoAd)

def fFmPeGeXeCuTaBlE():
    eXe = shutil.which('ffmpeg')
    if eXe: return eXe
    try: import imageio_ffmpeg; return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception as eXc: raise FileNotFoundError('ffmpeg is not installed.') from eXc

def oGgOpUsFrAmEsByTeS(dAtA): _, fRaMeS = pArSeOgGbUf(dAtA, dRaInAlL=True); yield from fRaMeS

def pArSeOgGbUf(bUf, dRaInAlL=False):
    fRaMeS = []
    while True:
        pOs = bUf.find(b'OggS')
        if pOs == -1: bUf = bUf[-3:] if len(bUf) >= 3 else bUf; break
        if len(bUf) < pOs + 27: break
        nSeGs = bUf[pOs + 26]; hEaDeReNd = pOs + 27 + nSeGs
        if len(bUf) < hEaDeReNd: break
        sEgTaBlE = bUf[pOs + 27:hEaDeReNd]; pAgEsIzE = sum(sEgTaBlE)
        if len(bUf) < hEaDeReNd + pAgEsIzE: break
        pAgEdAtA = bUf[hEaDeReNd:hEaDeReNd + pAgEsIzE]; bUf = bUf[hEaDeReNd + pAgEsIzE:]
        if pAgEdAtA[:8] in (b'OpusHead', b'OpusTags'): continue
        oFf = 0
        for s in sEgTaBlE:
            fRaMe = pAgEdAtA[oFf:oFf + s]; oFf += s
            if len(fRaMe) >= 4: fRaMeS.append(fRaMe)
    return (bUf, fRaMeS)

class VoIcEpLaYeR:
    def __init__(self, uId, rEgIoNpReFiX='ME', eXtReGiOn='ME', sEnDcHaT=None): self.uId = uId; self.rEgIoNpReFiX = rEgIoNpReFiX; self.eXtReGiOn = eXtReGiOn; self.SeNdChAt = sEnDcHaT; self.vOiCeReGiOnId = None; self.vOiCePoRt = None; self.vOiCeSeSsIoNtS = None; self.SdKvErIfYdOmAiN = 'ff.rtc.grtc.garenanow.com'; self._voice_f5 = 0; self._voice_f3 = 5094; self.VoIcEwRiTeR = None; self.VoIcErEaDeR = None; self.VoIcEpInGtAsK = None; self.VoIcEcOnNeCtTaSk = None; self.VoIcEiP = None; self.VoIcEpOrT = None; self.UdPtAsK = None; self.VoIcEsSrCrEfReSh = False; self.CuRrEnToGg = None; self.TrAcKtItLe = ''; self.TrAcKcHaNnEl = ''; self.TrAcKtOtAlFrAmEs = 0; self.TrAcKcUrReNtFrAmE = 0; self.PrOgReSsTaSk = None; self.StOpPeDfRaMe = 0; self.VoLuMe = 100

    async def sEnDcHaTmEsSaGe(self, mEsSaGe):
        if self.SeNdChAt:
            try: await self.SeNdChAt(mEsSaGe)
            except Exception: pass

    async def pRoGrEsSlOoP(self, pLaYbAcKtAsK):
        try:
            tOtAlFrAmEs = max(int(self.TrAcKtOtAlFrAmEs or 0), 1); tOtAlSeCoNdS = max(1, round(tOtAlFrAmEs / 50))
            def cLoCk(sEcOnDs): sEcOnDs = max(0, int(sEcOnDs)); return f'{sEcOnDs // 60}:{sEcOnDs % 60:02d}'
            def mAkEbAr(eLaPsEd, tOtAl, wIdTh=16): fIlLeD = min(wIdTh, int(eLaPsEd / max(tOtAl, 1) * wIdTh)); return '■' * fIlLeD + '□' * (wIdTh - fIlLeD)
            nExTrEpOrT = 15; lAsTfRaMe = 0
            while pLaYbAcKtAsK and (not pLaYbAcKtAsK.done()):
                await asyncio.sleep(1)
                if pLaYbAcKtAsK.done(): break
                cUrReNtFrAmE = max(0, int(self.TrAcKcUrReNtFrAmE or 0))
                if cUrReNtFrAmE + 100 < lAsTfRaMe: nExTrEpOrT = 15
                lAsTfRaMe = cUrReNtFrAmE; eLaPsEd = min(tOtAlSeCoNdS, (cUrReNtFrAmE + 1) // 50)
                if eLaPsEd >= nExTrEpOrT:
                    eLaPsEd = min(eLaPsEd, tOtAlSeCoNdS); bAr = mAkEbAr(eLaPsEd, tOtAlSeCoNdS); tItLe = (self.TrAcKtItLe or '▶ Now Playing').strip()[:65]; cHaNnEl = (self.TrAcKcHaNnEl or '').strip()[:35]; tItLeLiNe = f'[27EBF5]▶ [5427F5]{tItLe}'
                    if cHaNnEl: tItLeLiNe += f' | {cHaNnEl}'
                    mEsSaGe = f'{tItLeLiNe}\n[A627F5]\n[27EBF5][5427F5]{bAr}\n[27EBF5]{cLoCk(eLaPsEd)} [F227F5]/ [27EBF5]{cLoCk(tOtAlSeCoNdS)}  [A627F5]Vol:{int(self.VoLuMe)}%'; await self.sEnDcHaTmEsSaGe(mEsSaGe); nExTrEpOrT += 15
        except asyncio.CancelledError: pass
        except Exception as e: xMLoG('VOICE', f'Progress update error: {e}')

    def CoNfIgUrE(self, lOgInDaTaRaW=None, rEgIoN=None):
        if lOgInDaTaRaW:
            try:
                vD = xMExTrAcTgArEnAvOiCeDaTa(lOgInDaTaRaW)
                for eNtRy in vD['idc_servers']:
                    Ip, pOrT = eNtRy['ip_port'].split(':')
                    if eNtRy['idc'] == 'IDC2': self.vOiCePoRt = int(pOrT)
                    elif self.vOiCePoRt is None: self.vOiCePoRt = int(pOrT)
                w = vD.get('webrtc')
                if w and w.get('domains'): self.SdKvErIfYdOmAiN = w['domains'][0]
            except Exception as e: xMLoG('VOICE', f'configure failed: {e}')
        if rEgIoN and isinstance(rEgIoN, str) and rEgIoN.isalpha(): self.rEgIoNpReFiX = rEgIoN.upper(); m = {'EUROPE': 'eu', 'VN': 'vn', 'SA': 'sa', 'BR': 'br', 'ID': 'id', 'TW': 'tw', 'TH': 'th', 'SG': 'sg', 'ME': 'me', 'IND': 'in', 'NA': 'na', 'LATAM': 'la'}; self.eXtReGiOn = m.get(self.rEgIoNpReFiX, self.rEgIoNpReFiX.lower()[:2])

    def start(self, vOiCeReGiOnId):
        self.vOiCeReGiOnId = int(vOiCeReGiOnId)
        if not self.VoIcEcOnNeCtTaSk or self.VoIcEcOnNeCtTaSk.done(): self.VoIcEcOnNeCtTaSk = asyncio.create_task(self.vOiCeCoNnEcT())

    async def PlAy(self, UrL): await self.pLaYyT(UrL)

    async def PaUsEpLaYbAcK(self):
        tAsK = self.UdPtAsK
        if not tAsK or tAsK.done() or (not self.CuRrEnToGg): return False
        self.StOpPeDfRaMe = max(0, int(self.TrAcKcUrReNtFrAmE or 0))
        if self.PrOgReSsTaSk and (not self.PrOgReSsTaSk.done()):
            self.PrOgReSsTaSk.cancel()
            try: await self.PrOgReSsTaSk
            except asyncio.CancelledError: pass
        tAsK.cancel()
        try: await tAsK
        except asyncio.CancelledError: pass
        self.StOpPeDfRaMe = max(0, int(self.StOpPeDfRaMe or 0)); return True

    def ReSuMePlAyBaCk(self):
        if not self.CuRrEnToGg or not self.VoIcEiP or (not self.VoIcEpOrT): return False
        if self.UdPtAsK and (not self.UdPtAsK.done()): return False
        tOtAlFrAmEs = len(list(oGgOpUsFrAmEsByTeS(self.CuRrEnToGg)))
        if tOtAlFrAmEs <= 0: return False
        sTaRtFrAmE = min(max(0, int(self.StOpPeDfRaMe or 0)), tOtAlFrAmEs - 1); self.TrAcKcUrReNtFrAmE = sTaRtFrAmE; self.UdPtAsK = asyncio.create_task(self.vOiCeUdPlOoP(self.VoIcEiP, self.VoIcEpOrT, oGgDaTa=self.CuRrEnToGg, sTaRtFrAmE=sTaRtFrAmE)); self.PrOgReSsTaSk = asyncio.create_task(self.pRoGrEsSlOoP(self.UdPtAsK)); return True

    def StOp(self):
        for t in (self.UdPtAsK, self.PrOgReSsTaSk, self.VoIcEpInGtAsK, self.VoIcEcOnNeCtTaSk):
            if t and (not t.done()): t.cancel()
        w = self.VoIcEwRiTeR
        if w:
            try: w.close()
            except Exception: pass
        self.VoIcEiP = self.VoIcEpOrT = None

    async def vOiCeCoNnEcT(self):
        if not self.vOiCeReGiOnId: xMLoG('VOICE', 'ERROR: No region_id'); return
        self._voice_f5 = 0; self._voice_f3 = 5094; import aiohttp as _aiohttp
        async def rEaDvOiCeFrAmE(rEaDeR, tImEoUt):
            hEaDeR = await asyncio.wait_for(rEaDeR.readexactly(4), tImEoUt); fL = struct.unpack('>I', hEaDeR)[0]
            if fL <= 0 or fL > 65536: raise ValueError(f'invalid voice frame length: {fL}')
            return await asyncio.wait_for(rEaDeR.readexactly(fL), tImEoUt)
        sDkToKeN = None; rEdIrEcTiP, rEdIrEcTpOrT = (None, None); sDkVeRiFyUrL = f'https://{self.SdKvErIfYdOmAiN}/sdk/sdk_verify'; SdKvErIfYpAyLoAd = bytes.fromhex('0a8e010800100b180122074f6e65506c75732a013930cc80868c023a0961726d36342d76386142004a2439313864346563382d383733332d343930622d626334362d643132666139396337383238522a4646443538464234463736463634384332413545323145424346413341414538314234433942374439375a05766f69636562064e45323231316802720471636f6d12800160ad4251d2f821e2701e5e1d8b607d2b34dcb0c512300ac3e58396155780dc64686b20d05581c038ae28539fc3bc21ced330e31721e18e6c626972829f6878cb8ec7d95f2f7391bd25f9d7296f09f56f9bc5bccabaf10f09b58c39dc02c08995d6abe727d93bcea4123da86ad42f6500fa68e74ddc2ed2cb7af0aadd22d2ec93180120063800')
        def pArSeSdKrEsPoNsE(dAtA):
            nonlocal sDkToKeN, rEdIrEcTiP, rEdIrEcTpOrT
            if len(dAtA) < 4: return
            VpRoTo = xMDeCoDePrOtO(dAtA); F5 = VpRoTo.get('5'); CaNdS = F5 if isinstance(F5, list) else [F5] if F5 else []
            for _r in CaNdS:
                if isinstance(_r, bytes): _r = xMDeCoDePrOtO(_r)
                if isinstance(_r, dict):
                    RiP = _r.get('1'); RpOrT = _r.get('2')
                    if isinstance(RiP, str) and '.' in RiP and RpOrT: rEdIrEcTiP = RiP; rEdIrEcTpOrT = int(RpOrT); xMLoG('VOICE', f'SDK verify redirect: {rEdIrEcTiP}:{rEdIrEcTpOrT}'); break
            if not rEdIrEcTiP:
                mIp = re.search(b'([\\d]{1,3}\\.[\\d]{1,3}\\.[\\d]{1,3}\\.[\\d]{1,3})', dAtA)
                if mIp: rEdIrEcTiP = mIp.group(1).decode()
            PoS = 0
            while PoS < len(dAtA) - 2:
                if dAtA[PoS] == 18:
                    P2 = PoS + 1; VlEn = 0; ShIfT = 0
                    while P2 < len(dAtA):
                        _b = dAtA[P2]; VlEn |= (_b & 127) << ShIfT; P2 += 1; ShIfT += 7
                        if not _b & 128: break
                    if VlEn == 128 and P2 + 128 <= len(dAtA): sDkToKeN = dAtA[P2:P2 + 128]; break
                PoS += 1
        try:
            SsLcTx = __import__('ssl').create_default_context(); SsLcTx.check_hostname = False; SsLcTx.verify_mode = __import__('ssl').CERT_NONE
            async with _aiohttp.ClientSession() as SeSs:
                async with SeSs.post(sDkVeRiFyUrL, data=SdKvErIfYpAyLoAd, headers={'Host': self.SdKvErIfYdOmAiN, 'Accept': '*/*', 'Accept-Encoding': 'identity', 'Content-Type': 'application/x-www-form-urlencoded', 'Content-Length': str(len(SdKvErIfYpAyLoAd))}, ssl=SsLcTx, timeout=_aiohttp.ClientTimeout(total=8)) as ReSp:
                    RbOdY = await ReSp.read(); xMLoG('VOICE', f'SDK verify HTTPS: status={ReSp.status} len={len(RbOdY)}')
                    if ReSp.status == 200 and len(RbOdY) > 4: pArSeSdKrEsPoNsE(RbOdY)
        except Exception as e: xMLoG('VOICE', f'SDK verify HTTPS failed: {e}')
        if not rEdIrEcTiP:
            try:
                import socket as _sock; InFoS = await asyncio.get_event_loop().run_in_executor(None, lambda: _sock.getaddrinfo(self.SdKvErIfYdOmAiN, 8012, _sock.AF_INET)); TcPiPs = list(dict.fromkeys((iNfO[4][0] for iNfO in InFoS))); TcPpKt = struct.pack('>I', len(SdKvErIfYpAyLoAd)) + SdKvErIfYpAyLoAd
                for TiP in TcPiPs:
                    try:
                        Tr, Tw = await asyncio.wait_for(asyncio.open_connection(TiP, 8012), timeout=5.0); Tw.write(TcPpKt); await Tw.drain(); TbOdY = b''
                        try:
                            ChUnK = await asyncio.wait_for(Tr.read(65536), timeout=8.0)
                            if ChUnK: TbOdY = ChUnK
                        except asyncio.TimeoutError: pass
                        try: Tw.close()
                        except Exception: pass
                        if TbOdY:
                            pArSeSdKrEsPoNsE(TbOdY[4:] if len(TbOdY) > 4 else TbOdY)
                            if rEdIrEcTiP: break
                    except Exception: pass
            except Exception as e: xMLoG('VOICE', f'SDK verify TCP fallback failed: {e}')
        if not rEdIrEcTiP or not rEdIrEcTpOrT: xMLoG('VOICE', 'ERROR: No redirect from SDK verify'); return
        try: r2, w2 = await asyncio.wait_for(asyncio.open_connection(rEdIrEcTiP, rEdIrEcTpOrT), timeout=5.0)
        except Exception as e: xMLoG('VOICE', f'Step2 failed: {e}'); return
        w2.write(xMBuIlDvOiCeReDiReCt(self.uId, self.vOiCeReGiOnId, self.rEgIoNpReFiX, self.eXtReGiOn)); await w2.drain(); vOiCeIp, vOiCePoRt = (None, None)
        try:
            h2 = await asyncio.wait_for(r2.readexactly(4), timeout=5.0); rL = struct.unpack('>I', h2)[0]
            if 0 < rL <= 65536:
                rEsP2 = h2 + await asyncio.wait_for(r2.readexactly(rL), timeout=5.0); pRoTo = xMDeCoDePrOtO(rEsP2[4:]); iPvAl = pRoTo.get('1'); pOrTvAl = pRoTo.get('2')
                if isinstance(iPvAl, str) and '.' in iPvAl: vOiCeIp = iPvAl
                if isinstance(pOrTvAl, int): vOiCePoRt = pOrTvAl
        except asyncio.TimeoutError: pass
        try: w2.close()
        except Exception: pass
        if not vOiCeIp or not vOiCePoRt: xMLoG('VOICE', 'ERROR: No voice IP from redirect'); return
        try: r3, w3 = await asyncio.wait_for(asyncio.open_connection(vOiCeIp, vOiCePoRt), timeout=5.0)
        except Exception as e: xMLoG('VOICE', f'Step3 failed: {e}'); return
        self.VoIcEwRiTeR = w3; self.VoIcErEaDeR = r3; aUtH3 = xMBuIlDvOiCeAuTh(self.uId, self.vOiCeReGiOnId, vOiCePoRt, self.rEgIoNpReFiX); w3.write(aUtH3[:4]); await w3.drain(); w3.write(aUtH3[4:]); await w3.drain()
        try:
            rEsP3 = await rEaDvOiCeFrAmE(r3, 3.0)
            if rEsP3:
                _p = xMDeCoDePrOtO(rEsP3); self._voice_f3 = int(_p.get('3', 5094)); f5VaLuE = _p.get('5', _p.get('13', 0))
                if isinstance(f5VaLuE, dict): f5VaLuE = f5VaLuE.get('1', 0)
                if isinstance(f5VaLuE, list): f5VaLuE = f5VaLuE[0] if f5VaLuE else 0
                self._voice_f5 = int(f5VaLuE) & 4294967295
        except (asyncio.TimeoutError, TypeError, ValueError): pass
        if self._voice_f5 == 0:
            xMLoG('VOICE', 'f5=0 wrong MCU session')
            try: w3.close(); await w3.wait_closed()
            except Exception: pass
            self.VoIcEwRiTeR = None; self.VoIcErEaDeR = None; return
        cUsToM = xMBuIlDvOiCeCuStOm(self.uId, self.vOiCeReGiOnId, mCuIp=vOiCeIp, rEgIoNpReFiX=self.rEgIoNpReFiX); w3.write(cUsToM[:4]); await w3.drain(); w3.write(cUsToM[4:]); await w3.drain()
        try:
            rEsP4 = await rEaDvOiCeFrAmE(r3, 3.0)
            if rEsP4:
                rAw = rEsP4[4:] if rEsP4[:4] != b'\xfe\xff\xff\x7f' else rEsP4; iDx = rAw.find(b'\xfe\xff\xff\x7f')
                if iDx != -1:
                    tSiDx = rAw.find(b'\x17v', iDx)
                    if tSiDx != -1 and tSiDx + 6 <= len(rAw): self.vOiCeSeSsIoNtS = rAw[tSiDx + 2:tSiDx + 6]
        except asyncio.TimeoutError: pass
        if self.VoIcEpInGtAsK: self.VoIcEpInGtAsK.cancel()
        self.VoIcEpInGtAsK = asyncio.create_task(self.vOiCePiNgLoOp(w3, r3)); self.VoIcEiP = vOiCeIp; self.VoIcEpOrT = vOiCePoRt
        async def vOiCeTcPrEaDeR():
            try:
                while True:
                    try: dAtA = await rEaDvOiCeFrAmE(r3, 30.0)
                    except (asyncio.IncompleteReadError, ConnectionError):
                        if self.UdPtAsK and (not self.UdPtAsK.done()): self.UdPtAsK.cancel()
                        break
                    try:
                        p = xMDeCoDePrOtO(dAtA); iNnEr = p.get('1', {}); pKtTyPe = iNnEr.get('1', 0) if isinstance(iNnEr, dict) else 0; fIeLd2 = p.get('2', 0)
                        if pKtTyPe == 11 and fIeLd2:
                            self.VoIcEsSrCrEfReSh = True
                            async def dOrEaUtH(): a = xMBuIlDvOiCeAuTh(self.uId, self.vOiCeReGiOnId, vOiCePoRt, self.rEgIoNpReFiX); w3.write(a[:4]); await w3.drain(); w3.write(a[4:]); await w3.drain(); c = xMBuIlDvOiCeCuStOm(self.uId, self.vOiCeReGiOnId, mCuIp=vOiCeIp, rEgIoNpReFiX=self.rEgIoNpReFiX); w3.write(c[:4]); await w3.drain(); w3.write(c[4:]); await w3.drain()
                            asyncio.create_task(dOrEaUtH())
                    except Exception: pass
            except Exception as e: xMLoG('VOICE', f'TCP reader error: {e}')
        asyncio.create_task(vOiCeTcPrEaDeR()); xMLoG('VOICE', f'Step3: Done. Streaming to {vOiCeIp}:{vOiCePoRt + 2}')

    async def vOiCePiNgLoOp(self, wRiTeR, rEaDeR):
        try:
            while wRiTeR and (not wRiTeR.transport.is_closing()):
                await asyncio.sleep(5)
                try: pInGpKt = xMBuIlDvOiCePiNg(self.uId, self.vOiCeReGiOnId, self.vOiCePoRt, getattr(self, '_voice_f3', 11)); wRiTeR.write(pInGpKt); await wRiTeR.drain()
                except Exception: break
        except asyncio.CancelledError: pass

    async def vOiCeUdPlOoP(self, Ip, pOrT, eNcOdEtAsK=None, oGgDaTa=None, sTaRtFrAmE=0):
        import socket as _sock
        uDpPoRt = pOrT + 2
        if oGgDaTa is None and eNcOdEtAsK is not None:
            oGgDaTa = await eNcOdEtAsK
        if not oGgDaTa:
            return
        fRaMeS = list(oGgOpUsFrAmEsByTeS(oGgDaTa))
        cOnVeRtEd = []
        for f in fRaMeS:
            if f[0] == 120:
                continue
            if f[0] == 75 and len(f) > 2 and f[1] == 1:
                cOnVeRtEd.append(bytes([72]) + f[2:])
            else:
                cOnVeRtEd.append(f)
        fRaMeS = cOnVeRtEd
        if not fRaMeS:
            raise RuntimeError('No playable Opus frames were found')
        uDp = _sock.socket(_sock.AF_INET, _sock.SOCK_DGRAM)
        mAgIc = b'Ao'
        sEq = random.randint(0, 65535)
        tS = random.randint(0, 4294967295)
        fRaMeSaMpLeS = 960
        fRaMeDuRaTiOn = 0.02
        f3VaL = getattr(self, '_voice_f3', 5094)
        fIxEd2 = b'\x00\x00' + f3VaL.to_bytes(2, 'big')
        mIcOpEn = b'q\5\x07\x00\x00\x00\x00\x80\x02\x00\x00\x00\x00' + f3VaL.to_bytes(2, 'big')
        uDp.setblocking(False)
        try:
            uDp.sendto(mIcOpEn, (Ip, uDpPoRt))
        except OSError:
            pass
        try:
            sEqLoOp = sEq
            tSlOoP = tS
            sTaRtFrAmE = min(max(0, int(sTaRtFrAmE or 0)), len(fRaMeS))
            self.TrAcKcUrReNtFrAmE = sTaRtFrAmE
            nExTsEnD = time.monotonic()
            for i in range(sTaRtFrAmE, len(fRaMeS)):
                oPuSfRaMe = fRaMeS[i]
                f5VaL = getattr(self, '_voice_f5', 0)
                fIxEd1 = f5VaL.to_bytes(4, 'big')
                hEaDeR = struct.pack('>2sHI4s4s', mAgIc, sEqLoOp & 65535,
                                     tSlOoP & 4294967295, fIxEd1, fIxEd2)
                uDp.sendto(hEaDeR + oPuSfRaMe, (Ip, uDpPoRt))
                self.TrAcKcUrReNtFrAmE = i + 1
                sEqLoOp = (sEqLoOp + 1) & 65535
                tSlOoP = (tSlOoP + fRaMeSaMpLeS) & 4294967295
                nExTsEnD += fRaMeDuRaTiOn
                sLeEpTiMe = nExTsEnD - time.monotonic()
                if sLeEpTiMe > 0:
                    await asyncio.sleep(sLeEpTiMe)
            self.TrAcKcUrReNtFrAmE = len(fRaMeS)
            xMLoG('VOICE', f'UDP track completed: {len(fRaMeS)} Opus frames')
        except asyncio.CancelledError:
            self.StOpPeDfRaMe = max(0, int(self.TrAcKcUrReNtFrAmE or 0))
            raise
        except Exception as exc:
            xMLoG('VOICE', f'UDP send failed: {type(exc).__name__}: {exc}')
            raise
        finally:
            uDp.close()

    async def pLaYyT(self, UrL):
        import subprocess, tempfile as _tmp, hashlib
        if self.PrOgReSsTaSk and (not self.PrOgReSsTaSk.done()): self.PrOgReSsTaSk.cancel()
        if self.UdPtAsK and (not self.UdPtAsK.done()): self.UdPtAsK.cancel(); await asyncio.sleep(0.3)
        if not self.VoIcEiP or not self.VoIcEpOrT:
            await self.sEnDcHaTmEsSaGe('[FF0000][b][i]جار تجهيز الاتصال الصوتي...[/i][/b]')
            dEaDlInE = asyncio.get_running_loop().time() + 55.0
            while (not self.VoIcEiP or not self.VoIcEpOrT) and asyncio.get_running_loop().time() < dEaDlInE:
                connect_task = self.VoIcEcOnNeCtTaSk
                if connect_task and connect_task.done():
                    try:
                        connect_error = connect_task.exception()
                    except asyncio.CancelledError:
                        connect_error = 'voice connection was cancelled'
                    if connect_error:
                        raise RuntimeError(f'Voice connection failed: {connect_error}')
                await asyncio.sleep(0.25)
            if not self.VoIcEiP or not self.VoIcEpOrT:
                raise TimeoutError('Voice connection did not become ready within 55 seconds')
        vIdMaTcH = re.search('[?&]v=([\\w-]{11})', UrL); cAcHeKeY = vIdMaTcH.group(1) if vIdMaTcH else hashlib.md5(UrL.encode()).hexdigest()[:16]; cAcHeFiLe = os.path.join(xCd, f'{cAcHeKeY}.opus'); vOlUmEvAl = self.VoLuMe / 100.0
        def eNcOdE():
            if os.path.exists(cAcHeFiLe) and os.path.getsize(cAcHeFiLe) > 1000: xMLoG('VOICE', f'Cache hit: {cAcHeFiLe}'); return open(cAcHeFiLe, 'rb').read()
            import yt_dlp; wAvPaTh = _tmp.mktemp(suffix='.src')
            with yt_dlp.YoutubeDL({'format': 'bestaudio/best', 'outtmpl': wAvPaTh, 'quiet': True, 'no_warnings': True, 'noplaylist': True, 'nocheckcertificate': True, 'overwrites': True, 'ffmpeg_location': fFmPeGeXeCuTaBlE()}) as yDl: yDl.download([UrL])
            if not os.path.exists(wAvPaTh) or os.path.getsize(wAvPaTh) < 1000: raise Exception('yt-dlp returned an empty or invalid audio file')
            subprocess.run([fFmPeGeXeCuTaBlE(), '-loglevel', 'quiet', '-y', '-threads', '0', '-i', wAvPaTh, '-ar', '16000', '-ac', '1', '-af', f'volume={vOlUmEvAl},loudnorm=I=-16:TP=-1.5:LRA=11', wAvPaTh + '.processed.wav'], check=True); pRoCeSsEdWaV = wAvPaTh + '.processed.wav'
            try: os.unlink(wAvPaTh)
            except: pass
            wAvPaTh = pRoCeSsEdWaV; oGgPaTh = _tmp.mktemp(suffix='.opus'); subprocess.run([fFmPeGeXeCuTaBlE(), '-loglevel', 'error', '-y', '-threads', '0', '-i', wAvPaTh, '-c:a', 'libopus', '-application', 'voip', '-b:a', '96000', '-vbr', 'off', '-frame_duration', '20', '-ar', '16000', '-ac', '1', '-f', 'ogg', oGgPaTh], check=True); dAtA = open(oGgPaTh, 'rb').read()
            try:
                with open(cAcHeFiLe, 'wb') as cF: cF.write(dAtA)
            except: pass
            for p in (wAvPaTh, oGgPaTh):
                try: os.unlink(p)
                except: pass
            return dAtA
        lOoP = asyncio.get_event_loop()
        try: oGgDaTa = await lOoP.run_in_executor(None, eNcOdE)
        except Exception as e: await self.sEnDcHaTmEsSaGe(f'[FF0000][b][i]Download failed: {str(e)[:60]}[/i][/b]'); return
        await self.sEnDcHaTmEsSaGe(f'[FF0000][b][i]NOW PLAYING[/i][/b]\n[00BFFF][b][i]{self.TrAcKtItLe[:45]}[/i][/b]\n[FF0000][b][i]{self.TrAcKcHaNnEl[:30]}[/i][/b]'); self.CuRrEnToGg = oGgDaTa; self.TrAcKtOtAlFrAmEs = len(list(oGgOpUsFrAmEsByTeS(oGgDaTa))); self.TrAcKcUrReNtFrAmE = 0; self.UdPtAsK = asyncio.create_task(self.vOiCeUdPlOoP(self.VoIcEiP, self.VoIcEpOrT, oGgDaTa=oGgDaTa)); self.PrOgReSsTaSk = asyncio.create_task(self.pRoGrEsSlOoP(self.UdPtAsK))

def fMt(sEc): m, s = divmod(int(max(sEc or 0, 0)), 60); return f'{m}:{s:02d}'

def yTdLsEaRcH(qUeRy, n=1):
    import yt_dlp; oPtS = {'quiet': True, 'skip_download': True, 'extract_flat': True, 'noplaylist': True, 'no_warnings': True, 'nocheckcertificate': True}
    with yt_dlp.YoutubeDL(oPtS) as yDl:
        if qUeRy.startswith(('http://', 'https://')): return [{'title': qUeRy, 'url': qUeRy, 'channel': '', 'duration': 0}]
        iNfO = yDl.extract_info(f'scsearch{n}:{qUeRy}', download=False)
    oUt = []
    for eNtRy in (iNfO or {}).get('entries') or []:
        tRaCkUrL = eNtRy.get('webpage_url') or eNtRy.get('original_url') or eNtRy.get('url')
        if not tRaCkUrL or not str(tRaCkUrL).startswith(('http://', 'https://')): continue
        oUt.append({'title': eNtRy.get('title') or '?', 'url': tRaCkUrL, 'channel': eNtRy.get('uploader') or eNtRy.get('channel') or '', 'duration': int(eNtRy.get('duration') or 0)})
    return oUt
