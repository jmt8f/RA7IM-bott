import requests
import os
try:
    import psutil
except ImportError:
    psutil = None
import sys
import jwt
import json
import binascii
import time
import urllib3
import base64
import datetime
import re
import socket
import threading
import random
import asyncio
import aiohttp
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad
from xP import *
from music_player import VoIcEpLaYeR, yTdLsEaRcH
from datetime import datetime as dt
from concurrent.futures import ThreadPoolExecutor
from threading import Thread, Lock, Event
from cfonts import render, say

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

connected_clients = {}
connected_clients_lock = threading.Lock()

admin_uid = "7402735275"
ADMIN_UIDS = {"7402735275"}

EMOTE_LIST = [
    909000063, 909000068, 909000075, 909000081, 909000085,
    909000090, 909033001, 909033002, 909035007, 909035012,
    909051003, 909038010, 909038012, 909039011, 909040010,
    909037011, 909041005, 909045001, 909042008, 909049010,
    909000098
]


def is_admin(uid):
    return str(uid) in ADMIN_UIDS


spam_threads = {}
spam_threads_lock = threading.Lock()
music_session_lock = threading.Lock()
music_session_owner = None


def build_spam_invite(bot_uid, target_uid, key, iv):
    vals = [1048576, 32768, 2048, 64, 11233, 262144]
    r = random.choice(vals)
    fields = {
        1: 33,
        2: {
            1: int(target_uid),
            2: "ME", 3: 1, 4: 1, 6: "yyt", 7: 330, 8: 1000,
            9: 100, 10: "DZ", 12: 1, 13: int(target_uid), 16: 1,
            17: {2: 159, 4: "y[WW", 6: 11, 8: "1.132.9", 9: 3, 10: 1},
            18: 306, 19: 18, 24: 902027027,
            26: {},
            27: {1: 11, 2: int(bot_uid), 3: 1000},
            28: {},
            31: {1: 1, 2: r},
            32: r,
            34: {
                1: int(bot_uid), 2: 8,
                3: "\u0010\u0015\b\n\u000b\u0013\f\u000f\u0011\u0004\u0007\u0002\u0003\r\u000e\u0012\u0001\u0005\u0006"
            },
        },
    }
    return generate_packet(create_proto(fields).hex(), '0519', key, iv)


def _spam_worker(xSeT, target_uid, stop_event):
    try:
        bot_uid = int(xSeT.AccounT_Uid) if hasattr(xSeT, 'AccounT_Uid') and xSeT.AccounT_Uid else int(xSeT.DeCode_CliEnt_Uid)
    except Exception:
        bot_uid = 0

    while not stop_event.is_set():
        try:
            if not (hasattr(xSeT, 'CliEnts2') and xSeT.CliEnts2):
                time.sleep(1)
                continue
            pkt = build_spam_invite(bot_uid, target_uid, xSeT.key, xSeT.iv)
            if pkt:
                with xSeT.send_lock:
                    xSeT.CliEnts2.send(pkt)
            time.sleep(0.15)
        except Exception:
            time.sleep(0.5)


def spam_start(xSeT, target_uid):
    with spam_threads_lock:
        if target_uid in spam_threads and not spam_threads[target_uid].is_set():
            return True, "Already RuNnInG"

        stop_event = threading.Event()
        spam_threads[target_uid] = stop_event

    with connected_clients_lock:
        clients = list(connected_clients.values())

    if not clients:
        return False, "No connected accounts!"

    started = 0
    for client in clients:
        try:
            t = threading.Thread(
                target=_spam_worker,
                args=(client, int(target_uid), stop_event),
                daemon=True
            )
            t.start()
            started += 1
        except Exception:
            pass

    if started == 0:
        return False, "Failed to start spam threads"
    return True, "DoNe"


def spam_stop(target_uid):
    with spam_threads_lock:
        ev = spam_threads.pop(target_uid, None)
    if ev is None:
        return True, "UID was Not RunninG"
    ev.set()
    return True, "DoNe"



async def send_friend_request(target_uid, token, region=None):
    try:
        encrypted_id = EnC_Uid(target_uid, Tp='Uid')
        payload = f"08a7c4839f1e10{encrypted_id}1801"

        plain_text = bytes.fromhex(payload)
        key_bytes = bytes([89, 103, 38, 116, 99, 37, 68, 69, 117, 104, 54, 37, 90, 99, 94, 56])
        iv_bytes = bytes([54, 111, 121, 90, 68, 114, 50, 50, 69, 51, 121, 99, 104, 106, 77, 37])
        cipher = AES.new(key_bytes, AES.MODE_CBC, iv_bytes)
        encrypted_payload = cipher.encrypt(pad(plain_text, AES.block_size)).hex()

        url = "https://clientbp.ppmainecoonghj.com/RequestAddingFriend"
        headers = {
            "Authorization": f"Bearer {token}",
            "X-Unity-Version": "2018.4.11f1",
            "X-GA": "v1 1",
            "ReleaseVersion": "OB56",
            "Content-Type": "application/x-www-form-urlencoded",
            "User-Agent": "Dalvik/2.1.0 (Linux; Android 9)"
        }

        async with aiohttp.ClientSession() as session:
            async with session.post(url, headers=headers,
                                    data=bytes.fromhex(encrypted_payload),
                                    ssl=False, timeout=20) as response:
                if response.status == 200:
                    return True, "DoNe SenD"
                else:
                    return False, f"Failed: {response.status}"
    except Exception as e:
        return False, f"Error: {str(e)}"


async def remove_friend(target_uid, token, region=None):
    try:
        def _varint(n):
            out = b""
            while True:
                b = n & 0x7f
                n >>= 7
                if n:
                    out += bytes([b | 0x80])
                else:
                    out += bytes([b])
                    return out

        proto = b"\x08" + _varint(int(admin_uid))
        proto += b"\x10" + _varint(int(target_uid))

        key_bytes = bytes([89, 103, 38, 116, 99, 37, 68, 69, 117, 104, 54, 37, 90, 99, 94, 56])
        iv_bytes = bytes([54, 111, 121, 90, 68, 114, 50, 50, 69, 51, 121, 99, 104, 106, 77, 37])
        cipher = AES.new(key_bytes, AES.MODE_CBC, iv_bytes)
        encrypted_bytes = cipher.encrypt(pad(proto, AES.block_size))

        url = "https://clientbp.ppmainecoonghj.com/RemoveFriend"
        headers = {
            'Authorization': f"Bearer {token}",
            'User-Agent': "Dalvik/2.1.0 (Linux; Android 9)",
            'Content-Type': "application/x-www-form-urlencoded",
            'X-Unity-Version': "2018.4.11f1",
            'X-GA': "v1 1",
            'ReleaseVersion': "OB56"
        }

        async with aiohttp.ClientSession() as session:
            async with session.post(url, data=encrypted_bytes,
                                    headers=headers, ssl=False, timeout=20) as response:
                if response.status == 200:
                    return True, "DoNe ReMoVe"
                else:
                    return False, f"Failed: {response.status}"
    except Exception as e:
        return False, f"Error: {str(e)}"


def run_async(coro):
    try:
        loop = asyncio.new_event_loop()
        try:
            return loop.run_until_complete(coro)
        finally:
            loop.close()
    except Exception as e:
        return False, f"Async Error: {e}"


class xCLF():

    def __init__(xSeT, id, password, region=None):
        xSeT.id = str(id)
        xSeT.password = password
        xSeT.region = str(region or REGION).upper()
        xSeT.stop_event = threading.Event()
        xSeT.thread_pool = ThreadPoolExecutor(max_workers=20)
        xSeT.active_threads = []
        xSeT.thread_timeout = 30
        xSeT.InPuTMsG = ""
        xSeT.DeCode_CliEnt_Uid = ""
        xSeT.AccounT_Uid = ""
        xSeT.max_retries = 3
        xSeT.retry_count = 0
        xSeT.invite_block_until = 0
        xSeT.invite_processing = False
        xSeT.new_squad_event = threading.Event()
        xSeT.stop_secondary = threading.Event()

        # Music has its own asyncio loop so audio processing never blocks TCP chat.
        xSeT.Login_Data_Raw = None
        xSeT.voice_region_id = None
        xSeT.voice_region_event = threading.Event()
        xSeT.music_loop = None
        xSeT.music_loop_thread = None
        xSeT.music_loop_ready = threading.Event()
        xSeT.music_player = None
        xSeT.music_active = False
        xSeT.music_cancelled = False
        xSeT.music_generation = 0
        xSeT.music_worker = None
        xSeT.music_join_requested = False
        xSeT.music_joined = False
        xSeT.music_chat_authenticated = False
        xSeT.music_leave_sent = False
        xSeT.music_voice_auth_error = None
        xSeT.music_target_team_code = None
        xSeT.music_squad_owner = None

        xSeT.socket_send_lock = threading.Lock()
        xSeT.send_lock = threading.Lock()
        xSeT.squad_lock = threading.Lock()
        xSeT.squad_data = None

        xSeT.secondary_thread = None
        xSeT.JwT_ToKen = None
        xSeT.Online_Auth_Token = None
        xSeT.key = Key
        xSeT.iv = Iv
        xSeT.ts = 0
        xSeT.Name = f'Bot-{str(id)[-4:]}'
        xSeT.CliEnts = None
        xSeT.CliEnts2 = None
        xSeT._rx_buf = b""

        with connected_clients_lock:
            connected_clients[xSeT.id] = xSeT

        xSeT.GeNToKeNLogin()

    def Get_Player_Info(xSeT, uid):
        try:
            xDaTa = bytes.fromhex(EnC_AEs(f"08{EnC_Uid(uid, Tp='Uid')}1007"))
            uRL = "https://clientbp.ppmainecoonghj.com/GetPlayerPersonalShow"
            Hr = {
                'X-Unity-Version': '2018.4.11f1',
                'ReleaseVersion': 'OB56',
                'Content-Type': 'application/x-www-form-urlencoded',
                'X-GA': 'v1 1',
                'Authorization': f'Bearer {xSeT.JwT_ToKen}',
                'Content-Length': '16',
                'User-Agent': 'Dalvik/2.1.0 (Linux; U; Android 7.1.2; ASUS_Z01QD Build/QKQ1.190825.002)',
                'Host': 'clientbp.ppmainecoonghj.com',
                'Connection': 'Keep-Alive',
                'Accept-Encoding': 'gzip'
            }
            response = requests.post(uRL, headers=Hr, data=xDaTa, verify=False)
            if response.status_code in [200, 201]:
                packet = binascii.hexlify(response.content).decode('utf-8')
                DaTa_Pb2 = json.loads(DeCode_PackEt_Safe(packet))
                try:
                    a1 = str(DaTa_Pb2["1"]["data"]["1"]["data"])
                    a2 = DaTa_Pb2["1"]["data"]["21"]["data"]
                    name = DaTa_Pb2["1"]["data"]["3"]["data"]
                    player_server = DaTa_Pb2["1"]["data"]["5"]["data"]
                    player_bio = DaTa_Pb2["9"]["data"]["9"]["data"]
                    player_level = DaTa_Pb2["1"]["data"]["6"]["data"]
                    account_date = dt.fromtimestamp(DaTa_Pb2["1"]["data"]["44"]["data"]).strftime("%I:%M %p - %d/%m/%y")
                    last_login = dt.fromtimestamp(DaTa_Pb2["1"]["data"]["24"]["data"]).strftime("%I:%M %p - %d/%m/%y")
                    a = f'''
[FFFFFF][c][b]NaMe ! 
[0DFFF7]{name}
[FFFFFF]Id ! 
[0DFFF7]{xMsGFixinG(a1)}
[FFFFFF]LikEs ! 
[0DFFF7]{xMsGFixinG(a2)}
[FFFFFF]LeVeL ! 
[0DFFF7]{player_level}
[FFFFFF]SeRvEr ! 
[0DFFF7]{player_server}
[FFFFFF]Bio ! 
[0DFFF7]{player_bio}
[FFFFFF]CreaTinG ! 
[0DFFF7]{account_date}
[FFFFFF]LasT LoGin ! 
[0DFFF7]{last_login}'''
                    a = a.replace('[i]', '')
                    return a
                except Exception:
                    return f'\n[b][c][FFD700]FaiLEd GeTinG PLayer InFo !\n'
            else:
                return f'\n[b][c][FFD700]FaiLEd GeTinG PLayer InFo !\n'
        except Exception as e:
            return f'\n[b][c][FFD700]Error => {str(e)}\n'

    def GhoST_SeT(xSeT, teamcode, names_input):
        try:
            if not ChEck_TeamCode(teamcode):
                return False
            with connected_clients_lock:
                if len(connected_clients) < 3:
                    print("Error => You WanT 3 AccoUnTe!")
                    return False
                ghost_clients = list(connected_clients.values())[:3]

            first_client = ghost_clients[0]
            team_data = xSeT.GeTinFoSq(first_client, teamcode)

            if not team_data["success"]:
                print("Error In GeT Info Sq!")
                return False

            OwNer_UiD = team_data["OwNer_UiD"]
            SQuAD_CoDe = team_data["SQuAD_CoDe"]

            names_list = [name.strip() for name in names_input.split(',')]
            if len(names_list) == 2:
                with xSeT.socket_send_lock:
                    xSeT.CliEnts.send(xMsgPr(
                        '[b][c][FF0000]Error Use 3 name or 1 name!',
                        2, xSeT.DeCode_CliEnt_Uid, xSeT.DeCode_CliEnt_Uid,
                        xSeT.key, xSeT.iv))
                return False

            if len(names_list) == 1:
                names_list = [names_list[0]] * 3

            names_list = names_list[:3]
            while len(names_list) < 3:
                names_list.append(names_list[-1])

            threads = []
            for i, client in enumerate(ghost_clients):
                name = names_list[i]
                thread = threading.Thread(
                    target=xSeT.SeNT_GhoST,
                    args=(client, OwNer_UiD, name, SQuAD_CoDe, i + 1))
                threads.append(thread)
                thread.start()

            for thread in threads:
                thread.join(timeout=10)
            return True
        except Exception as e:
            print(f"Error => CmD GhOsT! {e}")
            return False

    def GeTinFoSq(xSeT, client, teamcode):
        try:
            if not (hasattr(client, 'CliEnts2') and client.CliEnts2):
                return {"success": False}

            with client.squad_lock:
                client.squad_data = None
            client.new_squad_event.clear()

            with client.send_lock:
                client.CliEnts2.send(JoinSq(teamcode, client.key, client.iv))

            if not client.new_squad_event.wait(timeout=5):
                return {"success": False}

            with client.squad_lock:
                data = client.squad_data
                client.squad_data = None

            if not data:
                return {"success": False}

            hexdata = data.hex()
            if len(hexdata) <= 10:
                return {"success": False}

            dT = json.loads(DeCode_PackEt_Safe(hexdata[10:]))
            OwNer_UiD, SQuAD_CoDe, ChaT_CoDe = GeTSQDaTa(dT)

            if OwNer_UiD and SQuAD_CoDe:
                with client.send_lock:
                    client.CliEnts2.send(Exit('000000', client.key, client.iv))
                time.sleep(0.3)
                return {"success": True, "OwNer_UiD": OwNer_UiD, "SQuAD_CoDe": SQuAD_CoDe}
        except Exception as e:
            print(f"Error => GeTinFoSq: {e}")
        return {"success": False}

    def GeTinFoSqMsG(xSeT, teamcode):
        try:
            if not (hasattr(xSeT, 'CliEnts2') and xSeT.CliEnts2):
                return {"success": False}

            with xSeT.squad_lock:
                xSeT.squad_data = None
            xSeT.new_squad_event.clear()

            with xSeT.send_lock:
                xSeT.CliEnts2.send(JoinSq(teamcode, xSeT.key, xSeT.iv))

            if not xSeT.new_squad_event.wait(timeout=5):
                return {"success": False}

            with xSeT.squad_lock:
                data = xSeT.squad_data
                xSeT.squad_data = None

            if not data:
                return {"success": False}

            hexdata = data.hex()
            if len(hexdata) <= 10:
                return {"success": False}

            dT = json.loads(DeCode_PackEt_Safe(hexdata[10:]))
            OwNer_UiD, SQuAD_CoDe, ChaT_CoDe = GeTSQDaTa(dT)

            if OwNer_UiD and ChaT_CoDe:
                with xSeT.send_lock:
                    xSeT.CliEnts2.send(Exit('000000', xSeT.key, xSeT.iv))
                time.sleep(0.3)
                return {"success": True, "OwNer_UiD": OwNer_UiD, "ChaT_CoDe": ChaT_CoDe}
            return {"success": False}
        except Exception as e:
            print(f"Error => GeT Team DaTa CmD MsG! {str(e)}")
            return {"success": False}

    def SeNT_GhoST(xSeT, client, OwNer_UiD, name, SQuAD_CoDe, client_num):
        try:
            if hasattr(client, 'CliEnts2') and client.CliEnts2:
                pkt = GhostSq(OwNer_UiD, name, SQuAD_CoDe, client.key, client.iv)
                with client.send_lock:
                    client.CliEnts2.send(pkt)
        except Exception as e:
            print(f"Error => SeNt GhOsTs! {e}")

    def SeNd_SpaM_MsG(xSeT, OwNer_UiD, ChaT_CoDe, message):
        try:
            threads = []
            with connected_clients_lock:
                message_clients = list(connected_clients.values())[:3]
            for client in message_clients:
                thread = threading.Thread(target=xSeT.SeNd_MsG,
                                          args=(client, OwNer_UiD, ChaT_CoDe, message))
                threads.append(thread)
                thread.start()
            for thread in threads:
                thread.join(timeout=30)
        except Exception as e:
            print(f"Error => SeNd Spam MsG In AccoUnT! {e}")

    def SeNd_MsG(xSeT, client, OwNer_UiD, ChaT_CoDe, message):
        try:
            if hasattr(client, 'CliEnts') and client.CliEnts:
                pkt = OpenCh(OwNer_UiD, ChaT_CoDe, client.key, client.iv)
                with client.socket_send_lock:
                    client.CliEnts.send(pkt)
                time.sleep(0.5)
                for i in range(50):
                    try:
                        msg_pkt = MsqSq(
                            f'[b][c]{generate_random_color()}{message}',
                            OwNer_UiD, client.key, client.iv)
                        with client.socket_send_lock:
                            client.CliEnts.send(msg_pkt)
                        time.sleep(0.4)
                    except Exception:
                        break
        except Exception as e:
            print(f"Error => SeNd SpaM MsG! {e}")

    def xS_EmoTe(xSeT, target_id, emote_id):
        try:
            fields = {
                1: 21,
                2: {
                    1: 804266880,
                    2: 909000001,
                    5: {
                        1: int(target_id),
                        3: int(emote_id),
                    }
                }
            }
            return GeneRaTePk(str(CrEaTe_ProTo(fields).hex()), '0515', xSeT.key, xSeT.iv)
        except Exception as e:
            print(f"Error => SeNd EmoTe! {e}")
            return None

    def Emote_Attack(xSeT, teamcode, target_ids, emote_number):
        try:
            emote_map = {}
            try:
                with open('emotes.json', 'r', encoding='utf-8') as f:
                    emotes_data = json.load(f)
                    for emote_entry in emotes_data:
                        emote_map[emote_entry['Number']] = emote_entry['Id']
            except FileNotFoundError:
                return False, "Error => Use Emote Json To Start!"
            except (json.JSONDecodeError, KeyError):
                return False, "Error => Emote File!"

            if emote_number not in emote_map:
                return False, f"Error => Emote Number!"

            emote_id_to_send = emote_map[emote_number]

            if hasattr(xSeT, 'CliEnts2') and xSeT.CliEnts2:
                with xSeT.send_lock:
                    xSeT.CliEnts2.send(JoinSq(teamcode, xSeT.key, xSeT.iv))
                time.sleep(0.5)
                for i, target_id in enumerate(target_ids, 1):
                    if target_id.isdigit():
                        emote_packet_data = xSeT.xS_EmoTe(target_id, emote_id_to_send)
                        if emote_packet_data:
                            with xSeT.send_lock:
                                xSeT.CliEnts2.send(emote_packet_data)
                            time.sleep(0.15)
                time.sleep(0.2)
                with xSeT.send_lock:
                    xSeT.CliEnts2.send(Exit('000000', xSeT.key, xSeT.iv))
                return True, "Done Sent Emote!"
            else:
                return False, "Error => Sent Emote!"
        except Exception as e:
            return False, f"Error => {str(e)}"

    def SeNd_MsG_Up(xSeT, client, OwNer_UiD, ChaT_CoDe, message):
        try:
            if hasattr(client, 'CliEnts') and client.CliEnts:
                pkt = OpenCh(OwNer_UiD, ChaT_CoDe, client.key, client.iv)
                with client.socket_send_lock:
                    client.CliEnts.send(pkt)
                time.sleep(0.5)
                for i in range(50):
                    try:
                        msg_pkt = MsqSq(
                            f'[b][c]{generate_random_color()}Your accounte is bannd\n\nتســــــــجـــــــــيل دخــــــــول\n\nتم اغتصـــــاب الفريـــــق بنـــــجاح بواســــطة\n{message}',
                            OwNer_UiD, client.key, client.iv)
                        with client.socket_send_lock:
                            client.CliEnts.send(msg_pkt)
                        time.sleep(0.4)
                    except Exception:
                        break
        except Exception as e:
            print(f"Error => SeNd MsG Up! {e}")

    def SeNd_SpaM_MsG_Up(xSeT, OwNer_UiD, ChaT_CoDe, message):
        try:
            threads = []
            with connected_clients_lock:
                message_clients = list(connected_clients.values())[:3]
            for client in message_clients:
                thread = threading.Thread(target=xSeT.SeNd_MsG_Up,
                                          args=(client, OwNer_UiD, ChaT_CoDe, message))
                threads.append(thread)
                thread.start()
            for thread in threads:
                thread.join(timeout=30)
        except Exception as e:
            print(f"Error => SpaM MsG In Sq! {e}")

    def LagSeT(xSeT, client, teamcode):
        try:
            if hasattr(client, 'CliEnts2') and client.CliEnts2:
                for i in range(200):
                    try:
                        with client.send_lock:
                            client.CliEnts2.send(JoinSq(teamcode, client.key, client.iv))
                            client.CliEnts2.send(Exit('000000', client.key, client.iv))
                        time.sleep(0.1)
                    except Exception:
                        break
        except Exception as e:
            print(f"Error => LaG DDos! {e}")

    def ConnEcT_SerVer_OnLiNe(xSeT, Token, tok, host, port, key, iv, host2, port2, online_tok=None):
        xSeT.key = key
        xSeT.iv = iv
        send_online = online_tok if isinstance(online_tok, (bytes, bytearray)) else None
        if send_online is None:
            if isinstance(tok, (bytes, bytearray)):
                send_online = tok
            else:
                send_online = bytes.fromhex(str(tok))

        while not xSeT.stop_secondary.is_set():
            try:
                xSeT.CliEnts2 = socket.create_connection((host2, int(port2)), timeout=10)
                xSeT.CliEnts2.settimeout(5)
                xSeT.CliEnts2.send(send_online)

                buffer = b''

                while not xSeT.stop_secondary.is_set():
                    try:
                        chunk = xSeT.CliEnts2.recv(99999)
                        if not chunk:
                            break
                        buffer += chunk

                        while True:
                            if len(buffer) < 5:
                                break

                            hexdata = buffer.hex()
                            if len(hexdata) < 10:
                                break

                            try:
                                packet_len = int(hexdata[4:10], 16)
                                full_len = 10 + packet_len * 2

                                if len(hexdata) < full_len:
                                    break

                                full_packet = buffer[:full_len // 2]
                                buffer = buffer[full_len // 2:]

                                xSeT.ProCeSs_PaCkEt(full_packet)
                            except (ValueError, IndexError):
                                buffer = b''
                                break
                            except Exception:
                                break

                    except socket.timeout:
                        continue
                    except OSError as e:
                        if e.errno == 9:
                            break
                        print(f"Error => Secondary OSError: {e}")
                        break
                    except Exception as e:
                        print(f"Error => Secondary inner loop: {e}")
                        break

            except Exception as e:
                if not xSeT.stop_secondary.is_set():
                    err = str(e)
                    if '103' in err or 'Connection abort' in err:
                        if not getattr(xSeT, '_sec_abort_n', 0):
                            xSeT._sec_abort_n = 0
                        xSeT._sec_abort_n += 1
                        if xSeT._sec_abort_n <= 3 or xSeT._sec_abort_n % 20 == 0:
                            print(f"Error => Secondary OSError: {e} (retry {xSeT._sec_abort_n})")
                        time.sleep(min(8, 1 + xSeT._sec_abort_n * 0.3))
                    else:
                        print(f"Error => Secondary outer loop: {e}")
                        time.sleep(2)
            finally:
                try:
                    if hasattr(xSeT, 'CliEnts2') and xSeT.CliEnts2:
                        xSeT.CliEnts2.close()
                except Exception:
                    pass

    def ProCeSs_PaCkEt(xSeT, full_packet):
        try:
            hexfull = full_packet.hex()

            if len(hexfull) < 30:
                return

            if hexfull[0:4] not in ('0515', '0e15', '0f15', '0500', '1215', '1216', '0516'):
                return

            packet = json.loads(DeCode_PackEt_Safe(hexfull[10:]))

            if '5' not in packet or 'data' not in packet['5']:
                return

            data5 = packet['5']['data']

            voice_node = data5.get('17')
            voice_value = voice_node.get('data') if isinstance(voice_node, dict) else voice_node
            owner_node = data5.get('1')
            owner_value = owner_node.get('data') if isinstance(owner_node, dict) else owner_node
            squad_node = data5.get('8')
            squad_value = squad_node.get('data') if isinstance(squad_node, dict) else squad_node
            if (xSeT.music_active and xSeT.music_join_requested
                    and voice_value is not None and owner_value is not None and squad_value
                    and not xSeT.music_chat_authenticated):
                try:
                    parsed_voice_id = int(voice_value)
                    if parsed_voice_id > 0:
                        chat_region_id = int(parsed_voice_id / 256 + 0.5) * 256
                        auth_fields = {1: 3, 2: {
                            1: int(owner_value), 3: 'en', 4: str(chat_region_id)}}
                        auth_packet = GeneRaTePk(
                            CrEaTe_ProTo(auth_fields).hex(), '1215', xSeT.key, xSeT.iv)
                        if not xSeT.CliEnts:
                            raise ConnectionError('Chat socket is not connected')
                        with xSeT.socket_send_lock:
                            xSeT.CliEnts.sendall(auth_packet)
                        xSeT.voice_region_id = parsed_voice_id
                        xSeT.music_squad_owner = int(owner_value)
                        xSeT.music_joined = True
                        xSeT.music_chat_authenticated = True
                        xSeT.voice_region_event.set()
                        print(f"[MUSIC] Squad joined; voice_region={parsed_voice_id}; chat auth sent")
                except Exception as voice_exc:
                    xSeT.music_voice_auth_error = f'{type(voice_exc).__name__}: {voice_exc}'
                    xSeT.voice_region_event.set()
                    print(f"[MUSIC] Voice authentication failed: {xSeT.music_voice_auth_error}")

            if '7' in data5 and 'data' in data5['7']:
                xSeT.AutH = data5['7']['data']

            is_invite = False
            try:
                invite_uid = data5['2']['data']['1']['data']
                squad_owner = data5['1']['data']
                squad_code = data5['8']['data']
                is_invite = True
            except Exception:
                pass

            if is_invite:
                if not xSeT.invite_processing and time.time() > xSeT.invite_block_until:
                    xSeT.invite_processing = True
                    try:
                        accept_packet = Acpt(squad_owner, squad_code, xSeT.key, xSeT.iv)
                        with xSeT.send_lock:
                            xSeT.CliEnts2.send(accept_packet)
                        time.sleep(0.3)

                        emote1 = random.choice(EMOTE_LIST)
                        with xSeT.send_lock:
                            xSeT.CliEnts2.send(xSeT.xS_EmoTe(int(squad_owner), emote1))
                        time.sleep(0.15)

                        emote2 = random.choice(EMOTE_LIST)
                        with xSeT.send_lock:
                            xSeT.CliEnts2.send(xSeT.xS_EmoTe(int(invite_uid), emote2))
                        time.sleep(0.15)

                        exit_packet = Exit(squad_owner, xSeT.key, xSeT.iv)
                        with xSeT.send_lock:
                            xSeT.CliEnts2.send(exit_packet)
                        time.sleep(0.15)

                        xSeT.invite_block_until = time.time() + 1.5
                    except Exception as e:
                        print(f"Error => Accept Invite: {e}")
                    finally:
                        xSeT.invite_processing = False
            else:
                try:
                    if ('1' in data5 and '31' in data5) or ('1' in data5 and '17' in data5):
                        xSeT.DaTa2 = full_packet
                        with xSeT.squad_lock:
                            xSeT.squad_data = full_packet
                        xSeT.new_squad_event.set()
                except Exception:
                    pass

        except Exception as e:
            print(f"Error => ProCeSs_PaCkEt: {e}")

    def _Send_Music_Message(xSeT, message):
        try:
            if not xSeT.CliEnts:
                return False
            pkt = xMsgPr(str(message), 2, xSeT.DeCode_CliEnt_Uid,
                         xSeT.DeCode_CliEnt_Uid, xSeT.key, xSeT.iv)
            with xSeT.socket_send_lock:
                xSeT.CliEnts.sendall(pkt)
            return True
        except Exception as exc:
            print(f"[MUSIC] Status message failed: {type(exc).__name__}: {exc}")
            return False

    async def _Send_Music_Message_Async(xSeT, message):
        xSeT._Send_Music_Message(message)

    def _Music_Loop_Worker(xSeT):
        loop = asyncio.new_event_loop()
        xSeT.music_loop = loop
        asyncio.set_event_loop(loop)
        xSeT.music_loop_ready.set()
        try:
            loop.run_forever()
        finally:
            pending = asyncio.all_tasks(loop)
            for task in pending:
                task.cancel()
            if pending:
                loop.run_until_complete(asyncio.gather(*pending, return_exceptions=True))
            loop.close()

    def _Ensure_Music_Loop(xSeT):
        if xSeT.music_loop_thread and xSeT.music_loop_thread.is_alive() and xSeT.music_loop:
            return True
        xSeT.music_loop_ready.clear()
        xSeT.music_loop_thread = threading.Thread(
            target=xSeT._Music_Loop_Worker,
            name=f"music-loop-{xSeT.AccounT_Uid}", daemon=True)
        xSeT.music_loop_thread.start()
        if not xSeT.music_loop_ready.wait(timeout=5):
            raise RuntimeError("Music event loop did not start")
        return True

    async def _Music_Play_Session(xSeT, voice_region_id, item, generation):
        try:
            if generation != xSeT.music_generation or xSeT.music_cancelled:
                return
            if xSeT.music_player is None:
                region_prefix = str(REGION or 'ME').upper()
                xSeT.music_player = VoIcEpLaYeR(
                    str(xSeT.AccounT_Uid), rEgIoNpReFiX=region_prefix,
                    eXtReGiOn=region_prefix,
                    sEnDcHaT=xSeT._Send_Music_Message_Async)
                xSeT.music_player.CoNfIgUrE(xSeT.Login_Data_Raw, region_prefix)
            player = xSeT.music_player
            player.TrAcKtItLe = str(item.get('title') or 'Unknown track')
            player.TrAcKcHaNnEl = str(item.get('channel') or '')
            player.start(int(voice_region_id))
            await player.PlAy(item['url'])
            if generation != xSeT.music_generation or xSeT.music_cancelled:
                return
            playback_task = player.UdPtAsK
            if playback_task is None:
                raise RuntimeError("Voice player did not start UDP playback")
            print(f"[MUSIC] Playback started: {player.TrAcKtItLe}")
            await playback_task
            if generation == xSeT.music_generation and not xSeT.music_cancelled:
                await xSeT._Send_Music_Message_Async(
                    f"[08D9D6][b]انتهت الأغنية بالكامل: {player.TrAcKtItLe}[/b]")
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            print(f"[MUSIC] Playback failed: {type(exc).__name__}: {exc}")
            if generation == xSeT.music_generation and not xSeT.music_cancelled:
                await xSeT._Send_Music_Message_Async(
                    f"[FF4040][b]تعذر تشغيل الموسيقى: {str(exc)[:100]}[/b]")
        finally:
            if generation == xSeT.music_generation:
                if xSeT.music_player:
                    try:
                        xSeT.music_player.StOp()
                    except Exception:
                        pass
                xSeT._Leave_Music_Squad()
                xSeT.music_active = False
                global music_session_owner
                with music_session_lock:
                    if music_session_owner is xSeT:
                        music_session_owner = None

    def _Leave_Music_Squad(xSeT):
        try:
            if xSeT.music_join_requested and not xSeT.music_leave_sent and xSeT.CliEnts2:
                leave_owner = xSeT.music_squad_owner or xSeT.AccounT_Uid
                pkt = Exit(int(leave_owner), xSeT.key, xSeT.iv)
                with xSeT.send_lock:
                    xSeT.CliEnts2.sendall(pkt)
                xSeT.music_leave_sent = True
                print('[MUSIC] Exit packet sent')
        except Exception as exc:
            print(f"[MUSIC] Leave squad failed: {type(exc).__name__}: {exc}")
        xSeT.music_join_requested = False
        xSeT.music_joined = False
        xSeT.music_chat_authenticated = False
        xSeT.music_target_team_code = None
        xSeT.music_squad_owner = None
        xSeT.voice_region_id = None
        xSeT.voice_region_event.clear()
        xSeT.new_squad_event.clear()
        with xSeT.squad_lock:
            xSeT.squad_data = None

    def Start_Music(xSeT, team_code, query):
        global music_session_owner
        with music_session_lock:
            if music_session_owner is not None and music_session_owner.music_active:
                if music_session_owner is not xSeT:
                    return False
                xSeT._Send_Music_Message('[FFB300]يوجد طلب موسيقى قيد التنفيذ بالفعل.')
                return False
            music_session_owner = xSeT
            xSeT.music_generation += 1
            generation = xSeT.music_generation
            xSeT.music_active = True
            xSeT.music_cancelled = False
            xSeT.music_join_requested = False
            xSeT.music_joined = False
            xSeT.music_chat_authenticated = False
            xSeT.music_leave_sent = False
            xSeT.music_voice_auth_error = None
            xSeT.music_target_team_code = str(team_code)
            xSeT.music_squad_owner = None
        xSeT._Send_Music_Message('[08D9D6][b]جارٍ دخول السكواد والبحث عن الأغنية...[/b]')
        xSeT.music_worker = threading.Thread(
            target=xSeT._Music_Request_Worker,
            args=(str(team_code), str(query), generation),
            name=f"music-request-{xSeT.AccounT_Uid}", daemon=True)
        xSeT.music_worker.start()
        return True

    def _Music_Request_Worker(xSeT, team_code, query, generation):
        global music_session_owner
        search_future = None
        try:
            if generation != xSeT.music_generation or xSeT.music_cancelled:
                return
            if not xSeT.CliEnts2:
                raise RuntimeError("Online connection is not ready")
            if not xSeT.Login_Data_Raw:
                raise RuntimeError("Login voice data is unavailable")
            # Search while joining so lookup latency overlaps squad entry.
            search_future = xSeT.thread_pool.submit(yTdLsEaRcH, query, 1)
            xSeT.voice_region_id = None
            xSeT.voice_region_event.clear()
            xSeT.new_squad_event.clear()
            xSeT.music_join_requested = True
            with xSeT.send_lock:
                xSeT.CliEnts2.sendall(JoinSq(team_code, xSeT.key, xSeT.iv))
            print(f"[MUSIC] Join request sent for team {team_code}")
            deadline = time.monotonic() + 18
            while not xSeT.voice_region_event.wait(timeout=0.25):
                if generation != xSeT.music_generation or xSeT.music_cancelled:
                    return
                if time.monotonic() >= deadline:
                    raise TimeoutError("No voice region was returned for the joined squad")
            if generation != xSeT.music_generation or xSeT.music_cancelled:
                return
            if xSeT.music_voice_auth_error:
                raise RuntimeError(xSeT.music_voice_auth_error)
            voice_region_id = xSeT.voice_region_id
            if not voice_region_id or not xSeT.music_chat_authenticated:
                raise RuntimeError("Voice-room authentication was not completed")
            results = search_future.result(timeout=30)
            if generation != xSeT.music_generation or xSeT.music_cancelled:
                return
            if not results:
                raise RuntimeError("لم يتم العثور على الأغنية في SoundCloud")
            item = results[0]
            xSeT._Send_Music_Message(
                f"[08D9D6][b]تم العثور على: {str(item.get('title') or 'Track')[:60]}[/b]")
            xSeT._Ensure_Music_Loop()
            future = asyncio.run_coroutine_threadsafe(
                xSeT._Music_Play_Session(voice_region_id, item, generation),
                xSeT.music_loop)
            future.result(timeout=60 * 60)
        except Exception as exc:
            if generation == xSeT.music_generation:
                if not xSeT.music_cancelled:
                    print(f"[MUSIC] Request failed: {type(exc).__name__}: {exc}")
                    xSeT._Send_Music_Message(
                        f"[FF4040][b]تعذر تشغيل الأغنية: {str(exc)[:110]}[/b]")
                xSeT._Leave_Music_Squad()
                xSeT.music_active = False
                with music_session_lock:
                    if music_session_owner is xSeT:
                        music_session_owner = None
        finally:
            if search_future and not search_future.done():
                search_future.cancel()

    def Stop_Music(xSeT, announce=True):
        global music_session_owner
        with music_session_lock:
            owner = music_session_owner
        if owner is None:
            if announce:
                xSeT._Send_Music_Message('[FFB300]لا توجد أغنية قيد التشغيل حالياً.')
            return False
        if owner is not xSeT:
            return owner.Stop_Music(announce=announce)
        xSeT.music_generation += 1
        xSeT.music_cancelled = True
        if xSeT.music_loop and xSeT.music_loop.is_running():
            async def _stop_player():
                player = xSeT.music_player
                if player:
                    for task in (player.UdPtAsK, player.PrOgReSsTaSk,
                                 player.VoIcEpInGtAsK, player.VoIcEcOnNeCtTaSk):
                        if task and not task.done():
                            task.cancel()
                    await asyncio.sleep(0.1)
                    player.StOp()
                if announce:
                    await xSeT._Send_Music_Message_Async(
                        '[08D9D6][b]تم إيقاف الموسيقى والخروج من السكواد.[/b]')
                xSeT._Leave_Music_Squad()
            try:
                fut = asyncio.run_coroutine_threadsafe(_stop_player(), xSeT.music_loop)
                fut.result(timeout=6)
            except Exception as exc:
                print(f"[MUSIC] Stop cleanup: {type(exc).__name__}: {exc}")
                xSeT._Leave_Music_Squad()
        else:
            if announce:
                xSeT._Send_Music_Message(
                    '[08D9D6][b]تم إيقاف الموسيقى والخروج من السكواد.[/b]')
            xSeT._Leave_Music_Squad()
        xSeT.music_active = False
        with music_session_lock:
            if music_session_owner is xSeT:
                music_session_owner = None
        return True

    def Stop_Account(xSeT):
        """Stop only this account's network, music and worker resources."""
        xSeT.stop_event.set()
        try:
            xSeT.Stop_Music(announce=False)
        except Exception:
            pass
        try:
            xSeT.Stop_Secondary()
        except Exception:
            pass
        # Stop_Secondary is reusable for reconnects and clears its own event;
        # set it again here so this account's online worker cannot reconnect.
        try:
            xSeT.stop_secondary.set()
        except Exception:
            pass
        for attr in ("CliEnts", "CliEnts2"):
            sock = getattr(xSeT, attr, None)
            if sock:
                try:
                    sock.shutdown(socket.SHUT_RDWR)
                except Exception:
                    pass
                try:
                    sock.close()
                except Exception:
                    pass
        try:
            xSeT.thread_pool.shutdown(wait=False, cancel_futures=True)
        except Exception:
            pass
        with connected_clients_lock:
            if connected_clients.get(xSeT.id) is xSeT:
                connected_clients.pop(xSeT.id, None)
        return True

    def cleanup_threads(xSeT):
        current_time = time.time()
        xSeT.active_threads = [t for t in xSeT.active_threads
                               if t['thread'].is_alive() and
                               current_time - t['start_time'] < xSeT.thread_timeout]

    def Stop_Secondary(xSeT):
        try:
            xSeT.stop_secondary.set()
            if hasattr(xSeT, 'secondary_thread') and xSeT.secondary_thread:
                try:
                    xSeT.secondary_thread.join(timeout=3)
                except Exception:
                    pass
            try:
                if hasattr(xSeT, 'CliEnts2') and xSeT.CliEnts2:
                    xSeT.CliEnts2.close()
            except Exception:
                pass
        except Exception:
            pass
        finally:
            xSeT.stop_secondary.clear()

    def ConnEcT_SerVer(xSeT, Token, tok, host, port, key, iv, host2, port2, online_tok=None):
        xSeT.key = key
        xSeT.iv = iv
        if isinstance(tok, (bytes, bytearray)):
            send_chat = tok
        else:
            send_chat = bytes.fromhex(str(tok))
        if online_tok is None:
            online_tok = getattr(xSeT, 'Online_Auth_Token', None)

        
        while not xSeT.stop_event.is_set():
            try:
                print(f"Connect chat {host}:{port} online {host2}:{port2}")
                xSeT.CliEnts = socket.create_connection((host, int(port)), timeout=15)
                xSeT.CliEnts.settimeout(30)
                xSeT.CliEnts.send(send_chat)
                try:
                    xSeT.DaTa = xSeT.CliEnts.recv(1024)
                except Exception:
                    xSeT.DaTa = b""
                if not xSeT.DaTa and online_tok is not None:
                    try:
                        xSeT.CliEnts.close()
                    except Exception:
                        pass
                    xSeT.CliEnts = socket.create_connection((host, int(port)), timeout=15)
                    xSeT.CliEnts.settimeout(30)
                    ot = online_tok if isinstance(online_tok, (bytes, bytearray)) else bytes.fromhex(str(online_tok))
                    xSeT.CliEnts.send(ot)
                    try:
                        xSeT.DaTa = xSeT.CliEnts.recv(1024)
                    except Exception:
                        xSeT.DaTa = b""
                if xSeT.DaTa:
                    break
                else:
                    print("No response from server, retrying...")
                    try:
                        xSeT.CliEnts.close()
                    except Exception:
                        pass
                    time.sleep(3)
                    continue
            except Exception as e:
                print(f"Error => ConnEcTinG To SeRVeR! {e}")
                time.sleep(3)
                continue

        xSeT.Stop_Secondary()

        with xSeT.squad_lock:
            xSeT.squad_data = None
        xSeT.new_squad_event.clear()

        xSeT.secondary_thread = threading.Thread(
            target=xSeT.ConnEcT_SerVer_OnLiNe,
            args=(Token, tok, host, port, key, iv, host2, port2, online_tok),
            daemon=True)
        xSeT.secondary_thread.start()

        xSeT.Exemple = xMsGFixinG('Fu*Ck YoU')

        while not xSeT.stop_event.is_set():
            try:
                if xSeT.CliEnts:
                    xSeT.CliEnts.settimeout(2.0)
                xSeT.DaTa = xSeT.CliEnts.recv(1024)

                if len(xSeT.DaTa) == 0:
                    try:
                        xSeT.CliEnts.close()
                        xSeT.Stop_Secondary()
                        xSeT.ConnEcT_SerVer(Token, tok, host, port, key, iv, host2, port2)
                        return
                    except Exception:
                        ResTarT_BoT()
                        return

                if len(xSeT.DaTa.hex()) > 4 and '1200' in xSeT.DaTa.hex()[0:4] and 900 > len(xSeT.DaTa.hex()) > 100:
                    if b"***" in xSeT.DaTa:
                        xSeT.DaTa = xSeT.DaTa.replace(b"***", b"106")

                    try:
                        xSeT.DaTa_Pb2 = json.loads(DeCode_PackEt_Safe(xSeT.DaTa.hex()[10:]))
                        if '5' in xSeT.DaTa_Pb2 and 'data' in xSeT.DaTa_Pb2["5"]:
                            if '8' in xSeT.DaTa_Pb2["5"]["data"]:
                                xSeT.InPuTMsG = 'InPuT_sTarT'
                            elif '4' in xSeT.DaTa_Pb2["5"]["data"] and 'data' in xSeT.DaTa_Pb2["5"]["data"]["4"]:
                                xSeT.InPuTMsG = xSeT.DaTa_Pb2["5"]["data"]["4"]["data"]
                            else:
                                xSeT.InPuTMsG = ""
                        else:
                            xSeT.InPuTMsG = ""
                    except Exception:
                        xSeT.InPuTMsG = ""

                    if '1' in xSeT.DaTa_Pb2["5"]["data"] and 'data' in xSeT.DaTa_Pb2["5"]["data"]["1"]:
                        xSeT.DeCode_CliEnt_Uid = xSeT.DaTa_Pb2["5"]["data"]["1"]["data"]
                        xSeT.CliEnt_Uid = EnC_Uid(xSeT.DeCode_CliEnt_Uid, Tp='Uid')
                    else:
                        xSeT.DeCode_CliEnt_Uid = ""

                if xSeT.InPuTMsG.startswith('InPuT_sTarT'):
                    with xSeT.socket_send_lock:
                        xSeT.CliEnts.send(xMsgPr(f'''

[b][c][FFFFFF]xASTRA       ᴮᴼᵀ

[e6df22][B] Telegram Official : 
[FF69B4]@IU_IE

[FF0000]البوت مصنوع لي اغتـــــــصاب الاعبين

[9370DB]To See Command ?
[0dff9a]@help

[0dfff7]EnJoY My FriEnD !
''', 2, xSeT.DeCode_CliEnt_Uid, xSeT.DeCode_CliEnt_Uid, key, iv))
                    time.sleep(0.5)
                    xSeT.ReConnecT_Main(Token, tok, host, port, key, iv, host2, port2)
                    return

                if xSeT.InPuTMsG in ("@start", "@help", "/help"):
                    with xSeT.socket_send_lock:
                        xSeT.CliEnts.send(xMsgPr(f'''                            
[FFFFFF][B]تحويل وضع الفريق
[0dff9a]@5x 123456
@6x 123456

[FFFFFF][B]سبام على لاعب
[8a0dff]@spam 123456

[FFFFFF][B] ايقاف سبام على لاعب
[0dfff7]@stop 123456

[FFFFFF][B]وضع الفريق في الاق
[f70dff]@lag teamcode

[FFFFFF][B]ارسال رسائل ملونة
[9370db]@mc meesage

[FFFFFF][B] ارسال رسائل تسجيل دخول
[ffa20d]@up teamcode meesage

[FFFFFF][B] معلومات عن اللاعب 
[e62f22]@get 123456


[FFFFFF][B] اوامر المطور فقط

[FFFFFF][B]ارسال طلب صداقة 
[22e650]@add 123456

[FFFFFF][B]حذف طلب صداقة
[8a0dff]@remove 123456

[FFFFFF][B]✦ تشغيل الموسيقى داخل السكواد
[08D9D6]@song <Team Code> <اسم الأغنية>

[FFFFFF][B]✦ إيقاف الموسيقى والخروج من السكواد
[FF4081]@stopsong
''', 2, xSeT.DeCode_CliEnt_Uid, xSeT.DeCode_CliEnt_Uid, key, iv))
                    time.sleep(0.5)
                    xSeT.ReConnecT_Main(Token, tok, host, port, key, iv, host2, port2)
                    return

                music_text = (xSeT.InPuTMsG or '').strip()
                music_lower = music_text.lower()
                if music_lower == '@song' or music_lower.startswith('@song '):
                    parts = music_text.split(maxsplit=2)
                    if len(parts) < 3 or not parts[1].isdigit() or not parts[2].strip():
                        with xSeT.socket_send_lock:
                            xSeT.CliEnts.send(xMsgPr(
                                '[b][c][FFEA00]الاستخدام الصحيح:\n@song <Team Code> <اسم الأغنية>',
                                2, xSeT.DeCode_CliEnt_Uid, xSeT.DeCode_CliEnt_Uid, key, iv))
                        continue
                    team_code, query = parts[1], parts[2].strip()
                    if not ChEck_TeamCode(team_code):
                        with xSeT.socket_send_lock:
                            xSeT.CliEnts.send(xMsgPr(
                                '[b][c][FF4040]Team Code غير صحيح.',
                                2, xSeT.DeCode_CliEnt_Uid, xSeT.DeCode_CliEnt_Uid, key, iv))
                        continue
                    xSeT.Start_Music(team_code, query)
                    continue

                if music_lower == '@stopsong':
                    xSeT.Stop_Music(announce=True)
                    continue

                if xSeT.InPuTMsG.startswith('@gghv'):
                    parts = xSeT.InPuTMsG[7:].split(" ", 1)
                    if len(parts) < 2:
                        with xSeT.socket_send_lock:
                            xSeT.CliEnts.send(xMsgPr(
                                '[b][c][FF0000]Error In Use!\nUse: @st teamcode name',
                                2, xSeT.DeCode_CliEnt_Uid, xSeT.DeCode_CliEnt_Uid, key, iv))
                        continue

                    teamcode, names_input = parts
                    if ChEck_TeamCode(teamcode):
                        with xSeT.socket_send_lock:
                            xSeT.CliEnts.send(xMsgPr(
                                '[b][c][99FF99]Done Sent GhosT!',
                                2, xSeT.DeCode_CliEnt_Uid, xSeT.DeCode_CliEnt_Uid, key, iv))

                        xSeT.GhoST_SeT(teamcode, names_input)

                        xSeT.ReConnecT_Main(Token, tok, host, port, key, iv, host2, port2)
                        return
                    else:
                        with xSeT.socket_send_lock:
                            xSeT.CliEnts.send(xMsgPr(
                                '[b][c][FF0000]Error In TeamCode!',
                                2, xSeT.DeCode_CliEnt_Uid, xSeT.DeCode_CliEnt_Uid, key, iv))

                if xSeT.InPuTMsG.startswith('@lag'):
                    teamcode = xSeT.InPuTMsG[5:].strip()
                    if not teamcode:
                        with xSeT.socket_send_lock:
                            xSeT.CliEnts.send(xMsgPr(
                                '[b][c][FF0000]Error In Use!\nUse: @lag teamcode',
                                2, xSeT.DeCode_CliEnt_Uid, xSeT.DeCode_CliEnt_Uid, key, iv))
                        continue

                    if ChEck_TeamCode(teamcode):
                        with xSeT.socket_send_lock:
                            xSeT.CliEnts.send(xMsgPr(
                                '[b][c][99FF99]Done Sent Lag!',
                                2, xSeT.DeCode_CliEnt_Uid, xSeT.DeCode_CliEnt_Uid, key, iv))

                        threads = []
                        with connected_clients_lock:
                            for client in connected_clients.values():
                                thread = threading.Thread(target=xSeT.LagSeT,
                                                          args=(client, teamcode))
                                threads.append(thread)
                                thread.start()

                        for thread in threads:
                            thread.join(timeout=60)

                        xSeT.ReConnecT_Main(Token, tok, host, port, key, iv, host2, port2)
                        return
                    else:
                        with xSeT.socket_send_lock:
                            xSeT.CliEnts.send(xMsgPr(
                                '[b][c][FF0000]Error In TeamCode!',
                                2, xSeT.DeCode_CliEnt_Uid, xSeT.DeCode_CliEnt_Uid, key, iv))

                if xSeT.InPuTMsG.startswith('@mc'):
                    word = xSeT.InPuTMsG[4:].strip()
                    if not word:
                        with xSeT.socket_send_lock:
                            xSeT.CliEnts.send(xMsgPr(
                                '[b][c][FF0000]Error In Use!\nUse: @mc message',
                                2, xSeT.DeCode_CliEnt_Uid, xSeT.DeCode_CliEnt_Uid, key, iv))
                        continue

                    for i in range(1, len(word) + 1):
                        current_word = word[:i]
                        with xSeT.socket_send_lock:
                            xSeT.CliEnts.send(xMsgPr(
                                f'[b][c]{generate_random_color()}{current_word}',
                                2, xSeT.DeCode_CliEnt_Uid, xSeT.DeCode_CliEnt_Uid, key, iv))
                        time.sleep(0.3)

                    time.sleep(0.5)
                    xSeT.ReConnecT_Main(Token, tok, host, port, key, iv, host2, port2)
                    return

                if xSeT.InPuTMsG.startswith('@gxyf'):
                    parts = xSeT.InPuTMsG[5:].split(" ", 1)
                    if len(parts) < 2:
                        with xSeT.socket_send_lock:
                            xSeT.CliEnts.send(xMsgPr(
                                '[b][c][FF0000]Error In Use!\nUse: @m teamcode message',
                                2, xSeT.DeCode_CliEnt_Uid, xSeT.DeCode_CliEnt_Uid, key, iv))
                        continue

                    teamcode, message = parts
                    if ChEck_TeamCode(teamcode):
                        with xSeT.socket_send_lock:
                            xSeT.CliEnts.send(xMsgPr(
                                '[b][c][99FF99]Done Sent Msg!',
                                2, xSeT.DeCode_CliEnt_Uid, xSeT.DeCode_CliEnt_Uid, key, iv))

                        team_data = xSeT.GeTinFoSqMsG(teamcode)

                        if team_data["success"]:
                            idT = team_data["OwNer_UiD"]
                            ChaT_CoDe = team_data["ChaT_CoDe"]
                            xSeT.SeNd_SpaM_MsG(idT, ChaT_CoDe, message)
                        else:
                            with xSeT.socket_send_lock:
                                xSeT.CliEnts.send(xMsgPr(
                                    '[b][c][FF0000]Error To Get Info Sq!',
                                    2, xSeT.DeCode_CliEnt_Uid, xSeT.DeCode_CliEnt_Uid, key, iv))

                        xSeT.ReConnecT_Main(Token, tok, host, port, key, iv, host2, port2)
                        return
                    else:
                        with xSeT.socket_send_lock:
                            xSeT.CliEnts.send(xMsgPr(
                                '[b][c][FF0000]Error In TeamCode!',
                                2, xSeT.DeCode_CliEnt_Uid, xSeT.DeCode_CliEnt_Uid, key, iv))

                if xSeT.InPuTMsG.startswith('@up'):
                    parts = xSeT.InPuTMsG[4:].split(" ", 1)
                    if len(parts) < 2:
                        with xSeT.socket_send_lock:
                            xSeT.CliEnts.send(xMsgPr(
                                '[b][c][FF0000]Error In Use!\nUse: @up teamcode message',
                                2, xSeT.DeCode_CliEnt_Uid, xSeT.DeCode_CliEnt_Uid, key, iv))
                        continue

                    teamcode, message = parts
                    if ChEck_TeamCode(teamcode):
                        with xSeT.socket_send_lock:
                            xSeT.CliEnts.send(xMsgPr(
                                '[b][c][99FF99]Done Sent Msg Up!',
                                2, xSeT.DeCode_CliEnt_Uid, xSeT.DeCode_CliEnt_Uid, key, iv))

                        team_data = xSeT.GeTinFoSqMsG(teamcode)

                        if team_data["success"]:
                            idT = team_data["OwNer_UiD"]
                            ChaT_CoDe = team_data["ChaT_CoDe"]
                            xSeT.SeNd_SpaM_MsG_Up(idT, ChaT_CoDe, message)
                        else:
                            with xSeT.socket_send_lock:
                                xSeT.CliEnts.send(xMsgPr(
                                    '[b][c][FF0000]Error To Get Info Sq!',
                                    2, xSeT.DeCode_CliEnt_Uid, xSeT.DeCode_CliEnt_Uid, key, iv))

                        xSeT.ReConnecT_Main(Token, tok, host, port, key, iv, host2, port2)
                        return
                    else:
                        with xSeT.socket_send_lock:
                            xSeT.CliEnts.send(xMsgPr(
                                '[b][c][FF0000]Error In TeamCode!',
                                2, xSeT.DeCode_CliEnt_Uid, xSeT.DeCode_CliEnt_Uid, key, iv))

                if xSeT.InPuTMsG.startswith('@dance'):
                    parts = xSeT.InPuTMsG[7:].split()
                    if len(parts) < 3:
                        with xSeT.socket_send_lock:
                            xSeT.CliEnts.send(xMsgPr(
                                '[b][c][FF0000]Error In Use!\nUse: @dance teamcode uid 409~1',
                                2, xSeT.DeCode_CliEnt_Uid, xSeT.DeCode_CliEnt_Uid, key, iv))
                        continue

                    team_code = parts[0]
                    emote_number = parts[-1]
                    target_ids = parts[1:-1]

                    if not ChEck_TeamCode(team_code):
                        with xSeT.socket_send_lock:
                            xSeT.CliEnts.send(xMsgPr(
                                '[b][c][FF0000]Error In TeamCode!',
                                2, xSeT.DeCode_CliEnt_Uid, xSeT.DeCode_CliEnt_Uid, key, iv))
                        continue

                    if not emote_number.isdigit() or not (1 <= int(emote_number) <= 409):
                        with xSeT.socket_send_lock:
                            xSeT.CliEnts.send(xMsgPr(
                                '[b][c][FF0000]Error In Emote Number!',
                                2, xSeT.DeCode_CliEnt_Uid, xSeT.DeCode_CliEnt_Uid, key, iv))
                        continue

                    valid_targets = [uid for uid in target_ids if uid.isdigit()]
                    if not valid_targets:
                        with xSeT.socket_send_lock:
                            xSeT.CliEnts.send(xMsgPr(
                                '[b][c][FF0000]Error In Uid!',
                                2, xSeT.DeCode_CliEnt_Uid, xSeT.DeCode_CliEnt_Uid, key, iv))
                        continue

                    with xSeT.socket_send_lock:
                        xSeT.CliEnts.send(xMsgPr(
                            '[b][c][99FF99]Done Sent Emote!',
                            2, xSeT.DeCode_CliEnt_Uid, xSeT.DeCode_CliEnt_Uid, key, iv))

                    success, message = xSeT.Emote_Attack(team_code, valid_targets, emote_number)

                    if not success:
                        with xSeT.socket_send_lock:
                            xSeT.CliEnts.send(xMsgPr(
                                '[b][c][FF0000]Error Send Emote!',
                                2, xSeT.DeCode_CliEnt_Uid, xSeT.DeCode_CliEnt_Uid, key, iv))

                    time.sleep(0.5)
                    xSeT.ReConnecT_Main(Token, tok, host, port, key, iv, host2, port2)
                    return

                if xSeT.InPuTMsG.startswith('@5x'):
                    player_id = xSeT.InPuTMsG[4:].strip()
                    if not player_id:
                        with xSeT.socket_send_lock:
                            xSeT.CliEnts.send(xMsgPr(
                                '[b][c][FF0000]Error In Use!\nUse: @5x player_id',
                                2, xSeT.DeCode_CliEnt_Uid, xSeT.DeCode_CliEnt_Uid, key, iv))
                        continue

                    if not player_id.isdigit():
                        with xSeT.socket_send_lock:
                            xSeT.CliEnts.send(xMsgPr(
                                '[b][c][FF0000]Error In Uid!',
                                2, xSeT.DeCode_CliEnt_Uid, xSeT.DeCode_CliEnt_Uid, key, iv))
                        continue

                    with xSeT.socket_send_lock:
                        xSeT.CliEnts.send(xMsgPr(
                            '[b][c][99FF99]Done Sent Sq 5!',
                            2, xSeT.DeCode_CliEnt_Uid, xSeT.DeCode_CliEnt_Uid, key, iv))

                    if hasattr(xSeT, 'CliEnts2') and xSeT.CliEnts2:
                        try:
                            with xSeT.send_lock:
                                xSeT.CliEnts2.send(OpenSq(key, iv))
                            time.sleep(0.3)
                            with xSeT.send_lock:
                                xSeT.CliEnts2.send(ChSq(5, xSeT.DeCode_CliEnt_Uid, key, iv))
                            time.sleep(1)
                            with xSeT.send_lock:
                                xSeT.CliEnts2.send(SendSq(1, player_id, key, iv))
                            time.sleep(3)
                        except Exception as e:
                            print(f"Error => 5x: {e}")

                    xSeT.ReConnecT_Main(Token, tok, host, port, key, iv, host2, port2)
                    return

                if xSeT.InPuTMsG.startswith('@6x'):
                    player_id = xSeT.InPuTMsG[4:].strip()
                    if not player_id:
                        with xSeT.socket_send_lock:
                            xSeT.CliEnts.send(xMsgPr(
                                '[b][c][FF0000]Error In Use!\nUse: @6x player_id',
                                2, xSeT.DeCode_CliEnt_Uid, xSeT.DeCode_CliEnt_Uid, key, iv))
                        continue

                    if not player_id.isdigit():
                        with xSeT.socket_send_lock:
                            xSeT.CliEnts.send(xMsgPr(
                                '[b][c][FF0000]Error In Uid!',
                                2, xSeT.DeCode_CliEnt_Uid, xSeT.DeCode_CliEnt_Uid, key, iv))
                        continue

                    with xSeT.socket_send_lock:
                        xSeT.CliEnts.send(xMsgPr(
                            '[b][c][99FF99]Done Sent Sq 6!',
                            2, xSeT.DeCode_CliEnt_Uid, xSeT.DeCode_CliEnt_Uid, key, iv))

                    if hasattr(xSeT, 'CliEnts2') and xSeT.CliEnts2:
                        try:
                            with xSeT.send_lock:
                                xSeT.CliEnts2.send(OpenSq(key, iv))
                            time.sleep(0.3)
                            with xSeT.send_lock:
                                xSeT.CliEnts2.send(ChSq(5, xSeT.DeCode_CliEnt_Uid, key, iv))
                            time.sleep(1)
                            with xSeT.send_lock:
                                xSeT.CliEnts2.send(SendSq(1, player_id, key, iv))
                            time.sleep(3)
                        except Exception as e:
                            print(f"Error => 6x: {e}")

                    xSeT.ReConnecT_Main(Token, tok, host, port, key, iv, host2, port2)
                    return

                if xSeT.InPuTMsG.startswith('@get'):
                    uid = xSeT.InPuTMsG[5:].strip()
                    if not uid:
                        with xSeT.socket_send_lock:
                            xSeT.CliEnts.send(xMsgPr(
                                '[b][c][FF0000]Error In Use!\nUse: @get player_id',
                                2, xSeT.DeCode_CliEnt_Uid, xSeT.DeCode_CliEnt_Uid, key, iv))
                        continue

                    if not uid.isdigit():
                        with xSeT.socket_send_lock:
                            xSeT.CliEnts.send(xMsgPr(
                                '[b][c][FF0000]Error In Uid!',
                                2, xSeT.DeCode_CliEnt_Uid, xSeT.DeCode_CliEnt_Uid, key, iv))
                        continue

                    player_info = xSeT.Get_Player_Info(uid)
                    with xSeT.socket_send_lock:
                        xSeT.CliEnts.send(xMsgPr(player_info, 2,
                                                 xSeT.DeCode_CliEnt_Uid,
                                                 xSeT.DeCode_CliEnt_Uid, key, iv))

                    time.sleep(0.5)
                    xSeT.ReConnecT_Main(Token, tok, host, port, key, iv, host2, port2)
                    return

                if xSeT.InPuTMsG.startswith('@spam'):
                    parts = xSeT.InPuTMsG[5:].strip().split()
                    if len(parts) < 1 or not parts[0].isdigit():
                        with xSeT.socket_send_lock:
                            xSeT.CliEnts.send(xMsgPr(
                                '[b][c][FF0000]Error In Use!\nUse: @spam uid',
                                2, xSeT.DeCode_CliEnt_Uid, xSeT.DeCode_CliEnt_Uid, key, iv))
                        continue

                    target_uid = parts[0]
                    ok, msg = spam_start(xSeT, target_uid)
                    color = '99FF99' if ok else 'FF0000'
                    with xSeT.socket_send_lock:
                        xSeT.CliEnts.send(xMsgPr(
                            f'[b][c][{color}]{msg}',
                            2, xSeT.DeCode_CliEnt_Uid, xSeT.DeCode_CliEnt_Uid, key, iv))
                    time.sleep(0.5)
                    xSeT.ReConnecT_Main(Token, tok, host, port, key, iv, host2, port2)
                    return

                if xSeT.InPuTMsG.startswith('@stop'):
                    parts = xSeT.InPuTMsG[5:].strip().split()
                    if len(parts) < 1 or not parts[0].isdigit():
                        with xSeT.socket_send_lock:
                            xSeT.CliEnts.send(xMsgPr(
                                '[b][c][FF0000]Error In Use!\nUse: @stop uid',
                                2, xSeT.DeCode_CliEnt_Uid, xSeT.DeCode_CliEnt_Uid, key, iv))
                        continue

                    target_uid = parts[0]
                    ok, msg = spam_stop(target_uid)
                    color = '99FF99' if ok else 'FF0000'
                    with xSeT.socket_send_lock:
                        xSeT.CliEnts.send(xMsgPr(
                            f'[b][c][{color}]{msg}',
                            2, xSeT.DeCode_CliEnt_Uid, xSeT.DeCode_CliEnt_Uid, key, iv))
                    time.sleep(0.5)
                    xSeT.ReConnecT_Main(Token, tok, host, port, key, iv, host2, port2)
                    return

                if xSeT.InPuTMsG.startswith('@add'):
                    if not is_admin(xSeT.DeCode_CliEnt_Uid):
                        with xSeT.socket_send_lock:
                            xSeT.CliEnts.send(xMsgPr(
                                '[b][c][FF0000]Error => DeV OnLy!',
                                2, xSeT.DeCode_CliEnt_Uid, xSeT.DeCode_CliEnt_Uid, key, iv))
                        continue

                    parts = xSeT.InPuTMsG[4:].strip().split()
                    if len(parts) < 1 or not parts[0].isdigit():
                        with xSeT.socket_send_lock:
                            xSeT.CliEnts.send(xMsgPr(
                                '[b][c][FF0000]Error In Use!\nUse: @add uid',
                                2, xSeT.DeCode_CliEnt_Uid, xSeT.DeCode_CliEnt_Uid, key, iv))
                        continue

                    target_uid = parts[0]
                    ok, msg = run_async(send_friend_request(
                        target_uid, xSeT.JwT_ToKen))
                    color = '99FF99' if ok else 'FF0000'
                    with xSeT.socket_send_lock:
                        xSeT.CliEnts.send(xMsgPr(
                            f'[b][c][{color}]Done',
                            2, xSeT.DeCode_CliEnt_Uid, xSeT.DeCode_CliEnt_Uid, key, iv))
                    time.sleep(0.5)
                    xSeT.ReConnecT_Main(Token, tok, host, port, key, iv, host2, port2)
                    return

                if xSeT.InPuTMsG.startswith('@remove'):
                    if not is_admin(xSeT.DeCode_CliEnt_Uid):
                        with xSeT.socket_send_lock:
                            xSeT.CliEnts.send(xMsgPr(
                                '[b][c][FF0000]Error => DeV OnLy!',
                                2, xSeT.DeCode_CliEnt_Uid, xSeT.DeCode_CliEnt_Uid, key, iv))
                        continue

                    parts = xSeT.InPuTMsG[7:].strip().split()
                    if len(parts) < 1 or not parts[0].isdigit():
                        with xSeT.socket_send_lock:
                            xSeT.CliEnts.send(xMsgPr(
                                '[b][c][FF0000]Error In Use!\nUse: @remove uid',
                                2, xSeT.DeCode_CliEnt_Uid, xSeT.DeCode_CliEnt_Uid, key, iv))
                        continue

                    target_uid = parts[0]
                    ok, msg = run_async(remove_friend(
                        target_uid, xSeT.JwT_ToKen))
                    color = '99FF99' if ok else 'FF0000'
                    with xSeT.socket_send_lock:
                        xSeT.CliEnts.send(xMsgPr(
                            f'[b][c][{color}]Done',
                            2, xSeT.DeCode_CliEnt_Uid, xSeT.DeCode_CliEnt_Uid, key, iv))
                    time.sleep(0.5)
                    xSeT.ReConnecT_Main(Token, tok, host, port, key, iv, host2, port2)
                    return

                if xSeT.InPuTMsG in ("welcome", "hi", "start", "/start", "bot", "/bot", "help", "/help"):
                    with xSeT.socket_send_lock:
                        xSeT.CliEnts.send(xMsgPr(
                            '[b][c]WeLcoMe IaM xASTRA_BoT If u WaNt See CommanD PuT @help',
                            2, xSeT.DeCode_CliEnt_Uid, xSeT.DeCode_CliEnt_Uid, key, iv))
                    time.sleep(0.5)
                    xSeT.ReConnecT_Main(Token, tok, host, port, key, iv, host2, port2)
                    return

                xSeT.retry_count = 0
                xSeT.cleanup_threads()

            except socket.timeout:
                continue
            except Exception as e:
                if xSeT.stop_event.is_set():
                    break
                if isinstance(e, socket.timeout):
                    continue
                print(f"Error => {e}")
                xSeT.retry_count += 1

                if xSeT.retry_count >= xSeT.max_retries:
                    print(f"Max retries reached for account {xSeT.id}. Restarting...")
                    xSeT.ReAccoUnT()
                    return

                try:
                    if xSeT.CliEnts:
                        xSeT.CliEnts.close()
                except Exception:
                    pass
                time.sleep(2)
                xSeT.ConnEcT_SerVer(Token, tok, host, port, key, iv, host2, port2)
                return

    def ReConnecT_Main(xSeT, Token, tok, host, port, key, iv, host2, port2):
        try:
            if hasattr(xSeT, 'CliEnts') and xSeT.CliEnts:
                xSeT.CliEnts.close()
        except Exception:
            pass
        time.sleep(0.5)
        xSeT.ConnEcT_SerVer(Token, tok, host, port, key, iv, host2, port2)

    def ReAccoUnT(xSeT):
        if xSeT.stop_event.is_set():
            return
        print(f"Restarting client for account {xSeT.id}...")
        time.sleep(5)
        try:
            xSeT.GeNToKeNLogin()
        except Exception as e:
            print(f"Error => ReSTaRT CLiEnT! {e}")
            time.sleep(10)
            while True:
                try:
                    xSeT.GeNToKeNLogin()
                    break
                except Exception as e2:
                    print(f"Error => ReSTaRT CLiEnT retry! {e2}")
                    time.sleep(10)

    def GeNToKeNLogin(xSeT):
    
        try:
            lg = xLogin(xSeT.id, xSeT.password, xSeT.region)
            if not lg.run():
                print(f"[{xSeT.id}] Login failed")
                time.sleep(10)
                return False
            xSeT.JwT_ToKen = lg.jwt
            xSeT.AccounT_Uid = lg.account_id
            xSeT.DeCode_CliEnt_Uid = str(lg.account_id)
            xSeT.key = lg.key
            xSeT.iv = lg.iv
            xSeT.ts = lg.ts
            xSeT.Login_Data_Raw = getattr(lg, 'login_data_raw', None)
            xSeT.Name = lg.name or f'Bot-{str(xSeT.id)[-4:]}'
            chat_tok = lg.chat_token()
            online_tok = bytes.fromhex(lg.online_token())
            xSeT.Online_Auth_Token = online_tok
            print(f"[{xSeT.id}] Logged in as {xSeT.Name} ({xSeT.AccounT_Uid})")
            print(f"Servers => chat={lg.chat_host}:{lg.chat_port} online={lg.online_host}:{lg.online_port}")
            xSeT.ConnEcT_SerVer(xSeT.JwT_ToKen, chat_tok,
                                lg.chat_host, lg.chat_port,
                                lg.key, lg.iv,
                                lg.online_host, lg.online_port,
                                online_tok)
            return True
        except Exception as e:
            print(f"[{xSeT.id}] GeNToKeNLogin error: {e}")
            time.sleep(10)
            return False



try:
    generate_packet = GeneRaTePk
except NameError:
    generate_packet = None
try:
    create_proto = CrEaTe_ProTo
except NameError:
    create_proto = None



def load_accounts():

    return [(a['id'], a['password']) for a in ACCOUNTS]


def main():
    try:
        print(render('ravX', colors=['white', 'red'], align='center'))
    except Exception:
        pass
    accounts = load_accounts()
    if not accounts:
        print("[red]No accounts found in ACCOUNTS[/red]")
        return
    threads = []
    for u, p in accounts:
        t = Thread(target=lambda uid=u, pw=p: _run_account(uid, pw), daemon=True)
        t.start()
        threads.append(t)
        time.sleep(0.8)
    for t in threads:
        t.join()



def _run_account(uid, pw):
    while True:
        try:
            xCLF(uid, pw)
        except Exception as e:
            print(f"[{uid}] crashed: {e}")
            time.sleep(10)


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print("\nShutdown")
        os._exit(0)
    except Exception as e:
        import traceback
        print(f"ErORr => {e}")
        traceback.print_exc()