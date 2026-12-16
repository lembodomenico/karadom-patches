# 381 - whatsapp

A_CALDO = True
_VER = 9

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
K = ctypes.WinDLL('kernel32', use_last_error=True)
U.GetGUIThreadInfo.argtypes = (W.DWORD, _P)
U.IsChild.argtypes = (_P, _P)
U.MsgWaitForMultipleObjectsEx.argtypes = (W.DWORD, _P, W.DWORD, W.DWORD, W.DWORD)
U.PeekMessageW.argtypes = (_P, _P, W.UINT, W.UINT, W.UINT)
U.TranslateMessage.argtypes = U.DispatchMessageW.argtypes = (_P,)
U.DispatchMessageW.restype = ctypes.c_ssize_t


# quello che si legge dalla pagina, solo quando l'utente preme un tasto o clicca il nome della chat
_JS_NOME = """const nomeEl=()=>{const h=document.querySelector('#main header');if(!h)return null;let m=null,v=-1;
for(const s of h.querySelectorAll('span[dir],span[title],h1,h2')){const r=s.getBoundingClientRect();if(!s.textContent.trim()||r.width<4||r.height<4||s.closest('button'))continue;
const p=parseFloat(getComputedStyle(s).fontSize)*1000-r.top;if(p>v){v=p;m=s}}return m};const nome=()=>{const e=nomeEl();return e?e.textContent.trim():''};"""
_JS_CLICK = "(()=>{" + _JS_NOME + """let giu=null;const sul=e=>{const n=nomeEl();if(!n||e.button)return false;const r=n.getBoundingClientRect();
return e.clientX>=r.left-2&&e.clientX<=r.right+2&&e.clientY>=r.top-3&&e.clientY<=r.bottom+3};
for(const t of ['pointerdown','mousedown','pointerup','mouseup','click'])window.addEventListener(t,e=>{if(!e.isTrusted||!sul(e))return;
e.stopImmediatePropagation();e.preventDefault();if(t==='click')chrome.webview.postMessage('karadom381:'+nome())},true)})()"""
_JS_SCELTO = "(()=>{" + _JS_NOME + """const s=getSelection();let a='';if(s.rangeCount&&!s.isCollapsed){let n=s.getRangeAt(0).startContainer;n=n.nodeType===1?n:n.parentElement;
const r=n&&(n.closest('[data-pre-plain-text]')||(n.closest('.message-in')||n).querySelector('[data-pre-plain-text]'));
if(r&&!r.closest('.message-out')){const m=/\\]\\s*([^]*?):\\s*$/.exec(r.getAttribute('data-pre-plain-text')||'');if(m)a=m[1].trim()}}
return JSON.stringify({testo:s.toString(),autore:a,chat:nome()})})()"""


# ------------------------------------------------------------------ il browser dentro a KaraDom (WebView2, gia' in Windows)
_CHIAMA = ctypes.WINFUNCTYPE(ctypes.c_long, _P, _P, _P)
_QI = ctypes.WINFUNCTYPE(ctypes.c_long, _P, _P, ctypes.POINTER(_P))
_CONTA = ctypes.WINFUNCTYPE(ctypes.c_ulong, _P)
_IUNKNOWN = bytes.fromhex('0000000000000000c000000000000046')


class _Risposta(object):
    """Un oggetto COM con la sola Invoke(a, b): tutte le risposte di WebView2 sono cosi'."""

    def __init__(self, fa):
        def qi(me, iid, r):
            if ctypes.string_at(iid, 16) == _IUNKNOWN:
                r[0] = me
                return 0
            r[0] = None
            return -2147467262

        def invoke(me, a, b):
            try:
                fa(a, b)
            except Exception as e:
                print('[381] web: %s' % e)
            return 0
        self.tieni = (_QI(qi), _CONTA(lambda me: 2), _CONTA(lambda me: 1), _CHIAMA(invoke))
        self.tavola = (_P * 4)(*[ctypes.cast(f, _P) for f in self.tieni])
        self.ogg = (_P * 1)(ctypes.addressof(self.tavola))
        self.p = ctypes.addressof(self.ogg)


def _com(o, n, *a):
    """Chiama il metodo numero n di un oggetto COM."""
    tipi, vero = [], []
    for v in a:
        if isinstance(v, str):
            tipi.append(ctypes.c_wchar_p)
        elif isinstance(v, W.RECT):
            tipi.append(W.RECT)
        elif isinstance(v, bool):
            tipi.append(ctypes.c_int)
        else:
            tipi.append(_P)
        vero.append(v)
    f = ctypes.cast(ctypes.cast(o, ctypes.POINTER(_P))[0], ctypes.POINTER(_P))[n]
    r = ctypes.WINFUNCTYPE(ctypes.c_long, _P, *tipi)(f)(o, *vero)
    if r < 0:
        raise OSError('WebView2 %d: %08x' % (n, r & 0xffffffff))


def _testo_com(o, n):
    s = _P()
    _com(o, n, ctypes.byref(s))
    try:
        return ctypes.wstring_at(s.value) if s.value else ''
    finally:
        ctypes.windll.ole32.CoTaskMemFree(s)


def _cartella():
    return os.path.join(os.environ.get('LOCALAPPDATA') or os.path.expanduser('~'), 'KaraDom', 'whatsapp_web')


def _caricatore():
    import base64
    import hashlib
    import lzma
    f, b = os.path.join(_cartella(), 'WebView2Loader.dll'), None
    if os.path.exists(f):
        with open(f, 'rb') as q:
            b = q.read()
    if b is None or hashlib.sha256(b).hexdigest() != _DLL_SHA:
        os.makedirs(_cartella(), exist_ok=True)
        with open(f, 'wb') as q:
            q.write(lzma.decompress(base64.b85decode(_DLL)))
    return ctypes.WinDLL(f)


class _Web(object):
    """Vive in un filo suo: KaraDom gli dice quanto e' grande il riquadro e lui ci sta dentro."""
    interno = True

    def __init__(self, hwnd):
        self.padre, self.vuole, self.messo = hwnd, None, None
        self.env = self.ctrl = self.web = None
        self.accende = self.esce = self.pronta = False
        self.coda, self.notizie, self.tieni, self.tid = queue.Queue(), queue.Queue(), [], 0
        self.filo = threading.Thread(target=self._gira, name='whatsapp381', daemon=True)
        self.filo.start()

    # ---- dal filo di KaraDom
    def dove(self, v):
        if v != self.vuole:
            self.vuole = v
            self.fai(self._posa)

    def fai(self, f):
        self.coda.put(f)
        if self.tid:
            U.PostThreadMessageW(self.tid, 0x8001, 0, 0)

    def viva(self):
        return self.web is not None and self.pronta

    def chiudi(self):
        self.esce = True
        self.fai(lambda: None)

    def prendi(self, per):
        def chiede():
            if self.web is not None:
                self._script(_JS_SCELTO, lambda v: self.notizie.put((per, json.loads(json.loads(v)))))
        self.fai(chiede)

    # ---- nel filo suo
    def _gira(self):
        ctypes.windll.ole32.CoInitializeEx(None, 2)
        self.tid = K.GetCurrentThreadId()
        m = W.MSG()
        while not self.esce:
            U.MsgWaitForMultipleObjectsEx(0, None, 500, 0x4FF, 4)
            while U.PeekMessageW(ctypes.byref(m), None, 0, 0, 1):
                U.TranslateMessage(ctypes.byref(m))
                U.DispatchMessageW(ctypes.byref(m))
            while not self.coda.empty():
                try:
                    self.coda.get_nowait()()
                except Exception as e:
                    print('[381] web: %s' % e)
        self.tid = 0
        if self.ctrl is not None:
            try:
                _com(self.ctrl, 24)
            except Exception:
                pass
            self.web = self.ctrl = None
            t = time.time()                            # il tempo di salvare e chiudersi bene
            while time.time() - t < 1.0:
                U.MsgWaitForMultipleObjectsEx(0, None, 50, 0x4FF, 4)
                while U.PeekMessageW(ctypes.byref(m), None, 0, 0, 1):
                    U.DispatchMessageW(ctypes.byref(m))

    def _r(self, fa):
        r = _Risposta(fa)
        self.tieni.append(r)
        return r.p

    def _posa(self):
        v = self.vuole
        if self.ctrl is None:
            if v is not None and not self.accende:
                self._accendi()
            return
        vede = v is not None and self.pronta
        if v is not None and self.messo != v:
            _com(self.ctrl, 6, W.RECT(0, 0, v[0], v[1]))
            self.messo = v
        if vede != getattr(self, 'vede', None):
            self.vede = vede
            _com(self.ctrl, 4, vede)

    def _guasto(self, perche):
        print('[381] web non parte: %s' % perche)
        self.accende = False
        self.vuole = None
        self.notizie.put(('errore', _t('Su questo PC manca WebView2 di Microsoft: aggiorna Microsoft Edge e riprova', 'Microsoft WebView2 is missing on this PC: update Microsoft Edge and retry')
                          if '80070002' in str(perche) else _t('WhatsApp non si apre: riprova fra poco', 'WhatsApp does not open: retry later')))

    def _accendi(self):
        self.accende, self.t0 = True, time.time()
        self.pronta, self.messo, self.vede = False, None, None
        try:
            d = _caricatore()
            v = 'WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS'
            prima = os.environ.get(v)
            os.environ[v] = '--mute-audio --disable-features=msWebOOUI,msPdfOOUI'
            f = d.CreateCoreWebView2EnvironmentWithOptions
            f.argtypes, f.restype = (ctypes.c_wchar_p, ctypes.c_wchar_p, _P, _P), ctypes.c_long
            r = f(None, _cartella(), None, self._r(self._env_pronto))
            if prima is None:
                del os.environ[v]
            else:
                os.environ[v] = prima
            if r < 0:
                self._guasto('%08x' % (r & 0xffffffff))
        except Exception as e:
            self._guasto(e)

    def _env_pronto(self, r, env):
        if not env:
            return self._guasto('%08x' % ((r or 0) & 0xffffffff))
        _com(env, 1)
        self.env = env
        _com(env, 3, self.padre, self._r(self._ctrl_pronto))

    def _ctrl_pronto(self, r, c):
        if not c:
            return self._guasto('%08x' % ((r or 0) & 0xffffffff))
        _com(c, 1)
        self.ctrl, w, t = c, _P(), ctypes.c_longlong()
        _com(c, 25, ctypes.byref(w))
        w = self.web = w.value
        g = ctypes.byref(t)
        _com(w, 34, self._r(self._messaggio), g)
        _com(w, 15, self._r(lambda a, b: self._caricata()), g)
        _com(w, 25, self._r(self._caduto), g)
        _com(w, 44, self._r(self._fuori), g)
        _com(w, 27, _JS_CLICK, self._r(lambda a, b: None))
        _com(w, 5, INDIRIZZO)
        self.accende = False
        self._posa()

    def _caricata(self):
        if not self.pronta:
            self.pronta = True
            self.notizie.put(('pronta', None))
            print('[381] whatsapp aperto in %.1f s' % (time.time() - self.t0))
            self._posa()

    def _messaggio(self, a, b):
        s = _testo_com(b, 5)
        if s.startswith('karadom381:'):
            self.notizie.put(('nome', s[11:]))

    def _caduto(self, a, b):
        k = ctypes.c_int(0)
        _com(b, 3, ctypes.byref(k))
        print('[381] web: processo caduto (%d)' % k.value)
        if k.value == 1:
            _com(self.web, 31)
        elif k.value == 0:
            self.web = self.ctrl = self.env = None
            self.vuole = None
            self.notizie.put(('chiusa', None))

    def _fuori(self, a, b):
        """I link dei messaggi si aprono nel browser dell'utente."""
        u = _testo_com(b, 3)
        _com(b, 6, True)
        if re.match(r'https?://', u):
            os.startfile(u)

    def _script(self, js, fa):
        def finito(r, s):
            self.tieni.remove(q)
            fa(ctypes.wstring_at(s) if s else 'null')
        q = _Risposta(finito)
        self.tieni.append(q)
        _com(self.web, 29, js, q.p)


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


class _GUI(ctypes.Structure):
    _fields_ = [('cb', W.DWORD), ('flags', W.DWORD), ('attiva', _P), ('fuoco', _P), ('cattura', _P), ('menu', _P), ('sposta', _P), ('cursore', _P), ('r', W.RECT)]




class _Pannello(object):
    """Sta dove stanno le Richieste remote: sopra la scaletta, sotto la barra dei tasti."""

    def __init__(self, lib):
        import tkinter as tk
        from moduli.ui_scale import S, F
        self.lib, self.S, self.su, self.giro = lib, S, False, None
        self.root = lib.parent.winfo_toplevel()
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
        self.casa = tk.Frame(self.corpo, bg=fondo)
        self.edge = _Web(int(self.casa.winfo_id()))
        self.root.bind_all('<ButtonPress-1>', self._fuoco, add='+')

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
        self._fai_posto()
        self.su, self.brano = True, self._brano()
        if self.edge.viva():
            self.invito()
        else:
            self.di('')
            self.attesa.config(text=_t('Apro WhatsApp…', 'Opening WhatsApp…'))
        if self.giro is None:
            self._giro()

    def _fai_posto(self):
        """Scaletta troppo alta: si abbassa finche' sopra ci sta la maschera."""
        lib = self.lib
        self.root.update_idletasks()
        manca = self.S(340) - self._tutto()[3]
        prima = int(lib.slider_height)
        nuova = max(200, prima - manca)
        if manca > 0 and nuova < prima:
            lib.slider_height = nuova
            lib.slider_frame.place_configure(height=nuova)
            self.root.update_idletasks()
            self.bassa = (prima, nuova)

    def _ridai_posto(self):
        lib, b = self.lib, self.__dict__.pop('bassa', None)
        if b and lib.slider_height == b[1]:            # se l'ha cambiata l'utente resta la sua
            lib.slider_height = b[0]
            if lib.slider_frame.winfo_manager():
                lib.slider_frame.place_configure(height=b[0])
                lib._posiziona_grip_tab()

    def nascondi(self):
        self.su = False
        self._ridai_posto()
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
        if getattr(self, 'fermo', False):
            self.edge.dove(None)
            return
        c = self.corpo
        if self.edge.viva() and not self.casa.winfo_manager():
            self.casa.place(x=0, y=0, relwidth=1, relheight=1)
        elif not self.edge.viva() and self.casa.winfo_manager():
            self.casa.place_forget()
        self.edge.dove((c.winfo_width(), c.winfo_height()))

    def _fuoco(self, e):
        """Click su KaraDom mentre si scriveva in WhatsApp: la tastiera torna a KaraDom."""
        if self.su and self._scrive_li():
            w = e.widget
            self.root.focus_force()
            if hasattr(w, 'winfo_class') and w.winfo_class() in ('Entry', 'Text', 'TEntry', 'Spinbox', 'TCombobox', 'Treeview'):
                w.focus_force()

    def _scrive_li(self):
        g = _GUI(ctypes.sizeof(_GUI))
        return bool(U.GetGUIThreadInfo(0, ctypes.byref(g)) and g.fuoco and U.IsChild(int(self.corpo.winfo_id()), g.fuoco))

    # ---- quello che arriva da WhatsApp
    def prendi(self, per):
        if not self.edge.viva():
            return
        self.edge.prendi(per)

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
                self.lib.entry_filtro.focus_force()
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
    g['_GLIFI']['whatsapp-classico'] = _GLIFO

    def prima(nome):
        k = '_o381_' + nome
        if k not in C.__dict__:
            setattr(C, k, C.__dict__[nome])
        return C.__dict__[k]
    fisso, premi, frase, tasto = prima('_fisso'), prima('premi'), prima('_frase'), prima('_tasto_img')

    def _tasto_img(self, d, glifo, forte, stato):
        if glifo != 'whatsapp-classico' or self.hc is not None:
            return tasto(self, d, glifo, forte, stato)

        def fa():
            """Quella classica: fumetto verde, bordo e cornetta bianchi."""
            import base64
            import io
            from PIL import Image, ImageEnhance
            s = Image.open(io.BytesIO(base64.b64decode(_CLASSICA))).convert('RGBa')
            n = int(round(d * (.92 if stato == 2 else 1)))
            s = s.resize((n, n), Image.LANCZOS).convert('RGBA')
            if stato == 1:
                s = Image.merge('RGBA', ImageEnhance.Brightness(s.convert('RGB')).enhance(1.15).split() + (s.getchannel('A'),))
            im = Image.new('RGB', (d, d), self.barra)
            im.paste(s, ((d - n) // 2, (d - n) // 2), s)
            return im
        return self._img((d, glifo, forte, stato), fa)

    def _fisso(self):
        fisso(self)
        u = self.u
        X, D, y = self.S + u(480), u(38), u(77)
        i = self.cv.create_image(X, y, image=self._tasto_img(D, 'whatsapp-classico', False, 0))
        self.zone.append(dict(nome='whatsapp', box=(X - D // 2, y - D // 2, X + D // 2, y + D // 2), i=i, d=D, glifo='whatsapp-classico', forte=False))
    C._tasto_img, C._fisso = _tasto_img, _fisso
    C.premi = lambda self, nome: _premi(self.root) if nome == 'whatsapp' else premi(self, nome)
    C._frase = lambda self, nome: 'WhatsApp' if nome == 'whatsapp' else frase(self, nome)


def _cambia_pannello():
    """Pannello gia' aperto con la versione di prima: si rifa'."""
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
    v.edge.chiudi()
    if getattr(v.edge, 'interno', False):              # si chiude prima di togliergli la finestra da sotto
        m, t = W.MSG(), time.time()
        while v.edge.filo.is_alive() and time.time() - t < 2.5:
            U.PeekMessageW(ctypes.byref(m), None, 0, 0, 0)      # chiudendosi parla con la finestra di KaraDom: gli si risponde
            v.edge.filo.join(0.02)
    v.fr.destroy()
    p = lib._wa381 = _Pannello(lib)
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


_DLL_SHA = '271b57e3ec03c436a15d80cafeb9fd1618a43793233d8b05c9446f8de0a51be4'
_DLL = '{Wp48S^xk9=GL@E0stWa8~^|S5YJf5;x^~+{#^hjmWy~m2!ahLP^G4+Shorl2xb9QVbs$*aKeJ$lE@+S)#u)AUx{hl6vblXoN6ELR>X^*%|KWN(X~ZUCJ+CD)oM$4N8DJN8OCgKZfB_Xlr;TcJeiXOArfT~4*8b)FYswD?Pif~_qmZf#2;ETfe)xa-sPUtji@bqg^z9Z6_l7qbY***jK>>buTOd}7&S4$BF^3P07DS9EvGJR*aACLSFCUSd|oqYIPD%5ga7?HrEM2P$1_{bB@}Hxy8-<tv4aKt$jX)G{}K1n!(p6X$&<VYCN#t9_GT&n?c@Y~;23EWTAf=#4oNsrxQ?tSqfQM3Ws9Y^{jzE1Q4oUCx&SzXba+Xf=BtLgsV*B?#d-2VxPN3?L4Rw%KrA?IiPvakshJr;v8zWRx(*)qMcDOb(EoPUvPEAZ@>CyOC*|&3JuQO8-#-@sKZOY+`*uFJV%FW5@S54O)9Hj&-wjx1|FrZ8r;rDJyr>v}Arii=sZ{&5!{FrZz3aF0f7A%|M;~dp7>^A@gUkE+I$~K>b~{SUg-dvVPXtIkGKa44IR0ZRe!gON&J_Ae%}R6jyTn??q3t0c=~J3IJ7{pc2if{Isbouv$#k8RaBpvqO<GuihU?5r?AyC3mV0uPMDL?IPK#Jt9f=_pVpVu0Yxc9(+5E-_G&IGD#L;AXyR86lC<YhHh(du~#+s9ujb=(n2<n(5rVphaB1<vq_lo0?!w_{w*bn(E7-Rpawwx<f{HpH|#IR^-Trt1K-4Fj9znW~4K%a*(a28oGY8PWnT@$OsN>yDT#Z-&6bSz#(bBaF*PmuiU+Qb{C5sj8k9x)p#W=iku;~HBpTW=}JXzd@*(LoN=zm7$5b!9%-4oh>9x%EC~Fcz*7s-5Nor2}v+sc_ltpYs!oy`)}K)+c=SU#%)Yd1{W^8F^+R$I4(Mp@=KGvo2moz-P4E#oR%^dpdFe_*L2`HHa|b!^TZyk!p2_Et6n-hVed3VgmG3Odtd1{=RN96{XuqZ!JG^c$JQ6A{Pp|fjyLh=<g2#ec&%DU%B6W5D`?2p7k+2)GA!Y$yI?>N`8-5ZgyN@4da<fT|SrZ{A?w0vIZqqGT0;~4`bK_RNQd0%7KSfy5?(O5Scf?ZbpU~Pw-w2FUe@N79Fn`od6Z_J7ItA`>a;UmH^(5VC9wE#t&0lKUbZjS@PLj`(;P>u$buG>sAY@UV&l-9fnP;;*D3{pIl};PQao>=O6Kd<dr1x<tl!AyUq2<#lgDWgNJ*r;w163V0XNo>ZLT;>l!6?q8C&uH=3?V-jI~f{!MsfPZB<n(qXXEoHF)x<}Iv5_?ft<;`W%a9WKe>w&7Y2_Xk_$5hc@s{lHcyVYQ}h=<mems}b=cUlN$^P_O@uMk531&M(0>9<gj+tDPCCqE4iF<>n0YM(x9ZqWBOE`rzkT<iEgq2OvMyym-2YOfUn#0aVKnQt0pu@bb+b4oh*^L622`i0d^GAz6aA7v!kqIM0-dW4o?yG127`<GG%W%n4-kI+cNs2X#6fCSL4}8cZ+Wp=Q=kXm!<Y(A?<3?}<!R;}f?M>J180lwZ7HSm}!kmvjKJ_^=DIO4BiB=1y_o>g`WdiOU9RQ|>bvow&A!^E_z(EkY|)EJ0+gxL8C!ewxa!y<XQpz$wGNGkdKza3y&>2|f3qk#Kn(RKjOc0OH?_`0O(*Rm`CswDsQ+p<Q&?TS^p)X5bhK7VWFWKNtxhoy{4Z-Eh81TrmE6hX!IOL3DGxq-I!C9s-r1vg>FCx=qdpxcg>=EDwCbOKNknt5Mw9EB{)nT2T8Y{&6)aDrKU!GiNZ+Qp7{oBDP-cG<HIL`KIm7RCrM9DSRaDZ5gNjNB)I~X@v~Wou=PoY9U`;zo^!XD`TAEc0bMssb$YhiFgU)iTZ5>Ld|lLj$sC{?0R;De4jL}z3cvcLL0l6|0<VXKj2lqz7)XNoCL{ONjJie1c$Aq9MEwHB+w(u2%x8x6~Zoe4|V76^;|ELEp2(~w=Gr-5Hh9(f@pDVo{8syBD<?3TX@tSta_W(@ftGj$PDk%Z3cFi`pFFfbPDA5<kVTl%@SAg@#5e+$-SpNV^KF`det(GwPpXd&EZ*C6r2LWsPW%w(vH<6<hn^tCN`u}Vno>0wsBWFt>%zTuS@HW1=I%?g6SSZ^Y-6rn6eN0*tOzO`EM9LNsT~@KuLg_B`X=CuJ%87!Dsv)6*JYgE#tZp9a$28?h`<V3K`v#x^y4-S>qL|ibri@w&JExnh+~r8;byL=N|gFbMR;JBkn5!kAAjw#_+|DoV=~P(a8G_z(W}Vr0=+<Vn=Oc2%f-^mk#S7{a?RPTkAbRG<42}I!<tF9ma!<k>9hR-$gJ(#~f>8i5~EIsgOpl3~E_$S-UR3Kd~fV>zHO1X~WV8&$tC_wC_E5n+p#~TRwgk##Zfy4XBF?W4GccU8dXZoe6VTm{pJjIoczdh&10j2u`hQt80%RujNllW6gV<WeIS9>)>CX5SrR_83q5j64O3mP#iRm2+F=XL6bxTTIWF;xyeVrc*e4U0P~MBz!#v0ld+vru<8*cwe{s=5n+HMqHm_b0Dzy(#~q3lAU~*k=0s7xXsJ#eL|(SV_r<L7`i5nQsa5?RGd1ow2B<OsxIY<e;9`l+M~f)+k+Y!iA|BulGp3!-m*Y%#5&>2SV<y(Ed_p5IR2@MPpiWv=s77_|V<I#mv96YIY~EziJJA-{(gq#VCFwFR4N~Feswa+IK&F=@LQ<Se=YSt_Ekg)a8dr9EggU-09QhM>k-rIvH7}*)A^E4V1f}(KsYNcAviv_b`4KtfbH}_Z>C9U($g&oaAyZ!Cn{ul58z4rUclC+B<kH-K=ddQj2gwtTmTBCqa5&ZvnnO(m;lC!<_9|=JqV!^YeXnq>I<u+sz751r)}j8;_=+G0MF_G`jv#(OJhI1Q20cu6y$iM8y^jVSJ*8?1gi6q{<5EF%C1ycm8L0c`ICiV$>~KE9(3A5lOLvR(=VAvON23|Q{#k!VA<spfmodF56*^H$03;tQFb-S|98b4XVPbZldv-QX(e=mA&5ZMB!VsWZeEMn#m&c2Y;28+#XH;@+OS9MY;0BvylSDCXE~YHz)@gyXCZ9^2yBw_?@!KB*zmrA(Q6WOR+%itqS^OX*#APfvQt!LG<uW-Yyo~Hf-!2uh(a=F+%bhG&?FV2M8KT=HU=BXBvYrmO3Hc!L8>gw0NpD|+5~m&%^7SHZq9Y%F;t;B3=j}r59yU`2-RSSDM!hMUZP7M_9@)ou0L+%ITtp8#MDiu#swN5I>cCt8^de8NtQ%723CEO^gQP1*UL2$7sxaTuZr3m{Fc01=KK1?8u>iAf8UPW}sd({;3odr{nta0UTn~Ejdks)c_T3!&T_RWtP~7e>=IqSesO^fD0!iU<>qjbrryaelokDg~H<Bg-pXw|o2z@g?wB4_BPcn{a?@{E5CEd026HySW!q$v)FKbJ;vt=HyHKa4yZ|-WIb#*9^A)2(uYr}L;@-lis3O98aQA@v@>9Ybywd=c6kI)$+_&Y;#6Ru2IOOfyRp#xjFJ3@W3IW-P?@S#?&M*Jr-tu5_sdW}V_I!|Uw^+lkz4phvOB6c$P;c}|?;phU94*OyKG;d+NZQL%Gvsapn=|<ASMDa=S=~YmsN%7n34I%EJ<DY5sil@Ic^})+oBELWlsEf<DVu$*hoctDJKL$i2y^UB^1U|Tfvw2n(q?pP(dPA>W4XD~_6Ly%2fJUH>O#pNbY5kK{M19nsQ38*xKmWka^Rl(~G_Rud8MmRpMj+n~@5AMoM&>vwg1&GxzPWcJgkk#h0lI@n3_S9A!4F&}JUtsA@`3Nhp5DF>R%DYz>?q_Mws>1iSq$lOmY~~n%VLCH6PlIR8RlvyGEZj!d>CSmk0u1TDWMYVQWI%`owib^4h`dF(n=A?(BkG2m>61}ih)a4=G+vF73x{~78brZAQQBFfFsjuLw9`<ua-%>5ZV-6+b|MVn)T{S9%+=2o>*l!{jvJ3WVXmg%1>!S1WG(t8(25Q_&jJa<X&UAQDTN7d3EX$um_&LhL7m(KH>NVQMg2?eYT#BTsaHv=>aspF*0<dueWY=EkG<0hSIgQZB>;<@#e*#eoR}vME&$IUWq=<>pK%s&0&FfvGI2wult;An~!7~cN2Sp(tdj{Ty$gV?0-SBi9bFTHxTKlistYXLJV#jk$OM1Lw}0(vBHjs?dU3kAVo*zC>7P87<&RN#$+psbMD9mM%K8kEP7F8!~^CTOmtI%Q~3i$M|$wXc>y2a$!$uiiiO&fus43#?ea2kUs8$>yGs!E9X_=RM4<>DUEBkn&+hQzMTpVjq6JYAV+A7vi0woN0#I5|xv>VveAbJC8mv)hZZ=x?fgD%%JeX`_YvOnXi))zM`NN#H)`kEnw>F|2rjj=eBJysg$GT$R*GVYq_u+0{;pt}O9?i%z`&AZV>!$%77PW_FokDVMfCkxb0{L+7O(l<NvBe|iJgnfeh?{-?uvdEX%~g0R7S{zry-5j~v>ZSVf?RVcpY(sd!6V<Tgt~qNbdi2Ib2#JVe7f^1sB-(>I{aXvtG%-kqwhff&N?jp#6O%2J?ZDe=F0dI?xo8Kg7$+5rlU|YxhCe5Y=B~menD;fWNqC-mPw>XWuNhzD5YF`M|14^z+lEiv1!EOL}Iy(0goG$Sn;MJ+)bX}yr=}}O#j$d5&Zo#2@JSh!Zzta=qC;|h-^Xa&1VLBXOaUuACQ|Q<LMrrW-z2ZmIOD+C@%cAB&nAn{`lKtCq6Q@a901#N&iuvpM>}!PlH{Q4+CthHB;G(lY&r-YNN#^rW1Ey>h-BeA9F;Zbx`!f!A@ii=7h=rPXsc-tCy@_hv$yLzhh=34?4R;atx?juUfj)RoNFiSc|vPbt#;!I~Bidix*c7M6b5En@S*O09C?9)5i1ph_bI+GYr%2YkiC;W8b%jLm+pU>UqfwZQ)oyJAP-!!QJhU98GQ}Cfz(N2G5|}QY|RLe~mb$Rw{Lh5Xd9?U{sZ36(`1K(@&AfV)?&fnrlB>cz(Qpo-ZR0+4dNnxjma`>u{5EV|1nQ^ffbEMABK6VC?`}8#uE0q8_9t@G9Qe4s&6;P2MqmLJDWIG+y-KT1ydN$9%h0d`j|Ax$SY|TU?@Qltw7up>YM6j-hXLNr|_69T3=a*!Kuv?LXFfLj+<;oBD*2Ep?+eT;<nR0w+S1=C;k@%yoDhwC|`;fT4#+KnH@^YSrTnEI`TamB$G&ZnJ*a?2=L~su_~2B*`6O&w5=xhI)`!^4gHA++)zUvND+b78NqFk8bPNvWgDwF;)0tUb=Z)LPmLMJLHNVCT`g`uu)_GFPQP`W@<H_VW@?3OU*k_?nbzs!Jw9nqvZ&C$#?vbFd!QT#{e!UX(3@&`Sr@dEK^BI-@AU~5pbI-LF+e50iCik8I8$?Sx1CzhwBjY@%4=;x7!(e;Z)~)_9~Y$9e|P2+mmT<Y>WfsTQFqp3(b2~Tm>X;tVm_h;f0LK(9mmM-F)&tNDgN(!T~oR|E(H)zs|#bW=%%V*y3eg5MzY2r!d0S<<TJ99wBsFzOC9PU<O5Qn>z9*m!1skpObUj`o;1s`}u3ycDQ)~pY|Vfzr0i!4y^0wL&`o|d&}T$u`96DoZ@siJ7uwtS87>4^NupLou_v{ZTnd?;+osnfqb@N)>UIN@0682cOAXYVb=fwt7D>_F20P!L$l1Ib*hWmjXV59gkD(~F}zq00E?UVEF4d*S>*E3mGTR;QTFh5c0V!B2JkQwS!&gucq&L^4{P;O(+9~f@3|&u&66-{W;ZcPB+K6cY=@$mK7;lvuq7@8Yl>(x<rY2eKXK}e64^>I(M8q&?E;oMy2t(>l~D9iVBIVz-}{*o2Io23(l!T5ML1x%hwTzJ{`@TqP{Vp<LJ0^CFNIUv8YLkmZc4o+<_CK;*ust`5SaT8omnB?nn^u^LR43;p03Sy8{W3T91{Dy0|LWSWNj;U`TwguZz6`I776H|rfzZBD56uXcvCGF3)b=V7F{u*G`&9+mOXfe`a`cGbK{Vt8Eoo;Y5<ELp`GB-Hab~g5cNbnE&-)8TC3$Qz=u8QO*HgttLw^Ib{~V6Id^k;_&I_nudN#y@41AgE+(cIWXT|<BsSn|0r~q22SP^N7^q`Givbh8n|1%ddk`#O)_gYgJZ+0cc)4~G3kU=GzRK3h#LN7anv(1mD^dFOFE;c2#&pJ993PL-G}~N@z^~CYAJ_HbhjA!2aH7IohFtl^mpSJyW^c0pc+0pr=z)y!vc1DrEkV9gYgZx6BC!%k$19tyE7pS6!#Q>y2t>SA{&TGUlN4rM3S<)x(%d=DXuD9ID-(CaP))`PYBK-nbSi%1;y{@e@7LqO^yj+{+g?@Rp(0z6OmN}4islnACJ@dX?aQE&&Vc1p)08v9fF!kow?ryjB}*NJGNlWlmLbn{jb&sBe;I~5Ok#%#St+3`4_848hK(cg>*iyV-brNBQ%5mdg>$l1QOzXaH4ST4VZt<@UljWM0KJ<khXAGpT+muntAkL&>PsZl6hV}FneAN5T>ar#ow4eT#P2*xo-^tY?!3a&dhC_j+-wV>F$tb#_*pwXf2fM5<nEwlv8r*xJ$lZM6W(AK#=-w2UVJ&3=ad8H@DrV&9@ST>gq|m(zv5@c6)4z7k@HjNnsHN^nZ}OQZ+)ZDkF|eYr&Tg|OduFK$t#SyHN6x*yYiyn*(7^gPRZg_6QhSfTHNw012MHEdmrtE)g<@j`&XtUFM+5u=2CE<h(3jZzWM$mTzx8l%zXT-7}r2kom`$sV>!j%yNnHkx@i|LJ@76j{X9Sx2J8slBu?Z@GpsMM<r1}xC@SixAx%dID7uv~!#Il5uLyn$;vMW?Q-$a7QiYAPdMT^}LrqbS^P2{ITeMyKGo1r)bORvB-EMn?ag>J~^7Ekz)YTh&7{@Pal9rVncaQKzS=5g-tEV=ygWY3HpfLLlf~qrzk`&o(xH@nVxq(c1VYA>OPDj9Ojr5V+ey4{PXp~^Zwt`Z^4@UwgGbT%^Nz7z$HL!ol<7{r~iV{9{P4s<$wO^yh=S@>zl5<2sp7NEhOmROe!EaHOU#qw9uP>?n-<c?V`k#&0g|thM&Oxeuad(6aU>3AQ{eB&BKOBi^0JJ=2!0q=5;IbskiA0M(4)t4d88B~&jfqQBGOiJUVmGrbYsHg6%JZxN#gT*VGNj;-SiDD<WXH6X+80`dM;N{*m~w!&#A#I2trO=K-chI<c~ktxsn$8}K2Ba`AMk(vkz-#}9O}SHYNSjUcjAbdS(}f2)>-DNxmDpQmEv>s#?*fme0eWvBYpSmet`Gf=qoQgWWJ-<@7;uENiY4g4UvuPVl*v4p!BGSqwju5C6?IJ^#1$H*3GQ3Q<nsHE0FsRj)j;XN|Y<h?{O=_+vR_u&(ag|>jhV=3l&eMXAno1gw}2>)@o#icJJRir6H^Yc73@RsEa%qW%E_oVjMasAys;YYiN0_@swH+0(gFyq)5DxPqJK&*o-_xF0nLR4{tob0bQwNS)F>Uep~`WPgWLp>n-pQFYGc=&JQ8Qk!^eo^PtS@^9{NL5V%>Hs0$H71Gnt<p&uLJL!BPGr6T5Wg3%^zuIU*0bk9c`|7xWq^XTzGM@MH4wZgr}&Tc^UP|ib5+yxnJt}DJo4ub*Ps^p^-3?PJ~lk#4n$ikEQo=e&xQNarQ`8D-A3OEJ+hS4kmnS0!AjzRi#n?d<T-TY|%kayC^)@1|bDX;Y^3PiBmZU}b-KiX@LzB5qy0UvOS2YPie_?$9Fu`;$tW{1kyp)HkY=P6TvfLt8P?N3uxNxBV0_sKm|&!L#Z>8I2`yy0Ugrnia!XyuhtYw8F+PJEmuuEkFMc=P>3{I2(2?ra97#ec3;uVokh?#<;ic|I%YMaw&hzSA|l<*;;@-hQ*-9g%0}%>X#!D!-Z5L00Qb{fF58m7Qn><=!@2E!hHx_yG6Ld@{oJW@XkJSqr;{=AWRif7b%lLJ}<O3u6-~w}@J}Mg&&o);<xhP>9Ea1$5=kGqInM8DE^2qMdmIY$iF{Y2(n{?BJU48X17$<Fjg!e_UzsdF$k_hBpa3Dhig#e^@cR!L)WqYXaJYROHhyJx9-nLo-Yd<Kta3F;<nlwmkb4i@_g@-)omUBJ@kuLozoCiK7ZmF$vjMf(!q!VMlT(CzUUI&SVuTvp=yMNPSxnITzZnPt1DRy2SDI_Pb%0jUei|aNbbTBW?VwF<ZWfA4dGZvw#*l?uIQ{u`Y+(i2*kN;to9ijxl)iXyR!KOQ!u?Buqdvs`a+dve0_V@rQFS#%4H<`ehv+Jr)iAUwW+6fcSL{hb%}N0=MH!61Kb1Cub@Luy&54C;3!}FmA>MSI{u^FHi-SKDMLSQwfh=zG3p+>RMz&#9zGG;d|(|%ki{5O1P(D%?OhXWK{Ija<tQj_C?TW8FU2U#bV&f5Lc<4TMpGcG*KTR9m0Tevkv>%dw9|A!|*|3K8Fdr$ug&=HQ-MJoXUlQ^cbh^>PEmK@`dieC#6&m^v|E5te$9@68<)8hHHf`X=UO2IDYn~eH+M(6C#yxh4D=FX^$SG;;vn_5RPh!vu3D(>f&$Fh2{R@x(;sxJuXtjjVHv~T%&Q}F4~_MwLJ@eDWl;X1LiAo3SkNi4*s63h6I1CzcjayPBjVf>fN>(LUwv?y-5%4x9+*xoMurOT~H`<QgmbaJQx`d{A0>(J4$q^UH2$*6^9*E`wgG?=J`QKfcP`TM6NGG>D6OkrLQ?SGK2IV|9-A*zn*$ga5mA~W25Dq;3wWX#%Z}e<-a-?Fln-n`3q{H_mWhnOH}OC+IE6@ZfQW&has5_WZYNWX9|V`ZgF!3GmU(A(fjKK_Q;mNqMv;EQuPXAIp6zw9GrnQYdPk9{UO2w3jXO_w)FpYgz-)h2&(5VTYst5mrd5RoOCVak5y%MF!&1J8NvtmAF%VtR&IDe8aPp+71VD?LC6P!HHH@wF<2VD#Io#hk`7t>cuTX8p={K5GmnHqlzxCJUd8$ym)12uttvD3Io`{vAq=3pc4hyChif|*d=o^nnM`2*ILd29mQ>uSur!DF+y;vmS<Zg3$HCsbJFpsX&Ntwmjd|s)#rzs}NHD`nTuGp8p#YrKYe3PxSS7EFy`Zg4E~{@vZ$AEFP>67PXd9_P#J`bamoL+@=ySekp#;FfTwTc}Tg-KV=qHpb7m?*Wm}NSr97a8F8-aWB)f$@FnJx@lF}EgvdZpTB`Ed4!$7X>Z4L66LVAeDnsgs{D(Url;-Rv^O8ME&zvbE*08FsWJd8)fS9_Rj)9Wuwreq_JYr@+?Y$##x?ZJ*W&L0SoX(*Y$jdChA2<k%<R@14eEmhF8WdQ@Y5MBtHuaoFpYdZn!^N)DW4@q95G&%N5E1sm(iJHu@GO{8Ri{*t^zRK$BfAX+qkyCV=?`g=q%f>z)}en`RIUARQrK*lkvutGk&%}Zmnd<lj@#90dgHyx@TR=3{a{YbEwS}5LUhAG@X!ky=}RPt7cW>~T=SyCvTSZ8QB=FrC(^mYU?O|jF8^I8^LV`abUtu-p4@S!AtP|wSml}A-aybnpRD;owRS2~g}L9E+K_Ir1L!&4;{Oc?4pBYhUkoVCv{lpnN5o&<aCF{o0FfWp0=iHVuZLa{MDq^AlL+hPoVrGfFtGV_)f^4Iwjjb5`T{G@NKe@h}_6LJVynn(qLkp%ej{bGZlsMXX%sp?LgINv{xRw;gtdr@^c&9I9DU+Z|yvF&gdGB8I(TQ>D7K>F?9Hpg~&QdT>`EYY6Ww1HG!r^YX`%+GEQZ$Djb#2M{Gl$ZNU`WS8#pykKDzd`9$mNrmuzK#7?+rjE0v(J*rh>qTMvs!;DD|_hQU-)h0V+odwM6xU?5UFQ}u0nW>0187AL}0u)27ILbR*W*{^MGUfO*}qTmhfPskm2jI*Pfja_c8sy*K@<awXjKFvR5wtwA9RZ<ocgH70Uizre~$1D=E@G)8es8u5Jp^+4*<}cqd%Z+=D=*G#PipUTJNxIc2WgtoU|rcijewA@M540xFh`{uWH!ykRs`qkwp}cx}spP{&nbh_PfW6{l^&g*n-OgjuNpmxu6dR%d^$W{3Efon&qwgN<Sv$=EK}DLf!whS|KP6=GZ$ws2TX>b4Lu;i7|{V%~gX6;Wah@Lv+#>$~Kj9ZE9v|L>J=u!SG@p>HGgMZN9l>qvpteR>Lmk(Z@_$twFcFC6iXk`==XI=?_3v}OKrqBa@AJNiA-yH4Nl%!A#n5)BEW?gpY!-kn$O{uIN9YYcp^0#5+f0WfeLc*-Oifg#+Q{RjV~YRFad5dg8TOU*s~=k~V*E;y?PKNw3P>{b`wX(wymg3p>5qg&@D^Ig%>&B5v;((pX`!54+@(W3r98~d|sF3c`;YL>^A@N`^oH7)@PSu+)Bs|@M0!V(xI58NZ&YwQ$d0*MB%DKOncuHgm8VNfEdhTHM*P#r-50V`0a8cm%6dh4srnaL-VVayNMpameDwnHY+on8sJ@J(oErQoLu*ustm*I$J3+gimQl`_}W2${CN7nXId1h&?I9YzrP>TJT*rGtNzYVcFg#fZ$f$-865M)sNcd4mn??{3rf^y=iWWNtsr-on?h9J-dF#pMRZM?Gv~oB$%Z4cFg8IT;B&mRf@I%-8$Bdnb|=XCR}Mc2_6+zjzUzZ8Rv&$n4#=5(;cC-iTdWas|F^F9ZaS@3yK#81?|?K>#N-)JP5@$m`zxYd{x;h%Y<po4k5yeVPnR(EO;0p|h`5uHeugA~7&+Xq7_s4G#f2G)G|K<^C0pkCY>8n$F+~+Qo#@#JFqs@_=U)u)=b#n%tz&c!FOoU0uq<4{u=!o}8=ZrNGsnKRjT^ATt$_ONzw;0pJ*zp8;D674Gq<Y7gTU{aFg23G*q#2sKpXpF&wIlNxE-E35K+1#tG5;265pEc?H67~}lSlvGKF@vOME>Ij55<DP})j2_uY51p6JQyM8*JmLzK!8BEydo|O}V{5OV4vyHQ$))e7;AK|j42euGx#!dj*`i#ejOS&iy&Z@MA7DRS>j1eMhY?WaY6J_&Yrn9OU>%|Jd#ddr;NK)Uq)8r!nY??vUGk06(o~V)F^klQ2Tb}uSwqeC5`QeY-@R?n-Sx`YIIspGI9xmGr<jdhh0B-hXqgoeH|V$0Z;Nb<E|h=>Jzh4UFQbkN&$0;h19iO9(e~JbHw^Bb`j|}K!bZGlWFbDlGU!}Z8Lqs}lz(j)o~d{hH>n8O9><5<4iy00Zdp_qCniV^tMRb*4%2~h#4A(c#F9p$3`24?oS{w9ajYVRvTYjyy_iJeuU}o&L|3V`$Lig~prfp&dQBWODkl+rD+~~S_|!#$q#?f;0cac~7+~^aH@_mtub}?o0<FbZaxJxJ`0jDk*zptP9C-}Ho||XIXncor0U0H`PBg*PX!<kQ^5rw-!u&*vdI7?B@QsE}L2)D>->yD_F#~zxcU@uEB@MxMq_r?ug{<K#;9_0=ElgIyKI&wh0*#NgR%9Oe6zWurTwUW2yJqvdQF(qx*KRJJCycW?U{YyC(7#(9)2y;ZE&w~{R6(ZKjxL|YbR)Q*=pAR668#+`fE_?cNJDC#Xs9%jH^WqqZ`k>n!4NS^t@;i_3t#N*M?y^>9B$%v{Nf1OSkly7uS){do>&6XluVysAN1h`K~BnbPf60eHxt4?8Y$}kVwE^?9e2(ocTTJ%MkJpGRM$?)LV0w-*#_s-8qJT>$Gvi(aPM!5Y$N6Gn;}1Sx;Lv+j?W>Xl-qxqvIzSDPV^t8mV)dOQwZ7+${|%f<#)XtW<?=j9h@7Q(mkY9hNzOHGMEAa7yz<9h`}O%Q%~FyMa{@a4AN;8r}_SS*?mF&8sv^<zMu$V8&$8^JJgyYkVQ|Er}@;C7>Vbt7#DZb<8<o8vaYuRbHA96BTN}jM^rs`r`2;kb|=lvzS2fEPK}c$)|pFISksSG;oKlHNbXZ1brr2LPh)KGN;dLY7U~2}LjWiwm1m!&=Z627G&(?P{7C^b(5BpL4^L9Q({=z%Mi$=lV(A`|U&<=wB6lGoM(S@YCMRw^l{r<ZJfvzwi}I?_R4V1muxtfp1?a}gbpHj|iWL}vN4m$iMGf3pgyC0s@)ju=%1pjXlOaKs6t4lKurJ4o_r__1OlBE~7y^pG^?zpb`+9*r)JkA+MmHIV-_((z5}4m16!t}e>#+rbWB1yV&1#ecEo3uG7hMjFZ;JomahHy85Y<3nq(9PBdipOZm5EJ<D=GWlyAX3l0idM=yi|M}i!%zlwnCHmn0*e2H1Jwyd$65Aqi~s;D6FI7DM~>%%1nKQidK`N`G{7@*ZyvocOWyd65KvgZK}8{f=mU?#o}W|95TjgY(ee^T2}_}Na^`ELnTOi=TCk*B$8Mfc6O)ig|#&!KFmy6bLe?~T&mbMOIad{AhrBJvi({CU)*|Jn;J5mIs8_6@Zk65FqBC}fRufsPB_Zj>xdf<+@ITOSOoUWA<hE}uc%${d-w-qEz_)BL;x!UA?To+rZ68h2YVZ_FP!}Isthc_5~@Dd{_`D^|CJ!5l{a#(VYMo*^0<;?qnx9@ZjmlR5|qfwVhvUqXn?!+%eDqJHgl^7^Kl%S$=qqpbd2tq?g`2?eh=&kJ~wbZPih2@Y|ltOY|HE;xL58hR^$Nqp3$vF%{6zAlY?}Wm5bpW*NndwC)lS&dzHbX#<hrDG%ZY=@w|=_V!r|O_^Rm*feRX(@}R<TBO)|t?IMza4~kRa*6zEt>1|j;?0X3AcJs^7MtB)*ESzLy{p(d=xJ1$x1JFaYyhLN8oXGeXna5q}fz)7a-!KLPv>9NJ-HEsbCn0PXp14CUH)J>~{8R1y^V0vwleLl!bRv=!>=j@>Ep1b@&}2P4TOs{bRQ~`N-b}K-5@oq<l-CQ&LeWT{JBp7gIAatKr!vgJE7tqg(FL7y)F%8OhCae)5e*gQ<+GlPcs7x}Pf-+d5w)!pxX`@?3jHhFu;DuW9iQORaR+5@7#e#SrqAeOU>ln^7M*TE=3j=$_!)NbUNhU+^(`%Vu|o@D2=y`Q`Ux1FJjj4`#E;z$5;|UD2P``KISWr_*F@5ak%PqWeEC57;j+Z+@qYVtbG}X`3>DROM2S#0(TUJ+gzT5<k+$EqSzBi{x)#LkhGUjR<|6Pve0%-3u-wSJ`@bIRx0WL~<;E=%*$oUbG_Y+EiJ$`>P+bosougtANf01(t#(R0VK8ZS*HBB^fqtrUbA{#_3o|fk{bWrD9M}EwcWOVQ{_KztYKBBl7@>aXG*bUh_a#L_P)`dGYQ^Udu<$|&X8B1oC@hN*h}}j#4jpUO(Ez+hA;q&<8b{^t>14gowJH_pb-eM-(Am|B&`%(CFBNIFc846)PX@!}(2KQ+mQ+6G;rB7u*aO9khhS<Enh1)mE_~PGH5v$0WomX9Jzg(KbP=B}_pZNm+%)ED6+bn^5I!#UY(BTa)RvDR%Fa{0KTWwL5`<X(j?^9y?aMmW<rjeklJ(dk6D0b;%cz-yPVi6B&9Bpr?&Td~<RIx&%)^QzxTTcSvSCC%YvH|IU&Zq)qcE&eY#SAfq_Fac%NwlnTrn*G3A=cjSz7e!VO~rH-^Y&{RGx$M!Rnb|5r~5tkvdaQYTVbY1Sfbg%Lr_kFfe$uN9}uWcnDF5uf8fG$pInLk;i|3DfFA#rvS2e%rEsYGk)U~aNy6siv^A$x#9+Kj}Br3o|s&hGz?6($=-<W)}vIoB+&2{?>Wl9ihs{#e6k<p83b%=JjqR_W^imt#(_iR2&drs$c}n^rv2_|qez}7Uqd?OK*MTj%imw(l4MEzXM<6U)~5<dYFy|l)H1LxQKeEtm+aPEzML=Q3zaD*qW)h{VUOirI%Ud6POVMFjjtLIT@r~d=5&no8-!%^EPp5<_IZx2wSc7TxawC{6M1fowrLr}`tG-86n<&;e<(LKDr3Ter|A&oC4h?ImSZeX%)N}2Tb1c79fdU<;5)<`$|!|E4gV8=hOD}p=Ld6ZDN>CL@QpGDxY8mI43*26XPyQ8W6(j>XPJov4jMY(xbE;h3++j@BRO1RK~PLV!>q~aLaBB%UCfTop{xX1vPhH=fc+2-HU_N%U3rQ=8U(a*1J$o<6D`5752Yk$z7E#xDi}1K?%KO+@)?7w6i&?HfTpqaF1_e<f>#F8kwg^@IIs2K_lD6Ji^`cTi0M3JRm4O<)Ob|cbzg84(AtV_BH`xWAyT#|RVt549RT#j`Er3+E;)P}@3|jYp&m{v`ztE=_Zw1O1dB+_v<;0!)o^i;xJ~RA+m{wUdwEHP)deFWMB0P3Bq6YXg&#`lg<=@g<n}wCw&X-e@T2Y#M~~m`$*qc+<9&XUVyMb!PX~ynGlfA<j@fa9W9yxB40E7Q?BKe=RNuPmsa}7`lVzm%d}jo#P&?{TaRnFye8iA_<H|%D%OQTw5Pj$dnE(al?G4fAz=uIoD}ddb*7;(NYRkj%xK2d)rGh9H@9C63Vf{~VmHW%{2@Bg`;Wtu-K#bs|0n;Ku$bG)BroB)&f(3e>Y3aIJEsui6w<5njOPOh(2gYi(`{k;w7eGWD_B4ej*d(#6ViV~rTD2XG3Vq0FnX8laSD8w?uX@Y~b<>zZ(x9<G{F^7pBywq=!!30EqOt>?5DiG+a^U3Xe)53R2BOd#b-DLf>sKOOQXynYJ9w0|s*9I}t({{W8>3>~x&LcLF=#KEW-<AXo3Dd&EogIwM$h<QhfeAtO^z0>sOL@WT)xoW@Z1iKCi#}w9BDDbd&lw?GlrN}kMbOj%tD*#w13$dxU8Ubr3_%dAqSZ2mx%GGIq0%>YX2Air!>GDTuRE@FJ3&wN%@agB(H$Ui_D*I09(G>57T*~!-dkrZ=K@ZUhkX;8I+urq<QvCM4@={ktdK&oU)IdF#5*MHXA4T^0Ezn<MZY??Pj@O5hZEwO)jJhZ%}?JLz;}I5!86#8+X0`6`zjPQf5)*J3|z7vz{nZ<b9GiV^>I3!eb&@!7+44scZ`-HK!!#5E>pE=WuL?-i|M%?{oa~tj#8A**4|hUx31P3&?Qhx*KPIvac*CFq}dq7C^XkA{|T7-bihMC9NqU;*{JixA__$VH2Dv(D=}MGM8~a6dig@47!`2r(m1v%ZO=avWO8CuxOz{sHL@e;qm6(i-G&dUKF<x1?1pS_3cmn3GcsW+?=KT#Jz!cm2IKXKjH5Cl>d=^pm{rJYv}7kr(nG*E=Q%f>K2XAj>E1cCK#LZvhc1vCOycocYCq>26c3x<5^A(K#%jE{xrDDGTj+aqMg;>J*HS2t!bhShwOPT8W875hJ?g|hXpLq&zRu}^AUe4VnQX?ZE4jc=fcU6UksqvLRy7h4wrl1gTQSCwcZ5TR*DRZo(YcsWR;k3N9K5%zcA)Sr#_e;PgPI0h=<Zha9+w#c!+4v9T+E%LC%KSgY6O>^MhN50iIJB1<itV+^c#@E_r?e2}QN2FJSFN4{#E(c#%<zS9?20{ue1(UJDrb-bxFj)Go26<#y^X1I}F>Z!)Z!h}qhW69Xa5<+KoBb2BjTISHsTfm}sH4rWQ#s8&yMKc$ILLI0KZz*EZkM|mgSW9HRkSC;XVvOBN443bhr(@jq4m(S%<1B%0uk`YM4R_I1=l@Fv)5A@Mpob8Ty7WP2W!sz|-4j@~YH~dCsbr7h>NbY1|u92FAoiAkq-(??sf#Wks`?(3R)I~kjIN1sfKZ?z%%^6Awx~dQfo^!N#lk&BPA_r@q*a<X>UOK1I%Gf0BAZ=l=lKh+~EMQ@p^I|njfPAr3#>;+67P!Z5uUr0Zoq)bXw^SQgZQg~j^~9LB4S28AQ_x3JBnKMKJ1$(&->F>s2k1}WCzj}26=6(F+miU~_Bz*7D_c8IRny$ZznWwDfeh2H(GLu$!q#{eQ4eV2S!?eznU2;X)RY7@=k^!^p^EM{oxvf_g)4azY)%vJFm2Iq)?iN$Zc)LX%QMRY7#A6#pT@FGe$JcfKzzkh(J^ne!s?h?*4jkDfu%JzjHh$e{M(6oUW|YAY^OgW*xZ+1BUS%Iqs~~#MgAZ?O1TNH<=c;(EQLzg=_glpFm5Dp_;8b)+BEQwtK(fcPeYhgoS)FyZ#b`A&m-@{v*NrgAS5JuL)9TX)?DsRxZcIuRNgbd(U!+_FNv+<DxkupyNo5J<4IqOOK{VRMIdNUgeWmmueJ2(FtSc%>3U>)7uDsnwyq}j@ete7M0sDyTao5mW>A-^gL4a!8lJ)<If0s_`1N>AVW_4YAo>WLsWJ)WiU9MwO$BD2^e~;Uvy2J5Lb;a?!J5=3IQ^^988O7m7j-=^0WL}#ls2QO(xq~IY25^LvP1={3!Ey0a?Ke1*nlleVz1GCzhPMbM#L%qSy_EevU9;Kfy^a02?&@wzZR*grD!B-_?3#jJgetbV9Jmo7y)nrS}a}!=^4*EV>-fHwQv@Il9(V0-qikhzc5+4`}}eh13c4TAk154lXx1SEgk<L@^_VGp`uclFugU5S+zx#I`?+uSk)E3V%WQMxS(c5Y*CdHz|pDoQXsb>k6Ho;8w6e-rTSkImOWpu(9(S8ewc&dAnjA=TNrRM{3--P;_Rsck7Ojwye_4p-iVh&&+xcUfg9|)h&8gf;Viah<9f_<_Z>(v=$Nl}I1j`;Mab)E<}{aPe$>pcG(&g92jzyI!h^|SOxhdgEiqR{KVb>JA-YBrSX1*?LlDKh&YI;GtGLZn$4O<ryUm@6F%i6=KH+QW(x_2!((#KBuTdPSi8ayGjyQYBSC;<)fk>Qv)%)TmGQ}1d{i7a09-*{A?|q~$Y!ul7{PGbYc>)v4dcBHz;8F8-_3{s@IK4#~w-LSIYA#o_X-om%brUf(Nop+@Cc3dRZJgiS;Gxw;UDBI1oW^W;M8hM}T6!&am77(RQVZ_wLTV1y8#b8Mqa7f}3x!`lP>G8Yr7tT}Uff#bQmuF__})IN0ZR;tAnfa+zp#F0Fmm$bwd6i8{pS6I#|IQ^4Rlp2uwIAk4+8(kK3<VBth9bK#@=5D7~u8dO*23o;~<G8p)8h6>2~e7D{Z#P$=*T^51G$@YC)UqGHIhaL>09DOGzG0ua+Q#!msl({3`>)Kf>Z#XO?GaZ<0B1j+N2*i8ufy`ai>UuuP8UjOH!m+wDI8a%`VTAooWT4VaV><g8JcscVta)14qvM@Yhs<a4l#1Z}umE4-LNh$U197K6{!fZuXC1a@j!;kOCUeEu{zqat$@kb~_Y??RB4<jh$pt7Kr}I<FW>t;{PC6|?VG0)$;yT!0xu1MddH{GT>sq4v!_C?9`ptTSK!q2k_)_6IE)ykDh28!2GZ%D=P{Mm%Y=z*;#_^4kYL-u~CyfISu&isjrM@5PvaUbi{PTXb0i+A&bFIZ4bBn|#M2(s*Rq;hwo3V62O_=2FUo&{9ki77I9k6A394Kqz`(;4=YZWvX>95nP*%e2#i(AYncO4p0}CMuykkjL1Q7UCMOVZf-=onRej~tUR!;%Ysn?+Df99xVzxmin{v_#CyxpdPR^u0!(FDcifQ4yx;t^{jQjLiwTk&QfvxUEW|)5CHmP}cWrN*u=1L_rwCfW{$d1^!iBNFyDfY<%eGOQ)|~TO;CCKPj^q~#lB#B9G#tdL9KQ^)5k1A?=T{+)bcer!i1ln|nv9CD9Bh?gnHK(9yarl9zN(an_?6-t%&L*GkeAW0D`7O>W!$j8Eqz;e!Cg`<sp#3j8iZwjni`7qFjqY*CdeMc@sA$~R2HfYe+7<X?cUS*Dd@m>|Ei!Pgb$_;3W#~zPSYv<C%=gPYe-8YKxaj?Qe+OWh;32ZUwp7SU(`sZ5jn{qt0yQTqa@uPjI<2KZEojBq;?|>p38UgBZ50OG~AWr=BT+8!fs_rK-1Q|f%@R-CmIQIuqaY%pF7z^{B~JiSv<ei>!IwpURQ2FOrmj;APB}R2Jlb2Vj5#-on7<w!Qk)PG_!h3!^?Y6diISOrO3irv-8lkSKXQJT4l9^8GYogG8=7LwOwbA4lIBY2%at_u4TZUWrvdh@?++#(1I4bmb`O++En1aaRs~z!<u41q!qN7@qdVHVMeWS^=NMc2KOTN8B;B!V*=&*D0+3|(=nMJVQvMM4i3<{$`oSRupcXu_^3K*HTh2tt4ZSh8Sr=-@G9;Ke3`o>EX|iv2Z4(qPmda3q+29_0;tR2kG91rD9#K+ZHP9e_Kge&{lz61L}=?sr%lCB<hN~xh+J1vYKnpB6>lg+1|P36T<;bczW>Wu_^c++1dt&!R~OsGw^~el{cCf*iw<|l!fo|D#go3oNC_6~|J_$02I-8<7U{yiAn}0YXBo#_k~+MDW!?Y4P9S8?X>t>}wBUHVPko`}`p#GnXLZ;iww?cNV@rhX@%=8$@Y1H}Zgv4I7wSyRz5hw;*g;&l8k_g9{><l_5!L=u+69{;mEv5Mf==QrGTs<k*Lf=hWVjf(!+Q~m$=hQL43!{37zT^yN2588c7nNdQT(Go=fTT|%W>_YZ3<%gL6J)!Z+Zez>r?>}eU0ww21#wY{qI#bqkmONh9Lbwa68jHBC?L@Pd*myEpMgxrP35yOC~8~&4Cl&CyLyb)N-*SXA~eb{K8o|Y1!Bk6O6a3gdsrI8mmrur+Qn~iD<;iA|(`0oHLAexTS6M7z(@LOXA0IZ#i-9ad2K%m#Q#;p@TB}yc@%Vo_1hLj2Qmp76&{8>IxVSnrDUwL0|DWuft6h&P#P)!zyy3Ca1T%T}zY#hECno!;1EvgtxzFzXMJVBamif2xc?V`F!#6b~P;3jY&_nG}HK%o4Hu}&AoX<54z%+Y>L6aK!2G7IC>2}8F7!{W_G$qU>DPqGRCx=;v@19DF28{*ppC@JoQ^V(906nPvwRhIw}uq5-+vT>7uEMvuqyul(NZzy*jF<h{5L(5d=E=?_O>#NiNopCN$G;?!v_I)&wvQ*OQPQDt)|{e}=O<aepeCY70v})Fw78K(W$h*Gf#ZCT;JGRn(J(sc3~o<@sS`VWIowMVOk&r}wnj#>5#aS!MXYMo9_q{kyL&l;yvtsw#jl^Sj@wq8G3H4pLqTo5S4mlb12gL(8J>lSm&_XP)(m`MWFKeUC6U5!7HNN<wX!dA8Kqyyrz~?~8r6<h_fz2gBeKg-Wp`DOgzhqp6z|X1LaICRb3IRfbW%%^55URZ8Nk@xUVM1jDva07;Cnie{2pIOKg6gAVe{$V@+&j`a4c5s+U9T_h(({o;k}JL<OnWfTAZ&fxD-n?IEYwf4_TEP9j*EhJ&PZHYw51tPEJBF#*HZq{p-pQLBTnb=SoF^#^VUu2vbLqDG=Ux_|YpBMmgQJ9=^^(kvWqcGQe>@OWA>G=({St!PYDr;SQCU&>ytU_bHN7aQ0`}-l{#vBz3_n7PWa7Bd>eUZg|#;8H5CMA}y3Mcrd*}hIM!HXh&b1%lct>l?Y4iP$X2Pn_Ti|8*6iNRK5g*20}i9ST_tFpcVWT<Jxi?(8sQt2jDnBUMXpszn@2+H5e^P*kntC1<Q^C?cDf0EG}ebvA>nt5G5I!ajrp3JS>G=hESJ;F&@FP|i6_iy)*$PhNB)NDq`R;T}~^`jkW0Us;}aKhqj74Jv%#v2liOHM~_g+MK;A3<l4oVeG0hD>*EPVQXdoiZ;$_d)o{`Fu%_dvUZeO~87led~XlpCp|APG9^vpIuG>vh%Pv5ev!N7_KLnpv;e6tg;QT)^j6PIb4);?fS)FhGe`9o&PrurIU(ybfBpe$pXW4w!1dP()as=BT17^>h5Da(F5o_IYUCfsbWWsb55?d7l|$-DLwoXxPKc}*wrNUl!g9-=w{d28H_2?_&F#r8=y#N%k)4!vO`gGos&0*To`;<YYhQCM5Fqnxv&=DA;-p;nNc0<Nvc4GbPsJZgzkoud^>~5{SR%@SB4WQvpN38GFHST3y@Q}^FHd)X8Ee(6fiL4NUg&^M7R#dg7h^}-$<_*se!Q4c-}vh)*R0RDTsT4j$v5=|IF4a1h8Uh9*0_<-qOnaKpH-&K|ML=<QtVn6$O6;W;7H3#@^G*It=pL**am2n*2IM+e<5ij#Z$s&jqrpB@?zmn<X&1UR2K}*5-@+B^2B<aVIT8Qa-LmZQa-CDEcOa?tLoOj{cS_`F<k3Yf8H@Nr?v)<(CPlRm6Ls?#NgZ1CirvaWIAH0>4?;g<;DL=0e*cVQQ12`f#Z-l>LKv$Mnx!Up;={Wl=jUbf2O)AvvB3?SOzwo8nrTFtYW58YSBQROa+r%UC34ZZREk0By?eO7M-6c^b6YbAP`N>};<5{vO#QP~P_t^nlnD>s`VXViR#M!dKi1((i$6UME_E>{F~?0Yc*W6@8SNNydumHC7F}#1{?3>MMfUE!<EetO=K)476Yt2?T<pX%8By=4c*<K-nLd5X7I23ZzhFIj6@fn)g(*C_ve%1LW|wOaX~tbTuAD&OY)6AgSWt(JGOVxrY<8P3sxgv#uf)8E7IasteC>W1%qFfoHH4*#juroPinmW#5sD!6<roTw^kdM>Gj_zr3+oB&U|J-edsq<{RtwldvH423%5|w`v#L7eTGcfvZF>CN?EWVhAlV6Iqrk1+KH4JS-7SyCAynXS{KF<$B967E=rq&L{pHR`ej>v45h$#6l9uZO!LL<W2_tlvX~;3+;NLpDq2H6=eFM<NGwVG?Yp;V*QxO5kufxL3<8+oa+3Ls^wZDbV~<Wv_QODx?cd^k2|-fWgK|$W}owBsl|z$`)}iu?*VSSb++wfVOb&r_;4H^?1entPc#gtH5_GH9UqLS)s_FI;4jrCr0$4UL|{|jr?x$a`4SPkx?FB9#LE5dp!(&VD|}a`R5a?vh;YX!pxykM8=|6xEYLk>$#))%P+mgj^4+Pg;FO^2^$p|SXc#OP5Ph`uK1wu7cO@Y1z%_Ip8pccbZW_+06PmCTFOyvAiWbn3K@ogyV71TOCS)WT(F9Kr6B)lvzzK1U%5qE|c`*`j0FAHrO;S5u=^9o6N{W;q;*Qq#xI;iR6^zY~nZC4Q1HI(?dn`m02?NZH4CcNqkCU$pz1A0{(hyEsTjf`~>YkBJ3|8FTy+ABNhlC|^cDC`0^vlqR7qw68QTa6B*9ZH^WKh=5i~`#`Z&JZ^f}yy|-qFi;^a9r}XOMy{aoI{zcwB!(nXuejims4oixU##<A@!frDg#XgZgCPhhi4ig0jttcM_1wm>i%m7)0js#@5%@^1i1Xoncp25q1gD=hCd2NyCN}*AXVkbt4mBMuUv5aNZ4{l*RT*XyreA^seEJgkhHxdl_^N;OuM4mq9|auN}A)yS9y#;xIy0O)@?64(i;~J$gr8z$*`D^W)ev?@EEjVR}-r9;`r`zUkKnu@7;;bHw@R^<u8HP$iZw78?Y)d)mRGC!-Rs6^F3*M;N`Pv!H*Q0)Gr=sLbWd5RL!YgQs;lCooivuU!3?{C2zb|3wLo|85reGG*+2IsJp6I`pr+`Bg|JD*lHPQgzU=L2ov$mMe6K{T4bfL($`Mq-?;az~B`mGaHQET|AkEi}?dGOs5hhDa{{c$%}*cB4AYV(NW#}n0-74=E14@kYRY<-6QXT-`I-Oz4D~FaP=5zCa58Dwki>=!DmirU228xDnWau*(?T>!<+(75_L$CR!x-ekrtf>7DxR$g{hn|#vD$-O`8Y-BF`y_$3}G1{-JtxwfHS>gR(rkBQHfUj{m5;h*v{>-}YeA$qGmxmo6y#TxuXcVh*2|K?p`*iH*;3(tcslXnW%|>wT9!{&_2pDa;mF<LSlw!}<#{lK0AG2^RrM%Fr0@il!~5l)SsIXF~pk)cXJi5It{^vpLofWwE*#IEVp2bfr3|-9V6#91;zUPDcaMjCzga>G+e!=3%Jqssz_80A}l{W#GK`VHy8her{ib6+f5C$+mBjw5f`^3?R+lmzF`z@;Wx5_KJpCidO<ilPymhH>V?dIOEobA?`upQuh8m`soi1s~pRg?Xs>eCFni7t)>5*%2nxd$l|<&o*+0{6{E1(xENOwp7W(KFWoWp9I-pSrDxUM35L7N3ikESXWFF=FYDi=uQ?$u=ZK2^5P_Gb@KMQBIe{8=lSvu(?gNZ(*NfSbTQU57LI=Gj<xp4BMAqL_ZBBo8Sw?rIc9P12(TcBTp?^BO@Pw!Vvm?EHfNx$O`zwe*WbdKiGve9UyS?LKHFY>!=a&a}FRWZ#ZWIIUj$}RWRzT#Qz3i<Q+6|B;3f`A+6u@OdPByQf&E|D<;bSKK8z~1elU6&ibq;>eGn66*C>fIDV4^a?)k=3841fTeB=L_DniMe}wa!F2T6gCB9J-8YuoiGmd@I@FV%?|TX5waAqvR8FrV_V&QRA~uqkK<(AlX0WYb60L>DC3Ac8hyzMK;<nPqnS;C+4Z*a?W5PfuX#F3&=Z>bBd`Wy{m)?o&Mo0K7q$!5%bJw!nQuJ_SOLmVzwJSHu3suAo<FzpBi!DH4__Zx17p1V@e8f*q5L>n1Bij@?7Sm8yY0g^0lqVEavy8$K!<M3d@Dl4Gl*h=Vsi}c7SlA#;*o<!4kPx2h``&zq{ZON!lml(s4X+<K{C>U>zq=_PgBI=}`|-y65NO)gHcP#HQfK0K%Zd={74SEOheqIKPZX1m(xLfG(~l;`pxcp4>bqOWPDBPlgG@%(Wh(@crmY>xLcsiJ=GQH|XygkKH9Nd^!TR#@Ik@cPPm0Xy(ibD?Wf(0~4TRo~xIdvzvAGsx?^G%~0*9Bv>%nz`~Z`nH+X~#KFpMp5G)k0uZM@{p?F^atnxw*&15TjVaS@m!<RwKN@&Fl0KGRcq$~B(Fg-Nb2Z(!{%(9?nrr+DI)+M-dAG#y9!eb!8UMi$i+svC&eRg7(&y{yGa3BM$(i{NbzH&nB$zrx`kRzYOx4S4$XN5}eokY@h9^wN;xp4^iILn6oPMdzv58$9a(5>mF-YrKBEn&upOp8_?ym(r;Gix!YCw`mO+!@?JCaPV@v@Ret%`yQ>{Z1bLwvSQiG@V!(by&d=Vx^C7u7zb8tr{?>~GrFbzpHCw-UoWI#APou>O=;i8pNFAaqtYEn+Qr8)fX;q5}?%=qpoglz-`tNHy?lGvRNJC)R&H#2O5>1Iy=H$G?+(74LLOczA0o;eh)XNbvy?Nty)Gtg^l*MzJYKP?>hfEf?~r>1~_;_xMrpKZ>hP8_8>iQ|nu_C);0u*BnMeAaKRFwL1~b*{(kxP-^DH*9cX-mBj&DB&s4jJyZ<W<GD~2mkV)8#l5o~)v;#vKRqqG2QY90MK7P|A*tQfxpgi6T5!DkClpeILV3u?MO4i;Dc=#7jJ7~?q)av|vAiUfxaA*!mZAoU_&KW7uo={o;<y>L#=N;&NOLxHqWf!z63DPA8ID<#@$?!tNs+u*hjySW<iYW(i>GO3cWa3dhgMVvVeoY-zZsQs13(JPFs^*1pzn(KzUKF7j2}xXmTr1X)`(R;w_V6L)V!c>c<GJP=1!~<+mLDh)6#66F+AJ^!zJ%{s}SM9+2X*M!<LHL&*A&uC@W2pvyTbD;q)yar+Z?5J9Ym;zWk4wCx19OxCboIW07p-$}c>XvqSj;8`Qp6k@S^25NIeSNP;tUqu4HI&sktxf9je3=SVXoGPzy@8Yj~c*ITMu^c$<gKQXs1al-+E(r^=DBT%@Z6K`K%+pN+L^InOVSi2(WaYri>dZY6$=+9S&q!DVhDOO+?N>JWz-Ffn6lgB)x)l70Xen^>Ln=)5BXi<0en{J}^i+Zi7F-wE#jST-Qf5D=VsGjJjt#CKaI^{c!ASb+a<^ww!Y2u1pqALf3ej63chgS?ahHF8X+5H*mD_3$JH|h45jl6Uv*RoMaync^~miT|H-XEIY3aHphwT7KA29LCHzA&9`N7}lbtlG=;%8Q}A!~+ynszDqa1`EFydGhVbfFa{JkPmUqH$1gJ@;<pNdSlizm?^SxZ>$_-EN4oHK*}h$`Yg?$NW;nHaOv^dbIDMwnt*u)zb)UfonhNO1j?+Z;W;VGQ`eY-tw|p5b09b!g*$S$L>X01J;}<iuxV)`50hV_oNq~|Um5rLAuNBA5N_i<7zOiA><|`h(#3Wa+sr_D86WPJ!#Pe(gG`=f0HX%pj=iml_>5I`RVHutDpQA+<3PR(On;n<hYr}?^}svA-Daql1B5PUZah7ONQ3JCd?^5Y#UzE8B9G3;BohpA7GrairX?8Jwm2Huy^gw0FLVQov>LeJiKxbuWBK2g;~vniX06D9G|xHwm2MU~{$eLk>MjrqVjd;^_7Qorrmzm51L{KJX;g|A`p9nwDnYq>pdrwk)?Da-psl{pAxIF~=Kz{kaLj`|5P*A6ch%P5=>?O6elOS>K>A&`a2TwApY_i+kQ#n0w;337D#o4)pCTZ}1Mi-S*VIOmmNz`9th|LVvowYvi`lzDD7>6|-8WC;N_f@{1vBT^k5{aK^3VSTonX6Z^qz)~BJJ=keR2BKm72Lt`zwK_#Sj1Sjfy^DTZ3%%c@Ld0u-j*MfPT->1d3V79PZkT>T+g@j&`P1B=2#OMz~zj!~ybINo!n=m2)k9IZ~PAg9vq!txg<^rF;&+1@U1K6ndfdRJ|-9>{xuD^SyY;Zj39mnKjUt#~+Zf5pd`XeA$NZ1^O5824o&s6C<UNv~*}a761{D2o9r{K>@2<Nu5M3a2vA0uw9`Zb9J&Smu|G)CpX~_c>{9hFyWDPj&>Y^BjA9Q2T_ERJL_7~Lq3(esto`I)RALH&4KadqksI?8dT~z)g`vI!KO{lPq1&njoPM6H?tO=Z|1V^A>o#Q<kj?*ZFxt-fw9!$L(!PCf-IZSm`jQ;kx_3|dUl!*=*TV3VWx)iKX>qghXpJSE7W&;%X|BsGEXCZU5R?}LP0m1>s$*_RwUzbMR(HI>ha!vSS=c(Bz$8R_qC#Lv$e_a+okRX)j=W`Lb>|eEs^ANsgRpM3kGI-4Mm5gR@jzlN(rtHkf((<NQF9(&e-iLOtdgLvr<T2#i8E&Va(I4bWD~40xpGi3w|2JW<Z6E%T0S?tYWVAPqY}CF<SzA8#5U$CT8<gHQWV@W$~{bk0`xF&m3w?9MLT8UXDztrPN$c!(wP5=|;3qB04uGyHS?Cc%ck>IQU%_B)p%0e#S=o`Ysa=5&tbqcxHa}+%YQ%<X_rI$AsVgmL2Ah<+y|x|FU7`np3b~D(|O*NQqlrz$$)OV%Qfg@*17S9U8-#gG#*nuBZSgCcCcJ1|2`@<c=0MkD>!ZH!?(}`c|^B)~k(FEB;=1FMkb#1AELRk6(ddGH{!96yCNo$;d2_p!1vQu4{9^oM$A8$7(*-0ZovNMMq(3sN9`j<NsInx!XU-rQ_FO6PZenlIVf#0paq<(z`9c#v+sSfNt)9y=`(*zYva`c!LI@Nj+MXvPl0EU=|v1IVb+MnhDa4E2YBwP8Rrwki(V1`>nBFUNE{#_=QyF?3SNeuo@rm1?f+iOZGen-b!JE=wx$Kqik7R(xQL?PT!reC8BeK)~vGUy?NCY%>1Z!sPBW+%E6;=PkjT^$Y>=pV8*5NrDk-SNfJ1x`*OmjA@=lqy>x??nkGMY{aK)GSClDV@%ZqO-)m-hw&<u>vp2FIfAo*KUau9E$PA&MGjp5@m*7;GWzRG#LeYCRxkwk1|0^>Jz>4RSEl<<?#URk25*xXX>F5hY-k&d2<>CpJ+I@8!Vr}%uF~h=K$$(MTK&QvV@mmO0#9e-?^gM+75%lXfjRyD62fxV}z&;I_hHPPWknBg(o=BJ+x8Oglmgrz`t50-I9u3kL^`Jx=gQHi-oLqPm&(mnJJVN$=-KWy%wN>pdzG^0osJR6|KtFYdF!L8#*o*3wKyGpBVJ-ib81mVv`beNkAAtg@yMP4&huP;SJ8F{dJLr^Zf1OT8u``^1c^RKxsf0*tEZ!>;ji|~1_-|fE+InG#$_2>vqC3}&)!0yL-q{RCG%rk0?BM|rn2>|noH&=6erMT(bn@~pz?-h;Td{UHPY4i&n;RJH8IlABSH0@Br)G|N1fx<jhxn&!SI(*-a{Lh_R3CfH^nG8;P-goH9Ec;tQ9YRS>rP67ES0qT2I-1o`*qi%$7q|Llg0UUoDF8<<j8uuCW^%y=~_tTp_P98zFS5M%xEc<n?gl`;*Xa5(hs}w42L@{IsX-L^xzi$rFgbV#q_a&0IZNd8n=9!ijAlhj_PIhy*!*o(ET`hPkVsC2REW~a&^1wFGtr8ndwkWY=DnD^Evu97oR7VAx<Jx(9y^lk;_0<Om`$MHgf*qu7XLLX9BQpeTbAO4wt4odgf!plJipgN~~CzTvHRFtm2lR!8o(4BqfiUfxiYLIG~;D^WLyW1jMpQMdrfE6@91fJ@CBmX$z#<r0L8jNL9<66UQBDiCGx^^{63!LWV#o?lr;`v6!?vnq12#OW%*7ohHlbIW*f;y*0c5Xx%R$t&9w}G`E-<aF(>ZgQ|)1@Yz6PICHIF7FRiWT*?!PO)nYo<Q9&m1|y!4>nV?sbUkxuc8OYNDoHlo3_DOK-)<+VD=B`UNKC!y&^x|6vY|^X(eA!Y2xj!cT!`p5%Lhj^J*7RJoM^DQN3$<q;>UtJRvBUrlyImnQvJr!3}heRmWx4Dj1%Y7$h}crgAslA?i;)#oov=WP8pjV-KRpruz5J^6uL0>zF1H~UcR9qoTD_%2CDwJrr&sw;VO|`X__g)*2<T?IQ-8EkyAa!tnDa^6v#pO`Bl%+ia(fKr3WxjhlA^P*X6G4sP6bXG=<!2yb$|dfaa|(dDvL<u77SBL~1QjP)c$BGk1P4N0K0zpgewqHf*;RBn(PHbR#*#u7I-$zB^N~LP}#|NwlNdpu?;bCMaTTWV_&UOTaU7y4AMuE@geHn&e;?6e!kpo=<bTB{n(hv^M0RME--QU_@garBB-p7(MQ2(Ux=ky0<hk8Hgl8ov9b%eLJ{Pt3ke1!F3SsX1QZCdjx?}*L+B5oEc*&uNy!K(DkaA{#X|8Oz(T`yQ;I#No`W=8Xv@*HGN3{@nHB4sYp}5<s4Rwy)uUXL^0ZwMZwqAXO>n~GRBJ5Vz)*C6_W>4xo;x9dz6&$L_q8`r?!%nc1W2N5$Bc_k<2}@tqFG0^sN;qdVl?9yTt<OvRQUHm7MXF^><ech71+$H7EA>OdGZ^H7hSOAKtR?c1d~8Q_wX(kcUFN(1oOfquKfsQ4PCkYS>TzT=Az73d&1J;&HmxKpeX7y$^=d3&ec1Ud6YePi*n}qMrd@)jYaQ{iP6jAy6=>O2l=>h%dP;J4)^Q5cu4W*y^5RiAl75{`)TVR83BiQ$#bt>jXiM7G};X@yX+p_49^@HNv0m_aJEC!#j|wDr9OR%}rBcY-=aVXw9&3MD?kJhX1H*Fxq-+<L&_DV=#<M9<-<JhmmnPBcWVkB=TtaF#=@pP3!j!H%ItBwFFst3ax`8QoMmnd*i$?nfZ|qGCDi~Xtd^w>fNV7zScm9On&C;1^o_F+DGmu8?)b|EN36IHtI&%Q(9Y-QrXOVHWaT*=Tb?k9Gj&YDSHK<>K~!VRj9g#i)1cAR;y6Zwf+)|9kp>T5}*R8Of?rhA$1CB8~`%`ozz+^F#fWy{;U1KLhNT2wm36gs4SLv>Xh&_Ckb4^+^77Wd*`Y|xam(JeeR$2739hl>7m&wniRuF0xA+XJ|9^`R>Z=i?OJ}dNzk|W1!DFX2H|p<jRs`+4TG(}9r9{R^^%Pfx|_#W_Mf3Dn7KCmy0{dJ>3xpm+c%*D^S_Kf6uajZkoE0|2Q6Jm=h9S;r#P41FW!Vn%jDePVF5!@>Z$dv=!+GV7ZY>iHd0YR@djA=pYIif*8Fm36abO$UXgfA63X#kDYc|RZH`B8b;c`O+WX65)q%r5;8Q`Hl>5<tHW-=E407ey)(176MlJ_ADthfqHU*m64=&@v4J=%%*-~}yCytu?#JJVg7mD>29(gjOIdZ0klR1dK;W(K}5qkta5N(H%Y$bZ>sQ8W%2`JI~&u;w63oDUqGiMSBSWVE$)g-?$?q7I0A+gENb!lP9a5fb5#v7u_N;1npi4oQq!?TkaOmA%0lu~+tQ`1ch16hIP;kQh*{znfSEBHB)tXJ9_0t&8^p$Lq)U~Ied{fJ7AV)!zdhxw|<2|TJFCZELPOzX+yRHi2D)P0-U)n>YvR^c0P;uGi{cG+}u<qk*PV*!LEbNDH7LeS{^L|-XGI!Fdf0+>F7*&H+-vVk0s!Ajvwe@m!3=-5f+k+SV2`eGKm8iS3|Q00w$o32C;E`jsyQ249D39{yqTdghmi_g$pIZve;S#}LgH1nO$1fe~0XsV0h2MGzJ=Tra8`=Kb`PH`P}#AYix%P{Z{-Nm((C}dd2@gH)*L5H4Zi>CW(;}k4CIYnLDXV(=T7&JOb()fkW)dQx~ONv$mD8!WP=t_%NLJP7JxdaHjJP3{59{G;9hH89G4v>WiA#^2FH@p*2R(r=;Uj4LbFBW1oMijn?YO7q0mu<&#dMq^~q~bVaj~A20&}+83%{R4;ICOta2aQcBBxsHV<*moMc;b<4``*ay1QeZ~28Eomde~XVMQki4ycCM$`>y9N?sTD6neG<rNj_I152;uW71HjoAfr(@ZzOv5UUPA8V|;BKL66&YR-QvS7SFi=_}(GT2MgZh(s_YC9A#2&@tDT=H%n<`?{@=j2X?&`T}{-5uPgeUu@py9;8<&dloXd9UGY@LSwn9W>HSThYTxl8P6ptGul<pa@W5ehz;Tx>$~4Sq@xl8m>9iugo?Tw0cty@<))1<@?~n;rPO=L@-v1v&A7@3b&|a+Ab*)g6{g@L0F(nGe;R7_JTz*(uDO-MayUZ$%<Dt4VyDm{w<0wyFV^b_(0~F<x7pe*AKSp(LMT4ROS0(i+`DDD&SL!nbY~v^gH3TB}%KY1SN#7U|9o}#GLq0P{uw9}TDS_XZr-b`txFx6|_R`bWu6;Zc!Q~J3o3UMvfUEn7s1tKCpTCj4@9&@Ycg@XOH&;^*nh2M3g{QOg6(i2;w_{ShyZsmK87DSRWnzB-JWZK<%l^G^$^|?BazBkP*rg5~-uu-U2Zoyh&^CQDj66+}$U7Yed2LBKHOeOf@>tRwL>M{mDeiK#0ZLgN^S_<{m4ulpzdR^O2v7yy##V%aGn&i>8b>}-nBUQ();f~2>)RwJ5NY!0mN7v8(8#1Hk~N3;eH5v=gI;`9<Q`?hk``(4-f$?%kTsn>e2TLfwIyW~LQxB!f`7|Xg^^82egEJH5r@eOtR*18@oR*GyXzCiV<!;wHJ=b<g2by8fmL_PL_&$}^clEivwbh)VnpRMs5Vx>$m|ac>Xn82t=&q;BL6CY({quj4)Kd{vBH`AioYbp8o^d=n#m=8eDvU~nlMc$^DyT3KLxyoS|H<;m*Rp%nNNA^c=b_kYVx(1|J;I$`UgI6^?Vtflt-6MlmvlDrpZJd8eWjFVQ)+TcfnB`mq_VK#S-0Hv%PsaknC6Ee_?{^cvc6}&-`z*s&Q`suNU<F*f&yZH=I$~Zeu>j!Lq;_2i(nfi@GOtL;&7HM3dgXLVyzIOPd#&L~_Z@IstuGQ4;LX#0+~iMk5M(<26}_)zy*Ok`Q`JFBYMzkQ)dG2<w_4y-+qa@DNmPCxDXMd|Y-xG%_;7ZgtR&VYBSBs9>_9`A=)CO+CDRTb39smwSKC7$@F;WTjyW!M8^J938j7>6fpu*vko6*$NWH^{Ett6+okLDgns`7k*s`_5#`a(nxYoekw-kUyv`MZdDO+rj-wU$Bgtm7IJ!3&lzxgb;7EUQhk~TrJj{$t-e`WJyt9!93le$d-L{Mh}TmUHqK#(;Yd0vu@up2GqFlX1e6iHsd<krIc*_3l0&cOj}%LqMO6<WWGA3xsg+EZyemL$md$4Z)n;CcJoI=%haI30GUkLPb6Jsdf!Q-?9gKNsuhJ@j@`o%C7gDj<y$?4AIiZu;GZ;A#aNuc1mqlm<GZp<t)b8Vw4itwwvaZ^$d~1;UbK69tc1eT?f{uQ9?g^y8oahwz;~gK%j^wiBxhckAwLBi$4&OBTtB6qhh>PmE)ElTuVw%W_L{UD<kcKVaM+OqPmyrh+KmBZp+~o{$v(<u{7-A=SpfpA5#a^wbKDi++Q8MMl(`l#tifq{ncm?r>6)|!iDLSyq*b%v%-F(<8`4LdJbxYWAY>Uct#V!gJVO8Y$FbeWA+IQTpN!v<>OQJL^KO*qJyyu+GiEPU7l_JgIc#sc(>QQayGVvhyVn19FJm~UjJ=w&l>iVN|*YOk#<=t1hx+`O0w3Xh|mSgR)^_=mrlF&BKgXp_LT0Xz@{;~a=DrOx^DqYEaH03Z)(Vw1^n{ut0@%`nq0e!Y?(uEDZE4=may5`Bju!~6%cOIAyIxGYVP1>H>>-ylHw3M9s)OQOv%bq#yc2v~`mMi7(00J4!?Tg;)jZPPlKdY@YxMq(dfJL3c{ed(`A4?x+Ce-lKJeB32OZQsqf9{L<H$L7;mRfF;f7hx-w5s>qusmM|C?;l1iBw*1d&{8_UeXylMR_AW8#*I>UZ!L{Su5#k7QSS8H1d-aZ)AT3pGV_ry|m3P$64f|ExHP;{x6l8Qovj>x2#{^sA-S_#AR+nU<yG?=VO857OJO<s{oIy)R9Js)KN(K14)%^g+~^<#vP)-AHdjjL~}Jqu9{OYA^KbBgJ4MJuQu`ld6@}&o?Kcn(v_OLc9lWZ0|k<kIm~#{%TC<8zx}_LG~C>&U-FpgG`VMYjXfICLPK}FELc=jd@?c}y&CYW2dn}D{k8k#F>?Va-6vK3jeAbKagqyfrG?+f`Sbt1=P%9~{wgoW=MD8CL}dvvPeprf{am=Vd3!&*<N9#P@s@84%vr9qWYaf%t9798VJxPV)eG#ZW{9(t&r3-ihq8lPKp)?JZwQLp#*~=q)cgMu-TYOo57$?>GNmbA@D|QBMkK_xXQ~5+K+pJtn3wlSFNQfA^in+mNaze70LelRNtp*o?T0#@h1EFQA{JJ?T8MZ5H?l7C0}{gfhz?>{YU|K(tub0grhzO#_7L_f%%HVNuH7YSEQ!M~t@Tm~wJp~kpj5{y&S<-ah4sKiPQHZZHBHwHAh;adPQLLhTCYS?ef5W;HWUn?AGL&<_hv59yl*8u%@l{-Ev*0(kk*T8VtO-mpsfnIrA*oGuf6OP>X#{nrUM8))1A0Ht2!{y1O!L!_@NZy#GP$0&yp(c6UW!YTMuH{*FQAbT?I{~^yLz@HX2XgQN=>_c&)a{bZsE8!9Ik0YVA{%!(AC0feD9R{{-H*ll3@`X6N`%^OoZ`QXaNZqSm+mMU6-<TmEKViDR<$y)mI3*-G4hZswg2_+4ssljQjfruU6J$U{wp%Pe>`{#J6$^I~f;57c{L(xrSbOc@!PK4jKYvc_xKoL$`QOtPZk&oD<@XCYr+PnL6AO)9NS(OYe&U>k<NXbjJF42V`z7ydDN&y(rV=`6ow$qp2&`Ew(ihV=prQda6CICTJ?CpBEWK<`jH{4D3Br&K94<rx0^#9}Bg=<35Zp6lzH%eF~@qv~17J7H&pTk1~-S^Xe0d`609tT^%b|J{Qf{b$%4{`3o1&QF2QA8{__H3+;7;;;C_I5#kG5Eg>ydJvnR33TyJC~cNjdvRmR`A(V1_C8|<)e+#4w@r9=M_Qo~1Q{W!7X<m`D|E$uCjF)e;ImG{4Pl?4&6<Lnab2S{@KS-d6t%2NSjSkW1pHT7NO97avLvWUV!cVK1*W!buGL9-Zc7a6MdWuZ_wxLdto=hL=TXZ1wix|v+!kq|DN16b-pv($VE<#gpM4j(=R%JF0HU1cIH2rpSlPbfJS~+NCGks@>HLrpk+ms!LJ{6UYAHK#CI<2Zms2?I9QVXMaRH}g;8X4@kx^<X->Aa9J?ocPq{qh39Nx*avJF5%e(d+l1=RmAGBCD-pRJXdUX(^Dn2K8sk+CwKQNFlWqdcZ|8-bo#slT2IPgYPc%#O45Da`eei)1B_T-r3rfNV&ywd7QG>EQ}e)2TSxo`lnn86cmaQ&tw%k%ukglByAiT8=Q)R<qx-Hq_AjU2$Ppb=Wkf2_TKP&v~SXbOreN$qJj(9ivsucxN25&2C|nP*oxtQqCbuZ!!j5!hVvJa=flMYsU{U%Cx2Bk)uFfAOU3}0xx+<>2MaU7oTh=zN^kxf7D4X+-Uz?Kv@&9`LAWOV!$YQ@|h)jG2{^t!Bkk1C%4TU(F2UfqR~{d#JG@1oN>g|9dS3)9dGde;qm(>>ra>tcfZH^Bz-F?88f7=)^3WV0u%Yo3OurMAsVhEkr+ATUA?j=q$K`aIG)m;)i^Pg=}8w<7jeK1Pff8`y#GfYU-+gN$ss;$fY6OqA><492KUsyNR~k#?kwTDg@EE!q17)^a+E6-YubJw8%5<I->jeu781H7TA&5xlK<7Xvfks4l}BO81>HAAJ4=0+tPIWqD;uS@?o=n2RLxBHDqvN$)Tq&GhIbU$Y4prw4HW3}v^q#J5<c1Nv}K0RK-t)k<pl2LZ3*Mc>X-G=glCzx3n^GXAwwA^60eiHe-W19^`oX4J3!BRV0NFg?q6uvXA(cSTk!0uM(zL4go=(<vzZf9sDp|SD!{o?)~b7Jb|K$MIBp(~6-8r1(=)T<?B0g@>t7OuxhS}D2^(>XY{J1G-Yuuj$I;XMT3<0UY^paI=+5SpWz!*W!4*Ej0JMmmX?@<1nvJ9|*DJMx21|{RW=A&MYdobmK#u|l&h~M(W_8_BoRfVBv82=0=vt#ap6kfx&x_*7`O5v$kKRRk>e2@)kNn5WA=k-*Q8r`*N+!1<fr;e}hl{JigC<y9(`%Kb^+tCGGz1B(F#c^e$Fm}4QLI8&yf_5?@O*e$<u;BO#$qhH5lxi77i_h0nU+o18x*q&N4mCa=pmCyNrMVYge6;;rge5s75>I>CWE6gp)0AQrf?@0FPOI5{SCiUibm>H*G<U?0uL#?%k#DVO89|ml0VKvbM?u=)1d*%7t9jV&;^}e%0G4nKkn223VXS@{V3C>+B6@zyS{?oK{!$koJ>}*yiV|^$2_ujG7Pc<A?>3BQ`x4=6((C0v2-c1B*naQ4*+A*7FgG4JBru4g7Hppyu}ZmSMLBHmW8!z6jU8oWh*lEdq}peK1eAA?!k%Zb!h%Ge`cKE@V5pEbf3f?@k5=JuVH7to<4`}#kbHoY84(_k)QOK)Yyi67w;V~?Oq*;4+yPC{@a1^{utiK<C-6=Iq6V2Fj57(qc3{BST2<!<-&7}Bb&}NwPV1gBhGnp72rK~_%nuP8xpSfI#X-jQVVJp1ak7z3gIPLChQ@YeimYmx(C2VZY0tN+tjCfvqhNSVKF}lh$lL&3pFT;_d*9~fo5H_MDMfu+at-S@I6dmzAMU?+bCv)`>VZM(UmEWm$>rgPqBN=on7qz6q+bIQRf%BRd+2S-Q3b3PtOaEJK3ME13*Z)aB#SQlp1JR;VONCucKyWlbLAV5Jne?)$U)nL+r&7;N>7wF6~v5QUGm|Y&yh}xHfs7D%VpM&<5Z1+5|~Je|t#v0h>mQIl)S&KwAdMf`XtxJDR$6{Yt+|vQ9MG*!niDl-nF!M!}7cQ$iYu3~JTHS<N-Co{56ANJ@z|?GE7(pY0%fJRQ(^J>HU3-f4qPl`9q-{ED6tO)#fY{HrPuDCFPb#xh`f$7f)6+Xu)V)|0n@nd^b%u-Wmee@Z6oJ%;jihDcz+;Av_0Khml?%`?p$$!9Kw%jgB`MIZYSJX-cGJHDy|eAi@phuFj+nmD>2(}cqTH`IK)m<=ngZbf_sIP(Yc98x1CnOSU?^)0J9@S@?jgw;$!Uto^Q6}&qwZox~V;b+CGO-i2`HpDepZvLbAOu#xQBGeeS{37hlHF?WD8>KV458AeAMYzLUbn_CFp}p(GMP>i%)I{z24f@m~xFrEZ0w%i>B?LRPD7I)*+Okl?BiGAk&988nY2ed%2Qyj%pgl&Z)3^xWwiAtHa``055Tuid{q;PyNeCA`e`~da@a5A>XC-Q@ix2F;dxB};I4~FjAH-g>l#ab3q6gWH1!5auC7yc~>^(x$iyPgKqCo6lXY^G(07e^P3}HZ+KQnz7flwQ$M_h5t!HkT1biP#`K{^fX+NSc<W3FhoFV6}_-Ao|h**J+Y*<nl=1plOP&zFvG<0f)aHgrr%-fk2R3U9N205P8if2?#g(a=TS-*x#`@QAwSx5mqhAoByUxMOiB?LA!V7FfF^N!IQl%xiOBubZvcpRqQqbDp+P7IXfgGGA$?8x!}tY=Y1?n_5zs(!0+Vh2uCM@hi=0b-*^il$=V^^wYd?S*oA01B$ag4|l!UVfVAFFod$Q@Q6j_I0C6$664L=j|i3?Z?ZU}!1t)+*r@C^f*+8nVcVdD4VBfQF=ltkfjyz6&l|2fv~XvU@&u&K%b6v{t|9Pd(tMm8$6lM6nqC+S9Y)Y(4uvRC|7c}LEY$c-2luIv2@!I3<_Clw#>8U#_KJD$?ppr5>RHz90xLmBQQU#bs&Lt=by{3Os*!7b;jQd*T7lldNANsZ>Bn0GB0bYzF5-<aurPK#xE`CAN#iPdE2bJr>4DSD%~SDOpnw(c___vS50S;&z>$j7dip!HBM!Z-F^~D1ZfCKauZddepyfTj#Xd;B2F_RO?bDE;o`7vFy)0n>xzoG1&Qo*@<+tebxRIo7su3{y)KIEFI~-A$4Pv=h;>3p94`|KX;89x^9-I^^K3Dg{-6mfwPbS*d5hv;~xRI(_#-hN&#|cnWm3vnfN^y9)<x6XpP=+p{h&XFy<W>tH+7ByT@=BLp1YSmRuPA2EE(v&g9N^Itz!Nv<-<o>{ax~UH+lN1YV(u6LX|8r3qIts=j026x<$VU9LjAz(Cotj$KR!Y&Bcn+O%N|=655+?7l7@S%yPwB?Sbb&fN=V<gE^i2GI{#3S!YZ1406q0nyivQNJ5`wG<X?cran5JVPk6JW4CyKZ{~(5?9W9&hgHIKCoDXv)fLkQ99_)T(hE$YXGO{d78~p0cVCgeUf|iV<sj;FP%<}Ano|TvWHnS3t5J@pj{x%fxZ23yb$P{{x#nL(ubr0afeR@p9(<IU&?3<}ds-f3&eQFiVkv^dDc?xdrRX)xXZ6tqnvgx(SMWKrHOvAsr)f_j)j*IqKW-lV%S?WBP8XE-;6f2mhEMg^9fsl}S>}4<J_;Ag+H}f^Dl<(Z_9Y7xmD(2Jch1&s@W+>#c^Y9Q(>M-Hi%}I`xj7Dnkbh#Lq3n#{nbpb)(iifBLA701Lm<^Jx|9EL0uS+l75wrar2a4;2%(^8gyC^8!$1Vg_+CbH#r=-4=cG-(l3fu~%ENTV={klJ70h5Lzy7#(2LL$RQll;GhW=6wzM>8`6Xw4%hv45@gDZ-1@j2Wn1wXCdgy<hS#SOdfR3HfoVgqHH+jt~7cDl(Uh50*;v3udgBbixDO5J>V`ka+7sUHQxwBHojcZ9s4z>>oM8h29~|-~Ag)HI=pkTZX<6&(&<d+%D7a%<}{$|0OVQMMs7mp&|WM*_NiQ=UNF~lq<@D6$~}33MXoG?yn<HYO_{nv1ztk3?jkkDEO7g0VSreKucNN<Y?VNi?)sDBD`g#gZnH8lJ(Kw-)z^wR^0zRuznf-B+wz#=X2vlgu#Uc1@;%nxPn0naH}!33#p{A^AOFdr^%LqIE3WD)B(+{jEh0v1vKo4aF=k}^H-O&;q9Cj8$@$@l}h_C$bhsCFM3J1l--8<iI><s9+wVhFb*5l+29>N{;|a0!N-jzUU71J!8ZhDWS2%&4a1@HerRZW^6_rSZSz#IDivROgP<m)trYj7$RLK+T7cQ~AQk@4?6iw9d6+JWlwa^{E8sz}nY~FMLE1pPyepvR^xt?&(`f#7?#R1!3hE6^mj%5I_M30p5ZsFrJd&bhS$mdSVp<KMpzTshb94V7swyL3|LsDnjKzvrG;K0EDO%9Uk@UdM<R-Fi;QDrNU5fa5oRn9pXMs!+i}eo5;ONJ9*fU~1hi^-S!rr-Kg7}OfHoxdk3uf1}tj{7G!mkl8bp7PJgsK!4y|MY@HDHkGP7+mm?ffnMqE_Ma^5~qz4+LxnMti$vVqbF*a|Wsi5{QmJWv}+u$W9++x%XfI;)S<0aUd5aYuRsm0{&H+$+pu^EWTe#y35R!*O-5Nv+-U>y!byc6}b+1TV~rUD0G0yl!0iy{z}XSG{3~`3xoIZe-_}i{l+hyydYwspq7PIqTYQ-WOc9s0FW0Zqus4XM1+Gzu!&5I^B}?`9gzIHlM+XAgZ9ng4^%o`!#mmUMCLF9hRc{jc_S6sQ4p;IU#>{n6~SP4<uDX<>IupkA#p_s__-p@rX4?GOB!DVUlx9jTT+N+nzo%KTpy*V;IDjr?h$|&fnzP@r<o+s?Ps!zgP}<(ts1ce@CJQ;hWO)A@-K@)W+YEYoaew0%(eK!75ZYyLRN3-<Zy5Han_BzItPcLS!2=ys=asenDtU$Q;=85fvn@Y0o8&^0<IStLxopXF>5`nmpn6Q(9m-0?cQ%EY^Y58A6Lh;38@}z7$FVQS{4`r8tKoV4t+Vd&qGta_^I+eRWfCeMGetian+Gjad>=y1h?nJR%+jw0GQcVZG5|r7r%P$HC^12Ai)><z{;f%a_E3ac~eu8eL_Wc^JE*Gn{yUX3BPQ<gljyy0xRZ&M+hp&+=8Q**~bl`$1BEO)+zQoUweuM7$nmSfjZ^iG{=(6m~xMY8=0sHw<_n%x#jZLW}g{^pqy)oIpQn$-ABz>xBL>4+7q8wRTCP}Q)dQ{EDl?S0!(A^ndpl{d;+*$35j;<1v0|`P*J7P7)s_egsHKFvzw0?x2<3(SPg|uDSzLdW-)*)gVFtW)qX3^iDeNKx*;EiYvur?3Kv+oZI8NQpBk#Xj90Uk;^Vue?D5)hhaH$VA1Ta*5f!;=_%YTa&JJl`7U$h@$kQ-k<)&abiRYALC9Z4jOl|RgKz2}J09Du(nldde`a{fdJ~RYgda^lkAq&Jd!x-1PlJ8mTgQM>RfXMgDqcE(QPinC5&?rHjb|L@8H+Jy1?kWr`E%A1+(IjIHj()%yMP@MJ?4+*s;N298RjF{;qPFr}13IVpM=6AcTFXfu<-I>Czwf?V^NGq`pPM#Qw^{#ZMafTxT(|J2lgMr>m^!c)JPSf!;~2@G(%U#5WsEGoIufFq&g^DqA#`?f;Qm#nr~(sSL&_VH5KJ$sS=ubPT`l06{uZfa!<O~FxxX6-O3hNZ60WweDBxa3Uq&+%!s1WW!)ef(pQjAhDil_Cqj?l$Db?4>aIpJ1`IQ4Pl>CTezJm|Tsju9!LKNv|IW^h$;K`L68|S;JkrZ!5C)f~~W~uXcA&uH7O%LFSEQZ~>#kx96t*wmKw=HYyHeW2g74KEL#O0oahi@Wg=T{Awqqt_{i9na9t^`Cfp-=q_M%x@yl?OnY^8ZS-a~00LN#qb7`8&78W(wFX;GyuDCH@zVV=DwV-<J7?GgUdtN<5Z7**|H|<M8gR$ucRg&(|PCwCL$m*<<uTM^<}h9iVCDh)h;=60Z2CQA~xeZj+)~urOVf|FGB?y^r%AdC2mWHXXoiF4Ift?*xf|ENkJ<)aWYQH_T0CVZ$_%mVVgxcXLpuR~1>9#H+oL&d&3RMUUcwX~7`Bl6Kcn>NhFqyoWhGHARNI63kLk$yqYb^~`p;4P|*KPJ~E&_(V3k`eiX&?((BB(v<Ni1RNp>hZ8@hA)AQ{OdC6xmWGEhELOgawP-q<-*oy8^r@{;+6aZJhng?9O<i6P_zRW`&v=s~7_ZKzR%TnuwDI);<=O20X?%6Em9ruEgn!ixYAM4@WV_uJ9O(csOd`oHk8bfedMizEnm9b5J2|WCeX?E9*s4PAMs()Lsd5t+I33v|J64li93TcI6fj|5Y}aIh-GOz0qvX|*yH8f5-v`XbT2UkE$EqogDn#7?2{1F;3Czsx&N`l>|Jg$ZoxmiinoUuJR8M&eUU&fW>I@4A=~WWgO$_l_VMC53UVd%<8H8zJDtxUF%JWL8zG%^fnUIY}=ZL`r;9QaSU+m7Hy9L=Apr~=){VL=VPW8^BwJ$jftNnznX@Wle>3sEJpjAd_oi#GntyugIz-UqkX7z@ho!$4qyHc2Z>PG82xVL=cEiF4V*ckiO?#T%NB?DOxCyZ<NwdPubnvZ&P8VCU>H+pj^)*RA&%cfIL0Jf3pN7UPhD4A`Qzl-obF&w-_Knb%lLECFssx>rs*=Ui?%rlgFP5O&fYc6VXZB9*;^QG|j)eDs+?-UTvf>1I{_?-Mp)ZjIe&T}ekTZZz>&W6vw`?B&zR=w^(GrcO$N$(84A_bqmizDX_iN}|Qb~Zz=kJpO6zy^X?ScfLc>|Cm4CNE;AVG@Is10j8L4>c<|VhU|6lgjI_$P1T5t&#V}WIMD*48KtX2Lxbfrpia(*xV(q_LVi+dCAeKe<mN_Cyu=y=F9!!fPElfCGY7GI7~8hrS|^7zLFr=j(fiOT)glyAxA<SvOL<^kyJIid!?LDNZ^00IPacQU=5-pei;eQY7o$fFD*FZ8}^dHLtk@Br)e#v9^R{OW1_Dn4ZkG*%sb<jyYG#M6=O|e%;>;IG0jtVb?B7XnJa@Q0vSvtaN@~_ki-7(ZFS=ve`Tc$Zfy;6KJMa*2JH^$Nk~=*R5I6SC=(*D_d@8HWUcET_v#;eFaZ{10L&jIk9=ujecG$|bTSZmU}BRP>gewm7tALq#yQBPE_<T@k}h24FV<|>39Jtc1~)~n-jfJkAZZIWKB5AUc<}8mt9%ocOh9KHPrNeF{3VPRc0Ah2yf7aRg}^B4zCl^np5^?+>3tzQ1an4ACKaVTwtwrc1s$sKuEi4}1CoZW*4kdFk;`&_$&qmO;r1&i1PGw03I>AWDITI1FE&3ARHQny5_<FnI>r+wA0z(m3+JpeiHR+IKCLsSj==uWVjnCn&BrM@Df`#3HtXi~A|6#w2fT2!%*7zri%k7-Amz4$H6n*D`$)od>%zFMNObv+NaJdVXf#d?IsYne`{}fZ)iT6Hgg}q4a!|TJr$oz?q3^6s_CId|lDfbj*NElgnN%IaajzUB!o=xDv29aH4%wO-UxiwgS8wY$Ng~+GIg-)9bC1E2F(Xm4P&K3)yF1;7n@E<wTV~Ck%8n62?6xOwzs~`c<>`SK;)tr6LcuRIliQkbJ@#g*DZ7&SOZ3utCWvv<fo_bkyd1N<XCXPlSXMS@RMX_nl)BEz7qddKh$~x|x${8y*q!N3=%s59(*b11@MXLnnONs?928h%fJWJe9I*Y1zIUy_@}YuXR0@E5_xOfNoCetl5!m0^#2y!dHDqb4WQEG0ETM(4!C1lY)93`#KI4MX8T!iAMYpB=P%EfWOA+~D#3ea2D;9*WEsa!I!wjN7tahnmirvk+#n>LjUMTkY-Wef}l3U4*4={3oK(H@MA`DTdwn%RZ#V2JL4dJ)=kX#QjMg5c`9;~}w7$j>q((u)s1C+5qcBeTSmXeXQb8&wUQJcq8&AorQI%pB$-aGF4x?yocrGED}<K=_V+^FE@-+^RJ^m~OH{0eM|)TdT$VPreh4t28c)JcBPy;<FP?Al~H3*lJ&hiV~agqUEmi~42itvoD2e(H%t+Y}YgSOm)6_SKHmLH~kG&<nc^KXtQ|RI25_Lb7Wj59mxvZnrWm3{FHL#5p#N*KW~XKez6ZVj38gaieWTK6WB}V!a{%X}CxK72N5iC@&xg3(z^G7KAu;skp%j*9ytc7)I|3p<LgX*>mqL4mRCaiBNcgj?Rfom(L~Z6M=>hNz^x~p(+Hvmw{`An`lt&n1L7w>##Fs_KJ@@$#0@JD1HIVHE4?40F7Ezd&6oHExS4<&qxdm*TeOORDev#4e}8f=lu9FnoK3l_)IFPQwC?n6ry)G!)H}mYy&E&IHl~cvWFccztbSZK|PMl&4by=m_R&fZ<=sAGMfgGAmufB({W5r_{C-Dm99}Kdrg#*rH^)ky`KJsPj2+$w1P^C|EJ0#SXV8`dkolD0(h6yG*;uce~a{XnPocrkll5`KJhZ!)BM*Hn=aJ-u${G4(18Cj`)a?k7f?g`!_Q{-LJi_RJ0V53YRc1gcxdH<8E*<AWKAtuNJUGIbA3Q-Xy@tiX4iDjMAt0OV>%9JX@{1;Qbe{Br14$TSMWb}ZtCMjx(g;uqS^%KY|8nJS2srfv{OBy@hE_#&|Jh3r|Z!AVx+mqEpxVGU(?h4GJw@TD;sBc?)f)snz=pc75V>YOu8V^=|QG1=A&mrjs3vNuWn*s!Cu0clEkzFGk$nNtPl8J?pe#HvOX{5UW;IyZ1nV1lq|4ou;Rvq5?TjxaV4foF-5NdHaWhr<iIedrM6pf;<Il*M3YQcq>ze%tOoV;P_0rRxR@omTN(`UodmPn3;7}B3`KAmKq|4w`GvG6?paNA8{pc|&q|c9v8njF0j4vEQr@1|0W@WQ5NnF|hm>|!8JHN$vJqNkb@&6+h2fBS^D7zO61nL>^n6~w;w*rX<s_42E1>^JQgY0e!x3G(!w<fP$mu9U*{{R3RC<!UE-mXvZ5r)iU6Dj*uF6MTV$!tE(7zN~+O^Z3adLfiPmOgzH+dNCT(G=#dbc?GskL9|14jHW3dOt<30tyZ&tEv;S{nGsmc*Vf&JF}tn6*vF@Co(3x)GC55ZVUp!PZzyoMgpCoRA7@BtYPc5<K>2IBS+jO5!<^`{90{BValFBN;A;T-+Hm%Lb{z`FzPRd~CK!9knH*Pfq7BNraS71R>w!3n7|Fe>uK8*+bBhU!>L6{HggPnL$_XXefD)T7@8Y>>hmyzk3%Zlrep<)w+ksy(`QfxrD06@_47Dg#r5s0@meYhIm*>63xu$Sjf`_duXwdYXSt!STRwQHsA#c;w%A|hfL<n`Y=Z^8A*6)R3hJ#0VQ61IMTj07H}}JlphSeFKNnrOGzbSv-s|53}TjU@8LUXmSF(d?2QX%!yDaw`*OTox0o$Z7~85H18~l5z9`ogmM){>zNV)%La-pxg9@Exjh>=gD}?>CB`0%-+?c03Z3p<cHz!V`)f>_~1e5@beC0IA0rg>1fdSse>-P3Sj7h+5TlEt+%7AWd*39A7a}H`KebLv+idNk*MBwpX-2uclu&AX7^p^Usas;ruDT>A{&zs8T@=z!rw0S>tY_BB03mFd&`bPs=Su7IZ39}bg7ALUhhO&uq%}h`fq758TjC3kfJ|h&GD?C+^%Y?c4`7g}BT}SqJ&q*2YnBex9zo*cYFR-B2I2i250zm0#tP=_*;9&)XCU^6$p|a$k<VUr~!G7)`hK9^G`uQRer&;KMsurT?I?C(yc|t)xKz@<NBC>O-M-0->EN*h1qM9u`@VNcPe**+EnqVNz0uBA@RiMByVO^gLrh+j_O|iEX>h{)@>6+;i><}0b^To-wCu8o#d24Cx!pWdJG@5p~y9C?|{~RdZ>G0O#RCHlKDRp<AAsG|8>=tm^EVx|+uIzwwZGNQUr8Eu!9VC>(0pGhH;1Ki+-dp_Y&gk*}^+{cbzltQWD+@fg!zNTa-w4W>4X3^FwcHbn(q*SV1!|<A+q4BMzc$5Nycv9#Q3Q!Y!EQMta@P_oC}ImJG3`Bs8y-knrUnOw&$6m=R4_u$$X?+^FSXAc$+6&(?lU_%Yy%%jP(Ufz1Iwr`2RNO1!WiX}QUKI-VjoE-9hJcIB5CI~x6PNz1IGAREA(<DI9=Cp*j{+kMZGD;nd|4`>0s!w-Joh-xySY6JX+G>*+R>z^FWIG?7R74J_yQ<kE@i_upW!|+!`7!)$i=%+S!xyRftqaz-PHuH>Z}9;5j~$*yK0=e+$u+_`+-EWfR-wc2yv56+SSd`dVY7@eSu|LgVp8ZhDL1M#_`TnQaNR<I?y&a3hmIX0K|~1y8i<%-zAd+3Lx(Pn=mZ9^VoLoj^2dd8S~PQOb<?Dfe@7v%g?qmQmHi_^zvfpM^E~8tt%c;d=G66Dhcgq<$-sp0);_SGdd0GrTqE^_ZINDGRJr|MOcY!z&~xp%#lp>hS>7?g@fr)e;)EE2DY=fp|_Orab9l-z^$KWKzC{!n4QNSf)OPRv0CF=sf+ArkUBO@=)}$AtI^oS6@wJfAPfd`;N!}@*YM^ssW7@e;IRDC7@kq$38aRFC}UJ2&;T355q|Eo?!F|6PsQP-7E}R$HX0Wd|a_+cw(sNJ9fpTqk-CLt%m3Rxsd|ZVsCw0%gXAxQD6N(80kM*&K|693!zLB9Xyv{-=}lbzUiS4^hX5!FnFyX2ESre8^>;r9`GIzC~|r&H>ca89RBjr=u-9AXd<%!&6s{qJ))=#vw)aUZohgdD5UJWwl_61Y>5gA8!z#G8*4a!qU5*H;40C<?1L-Wf0j95iD-E&N@!~S^R*Yy1Aj=wE2-UnCgHG}c$-tyDKM(6?1sT#@x6CH)+u?l`c&eUs!&v=<(KTB5mi{C5!#c7(qI}s#Fy<=KuA2|G8=5n@3uCYY5EI(T4}HmGF)9h&M{OmOVl9|tJzjYKhyj}pr4|4v-o<4sQnLB==)jw`6{oVfYmnlHlK_&ruAP=I`pzJrHo|2*HU@F;vN$}M770%w(fv0QpS`~n*1yOWy7QfD>+*ba`~K>A^U^?S^5le6Z%^Fhheqzg(9x8FCqwR(;PoLwaBA(vl-#3Gh!q7avP?3A~>)iHa8l>^p?dv(j+*vPRyxXlTdw$SZU%+j$YZlQt<y!fs^X4+cH@wQYxNe3-4{ry@X1}D!PCaO5KR{%u#&`dsNCZLc6#j6lOflEp@995!RdEGX8{P>80MbB}+9g&eG+aY&4zi297HxS_|N`ZPJ`ZQmm%Z9lW~mHk5b9+cg}es2{}pWEQ^KxL4u41^T~H*Jo}u6x#Ixx1N8)*u>AyMIT@c$Rx4<Jj*hZ$@bam+>Q)I*y2)h<8XKdAas;*Bn9VcFc_@_7h8$nJ@R18*DtwE!1r*K7n`^64D`#Kmn6o-_Vj_i+N?j}cey675T-}n9?a4NK2~>2?S(&CAFt+j{(=htgWZVVW(Y2NRZsn;X6E4b(8HS6Z<IL7Y#Ql-5p)`50KcB{aey_)-vaX$EyBk4vhnm%4wBik@?#h$I&Ful>jVm60VtZJb^z0g3b{!Q%ZilVpwqeJ%YJbMiGerKeo0i~WyWweO0sR*-h)I7s<8=8Cs9}W65Db(NMvM1a6wNMs2ZF^WOXneM2NCaJPezY@2ac>x?Ev4l(cUGoX(IWM$LwiHFS{;wPfl%S`RUOo260Vb0PK)&y8(^X!bjp3^EdAc)mvpLGETl94b=EAL)nGa!wj=+$iTEnA2UFXwPUan<MF^4nK#Kw$I{e9f?9R%EJv4^e}p+x)O%a|LPQI<ycD<FW_sixa;x}X>*X=jw7a2DBE@5At&SF4C`N8vXXopg%Z_RYz_X?BZaK{ctMp>8^jyK{*N9{w83Md)sddMcq~lMJX0``c@<<$i&0pf&i;5cD@1B%<-?x4)qxGfZtP9fE{W%Uqq(Fe@A3dFW0vF){ia=6ifu<j8|5p6Qmrw6H}U5bsZAsdZFACm5kQ8yJHOjkS6*ry(u3r>`e@@imVp7oR8`LGX(2$Kp?c6w8D;b5Ge=Fn>4h+(iu7?N0y{~aZST{v-DlLvgz15>*Hzr3C@Jo+!XMf5XaWN}F5@0J?ZN^p@K2KoP*P+a=?ZB97g}-969+!JI?gdIOP>$sTy6&r0p^l`a+#VzJ_H&RLx;6z5CV0x%&ru|OUzGc5%kU<_sn~H?R*B7{L%<R5{U-f|F|w&KE(2F3TRjE8UeVP9C#YJ9?`~AZOiI71F|F(Hx~UPF899(Py-<qTw!y@HM~^K`|$tik?7nu=VZGIz|4tXF_I|JE<|t;mcMf%g+&GSCh-|pic*M%9;3_HU3l5m237cAjnzmTXm(?b6Kgiq{J!SLg4PLqo;4@Sv*nL@<MTEiThp3I)KUD%4OUvN!IZ$Zx$9Ja<S<;tZ?=5sYy|Qj08`UJ8{(A7aV&0IPbpT^01Ov_^f39-HM`>C{x#`6cy@m-`iq}UOkS30`6COJI&+q@6>RW5UX9P&>j^93Dy6UWnhr|1m;MV{=^BA(%K)AYU{LtADwm-&60_(w*yE%xWF6HbZ9STU#4KCmmHYj}$tk!cy)YpjM>bM8#2q!_vL+#{&o|e{v|)kB81Nhu&W{p|h}9LmvgfAYqkjR{N9!;XXQ(%>_IZ?!i9FWtrShc9obK5$2<*TLX_QCs6ab2$C+q5*AIGgxPI^k@b2*r`hBIWb_;H~|u;XR3YOE2O3PUOP>U)+lTya!FT2Rrkd&@?B0SQH%u9z=9CL^MgZhA_+WPbE7X)nx89+j0l0P9sq@@?vBrIrS<FPw*giSgC22{kXd`t<n^2$?aju4x{(XWo|iB}#eI{=*{K7eg&HcRpm&n!N-tYN?fTGhil$&a#W<TkfR4IF1n;JkUmI?$R8<VVH0xfhkx~^LVhzSn&d|n&(-t<ZiZ2Vdj~I%JdbhM;an?Q>T0J2|VjS^Abd$S1+5?F&%kHAHxtSA#2qbv1cGio>s=lT}|foC5|WC_`|kol}IO4eh|!o>*o!#R{D8@BG<?sF!aC4c)BBybQi#VS#Ix=um0s9I6#T)xHR0wxIzw=kV35DVEQB^J~dN<Yv9Br|C_UxGwsF88|u8cvd5oBfzV7TJ$E9$<Zt$YLrn<2t4=9nopQ598IXwDZTH_?<z14svetigpw|3V#98+apgTL6LP5hog;@jIucJcT-obJ=3DU)S6C)=&#|_-1lB#$!i`5r{T-J<;g`Ak2&RNwt>34X>R^XkW!&VEprwDsl-p{e*I1xKYgcSL$!pFE95gDJvtEi)rnc4NrXN4`gM$jT#rGEopCt_A+Dd*ymfS1rF8Cc4Uvq<dLYmW=*vTbm<xB66iJeBw&g@}#8)?wcL_-hMx%mQL(>Vk1-7lA~-Q|`*TYDiUehAYhyNn7&*jh+n?qDd>Efa0GJshnD00ta;k1gnvpa&;sw+E12G#25VmNr5XF*H1+``aA<aoR&7gRW1qJ?4QCwZ|PEV=Mu*A;^22aPe$n<(1Y{F*a|eWwbkZ9gz#Apm<<oUb;X1`K;q$fWM+FSh1Tp{#ZkK_eu@Rg`EG^Eizc@&L0kTUAEe7k(M!Z2@rMe2tDm3Gp0y6RJ=T78q)hVoZox{3HFo5sLQ(ZwKHR*5;&9}%nOf0ME#KV)qppsR^;*G|hEU4Zwoi6Xo}*H!8Sv-wm^EIFP%lf&Z|e5YraSFl^pl_o$s~q@S#w5>L(e0%0XRHzB1o|B-|k8GOt{KZ9_=W~g^UI!NY>WazYAner*8^%%a@s6Ne@)G#zMax1D9*=T2LrJVJauX?!fEb)NMlS*(jY21_c4Uh@Q+n635^j<(gcsb`2^==#jzQ>X6(=dou=USjhlwO>r`mE`Uz)PUjiPb9;vaPN~>HG{VF3Q74lqZU3*wE_aqQ264W?*r3H_?|t{xe!w*<keIeD2kS@jx!=#c$J&VQhD=hyYVLABg}-R88K3WJym8T?9>@C<9Z@DL<Y8Z=Ra@$6>LnsX4X-yg5@?ewqbPijDSInO{ARLudzuY_akK-lRcD_M)vQ4i*mvHjU%ET=|4dMw`~ML0N7<vN=ml_Uo?O;o0oFJtP<m#!Q`I*21s_{fHclnRGR~9@_M~L#BA>B>jjg*0(!H!Y`kY#2a?7DP<v6|_;nkn$qAGeWgWAjaZEsAP{DW+)v1Y0d&<8sq?5{#fZtpkBq-UUMKCE5#>}N*}2Au22_^#I_iTT)<_tbr#85CH&aXB)z#!5{VBsWqk{SA3g4Jw)ZWik{$%yGzaG=Z3fK&!bVO4+R*r5we>YnmkEE!;`+7P#Xbi@r<C_azUN$mUr1g^r>r5*qe7*QFT28JiNFxD$lqFETakIDz`3?46B_3R;8AgbDEFQC%3_!PK@@2ix=5w?u;hSv5mQeU7g^DE=G4(Gxxk>+xwj-S{vldf#~lz|0<C+{XWJVN;p6VFenn%z`kw3T~~WUGnv1<WM$PMN_6WAPXiLQlin8c3um?918p?yZk$;{C%0s`+U;(eMqvu%od7xAe9~MVa*^X^0}y2@n4%=dMllqf3-Kf+PlEEMIZ9BD1aB{F|O^~>t;Y@{gDfxX$g3#yeC0u!xHmFNYXzK5N2bShgax+a{qULb9JD<Zn@U!7c7Gmdjol({F3U)*v$K(kp`VvEE!MLd`9;Z)O%}+Tn{5gw*(o$8Aw@Di}tc6>f3-hA@Bp28#K8msI9m@-s_1%%525GB0~LY>Klx9pazFfVepfgq-!BBCEO)kEfy?gk+>H21h_Tz+`FMr`{i&DAe%$g?7RgB=Er))C9i@%-I>7`C|_7$ebx+^)^L*?Z3+h8e+dsx9+<WR>=ZO3NORgi!A{#aybRCVTBf6-PMvN!!!%_c0NkUHKaM+4NI$-`6X_Fd&M;vXIA~ov>NHX8XgUpytNLSE9j+>DsR}RY=c>vqicj}!6)|(X6(C#OB1I?c`~c#%>p<L<1|nXA4)rk5G1A!^SgMw!t=|D1q~@VFtw5kPSbG|ROa8f<0~NX~$L`zKaQ|t;##F<{zJE`nEOAm1@#Y~+O*~P&1P8vaay6cl$nu8%9a}S2SCtdIf~D?|OiULODYsMRc>P}Gn_`xex1`N6u`$~`BX;^lUFmdT4WQsr#3<l#CelP@zW;FtF_jsaBEl~f-b*5Pk*>`A0&R3ld=RBcmTcj|grH75a|<w@fpIM{P#OyZQ&`OG#Ql~fI1Y@QhaBxlmXFu6YU-HF_H#CNR-vD^_lyrK^b{fdID-cR$TKa&;U_8TY8D#6wHAAe=;f2YN4ILBS;JraQQYoURtVk60?w7^=zyR3?z<+COeyq?F4(B%Z2|~p&-m2Uyy+;fLvE`HxV2KrQdZ03R&0l<9)^nAKx^M-dXePu8!LIi<d$BgPDIbl4IG-ztYS(o+mvk*Np#w6Q9oJqKU)oU=>k?4<i(*Mg`4cIB&=Bw&1HuvTNGD)Tff`Hf82>?RMy`TBR$iBGu~9O<n?y}KD%I@@bMk`3!b3+`D2y{`gqZ66Mp+`+8RE{s}7rz+aRCo5yQwfzXu&7#@&|OGypu+N1>LvMwag*I7O)Z2)(6_!%46K=T4s<gwdMAXHA`Q=MxM*6b$MwZ3zs&F=(HN0eaB&Pj|oV+d?J@5__t!xXVPSlY+_ba#^Q>qa8CpaLaTqZJ%Qi?xz=fAot(Dw|QR*E;2v|oj6yTA>h<7uUq&Uk2mpPXePW<^CBk!Hyj_$0l$C5L+4$WQxME9HHm{s7dqK~hIpzBaDH3HUt8HQ{1t2H5?+^K>W5iJ<e>c!It2_rHc*jolSnPT%b)XNJ#e_Xp(CN89l?X(qlcSId7Uh7W<yykUXj=x2J7wwIJBTQ)3xW1;S(PaxIC9@L2>sZY*jY|%V?m_oh11{%7qlV=lWd~au|Tei#!&NcAa|JG?QUmiOkj{Z2QwM2kUvNhzYw6e+<ev+^#s8Iwalw@NnOkjAe0zK%lhy@Zk5I$oou<3|Ku+UXI~n5L25b38VI#(6_Z2kFK^1*D&OYwVa=^WJwdvS(D&tI1Swkd5Je-L@$fFd5(+YlW-&Awucl*j@IsAsQVS|B;tXFY>vOJXJPtZd~No}$AVSz2s-bxjSp2dHh!ZtPARpp0h5)U-k19NScKn<C*%OIOzckT3HgvOR@UPed6&5MUEyBjq=@jjatSsvqhG|GJF3N`m-zP^GBi9}zURq9qx#sF>^6dV!;UFHOBv!elEBTn8<3{s;CI-^P7sRMH;&?AK49=R03y&0{G1}3KcS9l=MiAz@c0a1bf+ugUr+nM8W16tC?=yIW-x2xvadf)x}eg;VRfBz^_d|h{^fWh0pGxX7>`1I^NsxW>M+bL!W4V`V)Vq35iO7<f2_a(Lq!WGlOj_b$JgwLQpxsUL+HZSy$fG@8!(zYFW0Zvg$U7%5)8M=*Inemp-a7Ws&~0qS=si<cq7;UGCQshQ;sB<=Y1+>uU@C{5Fb_CINSQKk3>yEWMv8|<1diW3WcI^sA0n(++h)j!#bQ?Zq55f>w5DKD#&%L*qS#=O##?0JdJu#0RUklMvvI=SXVB;#fdyvH7c;q{~k5Iw&AHM{|THSlIwF1t#%U>ul;hX&=FdC_1M+eO_ZX++@6CccZQ@_o(VI9w9o<o9B_}J^Ia#GfdNqTQ*>}apqypH$ecX#_RPdgUJmMkbQJ1sxqQ;%v&_5Ef0(tIvnX_r^2iKUBGhK-Ep$AC#mETD8Cl;^vRS91`(F7et{81cQ8k~mNZ6)EO^>S;`et(Ng}CFd&-m1zZ@#&vPK*!yD_VAu{MOo2n?S8>g1OQP678acds<0xoRQ3+pwxgQLt8V+8zCa)cr`(5(iFo|MT6mv_5E?EqYU;t_4&&sq(_*|F@7M2Jfo*>mXl0&FcG7<W4d)pE?IC~y15(5n=QRk>E$J@Yh-1j-eacjbdLPWH11!N^6-L=nGy2~Qy=*D(eNc64^M61voBVF^2!v5`CUq(<_Of6s$95cgd!``g=K}M@&tixFknBH!TQ&Sm183HBc&a$hXEL-$hX%9L(EQpfi|{Q*)N@A5q%16d)8i!I#88PFD^uH04}u=xfAQANc$7<TMRGjKE|i{CU>*eL(sWhH)$Wx3*);)Vv4H~{}Zk%K=M_iu6s>O)BHdfO1JRSTjL9V9~Z|uH4c9Rg_W$MqHD-?Q$2~hp&&Q!28agxQ2u`j&Hs$5Er2Wnevc8IJh^1LPRvKyQ8x-|BYP2ww6g5~OP2S>Gxo~hP|{BjNlDd%VD;5B`4l1G`Wc8<k+Jd98rSt-C6Fy13|fG7A7CsC6I<FsE1u>>0=K3ic~%4Hk0_5~IlPWO!GZ)0hn~}>qCX7%&fT-8;v@Js+%4D;tL6=<x9#unAXj7lBs|1|aLYY-%yRrMJ7ntbmDWa$1aR(iygR`Et_Uhw)7f2-qy?_Z=sZ?KVoA4c@2ADG`L2mdus8@8{ZojCe+a{)cri~YRELy~xbjmd-2Jk`8T2-J*I_dF*K6QFyce2gm^^vDt_TQ+!fsg+YY3bwB;~U$xvU)m<M32LU>-(COF_sraBKxoD6Lq^IJrJ6KF1pJujLs)miCMU6AN4w>EX;fHJvo`GOUX%s9FS!D+Ia2h4XjR{1ZI;>?<AV!==iI&M)Zyzq{Vwv|3V_Q1HMzFgOa&ck**_G`Wq+u7q@xSqC&yB%dPo;g8lXGfSy`_EH)^gFaCW9qvAId*#>C$649a(kZw|1T5=HL3wr-5Df;-&^(?VZTlGjldOxp6M|wJ4%xcV2~g++L(0}FL;gXRADtA*oL>v%d9hRHhm$Q0cBJ9y{GiavLpXHJHR10f+A~t`4f$Rvmw!KI9=8)Z)sp<4s92Y2Z;wP9+04c(FJ==b)S5@$uroMETp_cN#T$Wh1^}TLtSGGlJSuJ6K;&TEgQ4*CYWr8A>7QppwOh#-h)#0xHQ+G?4M}<mO{Z<;rG4y6Bi*E&PQ58XQ)yYZ(UXIn1vt^O#*Ctdw*Kw*9_?xUrI=Kl62}KsqxZ&Kq5KIZOZgQ&EK>Ka7QkA>1%Cs#8xiQKT2xez|LlUu-NyT}kxg#P?}PcZ>MMQ1x<ce%)P|KOe4Cg9>&VH=dt%~8#!sjvhQ}cJr_%2ueiXLbB~C9w2LsZ{BsGW<`)w8+B}ODytrdZC!i|9O0}Pyg28PB2r4A9)lIvx2nkul8|LGDV1A}?=eyE)pVl=XcWXM<pGqqV@Cjs0hq8)Sv63gB!!~+NxEM?M0D+9hmuPTlZHiD8_K%h{@^{QLzcrSOVp$20h1HWl^SA%W|grS*pkPc;<A6qL>LcslFUoG~P3LpyqS(QK<8y^id$VbhJ-uFI#Ep(Ssb;^|i7MpAcI@OUdk0x@#45DdzD?hDrO@ff}hh<y&LUy2A@fmsQ50GoDWK%fp7@N*u7i{w~yeTSnHW!PRPt_E4#Vl}F%tG`kl{lj^`&2O-yM>ZyDcoo@J~6tidC<j<89Z+4g<T%njEMhG=qi1T{rb>8H0NMiof$hrn|*7>-w=nR|6PJSqR$JluUVON(LW7WM9INL`vIb3W$Dj*yBw&Hs=y%D4)|aM_~i8Eh-bj#5b~3d@*>#W8ZMGp>75ot=T?5Ro0^Ij7XX2mI3*E><qeC^<kJGIcOa<xPJ+%NHP}?23c-i&!G#<=a}(e&VWo1StA(b)*&H5mZLss>w1ia5w*h{j8nGH?hWuOP(d1N@UzhUAL{I%F`s6Tl&pH`;XeDyhak7D2mDE~bSEfcs^x8{{NR91u=M3?|>~u&dHk2b%?N8`GFP%9A;SCUZXp|cw^lCF*+cm-W*C;eIV*gpr@lKOCb?HWnfjj6V)jX|C1~~7h0ws1rD8@hM%dC(dlIWekhf}nQo?^2NHJ3VwG9Fd7qJNULtCuKCeuSs*IO$AH-K=+J04ObLdwAKLB!10RyesCeYEQhNOi2W)WA444oaiX?$KJ1bjqQ1)?YDZNoD-*=$$NA4jJiBt8*7VW&H(yZ^`GLPrsrhr>y50;?sFyVBX*cgLe1+V|8NRdb}jq@7%i18H-lS(5=?`MS<Xp-?n_<pw?F%MwYgP6Cz`0By$D{?Di0={Q&!;NJ~yx|?pMX*(?CaD3~qJ@LSfP|a!casAw{#!b>1dg*mGtHZkeUV;$$a!e5y^6{w6;~agYlyCJ?QiJ}p=AmE!5&J{9E1w;FdWGux0d{tgX#3<l-|_c@Dpabiz*$);gbyCZfXXRU9q?+)u);^@|7P?Goft8At}|FO-EdebKyClwdNrPxD$6Qv&$g2j!St-OdCMO{d8Df+4V=0pvJ3`m`xAx{A<0O-U`Q!3J(mZJl;Yb8C6t)V_`vKj^PbRThORqGF4Xjp6aQkyYtYzqkBx`l-NQwh!fD7&nr=ybQ?BOT+65XXB1@w+F9v?v;v#i^F6WAhkvFwYyCD_c9*c(JqnP45m`5Kc>(*z*IKB?%<{sfnn<XieZW1;#p&wH#$|U3ak$lSJVX+B`Rk9|(>71d6t~^ea-q3sL!s@iOQq6D-Pr$kA~C8p{;tQI>tAY@!8RqMm%x#9?^-NYU>cB&Muio+;e>??E7q7#m5Y^f*@qmPozDsb1gemuw2(mLUho*VpozQj%z%;XeO0dwk9kZ09vm_Soc;RxXlPurfTVULKW$@SKNXvU{k65`rPGs;qQqV%`^vRm>w8(fl2=nh*2qL}7gnI&c;V^e~;BHoCs-m=|i>FSapzd_#Y7cl6XSgl{T}ML6nS_@>#R5?qB4F4l=tC6y)D_lGS-urwqRd<d)WOmJb}<3ls@74V?AUxXNe{G!CmygVaF$5inG)%Z8D2JNJQjmZ%_X@%rmYC(44rcldb`ks(AN0X#O@Sl1x2HYbjgQw@C4?zB8I}MIZ*jZUa^(vzI;^7k(2KIPihHX*cx=1D?$Rg^f8|@;pFU0r;y9jPMXzJ{H;Wv5q-M&?5Fm(*A?yVsA{46N(B_k-hFHEg=bso24Jtl+S;z(PhOqJm4A;&-l*$mpFp$>OQLLxf<4<S{4511pqkB!G{4vqn_J4u}?Q7qc#eUJR1@ZVr7*5XFYtST(^-;uC;IX*CN7z)aLkBc(v!XCenn)Op1k#=+>rH5~{U@Z0)xmS|%?SojQI=mKyJ_$8xRFXj?kuAg<W*XsX2DWdnoxX+*G?0;BgXE8j`MnCO_}`oD;e!CHhka9b^yg<N$Ireh7VqigZ}j_TYFAKhK0jPT9vp*7Ra~i&6g@S*E9LK@41>1%ER)Miod6CI1Vg0bu)P4m))%bCK4lcQ|D}w#X=&M=DBJQf<Dqos0y;TIP9#S#{6KP)BG!y!A9PnP(l~n>XpbAzK%stfp*muBgD>JnB{BG`XQh0m;|!02r^|Fc_oSYSq>X7-A7KV%uMEOc+e@sxO?|P&5sjE$A(O6tzUlfxP&|RqvXA@oy{jo*_ErtKMFcRikEcrs_~)A^+<0TzUYN}3$WVN5sVEr@>`^~A>iLFUs5Y_np@Le!vk0RSE2Ey)oZbL2J*b_GssZm6G7L4pqT8Q}vDV<9$u8$%pRpL(daXL%Mok~H)n+4lG&$W`%zk3E%OTstuHftqOPbxH3MWvG7k{-Wn7T=>SLU@vsBq)?M@;Xt7t0=7NHs2wcu#WpXh`Bv-d!l6U9b_YpwKUd>uevL9UdS@sJ7R$$yK?aC?;q;#gv<L)G$gEit$}>W(s`xzHG^?YQh$bvX*~(4oA0ae0ut(ijraf1NpPufjewG^6nhWLaSWktwHm?097$v*Y^sXs>)cXMd|D%XL$^MwyJ5Wbper{e_%ZyOt@aA-gMA#uC=N;X+r0*Izp7<80J8u%DlMU+BZCBORZN;WE?P3i_6HGV3}yO?l6X0^E8NNud_8fh)Rt4P^HEf+~`%A4TzBGab9F|Agsi*(`nf~R*GQzwKB_j?OJUazN0J3!q0?(RwqMb#I}-3;dlT>kRGl+kmjB9I0jKmRKAd@Vq9(04Lx-DX^sj)bnCBrh82_84Zn6r11JdmNqCN9AA5yfLZV;2?JXWXp$r#BqI|R*nWw6kjLIIQ@S2zRjj}o6Y%<$9-U;KX-UeJ(Cn*(j2}X{cUq?FXMs_`gEC=$3E#nuOnNn#uWYt*KRtGMyv3IlCQYBK9g0g#c_e$IVDmBUN=)7&bUt$0v2yHJ3+{jiY(C*fnm8lAxDMogHN9h9$^^tFugK~dJm~h)6r+<N6W+!(4NaZ^*3T9QVBQ${F@xQ3UjmQBQ;Fsi^*^Y^GshBDX>jH3?<fnlqZA`jMrDxml5iP2sbcI0Vev{rc#8z%pPzvCU8iFrt7bwDM2y<Vyh8>E9mag+CYf5xd8vNOP9Q}tghWEv73>*>q(M5}BPo@h^;@%Y>6)_^&zG|}5sw}J*svjnS+c*s8@{R)iES%S4K;`P|Z(-w2$#@pg59`Xb5b8P7Dk6$Xx%<svtW0~o^r^Ikz$TyRM37?GydFoA3N?UNYx~NC#DHdKHX7^<=o(*M$aR%nka|G`*Q6^=>$9?M!6PxBAQKJ2qBmay-Oh5#6X_a_K}AtG#LEreHf3{o?EpWP&fen?$e0e{vMWS(UQS7Lf2OMKh-RUwvnCb!*>Z*ghE0lBgzlpyC!3{8_FgZp6>pgsR%6hw!=oHSKDDyFk9wgcx4trm=M#q(EoTP*hp=8u3UKp^2@>!X5+iAig*X)GI#Pe2^DU$v=IYVp<mXBXpVwFbUKQP%mgweTI$96qk8}8e&eIWt3vo&vtw+#JNNK<f&S#Q>_l*w`T_d#fZ>j7VXwF@oS+c|?2$AL1&AG3q)ALEkSs2Jkez+--cHPn#9AUGkO*W*kC;f;-Aw+?4|8FsgN}kVkY4=Le#8U}96j&X2K7Bp8>sfB8f5mJpl1$j6UW(cvsMmw=eoyauBF&<(sLW{TDIqE#>*2oTiSPC$a@2(E&2&O@%8%y_B?xWd6r>g+<;w%(q>H(S9xAwLz%vha2eC{+gV#SSkL*XD@erK#6fs$k!`oyJV4a5X&rX?`(!M!Bt+>-Zpl{2rPTSVzM@cHb*B99|B6yDZO<-FFpI)LlJRQ;$wzMbvxWc0p>mQ_glFCv>8xzv?16K`=lw4Nr@ya-;zDXu7eTC_$;)QdF21d;Q(}65Rl(Dhx0%;?y#dGT(qAyS$;SAqm2uRB#5qH!^dtlCHN<$12U|#b^I9VGhmd9#A@8pwsE*YTj$NcKjs<eO@7F~q%$@iB2wq?<H0lWd!Zg0(GnM{`;rbYmgCwIKB({~oRyZ*4ERVoKb(93e|y0<N#0fe)4wAYpp&Xt4-nk8lwwV9^a|66M07t_4JU8)UN8Lm`GMuFh&qAx{wJ&GQ{V1}_u;P|0uxzRfVW`prA5GRfFuzL8@062t+D@<PkD<}Izgb#c}K)-u}n087sQo44E$&4DI2;&%EHW@2eID9#TW)?x{Rh|{h2HRcA3-9xH?;$pp04>Jk?H4gKE8k8@eQzn%v$dGgTkeGTN5<-%gK>GQ@UdL|vEyi@P0xc)rw9W=RuFEDpKPg1c+j)|m?w2u_4x?({z~0Ez^D}_Yh)<u9fJaSK*pXWh%4H)g`w|6FdX{1Q7O^Yqffi1AeI;0CvDRDd$P|xl!8y!W=@fQp!Du(I7A(&Kl~wFrMH6QFIhT-uPPml4mkmbT4{OfChfb9HF5{ZhySXDLa&%w=%{n{9l@n$<&%5UCKD~%Uz0LXy3O*XIK;)sLNP=DXOLP%$nHM1S-aG%E-TY_*oa&S<M{VDL&j7W<t~1lP2^4g#8{u*ob4_dA8j;M7km>9WuX$ac%P0bJdK}OZ5RkHNLo6AB6Mg)C8+X=*vZl<IlLU`mHwq<sR2Zoh6HGe13&|Ue%Iicil;uG)mD-kXY^PrO?CUzcwRyXO)JaoEz{Y=t-@wLH*Hr-7#*KlVdA94EdZ;Qw_Vlqz*9#eHgmMq7VQF@bHrRGMEXrcfIbLKCXK^+bl!7oLVAzae>VElG{+k^VM%-Q$<yfF?njMPBz)_itCn_=21tv--|Gps1FJuN=`-d@9ujVBX@$2Xd*a=B8|xPZadNO0D>$wfLWb!l(2-ZqSJXag+xs%QuCg=X{KV+dvw~z`dcmV`yzPu0@tzzWqo9CkVo`V>=9OR`U($2jGh5IjxlPR(Aa4`;^CG@3Zt2ZEmd)BGkr0y+KC|B7J4(h4?8&f_L<6D^s-RJNA56C`#BU27Hk|-oNvd6$pDd$8cAl93jtc17Es=W&>DLr#0=sud__;T16j)Jv=&@$*Q0H5ACo@cxLwgbo3S@Hu@q10L0h^8H`lrgNcBo_Qo7SZH3GyFUj#5>;z<*+hOm@kPv#Ck}VX7^OqhQ-EU`za7vakMK5a&B);Gqmlqy}U2`rZNfu{~>hXWaM%B;|4k!Mm7Jq`*#5qf5>$NlF#UIN_-?CcoQ7MzV>8Ddd8U6Ed*E(5P6<(NS;U&dPa6Er=AMeX51Xy~DuXoP|;T^>4#6U<dG0(Dn}2@wv=t?q9q5y3{Z=4K&htt_Y>bYGErTSxK%E?48Q+nu;{Pcv_KhFWoFll$UA~!V$;N3yxEIz7_1SkOAa0ZAQG@JOYts`4t6UJC)#fGd)i|MD^br<52jwfN%0#7j~(sBdupuFNWp-1VnY-RTMPADA)eni+r3~+{c2D<l#yTK?Qm_4nZdR3DS|ru;oIqbhYSy+t7RbThD7DIXR0_7Wqcot=F3?cD}C3n!dt5DS~?L(#4TDsPHr*y&&<n$%W~_ljzID7}BXS{)u3n`O=|I8qbWX>YQWz@2G%P8ffQ^Ii3KHOLR>)boh(Jj0j<d7q6C_Y%_+*Ep0UY4ifkaR|)vN_MT0bDV_+KJwg)Q1`XT&0n$XJ777IUJnBE61i4Y*q0hxmUb6qqTcMr{OpN3!CAQS;7P>EsU$)}du|LR8m-Z694JRNxtm1<$@eNLHD)Zz?1pM=BTvfxBfBy_z8#M|aMq{kA7&&g(#=h@>^nq!bR50gvuAMbxu8WS@wd=Wi3Whz?%c0xGZutq?C2&RXCnT1wS;n1{x)^-!zHskM%%S|qopRfI%2e^HQh)=o|74as5H%5;`6*!`LLjRc>H(Z#mH5iLbE(Pv)(^RJWp1o$U8gVwy<k%kx5BFzQ)A{Cxv|?}En416E*6f<b^gUfF<5<+a@`SH^C3lF_8}{_*wT&dBTF&|Gx!F_o(3WygXKJh8w6SO>bsfC_l=(y7a#T~zU~Lz-RS}^n0tuDmUq4M#Vr7tIOm0ch-qdYX4}frmYNhX1xh1ojua;jQNd^`C+5Iro9$yAriyCPj;U9AHP{jK$MMK+5pTi%{#@yNJ>Di7qZ?&K=jkJZB%%KuVe}{N;FuPSEeFGUGm0?Z<VmbqfJIvt<GnzwNTqq6*_bH4Qqk-!yQ`h7YNs!r1)aoYsAwmD#y=^_*o|CIM4Q}e*Cyn$`^QAnpi@hobfPUzj53Ta48S0wo>o3xt;G<48?Jm`Ndp3Wm-LE+-XS2)o=<#9@NKcD3nNz^TztpllVN6LMibd3u#tve)B>DIc&Qq)P7Z{TXmqY~f3_(~MJf1ZlY?b%k={t0KDE33VaSMNnAYLA^<X5ql6rYA?jhlkJVUo@2hJ1J`8zMCfzV4nA3~Y>*tWnK?TY6kJZk5iz5ih6MMvEG_`?7aw&n0@mvIcv<=*x(CT?S8#N-eGcOObom6BG^G}m!BCRUA$nY{sl-9ToI)HBsSD7YK1*1P6X*h08SP99OgCDG^{%{;=VO^lehUP173rL0Jbsva#u`^U`bmm)=URUR_~jsBVAQcccX<l;~y{^zhoF1hWU&!gL^M5nz6r<9^MEEwMt_&bNp_}FNB)Q@1zdVs@NWy$-*f^LG*_SDDnc$2z?#dkE<`ZXE6+uSKguY;@(#3m<X=~Kvyx%CD73qRs9eUdZHFq^@M$I_fC`#-yvHa2Dy^?C0qKZG?-;qF=K+zQvsqfyS|>yGtGjOE^`#Yjn~;U&>mmp_&a@V7claTAXF2?xN=-&7*?@b27?1iFu5G5plkldxv>ozN@mDKI!JUMuwA^X6u6Qe$tx3h{7&ZDVKtCx$QVXObO#x3n4(o#>AAO~nPoYL$r5{>FdBVbVi^?PUlkw{5TNkRK}zUk@sGho@VkEurpZB=EuLc6^1G%XVf^J%JimdF{U9?np1wVnUaIIlj!|e(Z&-O3X~66(<le2?+XDXuWA-M%sL<#2^$KG9;!T=jHN0!K^whoKWilwLErQg>?_3@H1|qE@kh==w>wOMXODnYz7>{4_m7MG6bn@^9#E&2kL7<b)&(~#fxFgvy59Y-p6|^NklwyDPh%d7f^^t>37*Y&psYidJ}Vd&rKH2R#u^xq#eiKHj%!#5Jd_@$%8wIab%&lbU;`y12T9~mHiv=)RvnCq%-X7RYAqp5JV?IsKt+SJ>>30ga&_z^-B~Cu>wP^pceJ~=vK6}B~6yF8>HNG!y(wvA<P<!NuWCFe6cJ_QPcH=L7{w)v=}!{Y9NB4Macl;fE|oSi?q|d;?S>>$R=s;7mz8t<xtB=UaM<<*h|t0&Y-N7d{ZCYAWKGD{y6vgUIEAf3hK0D(FJY;qwn9-qduy#aPF@1P->)QzzMswwWfECSSX1u9k@hQy=2vPIs{SO{(3fvG>MCe8kx(P7ha|)9-EReZpx?Fa6Zx6QYZ8S_e3|aKs8!qvE9I|qhEp@Z_peq=d4KoMm@U^nT#^qdG+G7YH*oG6M5h6n!k#q6oIqp)3l`QQmlvo&MvZ^qsdO442!3whbl=Jg<!|nq4zl`8X@*T1t&=k!bHBZlRcvr-f#fjg1paWS(iX}x(}}#s4~`A*&1Q{r&DjHz{NEg&sS!3JMT$A3Z4E~CHvDBBf7Jfs5r9oR~gcqT&9LDH_pu&`O7ZR4lDEeg<6?ck}!vDy~>Z4x<kBym$^g_E<8&yo6Q<i(uwg26b87sI1d<Q|LX>;s>Q<-5D5<&QqKaks!JNwfam8WfxnnzWZDvLv3+iUz&>5!hg-yUfsr`#FQoNl<lvU*?t8I2({Is+x&}Tnb1z!3oX{XIAL=&6-f}Lrqa0n?x&VyR;-+=i<RMu?k}{Ol`v3SI%nxl3<;Cg5GalI?E|s-PUthGXtmaU2_rLSw6a<KjzG`A7V1&j}T6_$EnIHK4%+)KgyIXe6i*x63el2=z@Gh6!#UvzpD{%dGFw7lGYC|N&5iYh5pS<A_L7dHWUZf8t!%Kql_fmbe4vmSj)_z0lY#*}lo$nY@c?{ZRZmI@gr643BH=pWE7X5c@J_&^zKdlQPJ7~vV6i5f-oqH5kb!cUUp0#dyhZ|2aiebS9tSWf>YU-*|GIzX!nvl6lh#?cZ*s1A>(~0m{A|ui5_|Ia$xC3hhxfSsDLqz_gmY0xO*vffLq%Nrak%j}~jQCeeT7_K{T#u?euqM!^5uf^^BR9IrSh-DXKtz=)4Y$;oQ#<qX>Smh$MxYPfcA=Hf?mKgDhDQJ$6usbcAwP(c?#YHP2&pP=;5)dNJdWBpxcAjjI0;pW(0m|_r7lJ4za*(2pTP9g9l?|B+bec-P4W$12#hMhp2&u=l>nf~ioo!mETb~O7ZdpM?w9x4n_@Egl%jZ<=VboJwaC4utiGI<B5|npmlF)gOjHx;SBs`D#RM;D*ZySu*Quj#@=G8%!*2C!O2yY-kRfY%9-|ciT7lBY3g5oeA`1B>@lMWEwEiYS2a24+sIa0HspxMuQw-0YXJ#EvM&Y!5Djv#b^F<p)r2{EknS^7p?qy#CjB;AJLZ*(WlGaY`heEBymtm*k(pvBF9?#})b=Q3%Wsme9gnPm$HW^>nV{fcsLxA<gMyrTSxOENQcBvn8Wc*@2el%6XZoeKI`IZ<)8!XZZ0lm&$vggf6f4*oVhQ`@$z17>614Z?TxKh`Z8);){9^aWY@oF!k&7U{9e>J@X6Wf0Qk@z|o9AP*m%<iYWczRktUeUSPp7@{M6R2|HPa$c#{h<BP<{<^ApK4$EeEPEV)$Cce4X8X#ro=r8PUXS?(?Rc*aVKL*{|&$q{Rn_gfQ49zq7Xgy6ADeI!Bwbu?WbMBCq)%I1cZOZZETX+NmyE#%~LVbirH)2*Gr=Fb9o(V+I|z#&?sA%H3v%Dr<&yg#tI}{2-%mhb%+BvyW>h%t~0o(!dyrI7<!Ah7u^DjE6WqCUlv@HdieS{6+h42<*|Dz&cJ7YsRE%0%=;d;M#nH%fJc_B6o$eII)E;YPyxgg62)v@%C(TuH5PpNs_tfBz`UsO3f-DS72-$HmnjLu6G2Ml_>uTiHT_&o5v$Ua;B1Qz=Jf2wanGADG#4K3pmx$%iKjpQ1M;po<0Y-vK>s#<N(cI$HiLBzZC7FD;YOtqkHFSeKv_V!#K8Y`{LN-V&)O8qh8I?!cy7iHGW&*7d5K%OoGm{m;3EXppXC}&&P_T_*jarH?Tq~;re;J8MV-(wzZ`5PfH#99)e#uMG2>sLy&PPvGbymm7nZMRT=5|HU%@u6b?0d|vA?&wtua(%t38SDCmaQ}EAI?8XL6E}v{?hgAIBK$%>~c0R7^%jwEjuk=Jp`xG-M3Rs?}sZC?Y6bC=T22s|MBR-i_({ns-rj;>_#O+A+FeR$I{?_eM-TI*^Xy&OxWt;+zND_rQsc`f>S)$P-U@T1adx{P<i8XOSR1tWWR-5c(=f@WQl!`9W9W39lqc)iykKv?r;<SIrGL&_5yH(SzkAul7wIOA!IN`<7aA69iFoCFAeiMHilSBEV1~wt<{$9CiX<zay)qy4cW)6|w;t0yW9VL@=|<E&B=t^%as2&$)8j*AoR{3t?3dncd8X9w9ARUsxRa)tR(}q`UwoSRo3wgf&LQ`J$npvcLiF2VgHG8CFJ<%QZ1-xH7m3R?tkc$CZt&p8sHz`3_m*exg#htWeT<joVF33%2!PL2i%&;FYJf;$^dcAA1t!9WLK6j#5%atQR3TOIF#W`5#bC<9`&gqmk>!E56>lH$q{iNql6)))6c5i->q3F(pl08T{xPRpk*_E3+*Itg{1xbQXG#my3YUH;ox-dK-d))JKES81LhuTYHQ(q8)M;2F<Y6SG%&VdyMy#KdryzeFMz&eTy3~DH!C;iv5tI^6QAxi+hlyBUi}&Qil#CY~9SESkKd7cQlnyxngPNN$Q*4s}`WC2?d=@>lwP@ZPG-MqGkW)7WtWx17|phep5SR?ETZUkbG=T*woV!BQNB%7@u(?pIR{7O5V8>Is(NYo#C33k09P)2!Wgv#T4i>9#lJ;CYxOh7nf+`BO7XQJjpEEiGN<T=7#{|yGT|b2G01%BHv<Oj|1C%K}r>6WAIb;_o)N4JzmBb9y;}oA_vvVI{GmoC^$*qX?|oui==i<JWg>dm@^aTQ^&Mz0^FB06BYst@v}#=)nlBptjBhkp$S{8g#3Z;R8xM&XiftI?mWA`H<*iydsT57G9n!Ht1SJkhWX7Xsur}Y<GBO}K($ukiwM@>c@EAnaYoRr{SD2Y-e=o4f2hH2UFK81+H<c_V6u^bmNd@RL$RWNjXc$JwbK&RJe&i21{?o!{mQ$}devKj!+*RbZ*2<aEug%m6}2PkBnJteR#Tr4E0yfs4KbPjKR&Lz)hJUV6NhleZYxtnfgu29<u0*AN&UwskS}kTMui}w>1raW$SpBt;mNGEd`0XM*t<kQHxqwubGA+$<HgTh=gC5tbG5*%@%k*1x3VSvr@$=SeXs(SLY-Up)3Kp#NU7S)Wp_}@#I>m0fIZ%^+0O?2WpC<4$KLf&<*ssRB&+2pbU*DUD&PG90JWBgrTGqO4fY{XEo_B=d*t*KA}!9cr)4PK1~5+)tfY~)kjYdq`Z!Tbzw}xncsVUuqg;`_v%Yj&)hM7t#c)Od_9>7g@R4S^;VJ*z2e(akfQEI!O?q8LvL*j!t6WQjzsjZT^HTaf8-$KmYVZ_RyU%ZLWHN(a^A!$pB$@P(d=tv{v2#_E6RE$HTSn9EeBj84UdDpR1<kXSSKydLAIFOe_vVk=D|)gVL@KRbFK(Ra3?7_I3$TPP%)}+x#kxui(psD#n!HT@PrlHB3l*q2^}!OJs7!<C>5>ciHjDT%e+eYy-vNIGupkLF$#X6qyZX~2?6ucA<B>(dsGKD8X7!mCLPs9IYxmQgsm{6yHRdq&Z0t*YMDwmTvLUpVrz)%0v)3Jc5}v4&+!rQ>sUcEwObKJ-akFbJ3(L%oQ5w+y`Y8Oh)ew9a%YPLM>S+fg56I2@#E_lPh`Is6keFb;2grTAByGe-=kk>)PB`wTZEt&}s>nLh5osuX4@OxeJ~ynS_kkh=S|He1ZEuLrt#ACvU^NPfCa7L5nS*63*Af{qwG6<%DFQcLNteVw)oa1U)^r-ClWA5qOh&D+XN{+tY*L-$Ei!27b3=RawCb2$0hEs)CiZYq`oFc9k{L9=zF6j*UFdPaU9u)H0&-2RFOmK;y`}$mmNWQwWlg3IR^&SMyvP=06xk;Keq$?y?CY7sPE;$v(&O1fyP^E<N1`ZG#G<EtCY%E^xS@uJa9^Tw!96NUnmq(56`R>|sTmC<Psn|6!dQM)@`kkU8kWxa41>^yLDuBZA6QknL2@SuhVU?AR!M;Fd`Smw2FCgm5Xp2m%D^HL0OYN%iN5<1kr2L&IJjzSg>4+WntD#mtoo5@>`*Gpwp{cleNm*okoM-VDrqdA|26$b!c*&Nk3e5tALNt}2OzjfbZTQ+I+BH+g;so}``tuHn@5A(fzGXRRUZ?GrXO4YI%w}`3b~la+SRk7k?iC+4P(*;hoKTi0dFf^MF`F#F3XTwPe)+e^UEczZSQ-S48DyiU6QP475KzcR<;_J2T14mbF|fTfBL!yJ$o%=P=T3pOJT}<yhQK=+Y=u;`+|*jTVoor&WcpapR?kXbZS!^@&m$2e+iQW=EE|i2wyrno|<II8Ocf~TUkKK7FTw$rI#ER)PhDr={-Fvcl3U=liIvJqGvwDiPIp2Kxu&xd}EG{-5wmz#ZdLA#ZUi<2Edy!vx2N<@d2zTOt%Y)9bX_@9yk^$4V7{ynuyRTCUM;TL3IGz1)7%%cYa(rv&hS)T)XtZ`yKo>vin8A*hny8kJez*in2rWtLb7O(Pj2g%w3EOPs5c~;@gnIU9ztt>%&9@62-u@&AA__>ObID8{GjuP8X18k5cP+lqDmXa=skvlD}2A+7Vvn@9=8*T6CK#HorQ=1sap8vJbpXeX1(-eF0~?n<$;c6j~MC_7Qmbo5yBL0lH>L_n6X;_s}Z}599isqVkhU!Mrlt*k$fbu?ZY?BdjekPi!x6o?H=8JhH2s2kZF`9~nd(^21NZczUU~h{Yd2bg#&rlC~(EQlUf45FrRhm5m`+J=J{RLTLJ@5G_?hjx3o|SOffKW5Esql0KpqX!SuDB-&hi4ILzgx*`LsQ2=x5(TYo-|LVC|%yk)=)}M}htq+Q%7&PQ4IThue=|KqBF3yBv(o>z2sgbWTe18LSF}{*SE6wUgv~S%(Hy8i><odWume@m9!V*20k3Y#1iT<rirOEjC)Yw@OXX_@P(HPoLXnYQ|hdaw*9M|=dJr>MAj8wo-jLksld5QCaLfOs|qxgOo)0ARZgGD<$1AaEK6*ID4W}j@KB0~`V6jo>14Sj;FVnZ(${J;YuzP-R1&>ZIkI~qV7WwlheL7Uu8%ZKOm)sbjh*&J;oiTI6HUv3%_vD%;ctSXj{ZZTc~cjf2)hRTJ(gWKLALccUCmtb1Ru4y&YhEp1{>VQk4l-U4C@a^hB2DW|h+isun*kru2)F6@^^o{N5LuGQY6#DLCG;X{TmnD6v_8e)K%3D!oc%{B>@U8TR<Ns!>x<N<yQQ(;~<&BTx7lSF!L3R0NT`lmdpEA2;jecD)JN_~@Lm2-mDf;K;I+A?h^sowdslIX1FqsvD*A0~*oYsy^GE1p=OeXbrbA@ZbZ)7%x|Htv{2OGJB+tX5OL`J})q^Nq+w|*M%u2+*u5Fem1@+;nC7DBu)J)@fY@m5%iO3W$ocnUlupLo5U5<DJBP1CUgh_T$F8i!jB>w<d8h)uxOsQ(~CJqClWOm=d0J6khAT&Wyz4zw8rxz3JI#jhU;Q9!&mu!p>iP8nHVBYaJ0vc-_q9EEn!Ym57P+QdT2eanflC#096hA??AE?ueI{+jp=DJ++30|;ppb$r*`8~OQb{rB+YpJJZ+7~K$~%66R(9Q|hk@hNP6PvVW9QDx@*?&d~9T94tmU~{1#rQqq>FfHQd@uf7xi$=);omXvBz<@PwG4I!dN({&F#0@1`(m^b`C=(>0<Tbow+MX~?*$A|u<9_wGrD59)l9@iJ<XX;BPz&^ImXHTnxI1d~n7|kBYZmIMo*RrmIvTDopUY`_r#@1a2Bs54UU3im2uG2!R|{iWr05ib(z`NP3YyN$e#SDRy{G_{rP#X5n}Pe#KQCfDSA4>&7cT1MJ`X56Yd+H~Jzq>C3d{lk+Db1<B!73>dpPFpkRH5{o*w|~+clOTuo*o7h>s~gcbzJ!i8NAanuI{<4ZnK{)S^Wk^<gP{!+esm>v1%fp5YH`qPU;ZQ7NnbhpFitRnf1lsmFUKhI=?CNd_P6&(BLj`>`U}?=!F&PGicaPQ00>#4LI{Ou>v;X`>L;_rHG~Ox{*6vqVMrs7W7E6W!#HBer9VA<?G1hNM<@-da#CJBUP%RJ2@jLPnx{soc5E-t5w<g)Aq#L(EI*nAGyd<y`b2lE!1EyQXHnD}|;cM!lyPu_X82uq=+_eC+R0U-H(vAl3rf<@A;>wuuFSj}6+v`j{Fv_|}nv$vsUS=D699B67q-e54jjq}7H7`6=vKJy)I~_nJue<SXcu?zhyfh@SJyl&LF+vmif#8NZs;N1GvvL`Q=2L-<&_K7Z_!IvldirS#R`4Llu_BP1ar3_e>+upNT{!rH;pSjRA~duasJf^#xUZ3BWM+myA*uPHCm#kID5ReA(X^ydWX4fd>xn|m)Q;y+B7&MY2d;dB2EfD-rvRUgBU{gI#w*PyOKOh+{zJ&K2N{kI^E5c0?AacKP1z`?nCJS;vI2Uh2a2JE5@ExM%)yw573Xq}n-0N%)U%6OmYxA&l9>66sMz8jNHn9T0%^-iD4&3>ZP_-9*qpII9?%FFLN!0r$^sz<@==)2Xqxb1a!BV;Dnq7~SwW|0d8-5*^vSp1i3siZ=!MoJ|YP=x5tlZgBxTh2<bjXCfJ{@V$dR~{%RcQ+nC6OoNC%if8{o|P<-SG<!g&rXZ*;}hp*OTNdrCpPr*W~A!C5%FVB$TKsp9GqZxk<2~^J7x)&%<@yY-%*^7k&f82cpSZ;IfZ04-&N>%Lzp!q71f5NRS(DM10IeXrhH*Usyk^7<D^5+xx4GbzAGdgy9<#-`u*W`m>2z`GHrJD4C?&>B;}at!7s55Lbshihu?kgEtXKNSMYip!|E9fDf!-A9D!VpInse*EpdcL^15d<j|*kW_X)gs5etF_c~ggm9`bWbfll32sDPbB?2P4GKncm`FfYN*u_*yJcyoJ7Z0)0kTcwDCLV>3RAfXfu&r+k2pc#fuANsM`Mk4_BF*ty9=xb-wwLn^n;!~9UvhTeB;)7(Xb5a+8_shL&c^6(k>P*wC?+atR##1ibY80`BFvx3ivQFRh{?>e_*T~nph$jnQFYa}We;oLRJgz^S68dzTwv@YTtlO2x5f%OvXVMr!Chcd5VslCZT9Ic^&$UYM<viPLae|QX@i50G5sbaP(y(t%$TL=kHl$I08tBfhxf|q6kHUQ?JH~#`s#jEcpGL=j>4WrHM|_MF-=TgBgNT#FA$wT{n$7PhC+2<m0#xh$3xOudd4xJb*f9L_e)(AQEq`6-CTCH<CAalWW4ReRh3YcJUVr$lY>XS+mrIF96Tf1%dV4MhF2$<7c)ngP?R<r4ZRwG3p#)JAE5pn70>*&<Dm74%d!O!@8=om*T#X%P$2+E*oF=%+X+||)|JW~ByK|Bap8f>~w!D)XXP%RupDlzGl3EN&8;0O-7{pn<JS@)Ifj90MjVWS4+iE9q{PeID)}&RwF}R)d9Ohy<nXly`Nj*+A;W<{aH)z<9{!YoM@EVk0wgaufaKqbW^j&{`S>cJIDHS}noHNl{0XNn%o$juvHb@yBc4$*e;hgqe+dSUiXOYX~7k0tBQhZxN<~8P|g53CWF*%FkEIpoDf?jk^P{8j>Zf%1)u<sq!H5QFf6JLzDTh~APwPw(Ohz|@vr_3|K{F1B=bD!3@lw}xyEL`|oS|Wed-<AntfDhxBzXzqhPw^m!zs-CHy}l@ful$DP%LuMhlbo8B$)xzF=ih=xXz9%f2QVEY=oPKjG^D0_Qp*s*99kCNl%<jsnO$GEX&wXOr~H8eb3+OviB#A;W{hLHUqW7CZRyqEt_eZ1f(?!_s>xCq%}a4Gk*1lqlqbJ?(36cZT|AxY%f*8eW23RD6GjY^%JVO2<D{EPciK9D{>ix(Cd-cv)nGZ}tY_3+<zr7ucR?d+SQhjcECA8cr+ppJ4xxR&GZMceJyB9D`_y*+<3`t-N<OE-KQQ(ER;%&onD0M(m`U{*E)W9wug4`Ga3zaJMjD&tESP<&Fk#I~r)aQumM5ZuOTwm!6SI>h&xEHtQu2SU2Jy}rq+&Wp`#y@G*Q&ZSJz==<oDTR2D4kmlPKV1%opS%xK%{xyW_G)?5vTeMSSZZCk}KNI_KJ|d|ER1Y(DHhgwIT7KrOs&3HnpglOMh!Ok0M(k=qrZIzhDBtv{Mt%{N?z_7%US7Za`v^m;%s=8TCRF62J=Yt(EG+r{;k|qn&;OKnkE9z>h8O_bL9^ODOx4Z?2y4CDfBeoY}3R$5WGN6vU@Kv_7S&YCxDaA?eE8y#8~|7oM@XUU9d};I~$C2Y#A=igs_``lt6*;o|GQjlr<)v9?%V&3@x+-_oVGHg;GcJa2|DSHhT7WgFj<&atbFBsC~g##denT;2?!IDlcL-SYXG0x%RBqfHg!iKpCN#_<-%UtdMCpyLIXP(8g$64TQL^~@EZ`u(8EXf~7JiCX?%iYg8s8&|rxVR;%}`3nea$d}3|!>Y7Mx&HMuyH7kPMK;3}^u}$#Gdydbo7HlG?xIqO;q&xZej2Tu@6?rF88ufPaLE9*s~JKoT&|kg_^M}DsIR^E$D=3z-QA}!1#@iOsCPHj{9+CuCv0G634Xh|(M95%rM82FG&D5`=@25-`YL!s8~SnT`{WDr)HE#aWYs<#jBlPxL#Z3&ZY3Zg<MymLvnbruBOh=5e$2%h{oL&LGn{(&Qmc;;|6usOMP%Twk)285tC^lXyz1bdK5LRN+$17aa3<)-nMr>dboeuB5*hZa7O!7?fVV8R&h1-=age_o!+~i~P&jkx)H|9_(&xkJIW!)4blbakK3xJ%$sMy`cD8FB>vxU62V_!Aqm8;lv-b8<m*kmkhuOpacxaF+s{{(|lA{!`VLAJ{sSV(iB@-^OoeFa3QBUk|a`P6QDLH>F^}n;yOU70#lFC7vA}aAjNX6G;`%VWK@fxp@I0t3_-50p%>LnR2w?yfLz08#6I@P8aZVWwv*_47$mI$?K(fq$DBuQ#>KNPwy32bact#QDd!8zR`BXtER;u-EL7pe28=4aiSU7HI-bEqe(aw)R$0;%Wzjl^3q;Vt~HkBN~T8~#V7X{qG<IXmRe-nb4eUSAILTF4$GCC-$hpXS|!i8J!Y^IhRkDdYaMTOx9&mfk8iC&0H}nbcq(`i<_75UTYxcyJ7CCk?vtMnH`wKo$82e^qw=CCyP6^rwr}fU;KTM}3K3G%f@D^J}qHOQPe2Lh=YW1amjcl0mW9ys%}X6*(=Q@=%P$Z}EAuzHL~Dalsg|V$PHqJ8DqE6q4McLtCNhPi(g8jV45&h^oR>rg|_u5)RhWI=8unEA8N3`~CcxXoLACGb%1dWWHCMt#wa=W4X&q3<3C`k}cwBu|(Sa)XAm0DSz_4<C{*R7m-}YRXBpswZWyPyU%v{+cH}xdnqj6x;)@2I(c&#J6%&b?qNT<i5DYtHz#8Tdb42_Lnq@W_kAwET<DEUi)JciE;JEyr3fw3e#Mcz?_CR(D(W$RvBUzAIr3bO=XE4oKP)>Kf&vN>UAYi4pkF`VMr?iT@hA*qeRPN_(!v!AX^p_S#Xp&Gw|$JZ&PA}qR1Q3BSddnes&Ok*4H_|`uZ?=&R|CS)TJOr=aIPI1NlCz~M=WYj2G@nkM7`~Mvo@a`v%gjfC=zm<s)IjaH3dCK-c?Vf^cWw)UjPI}PX>5u@V-(0f}@a;A2dkJ`0Utjz+v8yPXSjhS0y-hdRGUXkc&j{+StrLazL7A?NFMAcS#YYmVR*Ppa3|jr#NlR1*Y$kD>kQtJk94s+yU1}L{LukO?{6Q+&AUJ@JpT$12xc%nnV#Dq9xu$8WMYxJLp*ZLL?w0366QP%-hC$?wE~c=@-5_^7}L1+k#r{XAfRfsK@FAD(PluftJ6o<1G~aTUST-jj{7vaEsy<nG><36TER_(Y<hy#0Y)ho7H4T2=|oe?D~~!m3L}%6{c>r5i}BSx1kS5zZtYJOY1$Q8)vlE3v>VKXPDFE76>yio{m5H+?7%dvNY8?n;Q+j0N&SJpYI%cqgLW^V?U_XcMfgbeGK%@2-CiZ|LwAC!!vskR4sGOr^<O7hlVBB<~i>ZEQt(s4=oCDGxHz_?d#9m>!Swl*&{=$-ovG|yiMS&U$eRkZz;ij1ve)?Ki=8dzS_*sM3(w^$!;9(1ad)Y-K<hNGlx4rXM14f>n|2)p)zJM7aqCBmrL(1)Gg2C4=YOKV5csg<7*!3?>k~diaj;NhR^PPf0e)7?x`G}EZBtGoVpL)E}QkfUZ$eoOGNyg9Oo^z{R^T4vfSPt>X!v;wFrK~^X{ZE79U$GW!SwNtN@<E|FBIE>^g5Zn3WlS7zrK@{gFlR6rubnyxdHu5awL4mitJn+%uLw%J#|QkYYqtT+itC7H9rQyIm)$4x`BVpyo+KYePs8;zUUT6$N^5Zf}Yk5k2ZT{VF~JTE`<prgU?-1tovgGsGo?s^PNURKIra7ZaLLD1ik4tun!q8d6@y5#0_Z2ZqaY{OA9?E!v$jg_kEsZZ=pVDx+D;F16*(OM6BC5{xm(vjj(;hg*F7SK{!4+9P_i7LGpRx2C^2*}=EMeU@$CMHG}D5n2<H@;);f&)aT`1G44TUUNz8`;4ZkrdSc9zWb<oa@F@uOIUaMzKY!iO2C;Ll=l93%1&V?kVb}GTm<m;Q<I(jPvv_D-ebz&uwpAgAW=bN!J?OX-6>+=>U5*P>NxLbj_kJ-XvZQI!zL;i%WlpsHmEV7Uh|F=igOu}iv;<bcamq{k0)grPlf&nD3tej&qeFTf1bHLjJARx4@(!g>~$B)Fa(`_^w&p9+Aiv}HkKvV%s=taW`i_VR`rbad@+d0Jzi>?w&a9WadvcxijgzeC;OV3BSK4p4vKiiLeq4$O%&~Ld<i@j%XX678`1L-)yqc55$U|g2K3N{RqMpD_(6(RY+I=ld!7RX+Gwc!U9TV5Yp~!&pF=7;a3ikLmB2J7LjWZHh@RINv3W8OnZ!I(v{btv#OLt5BD9X#VuVLIR+ji;bS))7^?FV^#{y%ubtE*<E{U#>@M72cFG&6iABtb?xk|#VScdrHH^-FQ(by@QW@@uQxD4y~hvLI1)*sxU&1UZhtA@$J?j9>k!Pb4`$^1{r;-;;*H^i4Ko|lBAvz;2HFS$FnuJ5D_6^;0()Iku9`4}C1iUMFthNTirZzH3PV$R+#LLx-X<SBG3^F)Wz6z5$z_f-etkv+P~92qZdHCS|V_s;T;37{#EY*@{+6gkrNxWoW(GqPGLuvSVff)*YrI%4D%hiCu*lwS7TZ~}*~ayQPVXN@@hud^U^7q}DP%EDe0c3=H*9vIsZ&U*Gw?O<nzh*6E|f0`Ody^2d{;(&V0HrZ;)q0cRAFR5#KIlxqUV}cEH0zPPWxCA5D{^vaQ@X)%v;T=C(Wmua=p|}@{D?RNGYU-+=q0VdL45iadGt0J=1NSFWd&J7-c~{9}+Y^Z9xH{!k@p#S3D>D1eREb>XWfpDX7)|HaWwxTARXRwJg~v5O`H^4r$Td|7Bas!4Ni@olID{6pk@o5omi{y%`7x_<L@<%U(F%@nG_i6vZt;>VCg;>=kE@2C)48A7p~vjiJj|pB`JxqOI>kTX-!f?#Hngn-1UoJ4V3-pxu}{lpoP;AL`U$sI;QO!ZhHd}USs@0DDR~z?_|va*2M5(j?;Ih1hC80X&|;h3c%Rd}(%|6!$vS0TBeUx|ie!WTD@D9Ok|q>*w`$)+%XaWne}R9nqMtkrEeBa!FVN$WAf`#xjF>pY@W&yu;$%jvcr+Di5iUT)+n6mC#p@;Dl6vSDx6Ukctq&qEsvvAWCB^9SGE7|IxXtCXHW`A>j#p<^`pxDAkEmmsseNCr+IC5Yig5JN1`#23#1@1dToFbMu-S$9`eEviW7@rxwkf@1HQ%s036cWCvaFMF0)IzzLi9HI0u7%8Vu{KFUw8kt1hd-SP8_3!n_Ib&!+}y4GxW3u7RZz#wkx@Q{~>`aA<J~~YI|oow<srlkg8H;DdiD``hlgRinjMhh71++k5Z<MmIWvt9Etv@%G>CLL{44%KQMI-aV8ePq(8Bdhg`0UQ^g1@aVzT_WY3so;W;QraL(l^Rq)mLTiZO7TXgFX7&Daiw+?wZW8K#Nzm*7u**!4?@QSK1ZXi>1y3ZRN-|tVz$Dz}cTA=%3c5&)MaI}8j-HaA#yN~{}=-qs9wT*HE(}hS>()QH;NkAYx6-Je+tjAX(t$7E(pmQF<RIxhews$b+UBx^i@$eSDpmHH+KzSLcYW(g1FB+JUQ-yvAdRi;G1SgY_E>#TG^jyQut)UmX@dCT@kjhP}nj}HwMv#PmXODrl_rwtk3^<SP8at*YA!HT%w(*1*yjbm#y@5gY%02{ipGYP*079k^o}UJqiwCVUPqR0w!FF8rQyXaLT1Q*5<lcf5D9$V*!)2%&xH{LE{rBqH*x~+m;}d-oS;l4i3#l(9?(lXD0WSq9MZH}IyI)^N>MQ9o_~bkk34lEEV*TbW3MQx6vSNpSau+4Pe;fo1xO@!vRZ_I0-!he*81;{>x2|dd7hP2FN%+hieB4i@N_Jm5H7H{tDo{$5AW~6NV{1Q{y?mmfMN%7j!l<THUH+1x7WZ}xX1E)cw6Dnp`Xh-f8q9I%m0e|0+#6uOe~D%zBv1^|a#ez*5TFi_yFsVO3ju7X5Xxa*(F!DeC^;XQ$1|9R-Yh#Q+77d$Qh`Sc8M3<GUWEwl(0p6<<@VAjYoj-KQJDm4Er6GZ-T}TF4R9Ix(a^(LFCyA;EsK4J+QLb!P{PqGC%6O!`vwpE@xel?j0c8HD@FJ~!el|07e6uCM9B>#q<DUQoCL92=nsL;?-hIc2gjPXhqcGE-fzrS0IZMLZiDR9aN80)HBV-Qf}QKApHo%mkBO7+#YG{`RgxNe6hWcVIzw@?m!~H7s!f7}fW#)}AlnL2*IEN`k5dV&DjrXsvhvZq8{;fSt-mk7#3&A2>n#m==FwYpKsXD_P3lK&LJ8qHuY##x7HX#o4tPn4>qPQPHir$4Ce@poP8OF2gW{QJa5QNJFempvyZ(E!Fi=^VDZMVH`Cj#I@XaPhk@AizeYX`hxyxTuA9K%-IaGi&IE~Pf?2{F|R+glU>B~~ir_2M$v{E1^eBh-CzW9*<OB8*RRXOg@Hk`x2-U&EBZ47flm1#o|j7OW?+wDO5mV&I<Z1KXD`52%=s>Y?&Zoh)|;R8XVtmQRNznQ=ggY@}xwG@~b-ICSeEo06X)I!UaF6Gz34KI0??0!>%%uxPOVBI!}eJn~HL{3$zN;<c_S2}{EDF1WqX71T`bZmYE615gi2s~*m=fAH{+D?zrm#3@RN&NfasXyFHbzgCZU2uZC;Q5Sv%g$dS%rk_kqwaGQ&j@+!^1Xw=E1u)8gu{1FQYbnB#-!`5J8yz?Cln|q6bMK^)d5A4lpE4=-?;m#?J^UC0Q6xr*bQZ-rU`Y~#f*9x1ET2^r`rgyhiLh$fqi<7aZ5Q*J#(^Mz+d~nmIzv{B!5@@3DH5h%y3XHgtx)QLcA?;RJbU~hgD>>tJ3tu@){ocky4zRjLrytkdGbmS^EjGUyqN3T9vNs<w4*m7h3+*l!vygmqtf|b-9V}(dE;0iT|e7;B&HFF#D5Nqd-nVJCFq{8tpU2J2MgE)KsDAwS{{|bPu&$o=`<1r#lrUokA%axhoOng=)kEHE-L8TvVFVLc88BGs#*LWnt#W*=4tv)dAhLOrC6SeJr|5aDPY0hl3h<<Cz6vv$Wsei~cskW>-4oq>`Gf0ut44NMNwGBsRV+%>a>Y=aCngiFh?lkE(*X27S&sB>r?8at|}H5gy>83#Lx_5`%|z`-qZe)u-I;#89|aqLO)9McibvU((f4R*tt8H~w9;M}ggtNJOb3TP3x;M;mNw*AyvaK7$FPHYRSVTf)1^1*!>cM{?QU^Mt2SXWP!v6o3gQ<U6Bkr0{*Rflr2YRkEP0be=JpFVf*$Pg4K22*{SYhM&j!&jcgnZp=W#t771=B36k^W>ZjB#|E}Fszc*%=6;t`Kfi;p+6W!J$<x<tY`-f>lDXQ1E`fKSwNeeNa349CWd@e>Fcba9a3@zHR7G$pR)FB$AONPxR{k4>l|{8d@yB-RG!~9Yk2;k$su{l|*><>FS=d2qBE9#<lGHHmns<GdwI-zDtLj@qkoW9#gMqlTmx0P^wz0rIsKE$vg51`CC7c#Gh<iN6%SB*@fxy2>_H6nkuWc;RM=N7rI>~u4&Tv348=s{BFS$DV5|Mui%qFwgcZlQu!-h78$9864%{q`?V@=`WQch!~?d$jwzDkhW59C8fupfV=kWdCh!ZQ~1>(T1zK&Qdin})F3ivG^!;&6M`mSxwJ%4H_0whHE7r0U~@I}2K58p;%WJm#K<B=D!+ZX9GVfA(Kj(!9dWf1o}eHSW~7+Kw_erRpVNaLC!hjjbGYYoS!gZ=1kYQka_0D}b*?2^$j*b;q)OKx4ug^c@DiUP&r4dwGiy^BH<rnhw7@>i`)MDlKnL39DNW*U=QQr0*j3N={w6$&os|Pr#ptfGLhAwkNQB0#@+dP>KP|R3&2GNOQo_lg_DuJ&;x+m5+^1xXG7pvCeN?Rl_+nEwTbnSFMU5x`#MSUO+?8(TQExUfi~U`(vv11SnSUDNBol6pp!Bo}{`+fqjjjZtz=*|44m(v*hu&U!HTR=BL|lqqK)@fV5n02EoI^3f(gEX+o$moM+>%Wx!vx{sZJl9~Q4yQpOK)&qe~^WgDjV2KIovhEE=h{gA9KlN2UrGW`-b{N2PkL%7Pg9{8_4p&nGP;X$^NH=>^SIq3%Gv}B#(4JN!dybj|fI`Pi!O~{um$lI-`FH34ot5@zd?0+84{CRq-s!<q-n_7ou*K{u#|5WH!G8-I$5lhm-ej5e%%IDo^_AX70l}<Oo<>&Rky7JF-1!9>rmMyFnjb$YCnA?D#*<ZF(*14eYrRduip&HHa=}8|V$t)q&Zq(1}z7SIys~|o6KKOClJ!;Pq^*|xofG5tI0Y1qV!Kd;m=LbbQJo#{ZS7_!n+LQ-MVazA2?@wSzmk--<4*Q?HRQA}HHJO)kPc8*IcLUs&@#*`Ey=?@#egkuUrn&<YVk#|sL5N@AQ;deqIuM`BU`PcuZ>S+L4l2eVT$r*f#)cOY6{7Cz8zju;61z!PkRR({*`ozqukFZP*^d)UvTgwqf=~HOekJoo6dk^v%u(#`OBE7zHA&#Gi&AZTndpN`NX!rUM21{=uCpzRL7N9~%d}1r7`ZUxZ4Z>AWxfTL+vbDS2}QvTA0^W3qc~JC0#i^Ql7ujC-aT&$OcU^Gg}G$$qj!aL%lnM}L-88V?oGQVk<=zw^j!#;?(9~*YE-8H1A)FpmuCig7+#@sI|vU_wc-rQD}gjN0ER2AjM0wlUE)-b(3!myTBKt<H5#Wyi%ex!jM)uXf8sab`VKtfGB{NDCKvQomWcDqm5ywe=C?OpG=yKod(vPA5<E4qGJ<{J)p@+EPMaN}0--79Y0ssWPUL%<IU+MiD9j$XffH49>56{TQGU!jmtJqDHOOhagUvEa`cfSvxatI8I>0xluH;w&7m?=-A^6vEWQ$^J-F}sOa~Jl77lw)^^hV<lg5^&weKEYaw!l(0u?I+Gdo-R+Q^6Y21fVl36=Mab8YIVo#d(i5N_FObnTQZ8>|yMY!bKsl8~ul=S<KQ&BWNuJb-=K%9Xh@RgSDF5N)4*F5}ad%q$!~nhnVImPD$fLjbE-=SD}zc**PnoKkOC^PB#l^`M!JILwW$g9UJGWO|{W?W+Z|i6RYTOs9B04i@iiqpS&bDiHep`6!X!=f|&|T4|>CSPj1Bwhgk%A>H3+g)dMArK@#YW!~6yNY2^`Say+;eO<z-sITt1YS(`rRGY~NyLsV})H!r~eVI@`NvZ3^u9TP>%O=77|vV|SaLG!I1DoAtXUZlV^An49fvLa1s-iUjMXPydBNlxjuqZ;9wQ`jq3Tq<>I#RGce1g)TU>(vN@Cy*1qVkV8PcfxCESFM53?kQnCQgl2hvm?kn{=P=tPhhwxkNojm<yqY~RQdnac?9DJRl_k~Q>qYSq+EzydILWjO6hrZ&0^zSX=lQ1%=Yg{W%iMVcgw%AF{Z7CM8HSxZfVo$U9@FPab6&m5W}QmWBrRnZ%B6cmCiSrwR;b?`%`|&dqF<d*r^ZCe6KX$a8-^pJoBgU8Z7p5D>T=J8-lB#(MQ)Lg)g)Kg~6A)Lh3a|+QQBJB%cYr>g4aUBbodo>}v@U;H=Drw@~ZxJeU|3xuu`U=57H|F75CG1s$o9k4MK2soURtha4Eg1N6ov5Hr>a;UB;{6;+$-bzJTZ$Q>3hbPfDQZ&Uz_kyz&6*4v*)9VHR980ygRNwJ}h53Rc!AcCuwsQNY325%XA7aqj3I*8@+WJDpa%i}HW-Cg|DIwlGxPj%oQM+liG{L=${p7l=d#I(jZaZn6_{8=0XxDG01Ev~V4d&7GlFT@~Hi4C31^~qI*9oCAoll5tuykI)bIIaknvt&+UMt~5?k+U~2)=T;l-$`Hei^fhvNoMIV^Br~1F$aX8_?5i29<%qCrgRW7ms+k64ZDF!v;LnFl{MZuid)f4(<TNe0;w(9NN!Z~<e()bA9vxG2UZ$M9Y7>^|6|`uXl{T;Oek(n6p6tr8<tU~?!F7N(Bmgi^T(Cs2o3ECRGexbsv+wzIkm@t3pNJAV8gwq7jnyzDmif5TFH%kZ8k{AK~M`B@LnjkZws+a)hO%xo$K!)rx-D{cHL1MDUg679*TEZo5h7n>20~!X<Yw9=_Zk<25u_s*c)>r6I9vJgtDt_okoW$*k6~p0lSx^&x#XsozFhils(CpLY91zrVd1F1TwN&Q>?peaSNOZ9)^6Unr(8x$dwu=IOV7qLK|-Mkxo}sJQJg*w>;75CFvamxT*OW|AbRLtz+;n_K;jEt+;VLPEBoEA8gEZL<)T_ux!?P7H{{*zbobK^yE}{nk5#2Hu8(y?JZZ+pybenSNV8aPc4gud|{xSjk86&-Pc+sb1}Lxg`!x`+o~&x`BT)7%Q!A&>hF&<FkWzjT|8+uEN`ooMQI}_LxFSvUlx5Ssue;mPN->9%K?~6log3MxdLoI3i*`BVdJBT*>P*W_3jQfZnH8WSq4L@CqQzC>!qG7_*naX1$z}%jlu)F>@Qa&mVIqn7oU;tJfKlFw%7cXB!TzMCPHrjPCcYTy!~|0F^L724pU3*+;Bw%DRjTCi7t9J%Y8q5WMs{B<;{7QzL7+$v*ha3>Ch<>@l>24nw1nu<B+bWOsS)4Azq+gmA3F82`1`F>YRoM)t|;?Ev3(*mcJdc2H;BQ7KI*rd6Ty<y#Zi;wyq(!PR@gPUtVd9h+WRe2$dmN?x*|awl8UugYbBnl#^ps+XaU(f0>~-T@{M)%NynYsTDT95E+FviI=p;wd_!WaOX?UzSK|r!I8}`HaCfQy?7QiJRNFF(|+e`$ol2LC~W!Tg$~bxOB{Xu^5Zu8qg1qc6bwEL{;(TUa%cG85w^#gY{9<bGMDdI?R_Nev>5FR2ADA>pksC)fn#Y@Pjr9ClX#YPaU6$^dH(Udzo;iiBXQ@kBB!WT|E`{$bH!D&?HG95I}q=osGE&88lyyUW$q}SOP)E@r>hpOs=l`0rsig=GTTNNQ89$QABPJS`y9H*9$(2kW^~p4eMQgnz*Xd`5cFP(SHUt=dli%)PjLWHCv&tn((w%JW(l%e6T?E-P!lF%V^V%)E?rj{D@#8bGxi;1&aRc9@QFuL8vV0|e?3X6{I%+x(#I7ZlmJa8{N9A-NmjI1rK;LphvaOz-Qc%5X>Bf(m<HwIG>MTWWrs-^zq!=Y{iIU6g}u-mMzIw(8xWZu>6?u$)2VF@skGf!*s=3!9iNCs0GeLh8N4?kz|v8itK7M1jP)0|<r9o76a}=QfFVDB6oJUm)u4RJ>kW*NgT$-M-n+lfqm}JkF!4N2KsEDLp&(-T_$Gp&l)bPjWC(vsYC6*`cmcc0=W0D>h&g@+a!%zyoP>$PR_p|IT|w1u^DHxIIzq8*1EM^P)(o<7$46gOaC~`MyhQQSlD~vw?U{XB`SQ!O!u2={*vk?K#B3u844$Z@{Kx$&dMtW5K#3*t1`Lxkh=D`LO<&^glga!e4p;Yi0*JFUT*xC!!dcQsfENdJ%z@suzp7i=q3XE+$wl%s9bCQ&i{$`zlyw^Yu+~Y?wC_S6=i=yYlBsL=)Mhb+1Qbg&G<60FV&yy?j!_4T^<JV*d-_FR&8h=qrSx;$i<AzAgPEI3xQn8uQOJG^;LR40SS1`Tb9-P7g+HO@GA}F7QOk<>bM$8<5HaO#N}V#OtMbXp%WSyIhWV87wRQzNI=Hms>iF$xHwYNO$0Ez4;0E!8<XS$844UHjo@6>d?pKAWH^6srsi?%F(Wr$$VcIaa?6naO51AX>SbtDqLGG^v#Fx&B2Mto!N+ww=g5$VrH_RI<-_K9i4DwuDJmn{@tHjjrF>D0QARv;P(CA)L2n@_8_IVnJe(hkF?`)5Kt89J!w6A8=8nJL(RYnJW>e)pV2{IT*=(ag4e{eoAJ(b#K5&OVWH#r}~6#OQzvH!p4wM}EfYsi>{p^F^poQ4;t|1_y)1|)DqgpO&v@QCtp7t}$-9+hCiveu!F+Y3TGhd8nThbTMNCO7BKa6(&CQx>?tob!F{MnfCRYr6#X%%-%IE!!Whm9+&xNH2K=KTY|M)2wa9Y(@np%nIQ&NA&0Y<%IQt@*u0mywS4d(Ut6_7Lk&jC=NOtZA{L5>#4P;dqIK*{eKZyz4C6kl?YMN{yi;UN)QX@_-j)6>iV1>=@?j8H@j)xlr4`mFi&3hWQlrOIndm>UR0kdjUahgSnAj#=FTm48K+-K+JLLC)I6B=&~~FjvVB$Z^~M#L<F5=&fBqg6YthC$UN;vlrC>c4_6$qj<TbguOva6X=6QZD-onFaG0Izu37aBy`WoAbIp2@8>x-RaR#Zw~ujHVbijywlsQZK6^jRq`C_zSu5R!$i82o=Ua!}H``R&q^5O5s?>+N0@x{M0ll31^at~kEL%j~)|v3n>aHtH|=Ct%}lSY&a#*~Tj#EO-?wK4yNB9m_Dw>$Gi1=R4LyJ~{LyG{&}@(<i5&iG>qizXi-1LAY{4Lz1L$(|agV5<3~w`Nu-^yWZo`M@kq1pJ2N)a$av`i%bqH$IwdY@Jhzkn%k^8y)<@I6~*HY`wvNkB@}Gj{;-gKE2O?2xE$`YqH+=)i$@Gj8n$4;Dg%EYd;6=WKSUL^Ws-Y3>UW>bO(u5zmBW3iQ<Gz_&QXjhJI6l}SWlID6tI7^m93CX@dfHH8X{32(kCUWLNy~bT7B&ZmV=ZSFn#m|n@m8cmD}F7b|A+knty17m+8RsG(uaP%5nC7qBfxR7*hf@GWcDOk0;D!hi~b6n2kC7SYUZWoPd%Pi>73j7630r!#oL*1ygR^GtDLIty~VChe+;%mM(FhYRqr=&hkBY)Ts&9z_rRVpAKb0iNT`H`=%LkfPod0;09^m!&B5xX^{ChmE|)kBH6(xlZJq0%x16Tm<>!|ty{b<?~nL``O{zz*QavQa;pET7N;mXY({6+QAcC9)odBt4S=gOb&v#Fiv)AHgl|qD&9F0+8EYgD70b$jlR8;U8aaWprtX3BAjViiA}%I_<5{QLm&1+pA{4@H(14??x6=5@k#&nkxjI!-?h3A;P{B%z1y=omNNy%L!aqdi2FJZWlDeW`OHq)ar8WA(E8O&2-q`CF6~gYokj$Rv^pUr_LE7IF>|-AzF-31@c}s3xeIv4db@dK#XGOb!^0Fl%&^`*xPyt(nab?Ode3oX(=gwt|k;=#goL@RYGeAIHt8bT(e**J-yWn4^nYU;aX+%X0Q(=A^i-us&KD{Gyk)>iwJD`+IXa6eLw_$vVOIEA+%>^|NY-aZ~|GyEn&dt3jZ8H=v%Oa67_g3+mMhH`20RZ#?NPg$vQDTTh`e@?X80QOB1VvIV=2FSF{;`hVNPdhJZYL|*mzHjuh6ux_PGq>FEVIk2IlJ(F;>(^c6Zy7T%l-63B)Lvvkesl+00|@E@d-Sb*C+3I!1+DLP2FHJ+6;}2k2!?@dV7D{ccReL9lEYgtPnRqKawM!@$gCO#90ct-xvF?NwY>i<`|O%3#ZLiGw^AWJbW#+x(h~TC8V$xq5U0WB=?Y!>o_j#+>Yp{L%gkO>sDc#CC@!^g~(n70aALaY@-N~4bMniJlhImHD-0pYra{rhBC;fD-n0eEO{i(IV+)Pm$Cl!#PvtbtCLFHGV2<x;cwQ%mOWF)I8Qg#xm`SA7b6EjEkr_3M=|;~>Gl{FcEEW)JNPbmhQh*7cy8%oDOn1F+*iE4rkR{T8A|ZK2OEgi$C0W}+<z=#5dA6H8enTn7O<+`$_Y@=_s@5M6Uvuos>4{-_yTmqCJO0B=zCQ`Q1??wH8Zb@IDc`jZT1g3VC|5fWz*QTBpR9VR5SPXrv2>JTnS_#yMtYMb?`tPjCLF{|H(-%Z>h(8Woql_ICLE2eLUS0T@6d5syGdXpOK*I+<v)(rQq#wJu-%cQ2vb>1G{@A)Tv`isGXQ<HTP7<q~j#(a=oZdX=q2Xng^)C1_~X1At+1foe7=cW6G2fii~sDQQ$j|T+L&NQxV;+_XEACu+Sh9FAW_Ph~|RH)^`fO(clh2dyCaBLrUsTP!2JAMZOn3w2-3E;JzyYDWZD8-O?m-eL9vnRA~f@4PXs?PgEO63~Mq^5S|sAp?CJkx30$fxQ$K`{BkKMOWISsmKA?!y3|xMC&-~QsYWSP6XcG@Ax5=^wW!|PQ1{tbuN004kMaOuW=TBTGb@^B!rHYgzLf=lnez_R)b!b?qUl{=v0bh}WALjd{IWY-%Mj4bsWA_TQK=(wL<cO^c`Iy6^RhHPz`htpSEJ6~lnu003h$5Y#<8Tqq<>3Qu&&UkUAAnP#k~`lW<R(4VsY)&f3giHsXc7XA(Y6&^sU=@h?u~SfEw(UePT<S=dYyqTIyFEm-ln21qFOA6xlinSh+3(to&7gB}SW{;x~*k>Rb<2;aE)GRf4r#R8k>3*83UaK(IIoRJV_8g?Pz811*l5112DLT-CIUa1ZHQYW7WU(yxV{=O!icGBCWd76y!p3}!xW;raIk5wnkvNJHZ1p$V%kw>l{Z-Z~Oh5tqb7UGdy2qlr-S7`9Uoc!dh-3kpL3U;3ctI@G!CsRJZ@5ezrAR2AN5ARU^!-tf%#$B!W7@?W~uj7e&C8Tz|T?typrl2QNiq3Jz<A3y5n(?tndc$U@jB1F2VnCQtjD|ggMJwh-mn?}|429|R|ZSOBM)Hq<m6GWrtw8xCCqW!br7B2lG>y=+7uuLR*#6R~rY*3w&W*)e1W&EdeA1{<+7C!Mnp#}k5;(KPxRp8$sW$zo?R(V|5Z2PgJ;`{drrvle`aD;YFvc690CUr%dTy9d^`dyHPAPlR_1fozj?fAXqmjp<XMgvFE-*gP!Q)fR;RJX{q>JYg$isL^~g*&f!xkvnzfbFK&IjW<DW5dqyQ@@*1E<>j^iuI9;JQv~}A&hy*Pqfdz>*Kzn-gaqCU}L{@Davma!v{O@C?uc39E6Z#-GEVFDC+=9GV_WiBW<%gtqhN1oD8HgAs%5hoJ$TMmvAPc|HOa(XEeGwqiJrGBK{Hi{B5QhJ8NRUUr2`%5d%oN_Igg8s$`O>b1+sGa3E`uJ85x8jh^j<WhFCB-~Tj_M@eeww<<{FANUf%iG+NjjLszO)w-{#PB5{ejXqdH1t@B)De4{MQM{aR(vx_Edi&$s4mU|S6bpIoA-VSy+TCWm9ShOnd%HAHeU}O+N$6$@cf10!9?oR%t>}}P)5j+J-~Rv3+||1-ZZF%VS{9rkEF}L_BI5J^G!iQ_4mCd*pbpvns8H)PbMs*rP+3_7rhMS1a&1t84G-f-J&7BpKmqF%V%t$A0o><)7^SihF<u^c<_laV=iqdP(PgPz)Qi#&aDMaeB^d9F{F2<o%)T8H7B}a9T#e6o<VfMFcHmjn-9eHLfGMkilfRfTr<|~lU<L8fL>LD}y+2Q<rW?#Yk8NF8*?Nup_ZXw+yHb*qsciFq4kDs5Pi=p8e|L>t(XL=<ceJpyguZTaU^|(+tx%L}0Vv<D*m`Q3C2v?tAgKC1DvPAT&0YgxvQ^Hyv;68Pf>)o>VM?vsIU^WvO{gB~c(*>GVPa}Q=^aJs=NGL_%aGAwptI@;9hQnuw0ww3!K}BCnLBYK9JQS(Pj8Qp@(Sj;AN!zwu!@^SMM27X`B3m8h^?q`4TzZECQ#&bx|5yn?>*#Ft9IwSlrUTUlb$I-9<j=&?9fq|HaY;-IUJ9@V|^zl=%s^cD8l8yz4v{Bh?5h*Kq7r48X>(5i^NEHy_R(VkclMzrmb3T3nh_Jurf^TEyi@nzqp;w-!|wtjqqrI%?XOvMby7oH4C|AIG7X&Iv({w-1a-x&7Y#UfShK3xr~5fPeGRiajYQ&-?wXx?eZ}$3vgx244~z+E&c+&zUHHgV4wYg0Rv+st|mL3+{%i0I@YKohyY5#I|3Dx_`OUluMx)%w*ekJVc#LDmPegzAPfESwKo@B9lmX=u;Qk(g5ZTdRZ09x;Ctsn{8hJ~KJ1Wch5CmadML4BGVWukWrkLDuy{ggdI)U7L{U98_dL*Gfee@S`%+{g40PcESHt1F8go5K3ZgPOoKI^RiR#PNVdK~|jOuvD5{CC$p2_UEN5?d2#X#;~&4YmUD}+Bdr8{;l`J?xE6!P?J#5g_1rb4*=z17m91(8^%M+$P@cbbfE076xT!t}n$iK8-A#F2ZN8#f+#+|a242i}4gevjs|)HVy?>5?S5n>RfEZ-Q9Y9XDnks@&$_o4-=-I3$nAD0zODVYxXKP%QTT*3BG)n`-8{)3>cBv@KF-QFcqBoU)eS4yFbC&uLG<f_{W-G7X@rNc;kA8O9^&2-+mx+-XgfgNYAt;^-%sI;bf5xKR8%I$)=&C17{T$sTS!p<hS}>!6TUB0yM@DejkKt2#Sd0K5Sx1<RE80f$jQ9wlK`RuOC8^`enHB?7-32+GnZ0$#zZ8iHS<L{6EeV_DTy-AET#@FD>UtcHZ7deBPJ)kN6Tih>LQ`+W&Tb)oi+z3|RWEiK^e$u5N!b-H2kEUlSLKH{5FQ*qdLBnoC7dCpBK00PF6<2hk?SGEz&>kXfP-xt!jc$1H-mI@5IlY{h|D)F5pu%=-s|1e|5xA(fxwl-&{qW6XCd|=0`p@Gj}(mtEFv2&Uw7K8VY6eGA$YRz!Hj$so$r89TNSa^$xa3149K@nrAz=KDL7eKA!8)(7~=KZ&{<Cq^%is0Cqy0pVOc|6f@7oD(5T!&8n*ejHxm&sBY2~IqfIct5~1}0o<lP_FhB-hQ&A2@iC9=kfaK2&Y`VBgwWBPNS1D(aQu%4b<#eWELOxF{%0&)U5f7LjR1j?>$U4(ej$c8_1(os>s`9%w(rak!A^yZ8G>Q|nlWgrTogSYwJ{E1lWLs^(nwCIpMb$LK-v3X)(?64c<+2|tLIX&_WL%!YLq<p^KuM1BfXO(cJLWXU^<_S(_{rk9emAFxpm%k1kSL5(Zde9}z~$*AJ&YSIO&;HFzh6*Cs33A|<NDZg)PgJwzM-Z1`dZ%%wrD`Y(dxCT$Dj$nerY7D*z;*I3AED%RCcW03KLv=u8zQpk(a<>nxV$z$+VF2gaR2H1|(g&H406qgqd7oD24E{kke9Qy`$d(Or#(r0Mu44z1WM9&yE~;!o6L;|GFrU9**wTffPjSKUYqY5E;XN$MpN{*{GygIWrOFs)dKTO<MouWm-kH|$SGT0nyfMYBDGJUGc^Mo(rne=;{p@r<`6IO{7)>B{#q?QG6Dv*YbPsU-VID=eDFB@Frv7fr3rGrHjb6pmrcPwd-29opWH>8ud9&%t9MURBnd(7yi7Qh1Cqc+!3`;S6QEZa+(l^lM0~Au-#S76sMwf|;qv5^a-u9^WrXnzIY6DR2i#LoXA7E%ev>%4ZATnZXAzJG+Yl7H2PCS-7VzNK#0O*x8PU!lwh`bPVYNid&HIF&!)TO*d?_0d)#Spe}Ly~ZM&QdC5wTbMr7zPGg4~UBtA5;D-A|HuCNSQ+~&#EgvEu^^{Xe1eSuXq#Vw8|*GS@S;YcMl!(USJ25zyKjTNj`$ko0fEHyxlNe5H(%vBn?mjNQf4fy*Cer4RgepQHS*>+)?~9iWLK(MM_RK;}t<dZR=k??W?nrQcj1wFW9L-%anAKgB8+~|G0S?m6V<<)Y???R{lI~lyEG!rU165VeqQ*lFjtYWNmQ1s^DX;J7+*U4=0rLQX!t;^ceHQ&9pyx7bs09GOG)~Q5)RLO?Z4c0pOSr#={G7^(V|<=Vjp*L9B-~M6@<A;r*vC|4}!#wIkO;hoKGtTN;IpKettE2GZ@&eJdW{XJQUZtz9YD$)r+>&|2r)4n?R0%`Lu$$DuYV{(wXI@`KQ9>Rf2&rdn(&eLX}9V81j{2rRR&ur)=E?6xR9eRE*~^4~aheomd-yA-0jQ=f`e%AF;vlpQ-s<d%~2{5rGMT`<m(s}hzVr6F38`@zMf4dwOSR8jE6?O4M{72B4lYQkc7fkblD14~G;y`b4Kc%v@k{@a69*Adz0)2d7dB~&;AQ>TZBva;-{v6`2CTdmOs>Q}Jt(Tk|5@la*X54Et?0{1#6MVg;Yf1A!f!h1I~R6w*DpNu1YRBg~AX8w*MX)7!#!RjR5FwMQG_t1l5HsIo{d>05Mn5No<P-tknHZJ9X0Lsy;#_l_2EceD2d<z~(X>gKX<)Cv6zVq3Q_};7CF20>!cX>b1z@RZJFUR*rkHCWmPZpeEmc4tP%Ge8XPyJQZ<|@tVTwGF*awmmg?3x<VDB|n+K7G8aSpa?oolPmRSdw4D^De)P4n9nF2Avvnv~wx8i@b5tzD-(oUm_tie2NZ?=(Qg-n~PW>!su;wpnebn570wcTaXAw0~qLbf1B<U&OcDzkS}2A;$wh7sJVDjJOG>@bDJLlj+LnXD={{i`6+1+b`0?7IkQOkcV%)svcVg&<n?cz;7Uvj@rJX8-*7*%>6-X+^&g9C8UC$0j`I<Swr-X1#ba46tGqQX@M%0jUR>RPWH~IoMG_v%fEUJ?Mk>_~QpIt$nBZJojW;k)U6xP8?=R!LddSyV&vCUuI(M#CBv9A-#iWzeHFY+@Q+}0?a)P@N^d>4(0DC4f7jR|f-0&m7)y@za`7em?mr8=rSh00|Z!-pjgx=#q9F&FzG(>DwlQPJhAO!u34}6!*fv%sp_aJR(OXvih?~L+@ad5<-z$moUnB2%8!?lR<>u`87S|GsG4Ryn4DcCnCrfiKLP4eV<xIX;Cy(m?A>Y2Q^_$7(JeXl+>qevSJns6LS2_!l@K%76|!U0$xbk<0!QC29t_xQ{=n8*MB)h)~BZpJ}|(`W~2yGfK@QiqC(ewB2;ee72v+ct6so5VV#c${PDCkRN#4w&aXjJQ0dKx{W-;YUQvd*F%^nRi9hc_fG8``VT3DZ!cm&i4nvk~lc|nSPs~IsRbx6moWovpr_<K6~O>CHZ1V2uVeUe!cqi_6tp5KTuw~#mF%ovD(;}qmv^vU}5TDm|p~lSdQ9YMCYE~qTzq9$PLFpy4hT-N4ul61C}xn)A<W(EmT~Pf<QPW@&*~5p-_z(;(+%jJHMF|mMgb5bhV4-O}v%Wv(!rI#|<!U9Rjq}@4Hwey_o3TAV_+WW46yWmBy3;`KZ5=_KzlUm28n3)!zk(r>ExEl1;qPC8IGoI>zo*30z9Z2}A+7cckWDKX_Fl{+M1^K!r)ACk)j*ar0;uAUpC$juC30d4|=rZF3p*SA6_6bAeCgmgHKQI013E{4Z*#LYZ;ws&><C&!{@Xsv9{8;_c)s&xl{fH(2^|8WBIQTL{XX<|B2#I4=&k%ZU*$xy{qMSX3B=mD9-jzZtl63lG6~3vfOR2)HnP2AgaQ>t5aLD?@V!RG|n$W^xHRan)UK$IOcImt3_}X3O@e1YaaeD{YwPa7AXWyk?cI;30Kn4gyG!#Q+F6HK{G4K|<!qY82aA=Ws+Xchu+g(1(S-K=(ldfRAuxm+#&`1$Wk#3T9jvCb@D!&rRLWAFxMNrhhmT@l}77z;*DKnNO(wja{y;?}4x%w9}{n#32flW=BbX8&M09A|h=MYf)DHW2Fq3e9oaSvVJo$y|0_%Egy6El7m5Q9cC)pOO_%!BX6<Og|tMh=tNe8Ob9VsLSuIvQKY52F1mbiU-He@O%*tXOS24o>g(Q|)Xr5jVr?1GfUU{+D|T4^znaHyN}LOS>%qyKhUF?S<pzQi9ARRTFA5doq)>h9DtprhQnKWpg`N($Nhq>(&jhOJ;TPZKs?>>#byXVV6%n8Qd}bFtIvmN+1#5$dzOD9h+PjGBeOsjn@x!(2nkkEr;Jeg9K<gI3CtYq*WkliXaXeELD<7`QTc(aLgZ%gD?_|{(qt2&m_?zyo9~QLb+G(&yyTd6%DV`&|@+6u1+}xQH)QZQKny0~4XpHi!e*5rZ6Zoq}InpG`i=WBw<P_i){?Y$f2z^s%1I1Ki=Y!y?88+8;75u-0$3$ddc5kL<dnzYp)+&=Tmh0?<#2K30!2H*0@AZRu^(AArE~&Dn=?&4JbLs2~ALd)d$L58@sZOI7ViSG013m0%sr8j${}%6@-Q>F;VKAo#h`pZlXsy?8{zya&(!?6E%8(<&nGup}Hk*7273@~$sMRp&17qmTHJDOVSKb}T|4>fG*^yI`D*`s?iD3Hae}S>;|1(-BQHDl9OXfL$&0As&ezMi|%h=3;$}4(QLSlsBD`+J<Fx*(1hdd9QY_@of0M!0Y+cYsaNq4H*S`C%T|52jGAl1x9-mVf#4g>&`;M7Ta5h>xB`w&7tvD`Hl>3iGxfaL<V4o12OKqyJBkeffrvZK-_1ov$yIh3V_Ek3QeC2}9LaiAIb;`w#OAA9x-u-Re=hUCszz5P8esXd!or)i%@6^z>h5*=7LYBLZH8S9n9SXGBsnIF&dQ8wwz-<>gNY!_Ao;<e?1+rK>sS=IWn<uh;X4GA;qy-yVd5ig*6$}4JiKgnXS%lCFo+I&x1p2Flw<rKW2G+Emkq$IU3ow$yb*q1ySVcMCfUw@Sq%bESw9dj?(QO7GX8UBz8l%{axpJg><?w0di0Q7yH`|S1azNmWnG(X1hsfp2Bl|0)AkT=j+^MRqfCyl2?gj{!+CCkSkp;Sz&4I#?(t75FPmjk?xGHw%p62cg?(f|tIg0IfT&Ow$^`$;L^ag~z$`Wm1+%$TG5xKUV>Q6I&oh2aSU5clXLHa4mEwbuPQMIWwl&3eN2XvTBt(~G?LMqnt+$P)CE{dkDA02Gu}IH`R0CF<yhEHPH!p6n%jS{-0E3Gy<h;npZ~c<~qm39Z#8T;+H-P|2MlX(f|EqugUitz4mJ^7{Sx#ASbv$4!5J`mlsVD%KQ_FkR-h$CxNxu6cgHIsTic>rRnZTj2Dym-LGu?;Z2-ng3uZ)+Bnj56O`!U7P^rsOM5YidAp;w~p#1QX<!B$)+GerQiyy)9B%d1o;8!F~47S2f#d~kSHw5-^+#9CD0Bb7i#KHWh>(A!UOgA6z$>Ai!)SMI#yQ0c)bf?cq`N8k-H~(X#>g-p@m7IiEpajyEZXVP}s2q*>;{Tf+g$riTuA$sGhC;7cTB|5+R0vD~5=;I}N#Qsg@92BQ#Fp!Oigb(MnAT0#$ec;g0R4G=!#;7FJ{b&$|=9f=7*xC^DuYDq)8(8eroc5uAw=LgjxZ&9zD=x25k3Hx~=-n-vHen%H0z#bcR;HU!*RNRES5T=fT9WYoBfLo43x?BX5+HH(wj;)r1T(Y}KVc5k33kEB3uFOg=nx7u{X(}wWQ+H(b)Rinc!!n2(A3OrDN6fdkQf0F{C1`s`qq$<=&OLn=h!sBp-(yOcn@)s^{p%a1+xMKgzh}~o~gj`EP(v1?|Yzwd495siW8PuuZY)gqdd}Fq<)69xk6u?FeOr%`Q4XJj)B*pdEE(Eqs;iKZfc@5I9gc#G1lZs_+b5QzFQ-0rWcnRc!!F4xj-9)*CKg44mWor3u$CQ5;Zw15I`~_>IvMJp+89$enm+-M#IEC#=H(tCUxxIT#zOo<dpc&{x0F{|3Oo`0vBJ0-c3$`YVH7E%{#kggs@4mWR30QRTWUq+3;s=xlAdxkgIT6+W)dlQUwINghgj*mV4>DA^^hp`DMs)Tx_KsLi=~*UBbyB}pv_SGJaWT^ii!P7gdiO#pC5WAHg4}&;XD<2CRSWTd?>U0{gc{cSf6>h+QBhS$*O#|AOU9EExB<NkG<6=eSLtX8G}mg4R#CR?daf1FUhDtv%O3r*9*B1snB^-!^6hG}*SFd@y+YkXeiz{&FNr4%X<61{SsM??<AF_LB&dq4KKjOa@42(!-SB<SkK0$e>g6)s$Wqud$IT?E>AiU{Ns>aBGa<kP9bajRZRDz&;33Eo$i<-PnnaY*VAcRpMIXBCIah^JA^AT)CBWN9TbBvp4M)sGYSu%bu@RHbJY8igkrxDY=7s_SGdcSBx>N3qN-HW_ES7KFeTPUM=yQ=sIXlew;v!O=G5`|1G-r+nGpYayf*yh{H?DO3Hs=)O5Z9^Qy&FIW#(f(4wN5h(h?6^1zQ`h0wD2)F$36AI)a6p}0lKX}bkd2jx$PwHjQ#6ddLkMJA<fHwtKlA2;?l>~^Fn;K#YEUrm`*e7->kUCUd2PomGd9aSGe;Q@s}a|JC#v+@gmf-+2cZ!sYuUb=7v$Fdjtj}c&9X(jhB?dmhgz$CKaf=j))xOcY*P>(;z<T3Pq&3T2KxZFR53vq{}s&VKTmXob(6e+2#>iaBBQ-DXwz55rx}xg^MBXZ49zGl|zf}8L(*bC1p%?hRYa_ZcuL?p|JfrK9G6LUk6y=iVIMBsWlN=-yaX9!hur!`XiwS-wTJF^A(O&1qWI2eI9}U2=Zp<+a6U4jibZpOF^0jdHx-Rf-xdO%~;or`+wu+U3)?Ic^Ups)v_j22{VMImZYZkE8HyR5an6wNqyBPcGIXWq87>%*LU1_G^=@|!N**h0oVptx9~<x=8721R?+OHE1NMoJL}yFWouI`xox1RSVVE@73&W8@W3YJL~4Bq4w68?Zv@9Yk3mS`D)Ukd!0&`mbD<ZOb^9GUR(3>*>n%=)WZ6cT-y#-yZA#zytmBPU)wy6!-m1{R)l8zIUH)%Mc{>lj{!c<YYfW`^Vvo;=ew?Neya<XtD*>Hx16c=o=f5vq`vfA(Wq-|AV=T~eltAQBN@8uNiMxYeTXYl_JcFMOuaDV^eTcAm0Y3{Q-sk!wu@=%B3W)H-C<Pcu<xTL43yyQe8<CHKdsk^$V8(!5<hkb0zuTV8ZUY&_KF3r&q(I8DDN^D}VCc+ftUH*@#`49}Ghm{Q2;oTqiVeB;WSz09VAxv-E-h(~-3J1&%CpGBffjUaDAqmQr_pt!yPG2u)EK>*vvLaG+M*b>QZuk6>vvFYxMtx)Fxi&o^>?=~_5uVbq-Z#{X&J#cGzl~EFn?cWCvKn!<?vx-<-Lq-y^wBrk;yTUEE~)worUeMW|0g#3!9@Sfmn|$^Klm(;$l~U08<3u@P^(z^Zl8zcmLT%r|5>_)T2tqJpQ$gy85C7{fLsv(AoZRo<#74kX_x;n|#q9Sp=6Mf%FUv87Ex-+PV$sOLBtd1`tyR<>>kzmR5@_4^DAbb3VZGIktV-JcGJx5MY=cW2_ta80Zzd^8HL31pNUnI$Uc0Y@l|xr$NQk>GG|;-p#PekWXG}U51tU0lN-3UVG#}5h!*Cf=o-=d*M|59@qUnGw6M#kSF%{L0ICVKNgL~V{Ig=$IE_ueD$SZF)1@H=OPSCz@xHxsCA>U3TuIYr|4XLlx)MGwfj8|74Q-i_LxiH-gB?Z8~{bMzmp8WVyNmY%2i0$xg%mgT-<AjVR@7h#>d;2M6(jk!)&|#grrikDh;|2Ysx(J&ODH|o^?P@@WFgSB|5S{hxR;O2QM>(G?pAc)z4Uj9y*D<TKjP>-&S`UX=??kvbtaR<TGjI!He6g?PWXQ$eRA~$or$*p|AbTH6O|0M%Hb0U)=z1Z<qjz@8J8dXQdLHIM9$hykc8SUtRg_y|~gz%#0W{%rm@Me~JPzt$Q{4@0$DgVbNdlfaW&MqkCBfK$j&i7Kf$Zoba}gw)s~~*~3IQ%+!=BKu>;$x{Q|4f)~C}`g~q9ao06G$hLkBZvlwH0+Vu|`(??Rl`NGd77!f|@xeEP8dET-<Cv%olH99;f0vst(4Ux>L?plh<Oo8JMP&LM-h6~eG#EQMMX%)M`Wx;eXM2-;ACHCa0!iTDdk_$OeJqd!-<QOk5APgmIp8Ctzpjx~(99&31JFu*_9jR%e(`$2n0bZVnL)gb@M7(M0>(nPH4dXt%Xpuq|FE89T&*BFFl~s*V!|lJGx}4&5+>mHf9+rPE9u#QOK!C0=%%e^2Ic?L_u04U?G^cnT5O_s<W=!aEgP~Kjg2YwCXYHTSXA_a=f4gFixyB-$&XefNpN|>AOn@-A7W*Ct6h^pZ=o9T6A>7Cw@?cL+A<UGo*nv7a@OPtzuEye@tvA{ld=+^vLDxpbq}stJ;nSjF?{_|_LC6N<mwMEIb?&M>|vo8=_>&Elm83K%*A@d|Lkr{eW7jSAn+pZSEEwn#RT_~+J5NL)L#U_+^hDsb@I?!b3Ie^ZC9)qxf59sOxS{XSewT+`tGBF`Gzl?F|K9de=w_m-wuZ+k`AIj&3(gl3AGm{P}N2q?^d4lG6T<j2n#5pV#pn6j2O=*!`#V+*)@9uSKFS#)QVE8wVv3{iQ~wrmRYc7e5v%7tqz=~a3>;lG}m|jLDVZ?<}gm^5Aa{RF6dnrw~QuWCexuGl-dCuAUnOuDl~kS3^7aZQ4jf?qUr10xKG?189m|X9IO_6#~#DI{6U@_CfV-gE&oj9fpg5BSZ~Ds*4BbAKXG?={I4J&(Pf&Il;!q@@M}qmXCMKKA0Es$4vm_aDm8)Gr&;G!LpyXIrJjUGZLJ=pgrLq<tiHr#JFYjQ`p0l%b;TOo`3+0nbefX&MjG2_2FUA_IJVLMkY7g<@e@~r(t7dPaAa5Wi=eObkQVVE%8X*^v2)oK5CUQ%Z+MHh{x?r2iis#vK4HuKm8bjt$k`Jo(`wFlKKT%N)@b{{pu^veMV9I{Lg&8=iEJPb11l_|n~YH^#<^*>*VTVL#D|b_V(Hin4hz1i(9QKTUh;-qe!s+4R!GOdgm@udyo#!YQJxsr^rP}bqy><r@6IfZ61#3oV!g@@CxBMostlUd7+W_DeF->Vq#!y=1`4TcepBPXn`|jw%qAm}1b4zuEf&0DwVHbHt$HlhOi;*JwaV>5yVSiNLD3M{n<YBuDdE_C6jcVP&zyi=(cZ1bvX*GE$rQrJ<*H*i`Dm69{W0tXF}`+3I(6)8ijM8s2d^kscT$d^!0JbQ=R5B1JnPpB)X2{mfmKxa*wdMupy;)^ZgH&G$o&}iBN@6UMv+#9l7$R(AestCwgpbq(t2u=kmPt%w*cPRzc|gIK<2sAHfuxuBGQtkq*!=J`$gMu$rWyhz)_64STJ)djdUE!!_QGs3`)B5CP(~ZTg4d5P0Uew-r1l~FaK|q!ryd5MQB6>>d7q%e~Blif7XZ8^@Y*_LT`!h*tPxtEnrMJ1tKMn!uR8k9s||_gnFCd1Teu{OkFtOt9fv_)I&Kz?>x=b&NLAJwS)fWH@<<Qe{0GddDGlj!Ws|t&uJu(lN$XU8X$BopAA_E;)GVbWIkwN(;|Lk8M1r-1MdeU5u_SPMskzcGgHr4X5?!yfH1im=C8W#JU;N^D|@y@^U>+P!|9(e1@Q=2uU($@e<8GJ|65Q02Z?ZZo8#vh1UEO=*y6~mBF+#I2rg|I%t~p|c+ma`I+21+iJ3g8s%X;!9pDPSs02!sCe6_a>6D{s7c<NZ>jut2)%Q=8kdWs6hb09_x?2Q(Xrk~m@W#H<L!B?&TT|w&kAP85$0$LYdRojIQ-9RE1V)g$ZAWa~xo~YK`|o;Z&<reMaXp2bovB(qfDlT;B-vM4RmxI^rFnP8+3BtTJPwFtPZFoVrs<s=$aDwC0Dx7euh^>f20Hx4f+8_o?@t3XmV^LKqu9Q}1T};@sm(nbg7)Jjx~FPi{(@i2Ga{UN>Wtb+1KLn4!@<u&e{D#S2Z5y1`Wt|YnJN{MkS-FF(7_NRRG0(~)A%z_oN&3m6!;miQu=&Zgr%1xIqKAHZOfD?LglkasqpjS^`J%0_(?R}rq2?M$4(8+E~48fr1ovG3pc(ud4cWFm;i64l>dy9us|kPWE8Gk&hhq!Aev_OHJ~9iE);@6B(q~CyO&2Dz_ARnw#kxwWwXKKl7%6FWvRc3V@gM-|MN>68@DIy%ISzgtojr8Rds+uhVYcSK?#@O9(Qd5dc`fq3xqVhNr2;58$5uRDBxO9Mq?uIyGmYTV7?nGR`XUG4rpM}!(Z!N;q+!Gh_)Fg$hSv`N6qpFEE17WYqQ7KtVI&?<r96~8EuWy0r`^9+%R@6Xbn3SdcV>N$V++E60*8%FvPAz*l_K5tCejaQ3Fq-G!xnFE->93v1#3Mijnmv+&t%V`dXF*uPXIl)8C1lfhqx*m2t9%`yr}0%|@6nHK&CnqSy5z7yRWPUb=YktdgT@tZ(fj#2%drEQS}~KyUbCZKDxZYN3jYf?ok#Ve-sOrzJoAF@-D?!r^XBbJ@rMP|t3v6m56Rx&OU^uQb~O8rl!V+N!;bkq={taNT?Ll{-u;=X*yXRHNy8=zls&_wH@D`0%Rs5@Gu)XPHfuJ0|!AdSn4Y7H&kZU<e2EYF464yMCg0Q-q}mm-hy`yW}!aGS~tr8@O3cu{O5EzTKf>zkyOH^y$}fe65-RTcF-@)GZf=A5z+xjiAwS0pti%_aaC?xOgG%aGaJb%Ez87L)8ik6Q{8TmTOm8b~t^P$m?Hyyu?t-^Xnge`U?GU(1hn6g;^X&(4saH1o~4wAl}NMlpnd&k$%j#t=JUiWaq>?h9$`A9zI^xnKy?J6cegoPus;KA{JH+`uqn~Dt0AjG@j5YHJZi+^hy0gULD=%Dd~1({9(CT0()}fTTuyzKh26Xa}IU>zz)w!c-L3wRR3J@TWt=9bJ!OE=!Jr=(rbZl@+J6Z)5&x*&cRgUR2!Nwd9Alu`Mb@B^J4^>i8zt9tZmaLn_Fjf7|%Gk9(jlRloDTjkNOi_whgPphT|U!j)sx=InSQ|z=~MJX%WvZW3Be{gOOxVzdt~l5oNJZwB(Yu=81ooihTb3oI=ihaFlJ0bUz{T+>PfceCC>;mes?z<AMfKf8}BIqT=b7`8$H57$pedY^Z4aq2n(n!GSk~CIH^B(hG|cwjxKSv!108m-c_DprN9JX>CmX9T6!WF9Oj?cm%exZczn(5OD_}Q2RP_or{R$|2x;q*AQbZXdpSgMxw0wrhDz)+U&Lxyn_zh`Bj#`+*_nP<fXz3@EKaBHZ%{q=XU~^xUw@7cD1X0llSc>>j;Wx+-zOpraIvcsC4C%-f>;eD!-{6;3A?qWIlTX3wc=ScQ=Tilz#RcMtWZa%=8OaVSn?igEh4+Kv?UQf2a>+Z!C3N;USI)Z7vLKURlRq@eJZ{7m_u_KXhE*;`YL(>$|cg`i&9;uo7J@RgL@MGtp0dwc2E}!uV_nm_{pQ)j(J%FDUd$9-SkQc*zG3Gk4{JD;wTigPX0&6=S<aBFX8`+M_AEC~~R)Q9^F_Sb;#Dw5zR82uL8Samw(~eZb~4p-33L?TJld(HYY9!nFCk(@i=4ewo-qgphp~yqBCJG3mIioB84xq1t-oSMF@Z+DWB0CjJh>u>F0M|5mt<GmR{97;45g!IUoVjKt!K)@mL--~W+fq$-6au{c=7ajHZmba3l?`8b-k?o&Bg<(P<s=i>1_SMwfLvoGhykr@6ypw1&a!|jnZQRN5K=2X3&2TLqx)=^EUuHxu@yfN1#OtAXg>++E+DxQ-L+-FcrE{_wtLg_7l1}8>$`Y?Micp+C=?W*j(mc?zI124XeSbn>d>F4yLz}|(3UxqXrTHQplEsE6OdG}(XkDBORZDgOTP@iV@oY!b}U&I`;QXg2fXZ=C;DIdvdUFD^t!agl>MXX#Z!B*!V1NoO_|Gn9y;<X}&ob6<;1d>2sN?g@&BYOvou}LzH(;7R7aVtj(3-?YOz_P!0sZP=A#zY7eulYN>4w(L8dzWkwVv~!AKIq)z?{+%X2P+wI!d6ogoN!A2+ZtC|0vKEl$rEB55l(9uzpw6$@4zJi?lO^0L3Zy><Cs=m6H=T=-j{V6!9Tm7>ijky#GbUBB|_k*Ff=Nr7B8|oy&h7CU?rIe(+0#&{jZZ@(qme&#*gt%V5Qd!L^8VWEX1K7Kg>kFm_gWi%s!F)UF29lm>2y83*W`f#Q&3{o^rO!-=dqEJc7DnXt(`#gtQTd-|$$2phl2nhqSCpy$8<eY@+$8Pahg$%GQKGB$<M$`svA72cI0#p|-TsJBUuJGDE9-gX0-`CUCILPMn`QG{ut_;vp(ZCP)7V>t2S%|HTBCH&65M2DtsD1HRlJ%Hf|C>QXAYh*Igi`362Q)zzi%T>hFfyLqc;sCfl^qqu~k;7vofSdKI)9BhccHYC?(hYy~TMYsZ`bUuw)@Qi#*vi*b=hg-PBn$CaAE|vcuj6CjTbf<2B$B6PS+9+eM{dxXx<>$zY{+Mf@LX2CvUy%^p_fobziOdqtw!9eQ<kH%`<83pwmWFyW<I3ytHKv3ek83!-2i6ry+Ui*GlIw!o{uN+mze+>RovGW^afC$wqrdxQ+26@|$5aLsD<VEz6<UuM(ft7}^W860;63`f0Bq(g)V?h$xYti9NsRkT1ZV4N5kKBXX&PY7l|TwxIMhMj3k2HBDK#yK5a}uDO9F?3jb!@i-mVi~SAX|?rkIu*5JM-N>8AMJUxjkaSq#VeDlFs`AOmkB4AZ`kjHh7Sd3MD)|JI;D$m0M2_M2O1c-giN00E1#1jvvI8CY*zvBYQl0ssI200dcD'
_CLASSICA = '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'
_GLIFO = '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'

try:
    apply()
except Exception as _e:
    print('patch 381: %s' % _e)
