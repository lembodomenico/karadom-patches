# 381 - whatsapp

A_CALDO = True
_VER = 6

import json
import ctypes
import os
import queue
import re
import sys
import threading
import time
from ctypes import wintypes as W

INDIRIZZO = 'https://web.whatsapp.com/'
_V = '#25d366'
_STATO = {}


def _spenta():
    try:
        from moduli.database import Database
        return str(Database.get_config('patch_381', '1')).strip() in ('0', 'no', 'off')
    except Exception:
        return False


def _chi_si():
    try:
        from moduli.licensing import load_license
        d = load_license() or {}
        return (str(d.get('nome', '')).strip().lower(),
                str(d.get('cognome', '')).strip().lower()) in (('domenico', 'lembo'), ('marco', 'corradini'))
    except Exception:
        return False


def _versione_5312():
    return _versione_vera() and _chi_si()


def _versione_vera():
    for dove, come in (('moduli.versione', 'APP_VERSION'), ('moduli.ui', 'APP_VERSION'), ('moduli.updater', 'CURRENT_VERSION')):
        try:
            v = str(getattr(__import__(dove, fromlist=[come]), come) or '')
            if v:
                return tuple(int(x) for x in v.strip().split('.')[:3] if x.isdigit()) >= (5, 3, 12)
        except Exception:
            continue
    return False


def _t(it, en):
    try:
        from moduli import i18n
        return en if str(getattr(i18n, '_current_language', 'it')).lower().startswith('en') else it
    except Exception:
        return it


# ------------------------------------------------------------------ Windows
_P = ctypes.c_void_p
U = ctypes.WinDLL('user32', use_last_error=True)
G = ctypes.WinDLL('gdi32')
K = ctypes.WinDLL('kernel32', use_last_error=True)
for _f, _r, _a in (('GetWindowLongPtrW', ctypes.c_ssize_t, (_P, ctypes.c_int)), ('SetWindowLongPtrW', ctypes.c_ssize_t, (_P, ctypes.c_int, ctypes.c_ssize_t)),
                   ('SetWindowPos', W.BOOL, (_P, _P, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, W.UINT)),
                   ('ShowWindowAsync', W.BOOL, (_P, ctypes.c_int)), ('IsWindow', W.BOOL, (_P,)), ('IsWindowVisible', W.BOOL, (_P,)), ('IsIconic', W.BOOL, (_P,)),
                   ('GetWindow', _P, (_P, W.UINT)), ('GetAncestor', _P, (_P, W.UINT)), ('GetWindowRect', W.BOOL, (_P, _P)), ('SetWindowRgn', ctypes.c_int, (_P, _P, W.BOOL)),
                   ('PostMessageW', W.BOOL, (_P, W.UINT, _P, _P)), ('SetForegroundWindow', W.BOOL, (_P,)), ('GetForegroundWindow', _P, ()),
                   ('ChildWindowFromPointEx', _P, (_P, W.POINT, W.UINT)), ('ScreenToClient', W.BOOL, (_P, _P)), ('GetWindowThreadProcessId', W.DWORD, (_P, _P)),
                   ('GetClassNameW', ctypes.c_int, (_P, W.LPWSTR, ctypes.c_int)), ('OpenClipboard', W.BOOL, (_P,)), ('GetClipboardData', _P, (W.UINT,)),
                   ('GetDpiForWindow', W.UINT, (_P,)), ('SetClipboardData', _P, (W.UINT, _P)), ('GetClipboardSequenceNumber', W.DWORD, ()), ('EnumWindows', W.BOOL, (_P, _P)), ('EnumChildWindows', W.BOOL, (_P, _P, _P))):
    getattr(U, _f).restype, getattr(U, _f).argtypes = _r, _a
G.CreateRectRgn.restype = _P
for _f, _r, _a in (('GlobalAlloc', _P, (W.UINT, ctypes.c_size_t)), ('GlobalLock', _P, (_P,)), ('GlobalUnlock', W.BOOL, (_P,)), ('CreateJobObjectW', _P, (_P, _P)),
                   ('SetInformationJobObject', W.BOOL, (_P, ctypes.c_int, _P, W.DWORD)), ('AssignProcessToJobObject', W.BOOL, (_P, _P))):
    getattr(K, _f).restype, getattr(K, _f).argtypes = _r, _a
_CB = ctypes.WINFUNCTYPE(W.BOOL, _P, _P)


def _classe(h):
    b = ctypes.create_unicode_buffer(80)
    U.GetClassNameW(h, b, 80)
    return b.value


def _rett(h):
    r = W.RECT()
    U.GetWindowRect(h, ctypes.byref(r))
    return r.left, r.top, r.right, r.bottom


def _finestra_di(pid):
    trovate = []

    def una(h, _):
        p = W.DWORD()
        U.GetWindowThreadProcessId(h, ctypes.byref(p))
        if p.value == pid and _classe(h) == 'Chrome_WidgetWin_1' and U.IsWindowVisible(h) and _pagina(h):
            trovate.append(h)
        return True
    U.EnumWindows(ctypes.cast(_CB(una), _P), None)
    return trovate[0] if trovate else None


def _pagina(h):
    """Il pezzo di finestra dove sta la pagina, senza la barra del titolo di Edge."""
    figli = []

    def uno(c, _):
        if _classe(c) == 'Chrome_RenderWidgetHostHWND' and U.GetWindowLongPtrW(c, -16) & 0x10000000:
            figli.append(c)
        return True
    U.EnumChildWindows(h, ctypes.cast(_CB(uno), _P), None)
    if not figli:
        return None
    return max((_rett(c) for c in figli), key=lambda r: (r[2] - r[0]) * (r[3] - r[1]))


def _testo_appunti():
    for _ in range(10):
        if U.OpenClipboard(None):
            try:
                h = U.GetClipboardData(13)
                if not h:
                    return None
                p = K.GlobalLock(h)
                try:
                    return ctypes.wstring_at(p) if p else None
                finally:
                    K.GlobalUnlock(h)
            finally:
                U.CloseClipboard()
        time.sleep(0.02)
    return None


def _rimetti_appunti(s):
    b = (s + '\0').encode('utf-16-le')
    for _ in range(10):
        if U.OpenClipboard(None):
            try:
                h = K.GlobalAlloc(2, len(b))
                ctypes.memmove(K.GlobalLock(h), b, len(b))
                K.GlobalUnlock(h)
                U.EmptyClipboard()
                U.SetClipboardData(13, h)
            finally:
                U.CloseClipboard()
            return
        time.sleep(0.02)


class _KI(ctypes.Structure):
    _fields_ = [('vk', W.WORD), ('scan', W.WORD), ('fl', W.DWORD), ('t', W.DWORD), ('x', ctypes.c_size_t), ('pad', ctypes.c_ubyte * 8)]


class _IN(ctypes.Structure):
    _fields_ = [('tipo', W.DWORD), ('ki', _KI)]


def _ctrl_c():
    q = (_IN * 4)()
    for i, (vk, su) in enumerate(((0x11, 0), (0x43, 0), (0x43, 2), (0x11, 2))):
        q[i].tipo, q[i].ki.vk, q[i].ki.fl = 1, vk, su
    U.SendInput(4, q, ctypes.sizeof(_IN))


# ------------------------------------------------------------------ Edge, in un programma a parte
def _edge():
    import winreg
    for radice in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
        try:
            p = winreg.QueryValue(radice, r'SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\msedge.exe')
            if p and os.path.exists(p.strip('"')):
                return p.strip('"')
        except OSError:
            pass
    for v in ('ProgramFiles(x86)', 'ProgramFiles', 'LOCALAPPDATA'):
        p = os.path.join(os.environ.get(v, ''), 'Microsoft', 'Edge', 'Application', 'msedge.exe')
        if os.path.exists(p):
            return p
    return None


def _cartella():
    return os.path.join(os.environ.get('LOCALAPPDATA') or os.path.expanduser('~'), 'KaraDom', 'whatsapp')


def _via_il_vecchio(cartella):
    """Edge rimasto acceso con la nostra cartella (KaraDom chiuso male): si chiude, solo quello."""
    try:
        import psutil
        for p in psutil.process_iter(['name']):
            if (p.info['name'] or '').lower() == 'msedge.exe':
                try:
                    c = ' '.join(p.cmdline())
                    if '--user-data-dir=' + cartella.lower() in c.lower() and '--type=' not in c:
                        try:
                            p.wait(4)                  # magari sta gia' chiudendo da solo
                        except psutil.TimeoutExpired:
                            p.kill()
                            p.wait(4)
                except Exception:
                    continue
    except Exception as e:
        print('[381] %s' % e)


# quello che si legge dalla pagina, solo quando l'utente preme un tasto o clicca il nome della chat
_JS_NOME = """const nomeEl=()=>{const h=document.querySelector('#main header');if(!h)return null;let m=null,v=-1;
for(const s of h.querySelectorAll('span[dir],span[title],h1,h2')){const r=s.getBoundingClientRect();if(!s.textContent.trim()||r.width<4||r.height<4||s.closest('button'))continue;
const p=parseFloat(getComputedStyle(s).fontSize)*1000-r.top;if(p>v){v=p;m=s}}return m};const nome=()=>{const e=nomeEl();return e?e.textContent.trim():''};"""
_JS_CLICK = "(()=>{" + _JS_NOME + """let giu=null;const sul=e=>{const n=nomeEl();if(!n||e.button)return false;const r=n.getBoundingClientRect();
return e.clientX>=r.left-2&&e.clientX<=r.right+2&&e.clientY>=r.top-3&&e.clientY<=r.bottom+3};
for(const t of ['pointerdown','mousedown','pointerup','mouseup','click'])window.addEventListener(t,e=>{if(!e.isTrusted||!sul(e))return;
e.stopImmediatePropagation();e.preventDefault();if(t==='click')karadom381(nome())},true)})()"""
_JS_SCELTO = "(()=>{" + _JS_NOME + """const s=getSelection();let a='';if(s.rangeCount&&!s.isCollapsed){let n=s.getRangeAt(0).startContainer;n=n.nodeType===1?n:n.parentElement;
const r=n&&(n.closest('[data-pre-plain-text]')||(n.closest('.message-in')||n).querySelector('[data-pre-plain-text]'));
if(r&&!r.closest('.message-out')){const m=/\\]\\s*([^]*?):\\s*$/.exec(r.getAttribute('data-pre-plain-text')||'');if(m)a=m[1].trim()}}
return JSON.stringify({testo:s.toString(),autore:a,chat:nome()})})()"""


class _Tubo(object):
    """Parla con la pagina da un tubo privato fra KaraDom e il suo Edge: nessuna porta aperta sul PC."""

    def __init__(self, notizie):
        self.notizie, self.n, self.attese, self.vivo, self.sess = notizie, 0, {}, False, None
        self.leggo_lui, self.scrivo = os.pipe()
        self.leggo, self.scrive_lui = os.pipe()

    def accendi(self, args):
        import msvcrt
        import subprocess
        m = [msvcrt.get_osfhandle(q) for q in (self.leggo_lui, self.scrive_lui)]
        try:
            for q in m:
                os.set_handle_inheritable(q, True)
            si = subprocess.STARTUPINFO()
            si.lpAttributeList = {'handle_list': m}
            p = subprocess.Popen(args + ['--remote-debugging-pipe', '--remote-debugging-io-pipes=%d,%d' % tuple(m)], startupinfo=si, close_fds=True)
        finally:
            os.close(self.leggo_lui)
            os.close(self.scrive_lui)
        self.vivo = True
        threading.Thread(target=self._ascolta, name='whatsapp381_tubo', daemon=True).start()
        return p

    def _ascolta(self):
        b = b''
        try:
            while True:
                d = os.read(self.leggo, 65536)
                if not d:
                    break
                b += d
                while b'\0' in b:
                    m, b = b.split(b'\0', 1)
                    m = json.loads(m.decode('utf-8', 'replace'))
                    if m.get('id') in self.attese:
                        self.attese.pop(m['id']).put(m)
                    elif m.get('method') == 'Runtime.bindingCalled' and m['params'].get('name') == 'karadom381':
                        self.notizie.put(('nome', m['params'].get('payload')))
        except Exception as e:
            print('[381] tubo: %s' % e)
        self.vivo = False
        for q in list(self.attese.values()):
            q.put({})
        for f in (self.leggo, self.scrivo):
            try:
                os.close(f)
            except OSError:
                pass

    def chiedi(self, metodo, tempo=2.0, **par):
        if not self.vivo:
            return None
        self.n += 1
        m = dict(id=self.n, method=metodo, params=par)
        if self.sess:
            m['sessionId'] = self.sess
        q = self.attese[self.n] = queue.Queue()
        try:
            os.write(self.scrivo, json.dumps(m).encode() + b'\0')
            v = q.get(timeout=tempo)
        except (OSError, queue.Empty):
            self.attese.pop(m['id'], None)
            return None
        if 'error' in v:
            print('[381] %s: %s' % (metodo, str(v['error'])[:120]))
        return v.get('result')

    def aggancia(self):
        for _ in range(20):
            p = [q for q in (self.chiedi('Target.getTargets') or {}).get('targetInfos', ()) if q.get('type') == 'page']
            if p or not self.vivo:
                break
            time.sleep(0.15)
        if not p:
            return False
        s = (self.chiedi('Target.attachToTarget', targetId=p[0]['targetId'], flatten=True) or {}).get('sessionId')
        if not s:
            return False
        self.sess = s
        self.chiedi('Page.enable')
        self.chiedi('Runtime.enable')
        self.chiedi('Runtime.addBinding', name='karadom381', executionContextName='karadom')
        return self.chiedi('Page.addScriptToEvaluateOnNewDocument', source=_JS_CLICK, worldName='karadom', runImmediately=True) is not None

    def scelto(self):
        """Testo selezionato, chi l'ha scritto e nome della chat aperta."""
        v = self.chiedi('Runtime.evaluate', expression=_JS_SCELTO, returnByValue=True) if self.sess else None
        try:
            return json.loads(v['result']['value'])
        except Exception:
            return None


class _Edge(object):
    """Tutto quello che tocca la finestra di Edge gira qui, fuori dal filo di KaraDom: se Edge si blocca, KaraDom no."""

    barra_sotto = True

    def __init__(self):
        self.h = self.pid = self.lavoro = None
        self.vuole, self.sveglia, self.esce = None, threading.Event(), False
        self.coda, self.notizie = queue.Queue(), queue.Queue()
        self.messo = self.bordi = self.tubo = None
        threading.Thread(target=self._gira, name='whatsapp381', daemon=True).start()

    def dove(self, v):
        if v != self.vuole:
            self.vuole = v
            self.sveglia.set()

    def fai(self, f):
        self.coda.put(f)
        self.sveglia.set()

    def viva(self):
        return bool(self.h and U.IsWindow(self.h))

    def _gira(self):
        while not self.esce:
            self.sveglia.wait(0.05 if self.vuole and self.viva() else 2.0)
            self.sveglia.clear()
            try:
                while not self.coda.empty():
                    self.coda.get_nowait()()
                if self.vuole and not self.viva():
                    if self.h:                         # chiusa da fuori
                        self.h = self.messo = None
                        self.notizie.put(('chiusa', None))
                        self.vuole = None
                        continue
                    if not self._accendi():
                        self.vuole = None
                        continue
                if self.viva():
                    self._posa()
            except Exception as e:
                print('[381] edge: %s' % e)
                time.sleep(0.5)

    def _accendi(self):
        import subprocess
        exe, cart = _edge(), _cartella()
        if not exe:
            self.notizie.put(('errore', _t('Microsoft Edge non trovato su questo PC', 'Microsoft Edge not found on this PC')))
            return False
        os.makedirs(cart, exist_ok=True)
        t0, h = time.time(), None
        vecchio = self.__dict__.pop('processo', None)
        if vecchio is not None:                        # quello di prima sta ancora chiudendo
            try:
                vecchio.wait(5)
            except subprocess.TimeoutExpired:
                vecchio.kill()
                vecchio.wait(3)
        _via_il_vecchio(cart)
        x, y, w, a, casa = self.vuole
        k = (U.GetDpiForWindow(casa) or 96) / 96.0
        self.tubo = _Tubo(self.notizie)
        p = self.tubo.accendi([exe, '--app=' + INDIRIZZO, '--user-data-dir=' + cart, '--no-first-run', '--no-default-browser-check', '--disable-sync',
                              '--disable-extensions', '--disable-background-mode', '--mute-audio', '--hide-crash-restore-bubble',
                              '--disable-features=CalculateNativeWinOcclusion,msImplicitSignin,msEdgeSidebarV2,msHubApps,Translate', '--window-position=%d,%d' % (x / k, y / k), '--window-size=%d,%d' % (w / k, a / k)])
        pid = p.pid
        self._lega(p)
        self.processo = p
        while time.time() - t0 < 25 and not self.esce:
            h = _finestra_di(pid)
            if h:
                break
            time.sleep(0.1)
        if not h:
            self.notizie.put(('errore', _t('WhatsApp non si apre: controlla Internet e riprova', 'WhatsApp does not open: check the Internet and retry')))
            return False
        s = U.GetWindowLongPtrW(h, -16) & ~0x00040000 & ~0x00010000 & ~0x00020000      # niente bordo da tirare ne' bottoni
        U.SetWindowLongPtrW(h, -16, s)
        U.SetWindowLongPtrW(h, -20, (U.GetWindowLongPtrW(h, -20) | 0x80) & ~0x40000)   # fuori dalla barra delle applicazioni
        self.h, self.pid, self.messo, self.bordi = h, pid, None, None
        self.notizie.put(('pronta', None))
        self.tubo.aggancia()
        print('[381] whatsapp aperto in %.1f s' % (time.time() - t0))
        return True

    def _lega(self, p):
        """Se KaraDom si chiude, in qualunque modo, si chiude anche lui."""
        if self.lavoro is None:
            self.lavoro = K.CreateJobObjectW(None, None)
            b = (ctypes.c_ubyte * 144)()
            ctypes.c_uint32.from_buffer(b, 16).value = 0x2000
            K.SetInformationJobObject(self.lavoro, 9, b, 144)
        K.AssignProcessToJobObject(self.lavoro, int(p._handle))

    def _posa(self):
        v, h = self.vuole, self.h
        if v is None:
            if self.messo is not None or U.IsWindowVisible(h):
                U.ShowWindowAsync(h, 0)
                self.messo = None
            return
        x, y, w, a, casa = v
        f = 0x10 | 0x4000                              # senza rubare il fuoco, senza aspettare
        self._davanti(h, casa, f)                      # prima di misurare: coperto da KaraDom, Edge spegne la pagina
        if self.messo != v[:4] or self.bordi is None:
            if self.bordi is None:
                U.SetWindowPos(h, None, x, y, w, a, f | 4)
                time.sleep(0.25)
                p, q = _pagina(h), _rett(h)
                if not p or p[2] - p[0] < 50:
                    return
                self.bordi = (p[0] - q[0], p[1] - q[1], q[2] - p[2], q[3] - p[3])
            s, t, d, g = self.bordi
            U.SetWindowPos(h, None, x - s, y, w + s + d, a + g, f | 4)      # la barra di Edge sta sotto alla testata, non sopra
            self.messo = v[:4]
        if not U.IsWindowVisible(h):
            U.ShowWindowAsync(h, 4)

    @staticmethod
    def _davanti(h, casa, f):
        """Appena sopra KaraDom, mai sopra le sue finestrelle."""
        sotto, n = U.GetWindow(h, 2), 0
        while sotto and sotto != casa and not U.IsWindowVisible(sotto) and n < 400:
            sotto, n = U.GetWindow(sotto, 2), n + 1
        if sotto != casa or U.GetWindowLongPtrW(h, -20) & 8:
            prima = U.GetWindow(casa, 3)
            while prima and (prima == h or not U.IsWindowVisible(prima)):
                prima = U.GetWindow(prima, 3)
            if not prima or U.GetWindowLongPtrW(prima, -20) & 8:      # dietro a una sempre-davanti lo diventerebbe anche lui
                prima = -2
            U.SetWindowPos(h, prima, 0, 0, 0, 0, f | 3)

    def _copia_da_dietro(self):
        """Ctrl+C dato solo a Edge, senza portarlo davanti: il fuoco resta a KaraDom."""
        suo, mio = U.GetWindowThreadProcessId(self.h, None), K.GetCurrentThreadId()
        if not U.AttachThreadInput(mio, suo, True):
            return
        giu, su = (ctypes.c_ubyte * 256)(), (ctypes.c_ubyte * 256)()
        giu[0x11] = giu[0xA2] = 0x80
        try:
            U.SetKeyboardState(giu)
            U.PostMessageW(self.h, 0x100, 0x43, 0x002E0001)
            U.PostMessageW(self.h, 0x101, 0x43, 0xC02E0001)
            time.sleep(0.12)
        finally:
            U.SetKeyboardState(su)
            U.AttachThreadInput(mio, suo, False)

    def prendi(self, per, casa):
        """Il testo scelto col mouse dall'utente, come un copia e incolla."""
        def ora():
            s = None
            d = self.tubo.scelto() if self.viva() and self.tubo is not None else None
            if d is not None:
                self.notizie.put((per, d))
                return
            if self.viva():
                prima, n = _testo_appunti(), U.GetClipboardSequenceNumber()

                def arriva(giri):
                    for _ in range(giri):
                        if U.GetClipboardSequenceNumber() != n:
                            time.sleep(0.04)
                            return _testo_appunti()
                        time.sleep(0.02)
                    return None
                self._copia_da_dietro()
                s = arriva(20)
                if s is None:
                    U.SetForegroundWindow(self.h)
                    for _ in range(20):
                        if U.GetForegroundWindow() == self.h:
                            break
                        time.sleep(0.02)
                    time.sleep(0.06)
                    if U.GetForegroundWindow() == self.h:
                        _ctrl_c()
                        s = arriva(30)
                    U.SetForegroundWindow(casa)
                if s is not None and prima is not None:
                    _rimetti_appunti(prima)
            self.notizie.put((per, dict(testo=s or '', autore='', chat='')))
        self.fai(ora)

    def chiudi(self):
        self.esce = True
        if self.viva():
            U.PostMessageW(self.h, 0x10, None, None)
        self.sveglia.set()


# ------------------------------------------------------------------ dal messaggio ai campi della scaletta
_RX_CHI = re.compile(r'^\s*\[[^\]\n]{4,40}\]\s*([^:\n]{1,60}):\s*', re.M)


def _leggi(s):
    """(chi scrive, testo) di quello che si e' scelto; chi scrive c'e' solo se WhatsApp lo mette nella copia."""
    m = _RX_CHI.search(s or '')
    chi = m.group(1).strip() if m else ''
    t = _RX_CHI.sub('', s or '')
    righe = [r.strip() for r in t.splitlines() if r.strip()]
    righe = [r for r in righe if not re.match(r'^\d{1,2}[:.]\d{2}$', r)]
    return chi, ' '.join(righe)[:160]


def _da_cercare(t):
    m = re.search(r'https?://\S+', t)
    if m:
        return m.group(0).rstrip('.,;)')
    t = ''.join(c if c.isalnum() or c in "'’& " else ' ' for c in t).replace('’', "'")
    p = [x for x in t.split() if x.strip("'&")]
    corte = [x for x in p if x.lower() not in ('di', 'by', 'dei', 'degli')]
    return ' '.join(corte or p)[:80]


def _nome(t):
    t = ''.join(c if c.isalnum() or c in "'’.& -" else ' ' for c in t)
    return ' '.join(t.split())[:40].upper()


def _misure():
    try:
        from moduli.database import Database
        d = json.loads(Database.get_config('whatsapp_misure_381', '') or '{}')
        return {k: float(d[k]) for k in ('sx', 'dx', 'alto') if d.get(k) is not None}
    except Exception:
        return {}


def _salva_misure(m):
    try:
        from moduli.database import Database
        Database.set_config('whatsapp_misure_381', json.dumps({k: round(v, 5) for k, v in m.items() if v is not None}))
    except Exception as e:
        print('[381] misure: %s' % e)


def _ha_lettere(s):
    return any(c.isalpha() for c in s)


class _Pannello(object):
    """Sta dove stanno le Richieste remote: sopra la scaletta, sotto la barra dei tasti."""

    def __init__(self, lib, edge=None):
        import tkinter as tk
        from moduli.ui_scale import S, F
        self.lib, self.S, self.su, self.giro = lib, S, False, None
        self.root = lib.parent.winfo_toplevel()
        self.edge = edge or _Edge()
        self.mis, self.tira = _misure(), None
        self.root.bind('<Destroy>', lambda e: e.widget is self.root and self.edge.chiudi(), add='+')
        hc = self._contrasto()
        fondo, testo, self.giallo = ('#0c0f3c', '#ffffff', '#ffd21f') if hc is None else (hc.get('window_bg', '#000000'), hc.get('window_text', '#ffffff'), hc.get('button_text', '#ffff00'))
        self.grigio = '#a9b4dc' if hc is None else testo
        self.fr = fr = tk.Frame(lib.parent, bg=fondo, highlightthickness=1, highlightbackground=_V if hc is None else testo)
        testa = self.testa = tk.Frame(fr, bg=fondo, cursor='arrow')
        testa.pack(fill='x', padx=S(9), pady=(S(8), S(5)))
        tk.Label(testa, text='WhatsApp', bg=fondo, fg=_V if hc is None else testo, font=F('Segoe UI', 13, 'bold')).pack(side='left')

        def tasto(s, c, f, **k):
            c, t = (c, '#ffffff') if hc is None else (hc.get('button_face', '#000000'), hc.get('button_text', '#ffff00'))
            b = tk.Button(testa, text=s, bg=c, fg=t, activebackground=c, activeforeground=t, relief='flat' if hc is None else 'solid', bd=0 if hc is None else 1,
                          cursor='hand2', takefocus=0, font=F('Segoe UI', 11, 'bold'), command=f, padx=S(12), pady=S(2), **k)
            b.pack(side='right', padx=(S(6), 0))
            return b
        tasto('✕', '#dc3545', self.nascondi)
        tasto(_t('Cerca in KaraDom', 'Search in KaraDom'), '#1f8f4d', lambda: self.prendi('brano'))
        tasto(_t('È il cantante', 'Is the singer'), '#1f5fc0', lambda: self.prendi('cantante'))
        self.avviso = tk.Label(testa, text='', bg=fondo, fg=self.grigio, font=F('Segoe UI', 11), anchor='w')
        self.avviso.pack(side='left', fill='x', expand=True, padx=S(12))
        self.corpo = tk.Frame(fr, bg=fondo, cursor='arrow')
        self.corpo.pack(fill='both', expand=True, padx=S(8), pady=(0, S(8)))
        for ev, fa in (('<Motion>', self._sul_bordo), ('<ButtonPress-1>', self._prendi_bordo), ('<B1-Motion>', self._tira_bordo),
                       ('<ButtonRelease-1>', self._lascia_bordo), ('<Double-Button-1>', self._intera)):
            fr.bind(ev, fa)
        self.attesa = tk.Label(self.corpo, text='', bg=fondo, fg=testo, font=F('Segoe UI', 14))
        self.attesa.place(relx=.5, rely=.5, anchor='center')

    @staticmethod
    def _contrasto():
        try:
            from moduli.theme import Theme
            t = Theme.get()
            return dict(t._sys_colors) if t.high_contrast else None
        except Exception:
            return None

    def di(self, s, forte=False):
        self.avviso.config(text=s, fg=self.giallo if forte else self.grigio)

    def invito(self):
        self.di(_t('Clicca il nome in cima alla chat = cantante.  Scegli il testo e premi «Cerca in KaraDom»', 'Click the name at the top of the chat = singer.  Select the text and press “Search in KaraDom”'))

    # ---- dove sta
    def _tutto(self):
        p = self.lib.parent
        ry = p.winfo_rooty()
        testa = self.lib.header_top
        x = testa.master.winfo_rootx() - p.winfo_rootx()
        dx = min(x, 16)
        sotto = testa.winfo_rooty() - ry
        bar = getattr(getattr(getattr(self.lib, 'system', None), 'monitor', None), 'info_bar', None)
        sopra = bar.winfo_rooty() - ry + bar.winfo_height() if bar is not None and bar.winfo_ismapped() else 0
        return x - dx, max(0, sopra), testa.master.winfo_width() + dx, sotto - max(0, sopra)

    def posto(self):
        """Le misure scelte dall'utente, in proporzione alla finestra; il lato mai toccato va da solo fino in fondo."""
        x, y, w, h = self._tutto()
        W_, H_, m = self.fr.master.winfo_width(), self.fr.master.winfo_height(), self.mis
        a = int(round(m['sx'] * W_)) if m.get('sx') is not None else x
        b = int(round(m['dx'] * W_)) if m.get('dx') is not None else x + w
        a, b = max(0, a), min(W_, b)
        largo = min(self._stretta(), W_)
        if b - a < largo:
            b = min(W_, a + largo)
            a = b - largo
        if m.get('alto') is not None:
            n = min(h, max(self.S(180), int(round(m['alto'] * H_))))
            y, h = y + h - n, n
        return a, y, b - a, h

    def _stretta(self):
        fissi = [q for q in self.testa.winfo_children() if q is not self.avviso]
        return max(self.S(520), sum(q.winfo_reqwidth() + self.S(6) for q in fissi) + self.S(30))

    # ---- i bordi si tirano col mouse
    def _lati(self, e):
        w, h, v, g = self.fr.winfo_width(), self.fr.winfo_height(), self.S(9), self.S(24)
        if not (e.x < v or e.x >= w - v or e.y < v or e.y >= h - v):
            return ''
        return ('n' if e.y < g and (e.y < v or e.x < g or e.x >= w - g) else 's' if e.y >= h - g and (e.y >= h - v or e.x < g or e.x >= w - g) else '') + \
               ('o' if e.x < g and (e.x < v or e.y < g or e.y >= h - g) else 'e' if e.x >= w - g and (e.x >= w - v or e.y < g or e.y >= h - g) else '')

    def _sul_bordo(self, e):
        if self.tira is None:
            c = {'n': 'sb_v_double_arrow', 's': 'sb_v_double_arrow', 'o': 'sb_h_double_arrow', 'e': 'sb_h_double_arrow',
                 'no': 'size_nw_se', 'se': 'size_nw_se', 'ne': 'size_ne_sw', 'so': 'size_ne_sw'}.get(self._lati(e), '')
            if str(self.fr.cget('cursor')) != c:
                self.fr.config(cursor=c)

    def _prendi_bordo(self, e):
        l = self._lati(e)
        if l:
            self.tira = (l, e.x_root, e.y_root, self.posto(), dict(self.mis))
            if 's' in l:
                self.lib.start_resize(e)

    def _tira_bordo(self, e):
        if self.tira is None:
            return
        l, x0, y0, (x, y, w, h), _ = self.tira
        W_, H_, largo = self.fr.master.winfo_width(), self.fr.master.winfo_height(), self._stretta()
        if 'o' in l:
            self.mis['sx'] = max(0, min(x + w - largo, x + e.x_root - x0)) / float(W_)
        if 'e' in l:
            self.mis['dx'] = min(W_, max(x + largo, x + w + e.x_root - x0)) / float(W_)
        if 'n' in l:
            tutto = self._tutto()[3]
            n = h - (e.y_root - y0)
            self.mis['alto'] = None if n >= tutto - 3 else max(self.S(180), n) / float(H_)
        if 's' in l:                                   # sotto c'e' la scaletta: si sposta il confine fra le due
            self.lib.do_resize(e)
        self._sistema()

    def _lascia_bordo(self, e):
        if self.tira is None:
            return
        l, x0, y0, (x, y, w, h), prima = self.tira
        mosso = abs(e.x_root - x0) + abs(e.y_root - y0) > 2
        if 's' in l:
            if mosso:
                self.lib.end_resize(e)
                self.root.update_idletasks()
                if self.mis.get('alto') is not None and 'n' not in l:      # il bordo di sopra resta dov'era
                    _, b, _, a = self._tutto()
                    n = b + a - y
                    self.mis['alto'] = None if n >= a - 3 else max(self.S(180), n) / float(self.fr.master.winfo_height())
            else:
                self.lib._force_end_resize()
        self.tira = None
        if mosso:
            _salva_misure(self.mis)
        else:
            self.mis = prima
        self._sistema()

    def _intera(self, e):
        """Doppio click sul bordo: di nuovo tutto lo spazio."""
        if self._lati(e):
            self.mis, self.tira = {}, None
            self.lib._force_end_resize()
            _salva_misure(self.mis)
            self._sistema()

    def mostra(self):
        lib = self.lib
        if not getattr(lib, 'slider_visible', False):
            lib.toggle_slider()
        if getattr(lib, '_rr_visible', False):
            lib._rr_frame.place_forget()
            lib._rr_visible = False
        self.su, self.brano = True, self._brano()
        if self.edge.viva():
            self.invito()
        else:
            self.di('')
            self.attesa.config(text=_t('Apro WhatsApp…', 'Opening WhatsApp…'))
        if self.giro is None:
            self._giro()

    def nascondi(self):
        self.su = False
        self.edge.dove(None)
        self.fr.place_forget()

    def _brano(self):
        s = getattr(self.root, '_karadom_system', None)
        return getattr(s, 'current_file', None) if getattr(s, 'is_playing', False) else None

    def _partito(self):
        prima, self.brano = self.brano, self._brano()
        return self.brano is not None and self.brano != prima

    def premi(self):
        self.nascondi() if self.su else self.mostra()

    def _giro(self):
        self.giro = None
        try:
            while not self.edge.notizie.empty():
                self._notizia(*self.edge.notizie.get_nowait())
            if self.su and (not getattr(self.lib, 'slider_visible', False) or getattr(self.lib, '_rr_visible', False) or self._partito()):
                self.nascondi()
            if not self.su:
                return
            self._sistema()
        except Exception as e:
            print('[381] %s' % e)
        self.giro = self.root.after(60, self._giro)

    def _sistema(self):
        x, y, w, h = self.posto()
        if w < 300 or h < self.S(120):
            self.edge.dove(None)
            if h < self.S(120) and self.fr.winfo_manager():
                self.fr.place_forget()
            return
        d = (x, y, w, h)
        if getattr(self, 'ora', None) != d or not self.fr.winfo_manager():
            self.ora = d
            self.fr.place(x=x, y=y, width=w, height=h)
            self.fr.lift()
            self.root.update_idletasks()
        c = self.corpo
        casa = U.GetAncestor(int(self.root.winfo_id()), 2)
        if self.attesa.cget('text') == '!' or getattr(self, 'fermo', False) or U.IsIconic(casa) or not c.winfo_viewable() or self._coperto():
            self.edge.dove(None)
            return
        self.edge.dove((c.winfo_rootx(), c.winfo_rooty(), c.winfo_width(), c.winfo_height(), casa))

    def _coperto(self):
        """Un altro pannello di KaraDom aperto sopra al nostro: WhatsApp si fa da parte."""
        c, r = self.corpo, self.fr.master
        rh, mio = int(r.winfo_id()), int(self.fr.winfo_id())
        x, y, w, h = c.winfo_rootx(), c.winfo_rooty(), c.winfo_width(), c.winfo_height()
        for px, py in ((.5, .5), (.04, .06), (.96, .06), (.04, .94), (.96, .94), (.5, .06), (.5, .94)):
            p = W.POINT(int(x + w * px), int(y + h * py))
            U.ScreenToClient(rh, ctypes.byref(p))
            q = U.ChildWindowFromPointEx(rh, p, 1)
            if q and q != rh and q != mio:
                return True
        return False

    # ---- quello che arriva da Edge
    def prendi(self, per):
        if not self.edge.viva():
            return
        self.edge.prendi(per, U.GetAncestor(int(self.root.winfo_id()), 2))

    def _notizia(self, cosa, v):
        if cosa == 'pronta':
            self.attesa.config(text='')
            self.invito()
        elif cosa == 'errore':
            self.fermo = True
            self.attesa.config(text=v)
            self.root.after(4000, self._riprova)
        elif cosa == 'chiusa':
            self.nascondi()
        elif cosa == 'nome':
            self._cantante(v)
        else:
            chi, testo = _leggi(v['testo'])
            if cosa == 'cantante':
                self._cantante(testo if testo.strip() else v['autore'] or v['chat'])
            elif not testo.strip():
                self.di(_t('Prima scegli col mouse il testo del messaggio', 'First select the message text with the mouse'), True)
            else:
                s = _da_cercare(testo)
                chi = _nome(chi or v['autore'] or v['chat'])
                if _ha_lettere(chi) and self._vuoto('entry_cantante'):
                    self._campo('entry_cantante', chi)
                self._campo('entry_filtro', s)
                self.lib._debounce_suggerimenti()
                self.di(_t('Cerco: %s  —  scegli il brano qui sotto e premi Aggiungi', 'Searching: %s  —  choose the song below and press Add') % s)
                self.lib.entry_filtro.focus_set()
                print('[381] cerca dal messaggio (%d lettere)' % len(s))

    def _cantante(self, chi):
        chi = _nome(chi or '')
        if not chi:
            self.di(_t('Prima apri la chat di chi vuole cantare', 'First open the chat of the singer'), True)
        elif not _ha_lettere(chi):
            self.di(_t('Questo contatto ha solo il numero: scrivi tu il nome in Cant', 'This contact only has a number: type the singer name'), True)
        else:
            self._campo('entry_cantante', chi)
            self.di(_t('Cantante: ', 'Singer: ') + chi)
            print('[381] cantante preso (%d lettere)' % len(chi))

    def _riprova(self):
        self.fermo = False
        self.nascondi()

    def _vuoto(self, n):
        e = getattr(self.lib, n)
        return not e.get().strip() or str(e.cget('fg')) in ('gray', 'grey', '#808080') or e.get().strip().lower() in ('inserisci il cantante', 'enter the singer')

    def _campo(self, n, s):
        e = getattr(self.lib, n)
        e.delete(0, 'end')
        e.insert(0, s)
        e.config(fg='white')


# ------------------------------------------------------------------ il bottone accanto a quello del brano successivo
def _premi(r):
    lib = getattr(getattr(r, '_karadom_system', None), 'libreria', None)
    if lib is None:
        return
    p = lib.__dict__.get('_wa381')
    if p is None:
        p = lib._wa381 = _Pannello(lib)
    p.premi()


def _bottone(g):
    """Un tondo in piu' nella fila dei comandi disegnata dalla 353."""
    C = g['_Centro']
    g['_GLIFI']['whatsapp-logo'] = _GLIFO

    def prima(nome):
        k = '_o381_' + nome
        if k not in C.__dict__:
            setattr(C, k, C.__dict__[nome])
        return C.__dict__[k]
    fisso, premi, frase, tasto = prima('_fisso'), prima('premi'), prima('_frase'), prima('_tasto_img')

    def _tasto_img(self, d, glifo, forte, stato):
        if glifo != 'whatsapp-logo' or self.hc is not None:
            return tasto(self, d, glifo, forte, stato)

        def fa():
            im = g['_palla'](d, stato, self.barra, self.hc, forte)
            s = self._segno(glifo, int(round(d * .56)), '#7cf2a8' if stato else _V)
            im.paste(s, ((d - s.width) // 2, (d - s.height) // 2), s)
            return im
        return self._img((d, glifo, forte, stato), fa)

    def _fisso(self):
        fisso(self)
        u = self.u
        X, D, y = self.S + u(480), u(38), u(77)
        i = self.cv.create_image(X, y, image=self._tasto_img(D, 'whatsapp-logo', False, 0))
        self.zone.append(dict(nome='whatsapp', box=(X - D // 2, y - D // 2, X + D // 2, y + D // 2), i=i, d=D, glifo='whatsapp-logo', forte=False))
    C._tasto_img, C._fisso = _tasto_img, _fisso
    C.premi = lambda self, nome: _premi(self.root) if nome == 'whatsapp' else premi(self, nome)
    C._frase = lambda self, nome: 'WhatsApp' if nome == 'whatsapp' else frase(self, nome)


def _cambia_pannello():
    """Pannello gia' aperto con la versione di prima: si rifa' tenendo la stessa finestra di WhatsApp."""
    import tkinter as tk
    r = getattr(tk, '_default_root', None)
    lib = getattr(getattr(r, '_karadom_system', None), 'libreria', None)
    v = lib.__dict__.pop('_wa381', None) if lib is not None else None
    if v is None:
        return
    su, v.su = v.su, False
    if v.giro is not None:
        v.root.after_cancel(v.giro)
        v.giro = None
    v.fr.destroy()
    tieni = hasattr(v.edge, 'barra_sotto')                    # quello di prima non sa leggere i nomi: si riapre
    if not tieni:
        v.edge.chiudi()
    p = lib._wa381 = _Pannello(lib, v.edge if tieni else None)
    if su:
        p.mostra()


def _rifai(g):
    """KaraDom gia' aperto: la fila si ridisegna col bottone nuovo."""
    import tkinter as tk
    r = getattr(tk, '_default_root', None)
    for w in list(g['_figli'](r)) if r is not None else ():
        c = getattr(w, '_g353_centro', None)
        if c is not None and c.vivo:
            c.ver = None
            g['_centro'](c.sca)


def apply():
    if _spenta() or sys.platform != 'win32' or not _versione_5312():
        return False
    import moduli.glow_button as gb
    g = getattr(gb.GlowButton._draw, '__globals__', {})
    if '_Centro' not in g:
        return False
    if getattr(g['_Centro'], '_ver381', None) == _VER:
        return True
    _bottone(g)
    g['_Centro']._ver381 = _VER
    _cambia_pannello()
    _rifai(g)
    print('[381] whatsapp')
    return True


def revert():
    pass


_GLIFO = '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'

try:
    apply()
except Exception as _e:
    print('patch 381: %s' % _e)
