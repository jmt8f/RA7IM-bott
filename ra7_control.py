# -*- coding: utf-8 -*-
"""RA7 CONTROL: web control plane for the original B9TGgFf xCLF engine."""
import os, re, json, time, hmac, hashlib, secrets, sqlite3, threading, asyncio
from contextlib import contextmanager
from pathlib import Path
from aiohttp import web
import app as engine

BASE = Path(__file__).resolve().parent
DB_PATH = Path(os.environ.get("RA7_CONTROL_DB", str(BASE / "ra7_control.sqlite3")))
SESSION_COOKIE = "ra7_owner_session"
SESSION_TTL = 12 * 3600
sessions = {}
sessions_lock = threading.RLock()
accounts = {}
accounts_lock = threading.RLock()
friend_last = {}
friend_lock = threading.Lock()


def _owner_password():
    value = os.environ.get("RA7_ADMIN_PASSWORD", "").strip()
    if value:
        if len(value) < 12:
            raise RuntimeError("RA7_ADMIN_PASSWORD must be at least 12 characters")
        return value
    path = BASE / ".ra7_owner_password"
    if path.exists():
        return path.read_text(encoding="utf-8").strip()
    value = secrets.token_urlsafe(24)
    fd = os.open(str(path), os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(value)
    print("[RA7 CONTROL] Owner password (save it):", value)
    return value

OWNER_PASSWORD = _owner_password()


@contextmanager
def db():
    c = sqlite3.connect(DB_PATH, timeout=20)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA journal_mode=WAL")
    try:
        yield c
        c.commit()
    except Exception:
        c.rollback()
        raise
    finally:
        c.close()


def init_db():
    with db() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS bot_accounts (
            uid TEXT PRIMARY KEY, encrypted_password BLOB NOT NULL, region TEXT NOT NULL,
            enabled INTEGER NOT NULL DEFAULT 0, status TEXT NOT NULL DEFAULT 'stopped',
            last_error TEXT NOT NULL DEFAULT '', created REAL NOT NULL, updated REAL NOT NULL
        )""")


def _enc(data: str) -> bytes:
    # AES-EAX using a private 0600 key file; never store plaintext credentials.
    from Crypto.Cipher import AES
    keyfile = BASE / ".ra7_credentials.key"
    if keyfile.exists(): key = keyfile.read_bytes()
    else:
        key = secrets.token_bytes(32)
        fd = os.open(str(keyfile), os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        with os.fdopen(fd, "wb") as f: f.write(key)
    cipher = AES.new(key, AES.MODE_EAX)
    ciphertext, tag = cipher.encrypt_and_digest(data.encode())
    return cipher.nonce + tag + ciphertext


def _dec(blob: bytes) -> str:
    from Crypto.Cipher import AES
    key = (BASE / ".ra7_credentials.key").read_bytes()
    raw = bytes(blob)
    cipher = AES.new(key, AES.MODE_EAX, nonce=raw[:16])
    return cipher.decrypt_and_verify(raw[32:], raw[16:32]).decode()


def _session_ok(request):
    token = request.cookies.get(SESSION_COOKIE, "")
    with sessions_lock:
        expiry = sessions.get(token)
        if expiry and expiry > time.time(): return True
        sessions.pop(token, None)
    return False


def require_owner(fn):
    async def wrapped(request):
        if not _session_ok(request):
            return web.json_response({"ok": False, "error": "unauthorized"}, status=401)
        return await fn(request)
    return wrapped


def _runtime(uid):
    with accounts_lock: rec = accounts.get(str(uid))
    if not rec: return None
    obj = rec.get("engine")
    if obj is None:
        obj = engine.connected_clients.get(str(uid))
    return obj


def _run(uid, password, region):
    uid = str(uid)
    with accounts_lock:
        rec = accounts.get(uid)
        if not rec or rec.get("stop").is_set(): return
        rec["status"] = "connecting"
        rec["last_error"] = ""
    try:
        # Allocate first so the manager can stop this exact xCLF instance while its
        # original constructor performs xLogin and runs the existing socket engine.
        obj = engine.xCLF.__new__(engine.xCLF)
        with accounts_lock:
            if uid in accounts: accounts[uid]["engine"] = obj
        obj.__init__(uid, password, region)
        with accounts_lock:
            if uid in accounts and not accounts[uid]["stop"].is_set():
                if getattr(obj, "JwT_ToKen", None):
                    accounts[uid]["status"] = "online"
                else:
                    accounts[uid]["status"] = "error"
                    accounts[uid]["last_error"] = "login_failed_or_connection_not_established"
    except Exception as exc:
        with accounts_lock:
            if uid in accounts:
                accounts[uid]["status"] = "error"
                accounts[uid]["last_error"] = str(exc)[:240]
    finally:
        with accounts_lock:
            rec = accounts.get(uid)
            if rec and rec["stop"].is_set(): rec["status"] = "stopped"


def _start(uid):
    uid = str(uid)
    with accounts_lock:
        rec = accounts.get(uid)
        if not rec: return False, "account_not_found"
        if rec.get("thread") and rec["thread"].is_alive(): return True, "already_running"
        rec["stop"] = threading.Event()
        rec["status"] = "starting"
        rec["last_error"] = ""
        password, region = rec["password"], rec["region"]
        t = threading.Thread(target=_run, args=(uid, password, region), daemon=True, name=f"ra7-{uid}")
        rec["thread"] = t
        t.start()
    with db() as c: c.execute("UPDATE bot_accounts SET enabled=1,status='starting',last_error='',updated=? WHERE uid=?", (time.time(), uid))
    return True, "starting"


def _stop(uid):
    uid = str(uid)
    with accounts_lock:
        rec = accounts.get(uid)
        if not rec: return False, "account_not_found"
        rec["stop"].set()
        rec["status"] = "stopping"
        obj = rec.get("engine") or engine.connected_clients.get(uid)
    if obj:
        try: obj.Stop_Account()
        except Exception as exc:
            with accounts_lock:
                if uid in accounts: accounts[uid]["last_error"] = str(exc)[:240]
    thread = rec.get("thread")
    if thread and thread is not threading.current_thread():
        thread.join(timeout=4)
    with db() as c: c.execute("UPDATE bot_accounts SET enabled=0,status='stopped',updated=? WHERE uid=?", (time.time(), uid))
    with accounts_lock:
        if uid in accounts: accounts[uid]["status"] = "stopped"
    return True, "stopped"


def load_accounts():
    init_db()
    with db() as c: rows = c.execute("SELECT * FROM bot_accounts").fetchall()
    for row in rows:
        try: password = _dec(row["encrypted_password"])
        except Exception:
            print("[RA7 CONTROL] Cannot decrypt credentials for UID", row["uid"])
            continue
        accounts[row["uid"]] = {"password": password, "region": row["region"], "status": "stopped",
                                "last_error": row["last_error"], "stop": threading.Event(),
                                "thread": None, "engine": None}
        # Intentionally do NOT auto-start accounts after server restart.
        with db() as c: c.execute("UPDATE bot_accounts SET enabled=0,status='stopped' WHERE uid=?", (row["uid"],))


async def home(request):
    return web.Response(text=HTML, content_type="text/html", charset="utf-8")


async def login(request):
    try: body = await request.json()
    except Exception: return web.json_response({"ok": False}, status=400)
    supplied = str(body.get("password", ""))
    if not hmac.compare_digest(supplied, OWNER_PASSWORD):
        await asyncio.sleep(0.7)
        return web.json_response({"ok": False, "error": "wrong_password"}, status=401)
    token = secrets.token_urlsafe(32)
    with sessions_lock: sessions[token] = time.time() + SESSION_TTL
    resp = web.json_response({"ok": True})
    resp.set_cookie(SESSION_COOKIE, token, httponly=True, secure=os.environ.get("RA7_COOKIE_SECURE", "0") == "1",
                    samesite="Strict", max_age=SESSION_TTL, path="/")
    return resp


@require_owner
async def logout(request):
    token = request.cookies.get(SESSION_COOKIE, "")
    with sessions_lock: sessions.pop(token, None)
    resp = web.json_response({"ok": True}); resp.del_cookie(SESSION_COOKIE, path="/"); return resp


@require_owner
async def list_accounts(request):
    data = []
    with accounts_lock:
        items = list(accounts.items())
    for uid, rec in items:
        obj = rec.get("engine")
        status = rec.get("status", "stopped")
        if obj and getattr(obj, "JwT_ToKen", None) and not rec["stop"].is_set(): status = "online"
        data.append({"uid": uid, "region": rec["region"], "status": status,
                     "running": bool(rec.get("thread") and rec["thread"].is_alive()),
                     "last_error": rec.get("last_error", "")})
    return web.json_response({"ok": True, "accounts": data})


@require_owner
async def add_account(request):
    try: b = await request.json()
    except Exception: return web.json_response({"ok": False, "error": "invalid_json"}, status=400)
    uid = str(b.get("uid", "")).strip(); password = str(b.get("password", "")); region = str(b.get("region", "ME")).upper()
    if not uid.isdigit() or not (6 <= len(uid) <= 15) or not password or len(password) > 512:
        return web.json_response({"ok": False, "error": "invalid_credentials"}, status=400)
    if region not in {"ME", "EU", "BD", "IND", "ID", "PK", "VN", "TH", "BR", "NA"}:
        return web.json_response({"ok": False, "error": "invalid_region"}, status=400)
    with accounts_lock:
        if uid in accounts: return web.json_response({"ok": False, "error": "duplicate_uid"}, status=409)
    encrypted = _enc(password)
    now = time.time()
    try:
        with db() as c: c.execute("INSERT INTO bot_accounts(uid,encrypted_password,region,enabled,status,created,updated) VALUES(?,?,?,0,'stopped',?,?)", (uid, encrypted, region, now, now))
    except sqlite3.IntegrityError:
        return web.json_response({"ok": False, "error": "duplicate_uid"}, status=409)
    with accounts_lock: accounts[uid] = {"password": password, "region": region, "status": "stopped", "last_error": "", "stop": threading.Event(), "thread": None, "engine": None}
    return web.json_response({"ok": True, "uid": uid})


@require_owner
async def account_action(request):
    uid = request.match_info["uid"]
    action = request.match_info["action"]
    if action == "start": ok, msg = _start(uid)
    elif action == "stop": ok, msg = _stop(uid)
    elif action == "restart":
        _stop(uid); await asyncio.sleep(0.4); ok, msg = _start(uid)
    elif action == "delete":
        _stop(uid)
        with accounts_lock: accounts.pop(uid, None)
        with db() as c: c.execute("DELETE FROM bot_accounts WHERE uid=?", (uid,))
        ok, msg = True, "deleted"
    else: return web.json_response({"ok": False, "error": "unknown_action"}, status=400)
    return web.json_response({"ok": bool(ok), "message": msg}, status=200 if ok else 404)


@require_owner
async def friend_request(request):
    try: b = await request.json()
    except Exception: return web.json_response({"ok": False, "error": "invalid_json"}, status=400)
    uid, target = str(b.get("bot_uid", "")), str(b.get("target_uid", ""))
    if not target.isdigit() or not (6 <= len(target) <= 15): return web.json_response({"ok": False, "error": "invalid_target_uid"}, status=400)
    with friend_lock:
        now = time.time(); prev = friend_last.get(uid, 0)
        if now - prev < 30: return web.json_response({"ok": False, "error": "cooldown_30_seconds"}, status=429)
        friend_last[uid] = now
    obj = _runtime(uid)
    if not obj or not getattr(obj, "JwT_ToKen", None): return web.json_response({"ok": False, "error": "bot_not_online"}, status=409)
    ok, result = await engine.send_friend_request(target, obj.JwT_ToKen, getattr(obj, "region", "ME"))
    return web.json_response({"ok": bool(ok), "result": str(result)})


HTML = r"""<!doctype html><html lang="ar" dir="rtl"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>RA7 CONTROL</title><style>
:root{color-scheme:dark;--red:#ed2638;--bg:#09090d;--panel:#15151c;--muted:#a5a5b2}*{box-sizing:border-box}body{margin:0;background:radial-gradient(circle at 85% 0,#351018 0,transparent 35%),var(--bg);color:#fff;font-family:Tahoma,Arial,sans-serif}.wrap{max-width:1050px;margin:auto;padding:22px}.head{display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid #44202a;padding:14px 0 22px}.logo{font-size:27px;font-weight:900;color:#fff}.logo b{color:var(--red)}.panel{background:#15151c;border:1px solid #33242a;border-radius:16px;padding:20px;margin:18px 0;box-shadow:0 12px 40px #0006}.hidden{display:none}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:12px}input,select,button{width:100%;padding:13px;border-radius:10px;border:1px solid #39343b;background:#0d0d12;color:#fff;font-size:15px}button{background:var(--red);border:0;font-weight:bold;cursor:pointer}button.alt{background:#29242a}button.danger{background:#6e1822}.actions{display:flex;gap:7px;flex-wrap:wrap;margin-top:12px}.actions button{width:auto;flex:1;min-width:78px;font-size:13px;padding:10px}.muted{color:var(--muted)}.account{border:1px solid #353039;border-radius:12px;padding:14px;margin:10px 0;background:#101015}.status{color:#ffb84d}.status.online{color:#41df91}.msg{padding:10px;color:#ffb84d;min-height:22px}.title{font-size:20px;margin:0 0 15px}@media(max-width:550px){.wrap{padding:12px}.head{align-items:flex-start}.actions button{min-width:70px}}
</style><div class="wrap"><header class="head"><div class="logo">RA7 <b>CONTROL</b></div><div class="muted">إدارة محرك Free Fire الأصلي</div></header><section id="login" class="panel"><h2 class="title">دخول المالك</h2><input id="pw" type="password" placeholder="كلمة مرور المالك"><div style="height:10px"></div><button onclick="doLogin()">دخول لوحة التحكم</button><div id="loginMsg" class="msg"></div></section><main id="app" class="hidden"><section class="panel"><h2 class="title">إضافة حساب Free Fire موجود</h2><div class="grid"><input id="uid" placeholder="UID الحساب"><input id="pass" type="password" placeholder="كلمة مرور/بيانات الدخول الأصلية"><select id="region"><option value="ME">ME</option><option>EU</option><option>BD</option><option>IND</option><option>ID</option><option>PK</option><option>VN</option><option>TH</option><option>BR</option><option>NA</option></select><button onclick="addAccount()">إضافة الحساب</button></div><div id="addMsg" class="msg"></div></section><section class="panel"><h2 class="title">إرسال طلب صداقة</h2><div class="grid"><select id="friendBot"></select><input id="target" placeholder="UID اللاعب المستهدف"><button onclick="sendFriend()">إرسال طلب الصداقة</button></div><div id="friendMsg" class="msg"></div></section><section class="panel"><div style="display:flex;justify-content:space-between;align-items:center"><h2 class="title">الحسابات المُدارة</h2><button class="alt" style="width:auto" onclick="refresh()">تحديث</button></div><div id="accounts"></div></section><button class="alt" onclick="doLogout()">تسجيل الخروج</button></main></div><script>
async function api(url,data){let r=await fetch(url,{method:data?'POST':'GET',headers:{'Content-Type':'application/json'},credentials:'same-origin',body:data?JSON.stringify(data):undefined});let j=await r.json();if(r.status===401){document.getElementById('app').classList.add('hidden');document.getElementById('login').classList.remove('hidden')}return j}
async function doLogin(){let j=await api('/api/login',{password:pw.value});loginMsg.textContent=j.ok?'تم الدخول':'كلمة المرور غير صحيحة';if(j.ok){login.classList.add('hidden');app.classList.remove('hidden');refresh()}}
async function doLogout(){await api('/api/logout',{});app.classList.add('hidden');login.classList.remove('hidden')}
async function addAccount(){let j=await api('/api/accounts',{uid:uid.value,password:pass.value,region:region.value});addMsg.textContent=j.ok?'تمت إضافة الحساب. شغّله من القائمة.':(j.error||'فشل');if(j.ok){uid.value='';pass.value='';refresh()}}
async function act(uid,a){if(a==='delete'&&!confirm('هل تريد حذف الحساب؟'))return;let j=await api(`/api/accounts/${encodeURIComponent(uid)}/${a}`,{});alert(j.message||j.error||'تم');refresh()}
async function refresh(){let j=await api('/api/accounts');if(!j.ok)return;accounts.innerHTML='';friendBot.innerHTML='';for(let a of j.accounts){let o=document.createElement('option');o.value=a.uid;o.textContent=a.uid+' — '+a.status;friendBot.appendChild(o);let d=document.createElement('div');d.className='account';let st=a.status==='online'?'status online':'status';d.innerHTML=`<b>UID: ${a.uid}</b><div class="${st}">الحالة: ${a.status}</div><div class="muted">المنطقة: ${a.region} · ${a.running?'الخيط يعمل':'الخيط متوقف'}</div><div class="muted">آخر خطأ: ${a.last_error||'لا يوجد'}</div><div class="actions"><button onclick="act('${a.uid}','start')">تشغيل</button><button class="alt" onclick="act('${a.uid}','stop')">إيقاف</button><button class="alt" onclick="act('${a.uid}','restart')">إعادة تشغيل</button><button class="danger" onclick="act('${a.uid}','delete')">حذف</button></div>`;accounts.appendChild(d)}}
async function sendFriend(){let j=await api('/api/friend',{bot_uid:friendBot.value,target_uid:target.value});friendMsg.textContent=j.ok?'نجح إرسال الطلب: '+j.result:'فشل الإرسال: '+(j.error||j.result||'unknown')}
</script></html>"""


def create_app():
    load_accounts()
    appweb = web.Application(client_max_size=16*1024)
    appweb.router.add_get('/', home)
    appweb.router.add_post('/api/login', login)
    appweb.router.add_post('/api/logout', logout)
    appweb.router.add_get('/api/accounts', list_accounts)
    appweb.router.add_post('/api/accounts', add_account)
    appweb.router.add_post('/api/accounts/{uid}/{action}', account_action)
    appweb.router.add_post('/api/friend', friend_request)
    return appweb


def main():
    host = os.environ.get("HOST", "0.0.0.0")
    port = int(os.environ.get("PORT", "8080"))
    print(f"RA7 CONTROL listening on http://{host}:{port}/")
    print("Owner password is stored in .ra7_owner_password (or RA7_ADMIN_PASSWORD env).")
    web.run_app(create_app(), host=host, port=port)

if __name__ == "__main__": main()
