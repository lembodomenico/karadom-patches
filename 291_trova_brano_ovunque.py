# 291 - trova il brano ovunque nel PC (indice come Everything)

import os
import time
import struct
import sqlite3
import threading
import ctypes
from ctypes import wintypes

_VER = 2
A_CALDO = True

# [30-11-2026] Utente: "cliccando su un brano che non e' piu' nella sua posizione, cercarlo nel PC il piu' velocemente
# possibile, costruendo qualcosa simile a Everything che ha gia' tutto indicizzato".
# - INDICE di TUTTI i dischi locali (non di rete), solo i file che KaraDom suona (mp3, mid, kar, video...):
#   %LOCALAPPDATA%\KaraDom\elenchi\pc.db (nome -> percorsi).
# - Costruito come Everything: sui dischi NTFS si legge la tabella dei file del disco (MFT, FSCTL_ENUM_USN_DATA):
#   pochi secondi per milioni di file. Se Windows non lo permette (serve l'amministratore) o il disco non e' NTFS:
#   scansione delle cartelle in sottofondo, a passo leggero, mai mentre suona.
# - Sempre aggiornato: Windows avvisa di ogni file creato/cancellato/rinominato su ogni disco (ReadDirectoryChangesW).
# - Click su un brano che non c'e' piu': prima l'indice del PC (frazioni di millisecondo), poi quello che c'era prima
#   (preferiti 290/138). Il nuovo percorso si memorizza come prima (scaletta, playlist).
# v2 [30-11] utente "non funziona": il brano cliccato (112 Sir J - L Ultimo Della Sera Che Figata Di Serata.mp3) sul PC
# c'era come "..._Extra.mp3": il nome IDENTICO non bastava. Ora anche il nome SIMILE: stesse parole senza accenti e
# punteggiatura, con o senza aggiunte in coda (_Extra, BY DOM, CORI, OK, numeri...). Tabelle w_ (con la colonna norm).
# Spegnibile: patch_291=0.

_EXT = {'.mp3', '.mp4', '.avi', '.mkv', '.flv', '.wav', '.flac', '.aac', '.ogg', '.wma', '.m4a', '.webm',
        '.mov', '.wmv', '.mpg', '.mpeg', '.mid', '.midi', '.kar', '.kfn', '.mkf', '.m4v', '.aiff', '.aif',
        '.opus', '.ape', '.m4b', '.mp2', '.ra', '.rm', '.mka', '.3gp', '.cdg', '.zip'}
_SALTA = {'windows', '$recycle.bin', 'system volume information', '$windows.~bt', '$windows.~ws', 'recovery',
          'windowsapps', 'winsxs', 'config.msi', 'msocache', 'perflogs'}
_k32 = ctypes.WinDLL('kernel32', use_last_error=True)
_k32.CreateFileW.restype = wintypes.HANDLE
_k32.CreateFileW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD,
                             wintypes.DWORD, wintypes.HANDLE]
_k32.DeviceIoControl.argtypes = [wintypes.HANDLE, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD, ctypes.c_void_p,
                                 wintypes.DWORD, ctypes.POINTER(wintypes.DWORD), ctypes.c_void_p]
_k32.ReadDirectoryChangesW.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD, wintypes.BOOL,
                                       wintypes.DWORD, ctypes.POINTER(wintypes.DWORD), ctypes.c_void_p, ctypes.c_void_p]
_k32.CancelIoEx.argtypes = [wintypes.HANDLE, ctypes.c_void_p]
_k32.CloseHandle.argtypes = [wintypes.HANDLE]
_INVALID = wintypes.HANDLE(-1).value
_st = {'pronti': set(), 'lavoro': None, 'avvio': time.time(), 'guardiani': {}, 'durante': {}}
_scrivi = threading.Lock()


def _spenta():
    try:
        from moduli.database import Database
        return str(Database.get_config('patch_291', '1')).strip() in ('0', 'no', 'off')
    except Exception:
        return False


def _log(msg):
    try:
        print('[291] %s' % msg)
    except Exception:
        pass


def _buono(nome):
    return os.path.splitext(nome)[1].lower() in _EXT


def _file_db():
    base = os.environ.get('LOCALAPPDATA') or os.path.expanduser('~')
    d = os.path.join(base, 'KaraDom', 'elenchi')
    os.makedirs(d, exist_ok=True)
    return os.path.join(d, 'pc.db')


def _con():
    c = sqlite3.connect(_file_db(), timeout=30, check_same_thread=False)
    c.execute('PRAGMA journal_mode=WAL')
    c.execute('PRAGMA synchronous=NORMAL')
    c.execute('CREATE TABLE IF NOT EXISTS vol (radice TEXT PRIMARY KEY, serie REAL, quando REAL, modo TEXT, quanti INTEGER)')
    return c


def _tab(r):
    return 'w_' + r[0].upper()                          # una tabella per disco: rifatta a parte e scambiata


def _norm(nome):
    import re
    import unicodedata
    s = unicodedata.normalize('NFKD', os.path.splitext(nome)[0].lower())
    s = ''.join(ch for ch in s if not unicodedata.combining(ch))
    return ' '.join(re.findall(r'[0-9a-z]+', s))


def _con_norm(righe):
    return ((n, p, _norm(n)) for n, p in righe)


def _tabelle(c):
    ok = {x[0] for x in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    return [_tab(r[0]) for r in c.execute('SELECT radice FROM vol') if _tab(r[0]) in ok]


# ------------------------------------------------------------------ i dischi --

def _dischi():
    out = []
    mask = _k32.GetLogicalDrives()
    for i in range(26):
        if not mask & (1 << i):
            continue
        r = '%s:\\' % chr(65 + i)
        if _k32.GetDriveTypeW(r) in (2, 3):              # removibile, fisso (niente rete/CD)
            out.append(r)
    return out


def _info(r):
    serie = wintypes.DWORD()
    fs = ctypes.create_unicode_buffer(64)
    if _k32.GetVolumeInformationW(r, None, 0, ctypes.byref(serie), None, None, fs, 64):
        return float(serie.value), fs.value.upper()
    return None, ''


# ------------------------------------------------------------ suona / respira --

def _suona():
    try:
        import json
        import tempfile
        base = os.environ.get('LOCALAPPDATA') or tempfile.gettempdir()
        with open(os.path.join(base, 'KaraDom', 'studio_bridge.json'), 'r', encoding='utf-8') as f:
            d = json.load(f)
        return bool(d.get('playing')) and time.time() - float(d.get('ts', 0)) < 3
    except Exception:
        return False


_resp = {'n': 0, 't': 0.0}


def _respira(ogni=500):
    _resp['n'] += 1
    if _resp['n'] % ogni:
        return
    ora = time.perf_counter()
    if ora - _resp['t'] >= 0.010:                        # 10 ms di lavoro, 20 ms di pausa
        time.sleep(0.020)
        _resp['t'] = time.perf_counter()
        while _suona():
            time.sleep(1.0)


# ------------------------------------------------- lettura MFT (come Everything) --

class _MED(ctypes.Structure):
    _fields_ = [('start', ctypes.c_uint64), ('low', ctypes.c_int64), ('high', ctypes.c_int64)]


def _mft(r):
    """[(nome, percorso)] dei brani del disco r leggendo la MFT. None se non si puo' (non admin / non NTFS)."""
    h = _k32.CreateFileW('\\\\.\\' + r[:2], 0x80000000, 0x3, None, 3, 0, None)
    if not h or h == _INVALID:
        return None
    try:
        med = _MED(0, 0, 0x7FFFFFFFFFFFFFFF)
        dim = 1 << 20
        buf = ctypes.create_string_buffer(dim)
        ret = wintypes.DWORD()
        cartelle, brani = {}, []
        unp = struct.unpack_from
        while True:
            if not _k32.DeviceIoControl(h, 0x000900B3, ctypes.byref(med), ctypes.sizeof(med), buf, dim,
                                        ctypes.byref(ret), None):
                e = ctypes.get_last_error()
                if e == 38:                              # fine della tabella
                    break
                return None
            raw = buf.raw[:ret.value]
            med.start = unp('<Q', raw, 0)[0]
            off = 8
            n = len(raw)
            while off < n:
                ln = unp('<I', raw, off)[0]
                if ln == 0:
                    break
                frn, par = unp('<QQ', raw, off + 8)
                att = unp('<I', raw, off + 52)[0]
                nl, no = unp('<HH', raw, off + 56)
                nome = raw[off + no:off + no + nl].decode('utf-16-le', 'replace')
                if att & 0x10:
                    cartelle[frn & 0xFFFFFFFFFFFF] = (par & 0xFFFFFFFFFFFF, nome)
                elif os.path.splitext(nome)[1].lower() in _EXT:
                    brani.append((par & 0xFFFFFFFFFFFF, nome))
                off += ln
            _respira(4)
        memo = {5: r.rstrip('\\')}                       # 5 = la radice del disco NTFS

        def via(frn):
            giro = []
            while frn not in memo:
                v = cartelle.get(frn)
                if v is None or len(giro) > 200:
                    return None
                giro.append((frn, v[1]))
                frn = v[0]
            p = memo[frn]
            for f, nm in reversed(giro):
                if p is None:
                    memo[f] = None
                    continue
                low = nm.lower()
                p = None if (low in _SALTA or low.startswith('$')) and p.count('\\') == 0 else p + '\\' + nm
                memo[f] = p
            return memo[giro[0][0]] if giro else p
        out = []
        for par, nome in brani:
            d = via(par)
            if d:
                out.append((nome.lower(), d + '\\' + nome))
        return out
    finally:
        _k32.CloseHandle(h)


def _cammina(r):
    out = []
    stack = [r]
    while stack:
        d = stack.pop()
        try:
            with os.scandir(d) as it:
                for e in it:
                    _respira()
                    try:
                        if e.is_dir(follow_symlinks=False):
                            low = e.name.lower()
                            if d == r and (low in _SALTA or low.startswith('$')):
                                continue
                            stack.append(e.path)
                        elif _buono(e.name):
                            out.append((e.name.lower(), e.path))
                    except Exception:
                        continue
        except Exception:
            continue
    return out


def _indicizza(r, forza=False):
    serie, fs = _info(r)
    if serie is None:
        return
    # a ogni avvio di KaraDom si rifa' (i file spostati a KaraDom chiuso); intanto vale l'indice di prima.
    # I cambi visti dai guardiani MENTRE si costruisce si rimettono sopra dopo lo scambio.
    with _scrivi:
        _st['durante'][r] = []
    t = time.time()
    try:
        righe, modo = (_mft(r), 'mft') if fs == 'NTFS' else (None, '')
        if righe is None:
            righe, modo = _cammina(r), 'cartelle'
        tb, nuova, sig = _tab(r), _tab(r) + '_nuova', int(time.time() * 1000)
        c = _con()
        try:
            c.execute('DROP TABLE IF EXISTS %s' % nuova)
            c.execute('CREATE TABLE %s (nome TEXT, path TEXT, norm TEXT)' % nuova)
            for i in range(0, len(righe), 20000):            # a pezzi: la ricerca intanto risponde
                with c:
                    c.executemany('INSERT INTO %s VALUES (?,?,?)' % nuova, _con_norm(righe[i:i + 20000]))
                _respira(1)
            c.execute('CREATE INDEX i_n_%s_%d ON %s (nome)' % (r[0], sig, nuova))
            c.execute('CREATE INDEX i_p_%s_%d ON %s (path)' % (r[0], sig, nuova))
            c.execute('CREATE INDEX i_m_%s_%d ON %s (norm)' % (r[0], sig, nuova))
            with _scrivi:
                with c:
                    c.execute('DROP TABLE IF EXISTS %s' % tb)
                    c.execute('ALTER TABLE %s RENAME TO %s' % (nuova, tb))
                    c.execute('INSERT OR REPLACE INTO vol VALUES (?,?,?,?,?)', (r, serie, time.time(), modo, len(righe)))
                rifare = _st['durante'].pop(r, [])
        finally:
            c.close()
        for add, rem in rifare:
            _cambi(r, add, rem)
        _st['pronti'].add(r)
        _log('%s indicizzato (%s): %d brani in %.1f s' % (r, modo, len(righe), time.time() - t))
    finally:
        with _scrivi:
            _st['durante'].pop(r, None)


# -------------------------------------------------- Windows avvisa dei cambi --

class _Guardiano(threading.Thread):
    def __init__(self, r):
        threading.Thread.__init__(self, daemon=True, name='291-guarda-' + r[0])
        self.r, self.h, self.fermo = r, None, False

    def ferma(self):
        self.fermo = True
        try:
            if self.h:
                _k32.CancelIoEx(self.h, None)
        except Exception:
            pass

    def run(self):
        h = _k32.CreateFileW(self.r, 0x0001, 0x7, None, 3, 0x02000000, None)
        if not h or h == _INVALID:
            return
        self.h = h
        dim = 65536
        buf = ctypes.create_string_buffer(dim)
        n = wintypes.DWORD()
        try:
            while not self.fermo:
                if not _k32.ReadDirectoryChangesW(h, buf, dim, True, 0x1 | 0x2, ctypes.byref(n), None, None):
                    break
                if self.fermo:
                    break
                if n.value == 0:                             # troppi cambi insieme: si rifa' il disco
                    threading.Thread(target=_indicizza, args=(self.r, True), daemon=True).start()
                    continue
                raw = buf.raw[:n.value]
                off, add, rem = 0, [], []
                while True:
                    nxt, az, ln = struct.unpack_from('<III', raw, off)
                    p = os.path.join(self.r, raw[off + 12:off + 12 + ln].decode('utf-16-le', 'replace'))
                    if az in (1, 5):
                        add.append(p)
                    elif az in (2, 4):
                        rem.append(p)
                    if not nxt:
                        break
                    off += nxt
                if add or rem:
                    with _cq['lock']:
                        _cq['l'].append((self.r, add, rem))
                    _cq['ev'].set()
        finally:
            try:
                _k32.CloseHandle(h)
            except Exception:
                pass


_cq = {'l': [], 'lock': threading.Lock(), 'ev': threading.Event()}


def _lavora_cambi():
    """Un solo lavoratore: i cambi dei guardiani a gruppi (il guardiano torna subito ad ascoltare Windows)."""
    while True:
        _cq['ev'].wait()
        time.sleep(0.15)                                 # raccoglie gli avvisi che arrivano insieme
        with _cq['lock']:
            lotto, _cq['l'] = _cq['l'], []
            _cq['ev'].clear()
        per = {}
        for r, add, rem in lotto:
            a, b = per.setdefault(r, ([], []))
            a.extend(add)
            b.extend(rem)
        for r, (add, rem) in per.items():
            try:
                _cambi(r, add, rem)
            except Exception as e:
                _log('cambi %s: %s' % (r, e))


def _cambi(r, add, rem):
    with _scrivi:
        d = _st['durante'].get(r)
        if d is not None:
            d.append((list(add), list(rem)))             # si sta rifacendo il disco: si rimettono dopo
    nuovi, via, cartelle_via = [], [], []
    for p in rem:
        if _buono(p):
            via.append(p)
        else:
            cartelle_via.append(p)                       # forse una cartella: via tutto quello che c'era sotto
    for p in add:
        if _buono(p):
            if os.path.isfile(p):
                nuovi.append((os.path.basename(p).lower(), p))
        elif os.path.isdir(p):
            nuovi.extend(_cammina(p))
    if not (nuovi or via or cartelle_via):
        return
    tb = _tab(r)
    with _scrivi:
        c = _con()
        try:
            if tb not in _tabelle(c):
                c.execute('CREATE TABLE IF NOT EXISTS %s (nome TEXT, path TEXT, norm TEXT)' % tb)
                c.execute('CREATE INDEX IF NOT EXISTS i_m_%s_0 ON %s (norm)' % (r[0], tb))
                c.execute('CREATE INDEX IF NOT EXISTS i_n_%s_0 ON %s (nome)' % (r[0], tb))
                c.execute('CREATE INDEX IF NOT EXISTS i_p_%s_0 ON %s (path)' % (r[0], tb))
                c.execute('INSERT OR IGNORE INTO vol VALUES (?,?,?,?,?)', (r, None, 0, 'cambi', 0))
            with c:
                for p in via:
                    c.execute('DELETE FROM %s WHERE path=?' % tb, (p,))
                for d in cartelle_via:
                    pre = d.rstrip(os.sep) + os.sep
                    c.execute('DELETE FROM %s WHERE path >= ? AND path < ?' % tb, (pre, pre[:-1] + chr(ord(os.sep) + 1)))
                for n, p in nuovi:
                    c.execute('DELETE FROM %s WHERE path=?' % tb, (p,))
                c.executemany('INSERT INTO %s VALUES (?,?,?)' % tb, _con_norm(nuovi))
        finally:
            c.close()


def _lavora():
    threading.Thread(target=_lavora_cambi, daemon=True, name='291-cambi').start()
    while time.time() - _st['avvio'] < 45:               # KaraDom prima si apre in pace
        time.sleep(3)
    try:
        c = _con()
        c.execute('DROP TABLE IF EXISTS f')              # tabella unica della prima prova
        for (t,) in c.execute("SELECT name FROM sqlite_master WHERE type='table' AND substr(name, 1, 2) = 'v_'").fetchall():
            c.execute('DROP TABLE IF EXISTS %s' % t)     # tabelle della v1 (senza norm)
        c.close()
    except Exception:
        pass
    while True:
        try:
            voluti = _dischi()
            for r in list(_st['guardiani']):
                g = _st['guardiani'][r]
                if r not in voluti or not g.is_alive():
                    g.ferma()
                    del _st['guardiani'][r]
                    _st['pronti'].discard(r)
            for r in voluti:
                if r not in _st['guardiani']:
                    g = _Guardiano(r)                    # prima il guardiano: nessun cambio perso durante l'indice
                    _st['guardiani'][r] = g
                    g.start()
                if r not in _st['pronti']:
                    while _suona():
                        time.sleep(2)
                    try:
                        _indicizza(r)
                    except Exception as e:
                        _log('%s: %s' % (r, e))
        except Exception as e:
            _log('giro: %s' % e)
        time.sleep(30)                                   # chiavette/dischi nuovi


# --------------------------------------------------------------- la ricerca --

def _somiglia(vecchio, candidati):
    pv = vecchio.lower().replace('/', '\\').split('\\')[:-1]

    def punti(p):
        pc = p.lower().split('\\')[:-1]
        n = 0
        while n < min(len(pv), len(pc)) and pv[-1 - n] == pc[-1 - n]:
            n += 1
        return n
    return max(candidati, key=punti)


def trova(vecchio):
    v = str(vecchio).replace('/', os.sep)
    nome = os.path.basename(v).lower()
    if not nome or not os.path.exists(_file_db()):
        return None
    t = time.perf_counter()
    q = _norm(nome)
    parole = q.split()
    est = os.path.splitext(nome)[1]
    c = _con()
    try:
        tabelle = _tabelle(c)

        def cerca(sql, arg):
            out = []
            for tb in tabelle:
                out += [r[0] for r in c.execute(sql % tb, arg)]
            return [p for p in out if os.path.isfile(p)]
        cand, come = cerca('SELECT path FROM %s WHERE nome=? LIMIT 200', (nome,)), 'stesso nome'
        if not cand and len(parole) >= 4:                 # nomi troppo corti: solo identici
            cand, come = cerca('SELECT path FROM %s WHERE norm=? LIMIT 200', (q,)), 'stesse parole'
            if not cand:                                 # il file ha qualcosa in piu' in coda (_Extra, BY DOM, CORI...)
                cand, come = cerca('SELECT path FROM %s WHERE norm>? AND norm<? LIMIT 200',
                                   (q + ' ', q + ' ~')), 'nome con aggiunta'
                cand = [p for p in cand if len(_norm(os.path.basename(p)).split()) - len(parole) <= 3]
            k = len(parole) - 1
            minimo = max(3, min(len(parole) - 3, (len(parole) * 7 + 9) // 10))   # fino a 3 parole in coda (BY DOM CORI)
            while not cand and k >= minimo:   # il vecchio aveva qualcosa in piu'
                cand, come = cerca('SELECT path FROM %s WHERE norm=? LIMIT 200', (' '.join(parole[:k]),)), 'nome piu corto'
                k -= 1
    finally:
        c.close()
    if not cand:
        _log('non trovato nel PC (%.1f ms): %s' % ((time.perf_counter() - t) * 1000, nome))
        return None
    stessa = [p for p in cand if os.path.splitext(p)[1].lower() == est] or cand
    corti = min(len(_norm(os.path.basename(p))) for p in stessa)
    stessa = [p for p in stessa if len(_norm(os.path.basename(p))) == corti]
    p = _somiglia(v, stessa)
    _log('ritrovato nel PC (%s) in %.1f ms: %s' % (come, (time.perf_counter() - t) * 1000, p))
    return p


# [05-12-2026] Utente: "applica tutte le patch anche agli altri con la versione 5.3.12": oltre ai PC del titolare
# vale per tutti i KaraDom 5.3.12.
def _versione_5312():
    for dove, come in (('moduli.versione', 'APP_VERSION'), ('moduli.ui', 'APP_VERSION'),
                       ('moduli.updater', 'CURRENT_VERSION')):
        try:
            v = str(getattr(__import__(dove, fromlist=[come]), come) or '')
            if v:
                return v == '5.3.12'
        except Exception:
            continue
    return False


def apply():
    if not _versione_5312():
        return False                 # solo KaraDom 5.3.12
    if _spenta():
        return False
    try:
        import moduli.libreria as ml
        C = ml.LibreriaSlider
    except Exception as e:
        _log('libreria: %s' % e)
        return False
    if getattr(C, '_ver291', None) == _VER:
        return True
    prima = getattr(C, '_o291_ritrova', None) or getattr(C, '_ritrova_file_nei_preferiti', None)
    C._o291_ritrova = prima

    def _ritrova_file_nei_preferiti(self, vecchio):
        try:
            p = trova(vecchio)
            if p:
                return p
        except Exception as e:
            _log('ricerca: %s' % e)
        return prima(self, vecchio) if prima else None

    C._ritrova_file_nei_preferiti = _ritrova_file_nei_preferiti
    C._ver291 = _VER
    if not _st['lavoro']:
        _st['lavoro'] = threading.Thread(target=_lavora, daemon=True, name='291-indice')
        _st['lavoro'].start()
    _log('brani spostati: cercati in tutto il PC (indice come Everything)')
    return True


def revert():
    return False
