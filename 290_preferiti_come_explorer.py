# 290 - preferiti come explorer

import os
import sys
import time
import json
import hashlib
import sqlite3
import tempfile
import threading
import ctypes
from ctypes import wintypes

_VER = 8

_EXT = {'.mp3', '.mp4', '.avi', '.mkv', '.flv', '.wav', '.flac', '.aac', '.ogg', '.wma', '.m4a', '.webm',
        '.mov', '.wmv', '.mpg', '.mpeg', '.mid', '.midi', '.kar', '.kfn', '.mkf', '.m4v', '.aiff', '.aif',
        '.opus', '.ape', '.m4b', '.mp2', '.ra', '.rm', '.mka', '.3gp'}
_SEP = os.sep
_DOPO = chr(ord(os.sep) + 1)

_st = {'lib': None, 'motore': False, 'tk': False}
_coda = []
_coda_lock = threading.Lock()
_sveglia = threading.Event()
_tk_coda = []
_tk_lock = threading.Lock()
_mem = {'add': {}, 'rem': set(), 'lock': threading.Lock()}
_guardiani = {}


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


def _titolare():
    return _titolare_licenza() or _versione_5312()


def _titolare_licenza():
    try:
        from moduli.licensing import load_license
        d = load_license() or {}
        return (str(d.get('nome', '')).strip().lower(),
                str(d.get('cognome', '')).strip().lower()) == ('domenico', 'lembo')
    except Exception:
        return False


def _Database():
    try:
        from moduli.database import Database
        return Database
    except Exception:
        import moduli.libreria as lib
        return getattr(lib, 'Database', None)


def _spenta():
    try:
        return str(_Database().get_config('patch_290', '1')).strip() in ('0', 'no', 'off')
    except Exception:
        return False


def _log(msg):
    try:
        print('[290] %s' % msg)
    except Exception:
        pass


def _k(p):
    return os.path.normcase(os.path.normpath(p))


def _kv(p):
    return p.replace('/', '\\').lower()


def _pre(k):
    return k.rstrip('\\/') + _SEP


def _sotto(kp, kcart):
    return kp.startswith(_pre(kcart))


def _radice(p):
    return p + _SEP if len(p) == 2 and p[1] == ':' else p


def _vero(p):
    try:
        r = os.path.realpath(p)
        if r.startswith('\\\\?\\'):
            r = r[4:]
        if _k(r) == _k(p):
            return r
    except Exception:
        pass
    return p


def _suona():
    try:
        base = os.environ.get('LOCALAPPDATA') or tempfile.gettempdir()
        with open(os.path.join(base, 'KaraDom', 'studio_bridge.json'), 'r', encoding='utf-8') as f:
            d = json.load(f)
        return bool(d.get('playing')) and time.time() - float(d.get('ts', 0)) < 3
    except Exception:
        return False


def _aspetta_silenzio():
    while _suona():
        time.sleep(1.0)


_resp = {'n': 0, 't': 0.0, 's': 0.0}


_partenza = time.time()


def _cpu_processo():
    try:
        class FT(ctypes.Structure):
            _fields_ = [('lo', wintypes.DWORD), ('hi', wintypes.DWORD)]
        a, b, k, u = FT(), FT(), FT(), FT()
        h = ctypes.windll.kernel32.GetCurrentProcess()
        ctypes.windll.kernel32.GetProcessTimes(h, ctypes.byref(a), ctypes.byref(b), ctypes.byref(k), ctypes.byref(u))
        return ((k.hi << 32 | k.lo) + (u.hi << 32 | u.lo)) / 1e7
    except Exception:
        return None


def _aspetta_avvio():
    while time.time() - _partenza < 60:
        time.sleep(2)
    for _ in range(60):
        c0, t0 = _cpu_processo(), time.time()
        time.sleep(3)
        c1 = _cpu_processo()
        if c0 is None or c1 is None or (c1 - c0) / (time.time() - t0) < 0.25:
            break
    _aspetta_silenzio()


def _respira_ora():
    _resp['n'] = 199
    _respira()


def _respira():
    _resp['n'] += 1
    if _resp['n'] % 200:
        return
    ora = time.perf_counter()
    if not _resp['t']:
        _resp['t'] = ora
    if ora - _resp['t'] >= 0.010:
        time.sleep(0.025)
        _resp['t'] = time.perf_counter()
        if ora - _resp['s'] > 1.0:
            _resp['s'] = ora
            if _suona():
                _aspetta_silenzio()


_filtro = {'t': 0, 'p': []}


def _buono(nome):
    if os.path.splitext(nome)[1].lower() not in _EXT:
        return False
    if time.time() - _filtro['t'] > 30:
        try:
            f = str(_Database().get_config('filtro_estensioni', '') or '').strip()
            _filtro['p'] = [x.strip().lower() for x in f.split(',') if x.strip()]
        except Exception:
            _filtro['p'] = []
        _filtro['t'] = time.time()
    if _filtro['p']:
        from fnmatch import fnmatch
        n = nome.lower()
        return any(fnmatch(n, p) for p in _filtro['p'])
    return True


def _cammina(cartella):
    out = []
    stack = [cartella]
    while stack:
        d = stack.pop()
        try:
            with os.scandir(d) as it:
                for e in it:
                    _respira()
                    try:
                        if e.is_dir(follow_symlinks=False):
                            stack.append(e.path)
                        elif _buono(e.name):
                            out.append(e.path)
                    except Exception:
                        continue
        except Exception:
            continue
    return out


def _ntfs(p):
    try:
        r = os.path.splitdrive(os.path.abspath(p))[0] + _SEP
        b = ctypes.create_unicode_buffer(64)
        if ctypes.windll.kernel32.GetVolumeInformationW(r, None, 0, None, None, None, b, 64):
            return b.value.upper() == 'NTFS'
    except Exception:
        pass
    return False


def _serie(p):
    try:
        r = os.path.splitdrive(os.path.abspath(p))[0] + _SEP
        s = wintypes.DWORD()
        if ctypes.windll.kernel32.GetVolumeInformationW(r, None, 0, ctypes.byref(s), None, None, None, 0):
            return float(s.value)
    except Exception:
        pass
    return None


# ----------------------------------------------------------- il DB della 245 --

def _file_db():
    base = os.environ.get('LOCALAPPDATA') or os.path.expanduser('~')
    return os.path.join(base, 'KaraDom', 'elenchi', 'brani.db')


def _db_acceso():
    try:
        from moduli.database import Database
        return str(Database.get_config('db_brani_245', '0')).strip() == '1'
    except Exception:
        return False


def _con():
    f = _file_db()
    if not _db_acceso() or not os.path.exists(f):
        return None
    c = sqlite3.connect(f, timeout=30)
    c.execute('PRAGMA synchronous=NORMAL')
    c.execute('CREATE TABLE IF NOT EXISTS cartelle290 (chiave TEXT PRIMARY KEY, mtime REAL) WITHOUT ROWID')
    return c


def _nome(k):
    return k.rsplit(_SEP, 1)[-1]


def _file_nomi():
    return os.path.join(os.path.dirname(_file_db()), 'nomi.db')


def _nomi_con():
    f = _file_nomi()
    if not _db_acceso() or not os.path.exists(f):
        return None
    c = sqlite3.connect(f, timeout=10)
    c.execute('PRAGMA synchronous=NORMAL')
    return c


def _nomi_allineati():
    c = _con()
    if c is None:
        return
    try:
        nb = c.execute('SELECT count(*) FROM basi').fetchone()[0]
        n = _nomi_con()
        nn = -1
        if n is not None:
            try:
                nn = n.execute("SELECT v FROM meta WHERE k='quanti'").fetchone()[0]
            except Exception:
                nn = -1
            finally:
                n.close()
        if nb == nn:
            return
        _aspetta_silenzio()
        t = time.time()
        tmp = _file_nomi() + '.nuovo'
        if os.path.exists(tmp):
            os.remove(tmp)
        w = sqlite3.connect(tmp)
        w.execute('PRAGMA journal_mode=OFF')
        w.execute('PRAGMA synchronous=OFF')
        w.execute('CREATE TABLE n (nome TEXT, chiave TEXT)')
        w.execute('CREATE TABLE meta (k TEXT PRIMARY KEY, v INTEGER)')
        cur = c.execute('SELECT chiave FROM basi')
        tot = 0
        while True:
            pezzo = cur.fetchmany(50000)
            if not pezzo:
                break
            w.executemany('INSERT INTO n VALUES (?,?)', ((_nome(r[0]), r[0]) for r in pezzo))
            tot += len(pezzo)
            _respira_ora()
        w.execute('CREATE INDEX i_nome ON n (nome)')
        w.execute("INSERT INTO meta VALUES ('quanti', ?)", (tot,))
        w.commit()
        w.close()
        for _ in range(20):
            try:
                os.replace(tmp, _file_nomi())
                break
            except Exception:
                time.sleep(0.2)
        _log('nomi dei brani pronti (per ritrovare i file spostati): %d in %.1f s' % (tot, time.time() - t))
    finally:
        c.close()


def _nomi_cambia(add, rem):
    n = _nomi_con()
    if n is None:
        return
    try:
        with n:
            for k in rem:
                n.execute('DELETE FROM n WHERE nome=? AND chiave=?', (_nome(k), k))
            n.executemany('INSERT INTO n VALUES (?,?)', ((_nome(k), k) for k in add))
            n.execute("UPDATE meta SET v = v + ? WHERE k='quanti'", (len(add) - len(rem),))
    finally:
        n.close()


def _letti():
    try:
        c = _con()
        if c is None:
            return []
        try:
            return [r[0] for r in c.execute('SELECT cartella FROM letti')]
        finally:
            c.close()
    except Exception:
        return []


def _coperta(k, letti):
    return any(k == l or _sotto(k, l) for l in letti)


def _db_applica(add, rem):
    """Scrive i cambi nel DB. Torna i brani DAVVERO nuovi (prima non c'erano) e quelli davvero tolti."""
    c = _con()
    if c is None:
        return dict(add), set(rem)
    try:
        letti = [r[0] for r in c.execute('SELECT cartella FROM letti')]
        veri_add, veri_rem = {}, set()
        nuovi_db = []
        with c:
            for k in rem:
                if c.execute('DELETE FROM basi WHERE chiave=?', (k,)).rowcount:
                    veri_rem.add(k)
                a = _pre(k)
                for (kk,) in c.execute('SELECT chiave FROM basi WHERE chiave >= ? AND chiave < ?',
                                       (a, a[:-1] + _DOPO)).fetchall():
                    veri_rem.add(kk)
                c.execute('DELETE FROM basi WHERE chiave >= ? AND chiave < ?', (a, a[:-1] + _DOPO))
                c.execute('DELETE FROM cartelle290 WHERE chiave = ? OR (chiave >= ? AND chiave < ?)',
                          (k, a, a[:-1] + _DOPO))
                if not _coperta(k, letti):
                    veri_rem.add(k)
            for k, p in add.items():
                if not _coperta(k, letti):
                    veri_add[k] = p
                    continue
                if c.execute('SELECT 1 FROM basi WHERE chiave=?', (k,)).fetchone():
                    continue
                c.execute('INSERT INTO basi VALUES (?,?)', (k, p))
                nuovi_db.append(k)
                veri_add[k] = p
        tolti_db = [k for k in veri_rem if _coperta(k, letti)]
    finally:
        c.close()
    try:
        _nomi_cambia(nuovi_db, tolti_db)
    except Exception as e:
        _log('nomi: %s' % e)
    return veri_add, veri_rem


def _svuota_ultima_245():
    for m in list(sys.modules.values()):
        try:
            u = getattr(m, '_ultima', None)
            if isinstance(u, dict) and hasattr(m, '_scrivi') and hasattr(m, '_letta'):
                u.clear()
        except Exception:
            pass


def _nome_file(cartella, coda):
    base = os.environ.get('LOCALAPPDATA') or os.path.expanduser('~')
    h = hashlib.sha1(os.path.normpath(cartella or '').lower().encode('utf-8', 'replace')).hexdigest()[:16]
    return os.path.join(base, 'KaraDom', 'elenchi', h + coda)


def _gz_superati(chiavi):
    letti = _letti()
    viste = set()
    for kp in chiavi:
        k = os.path.dirname(kp)
        while k and k not in viste:
            viste.add(k)
            if not _coperta(k, letti):
                for var in (k, k + _SEP):
                    g = _nome_file(var, '.txt.gz')
                    if os.path.exists(g):
                        try:
                            os.remove(g)
                        except Exception:
                            pass
            su = os.path.dirname(k)
            if su == k:
                break
            k = su


# ------------------------------------- recupero dei cambi fatti a KaraDom chiuso --

def _ripassa(cartella):
    """Una cartella alla volta: la memoria resta piccola anche con milioni di file.
    Su NTFS si aprono solo le cartelle con la data cambiata; sugli altri dischi tutte."""
    c = _con()
    if c is None:
        return {}, set()
    t0 = time.time()
    cartella = _vero(_radice(cartella.rstrip('\\/')))
    kl = _k(cartella).rstrip('\\/')
    fidata = _ntfs(cartella)
    add, rem = {}, set()
    viste = 0
    aperte = 0
    righe_mt = []
    try:
        serie = _serie(cartella)
        r = c.execute('SELECT mtime FROM cartelle290 WHERE chiave=?', ('?vol|' + kl,)).fetchone()
        if r and serie is not None and r[0] != serie:
            _log('%s: ALTRO disco (numero di serie diverso): non tocco niente' % cartella)
            return {}, set()
        prima_volta = not c.execute('SELECT 1 FROM cartelle290 WHERE chiave=?', (kl,)).fetchone()
        stack = [(_radice(cartella), None)]
        while stack:
            d, mt = stack.pop()
            kd = _k(d)
            try:
                if mt is None:
                    mt = os.stat(d).st_mtime
            except Exception:
                continue
            viste += 1
            r = c.execute('SELECT mtime FROM cartelle290 WHERE chiave=?', (kd,)).fetchone()
            cambiata = (not fidata) or prima_volta or not r or r[0] != mt
            sotto, file_qui = [], {}
            try:
                with os.scandir(d) as it:
                    for e in it:
                        _respira()
                        try:
                            if e.is_dir(follow_symlinks=False):
                                sotto.append((e.path, e.stat(follow_symlinks=False).st_mtime))
                            elif cambiata and _buono(e.name):
                                file_qui[_k(e.path)] = e.path
                        except Exception:
                            continue
            except Exception:
                continue
            stack.extend(sotto)
            if not cambiata:
                continue
            aperte += 1
            a = _pre(kd)
            n = len(a)
            nel_db = set()
            for (kk,) in c.execute("SELECT chiave FROM basi WHERE chiave >= ? AND chiave < ? "
                                   "AND instr(substr(chiave, ?), ?) = 0", (a, a[:-1] + _DOPO, n + 1, _SEP)):
                nel_db.add(kk)
            for kk, p in file_qui.items():
                if kk not in nel_db:
                    add[kk] = p
            for kk in nel_db:
                if kk not in file_qui:
                    rem.add(kk)
            if not prima_volta:
                ora = {_k(s) for s, _m in sotto}
                for (kk,) in c.execute("SELECT chiave FROM cartelle290 WHERE chiave >= ? AND chiave < ? "
                                       "AND instr(substr(chiave, ?), ?) = 0", (a, a[:-1] + _DOPO, n + 1, _SEP)):
                    if kk not in ora:
                        rem.add(kk)
            righe_mt.append((kd, mt))
        if prima_volta:
            a = _pre(kl)
            visitate = {kd for kd, _m in righe_mt}
            visitate.add(kl)
            for (kk,) in c.execute('SELECT chiave FROM basi WHERE chiave >= ? AND chiave < ?', (a, a[:-1] + _DOPO)):
                _respira()
                if os.path.dirname(kk) not in visitate:
                    rem.add(kk)
            righe_mt.append((kl, os.stat(_radice(cartella)).st_mtime))
        a = _pre(kl)
        tot = c.execute('SELECT count(*) FROM basi WHERE chiave >= ? AND chiave < ?', (a, a[:-1] + _DOPO)).fetchone()[0]
        via = 0
        for kk in rem:
            via += c.execute('SELECT count(*) FROM basi WHERE chiave=?', (kk,)).fetchone()[0]
            q = _pre(kk)
            via += c.execute('SELECT count(*) FROM basi WHERE chiave >= ? AND chiave < ?',
                             (q, q[:-1] + _DOPO)).fetchone()[0]
        if via > 200 and via > tot * 0.5:
            _log('%s: risulterebbero spariti %d brani su %d: disco diverso o non pronto, non tocco niente'
                 % (cartella, via, tot))
            return {}, set()
        with c:
            c.executemany('INSERT OR REPLACE INTO cartelle290 VALUES (?,?)', righe_mt)
            if serie is not None:
                c.execute('INSERT OR REPLACE INTO cartelle290 VALUES (?,?)', ('?vol|' + kl, serie))
    finally:
        c.close()
    _log('%s: %d cartelle, %d aperte, %d brani nuovi, %d spariti (%.1f s)%s' % (
        cartella, viste, aperte, len(add), len(rem), time.time() - t0, '' if fidata else ' [disco non NTFS]'))
    return add, rem


# ---------------------------------------------------- i guardiani di Windows --

_k32 = ctypes.WinDLL('kernel32', use_last_error=True)
_k32.CreateFileW.restype = wintypes.HANDLE
_k32.CreateFileW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p,
                             wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE]
_k32.ReadDirectoryChangesW.restype = wintypes.BOOL
_k32.ReadDirectoryChangesW.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD, wintypes.BOOL,
                                       wintypes.DWORD, ctypes.POINTER(wintypes.DWORD), ctypes.c_void_p,
                                       ctypes.c_void_p]
_k32.CancelIoEx.argtypes = [wintypes.HANDLE, ctypes.c_void_p]
_k32.CloseHandle.argtypes = [wintypes.HANDLE]
_INVALID = wintypes.HANDLE(-1).value


class _Guardiano(threading.Thread):
    def __init__(self, cartella):
        threading.Thread.__init__(self, daemon=True, name='290-guarda')
        self.cartella = cartella
        self.h = None
        self.fermo = False

    def ferma(self):
        self.fermo = True
        try:
            if self.h:
                _k32.CancelIoEx(self.h, None)
        except Exception:
            pass

    def run(self):
        h = _k32.CreateFileW(self.cartella, 0x0001, 0x7, None, 3, 0x02000000, None)
        if not h or h == _INVALID:
            _log('non posso guardare %s (errore %d)' % (self.cartella, ctypes.get_last_error()))
            return
        self.h = h
        dim = 1048576
        buf = ctypes.create_string_buffer(dim)
        n = wintypes.DWORD()
        _log('guardo %s' % self.cartella)
        try:
            while not self.fermo:
                ok = _k32.ReadDirectoryChangesW(h, buf, dim, True, 0x1 | 0x2, ctypes.byref(n), None, None)
                if not ok and dim > 65536 and ctypes.get_last_error() == 87:
                    dim = 65536
                    continue
                if not ok or self.fermo:
                    break
                if n.value == 0:
                    with _coda_lock:
                        _coda.append((0, self.cartella))
                    _sveglia.set()
                    continue
                raw = buf.raw[:n.value]
                off = 0
                ev = []
                while True:
                    nxt = int.from_bytes(raw[off:off + 4], 'little')
                    az = int.from_bytes(raw[off + 4:off + 8], 'little')
                    ln = int.from_bytes(raw[off + 8:off + 12], 'little')
                    ev.append((az, os.path.join(self.cartella, raw[off + 12:off + 12 + ln].decode('utf-16-le', 'replace'))))
                    if not nxt:
                        break
                    off += nxt
                with _coda_lock:
                    _coda.extend(ev)
                _sveglia.set()
        finally:
            try:
                _k32.CloseHandle(h)
            except Exception:
                pass
            self.h = None


def _da_guardare():
    cart = []
    try:
        for p in (_Database().get_preferiti() or []):
            if p.get('path'):
                cart.append(os.path.normpath(p['path']))
    except Exception:
        pass
    cart.extend(_letti())
    tenute = {}
    for c in cart:
        tenute.setdefault(_k(c), c)
    finali = []
    for k in sorted(tenute, key=len):
        if not _coperta(k, finali):
            finali.append(k)
    out = {}
    for k in finali:
        p = _vero(_radice(tenute[k].rstrip('\\/')))
        try:
            if os.path.isdir(p):
                out[k] = p
        except Exception:
            pass
    return out


def _sorveglia_guardiani():
    voluti = _da_guardare()
    for k in list(_guardiani):
        g = _guardiani[k]
        if k not in voluti or not g.is_alive():
            g.ferma()
            del _guardiani[k]
    nuovi = []
    for k, p in voluti.items():
        if k not in _guardiani:
            g = _Guardiano(p)
            _guardiani[k] = g
            g.start()
            nuovi.append(k)
    return nuovi


# ------------------------------------------------------- dai cambi all'elenco --

def _risolvi(eventi):
    stato = {}
    ripassa = []
    for az, p in eventi:
        if az == 0:
            ripassa.append(p)
        elif az in (1, 5):
            stato[_k(p)] = ('add', p)
        elif az in (2, 4):
            stato[_k(p)] = ('rem', p)
    add, rem, albero = {}, set(), set()
    for k, (cosa, p) in stato.items():
        if cosa == 'add':
            try:
                if os.path.isdir(p):
                    albero.add(os.path.dirname(p))
                    for f in _cammina(p):
                        add[_k(f)] = f
                elif os.path.isfile(p) and _buono(os.path.basename(p)):
                    add[k] = p
            except Exception:
                pass
        else:
            rem.add(k)
            if os.path.splitext(p)[1].lower() not in _EXT:
                albero.add(os.path.dirname(p))
    return add, rem, albero, ripassa


def _applica(add, rem, albero=()):
    for cart in albero:
        _albero_cambiato(cart)
    albero = ()
    if add or rem:
        try:
            add, rem = _db_applica(add, rem)
        except Exception as e:
            _log('DB non aggiornato: %s' % e)
        _svuota_ultima_245()
        if add or rem:
            _log('cambi sul disco: %d brani nuovi, %d tolti' % (len(add), len(rem)))
            _gz_superati(list(add) + list(rem))
            m = _mem
            with m['lock']:
                for k in rem:
                    m['add'].pop(k, None)
                m['add'].update(add)
                m['rem'] |= set(rem)
                for k in add:
                    m['rem'].discard(k)
            try:
                _spostati(add, rem)
            except Exception as e:
                _log('spostati: %s' % e)
    for cart in albero:
        _albero_cambiato(cart)


# ------------------------------------------ brani spostati: il percorso nuovo ovunque --

_TABELLE = (('playlist_brani', 'path'), ('playlist_auto_items', 'path'), ('volume_cache', 'path'),
            ('righe_lista', 'path'))


def _simile(vecchio, candidati):
    pv = _k(vecchio).split(_SEP)[:-1]

    def punti(p):
        pc = _k(p).split(_SEP)[:-1]
        n = 0
        while n < min(len(pv), len(pc)) and pv[-1 - n] == pc[-1 - n]:
            n += 1
        return n
    return max(candidati, key=punti)


def _spostati(add, rem):
    if not (add and rem):
        return
    per_nome = {}
    for k, p in add.items():
        per_nome.setdefault(os.path.basename(k), []).append(p)
    mappa = {}
    for k in rem:
        nome = os.path.basename(k)
        if os.path.splitext(nome)[1] in _EXT and nome in per_nome:
            mappa[k] = _simile(k, per_nome[nome])
    if mappa:
        _aggiorna_percorsi(mappa)


def _aggiorna_percorsi(mappa):
    tot = 0
    try:
        D = _Database()
        dbp = getattr(D, 'DB_PATH', None)
        if dbp and os.path.exists(dbp):
            c = sqlite3.connect(dbp, timeout=15)
            try:
                with c:
                    for t, col in _TABELLE:
                        try:
                            righe = c.execute('SELECT rowid, %s FROM %s' % (col, t)).fetchall()
                        except Exception:
                            continue
                        for rid, p in righe:
                            nuovo = mappa.get(_k(str(p))) if p else None
                            if nuovo:
                                try:
                                    c.execute('UPDATE OR IGNORE %s SET %s=? WHERE rowid=?' % (t, col), (nuovo, rid))
                                    tot += 1
                                except Exception:
                                    pass
            finally:
                c.close()
    except Exception as e:
        _log('percorsi nel DB non aggiornati: %s' % e)

    def scaletta():
        lib = _st['lib']
        n = 0
        if lib is not None:
            for iid, data in list((getattr(lib, '_sc_row_data', None) or {}).items()):
                try:
                    nuovo = mappa.get(_k(str(data.get('path', '') or '')))
                except Exception:
                    nuovo = None
                if nuovo:
                    data['path'] = nuovo
                    n += 1
            if n:
                try:
                    lib.salva_righe()
                except Exception:
                    pass
        if n or tot:
            _log('brani spostati: %d percorsi aggiornati (scaletta %d, playlist e volumi %d)' % (n + tot, n, tot))
    _in_finestra(scaletta)


def _trova_nuovo(vecchio):
    nome = os.path.basename(_k(vecchio))
    if not nome:
        return None
    t0 = time.time()
    n = _nomi_con()
    c = _con()
    if n is not None and c is not None:
        try:
            chiavi = [r[0] for r in n.execute('SELECT chiave FROM n WHERE nome = ? LIMIT 50', (nome,))]
            cand = []
            for kk in chiavi:
                r = c.execute('SELECT path FROM basi WHERE chiave=?', (kk,)).fetchone()
                if r:
                    cand.append(r[0])
        finally:
            n.close()
            c.close()
        cand = [p for p in cand if os.path.exists(p)]
    else:
        for x in (n, c):
            if x is not None:
                x.close()
        cand = []
    if cand:
        if cand:
            p = _simile(vecchio, cand)
            _log('ritrovato dall\'indice in %.2f s: %s' % (time.time() - t0, p))
            return p
    su = os.path.dirname(os.path.dirname(vecchio))
    for base in (os.path.dirname(su), su):
        if not base or not os.path.isdir(base):
            continue
        stack = [base]
        while stack and time.time() - t0 < 2.0:
            d = stack.pop()
            try:
                with os.scandir(d) as it:
                    for e in it:
                        try:
                            if e.is_dir(follow_symlinks=False):
                                stack.append(e.path)
                            elif e.name.lower() == nome:
                                _log('ritrovato vicino a dove stava in %.2f s: %s' % (time.time() - t0, e.path))
                                return e.path
                        except Exception:
                            continue
            except Exception:
                continue
        break
    c = _con()
    if c is not None:
        try:
            coda = _SEP + nome
            cand = [r[0] for r in c.execute('SELECT path FROM basi WHERE substr(chiave, ?) = ? LIMIT 50',
                                            (-len(coda), coda))]
        finally:
            c.close()
        cand = [p for p in cand if os.path.exists(p)]
        if cand:
            p = _simile(vecchio, cand)
            _log('ritrovato in tutto il DB in %.2f s: %s' % (time.time() - t0, p))
            return p
    return None


# ------------------------------------------------- le liste in memoria (KaraDom) --

def _cambi_terna(terna, kcart, add, rem):
    """Posizioni da togliere e brani da aggiungere per l'elenco di questa cartella (una passata, niente copie)."""
    brani = terna[0]
    rem_l = {k for k in rem if k == kcart or _sotto(k, kcart)}
    add_l = sorted(p for k, p in add.items() if _sotto(k, kcart))
    if not (rem_l or add_l):
        return None
    togli = []
    if rem_l:
        pref = tuple(_pre(k) for k in rem_l)
        lenti = len(rem_l) > 1000
        sep = _SEP
        for i, p in enumerate(brani):
            if not i % 2000 and lenti:
                _respira_ora()
            kk = p.replace('/', sep).lower()
            if kk in rem_l or kk.startswith(pref):
                togli.append(i)
    if not (togli or add_l):
        return None
    return togli, add_l


def _righe016(v):
    parole = v.get('parole')
    if parole is None:
        nl = v['nome'].lower()
        senza, est = os.path.splitext(nl)
        parole = senza.split() + ([est[1:]] if est else [])
    return (v.get('nome_lower') or v['nome'].lower(), ' ' + ' '.join(parole) + ' ', v.get('ext', ''))


def _nuova_terna(lib, terna, togli, add_l):
    """Togliere = l'ultimo prende il posto del tolto (niente scorrimento di milioni di posizioni)."""
    import re
    nb = list(terna[0])
    nv = list(terna[1]) if terna[1] is not None and len(terna[1]) == len(terna[0]) else None
    ni = dict(terna[2]) if isinstance(terna[2], dict) else {}
    mosse = []
    for i in sorted(togli, reverse=True):
        ni.pop(nb[i], None)
        ultimo = len(nb) - 1
        if i != ultimo:
            nb[i] = nb[ultimo]
            if nv is not None:
                nv[i] = nv[ultimo]
            mosse.append(('sposta', ultimo, i))
        else:
            mosse.append(('via', i, None))
        nb.pop()
        if nv is not None:
            nv.pop()
    for p in add_l:
        nb.append(p)
        v = lib._voce_brano(p)
        if nv is not None:
            nv.append(v)
        mosse.append(('nuovo', len(nb) - 1, v))
        ni[p] = re.findall(r"[a-zA-Z0-9àèéìòóù]+", os.path.splitext(os.path.basename(p))[0].lower())
    if nv is None:
        nv = [lib._voce_brano(p) for p in nb]
        mosse = None
    return (nb, nv, ni), mosse


def _tabella016_aggiorna(f, mosse):
    con = sqlite3.connect(f, timeout=10)
    try:
        with con:
            for cosa, a, b in mosse:
                if cosa == 'sposta':
                    con.execute('DELETE FROM basi WHERE pos=?', (b,))
                    con.execute('UPDATE basi SET pos=? WHERE pos=?', (b, a))
                elif cosa == 'via':
                    con.execute('DELETE FROM basi WHERE pos=?', (a,))
                else:
                    con.execute('INSERT OR REPLACE INTO basi VALUES (?,?,?,?)', (a,) + _righe016(b))
    finally:
        con.close()


def _lavora_memoria():
    lib = _st['lib']
    m = _mem
    with m['lock']:
        if not (m['add'] or m['rem']):
            return
        add, rem = dict(m['add']), set(m['rem'])
        m['add'].clear()
        m['rem'].clear()
    if lib is None:
        return
    _aspetta_silenzio()
    cache = getattr(lib, '_cache_brani', None)
    if cache is None:
        cache = lib._cache_brani = {}
    lavori = []
    for chiave, terna in list(cache.items()):
        try:
            r = _cambi_terna(terna, _k(chiave), add, rem)
        except Exception as e:
            _log('elenco %s: %s' % (chiave, e))
            continue
        if r:
            lavori.append((chiave, terna, r))
    corrente = getattr(lib, 'brani_completi', None)
    attivo = getattr(lib, 'percorso_attivo', '') or ''
    if corrente and attivo and not any(t[0] is corrente for _c, t, _r in lavori):
        r = _cambi_terna((corrente,), _k(attivo), add, rem)
        if r:
            lavori.append((None, (corrente, getattr(lib, 'brani_pc', None), getattr(lib, 'indice_preferiti', {})), r))
    if not lavori:
        return

    for chiave, terna, (togli, add_l) in lavori:
        nuova, mosse = _nuova_terna(lib, terna, togli, add_l)
        passo = {'ok': None}
        fatto = threading.Event()

        def ferma_tabella(terna=terna, passo=passo, fatto=fatto):
            try:
                pronta = getattr(lib, '_tabella016', None)
                if getattr(lib, 'brani_completi', None) is terna[0] and pronta and pronta[0] is terna[1]:
                    passo['ok'] = pronta[2]
                    lib._tabella016 = None
            finally:
                fatto.set()

        _in_finestra(ferma_tabella)
        fatto.wait(10)
        f016 = passo['ok']
        if f016 and mosse is not None:
            try:
                _tabella016_aggiorna(f016, mosse)
            except Exception as e:
                _log('tabella di ricerca non aggiornata (%s): si rifa\'' % e)
                try:
                    os.remove(f016)
                except Exception:
                    pass
                f016 = None
        else:
            for ff in (f016, _nome_file(chiave if chiave is not None else os.path.normpath(attivo).lower(),
                                        '.ricerca.db')):
                try:
                    if ff and os.path.exists(ff):
                        os.remove(ff)
                except Exception:
                    pass
            f016 = None

        def metti(chiave=chiave, terna=terna, nuova=nuova, f016=f016, n_t=len(togli), n_a=len(add_l)):
            if chiave is not None:
                if cache.get(chiave) is not terna:
                    with _mem['lock']:
                        _mem['add'].update(add)
                        _mem['rem'] |= rem
                    _sveglia.set()
                    return
                cache[chiave] = nuova
            if getattr(lib, 'brani_completi', None) is terna[0]:
                lib.brani_completi, lib.brani_pc, lib.indice_preferiti = nuova
                if f016:
                    lib._tabella016 = (nuova[1], len(nuova[1]), f016)
            _log('%s: +%d -%d brani (ora %d), senza rileggere il disco' % (chiave or attivo, n_a, n_t, len(nuova[0])))

        _in_finestra(metti)


# ------------------------------------------------------------------ l'albero --

def _albero_cambiato(cartella):
    lib = _st['lib']
    if lib is None:
        return
    cache = getattr(lib, '_pref_scan_cache', None) or {}
    kc = _k(cartella)
    chiavi = [c for c in list(cache) if _k(c) == kc]
    if not chiavi:
        return
    try:
        from moduli.disco_lento import lista_sottocartelle_sicura
    except Exception:
        return
    nuove = lista_sottocartelle_sicura(chiavi[0])
    if nuove is None:
        return

    def nella_finestra():
        for c in chiavi:
            cache[c] = nuove
        tree = getattr(lib, 'tree', None)
        if tree is None:
            return
        for nodo in _nodi(tree, kc):
            figli = tree.get_children(nodo)
            if figli and tree.item(figli[0])['text'] == '...':
                if not nuove:
                    tree.delete(figli[0])
                continue
            if not figli:
                if nuove:
                    tree.insert(nodo, 'end', text='...')
                continue
            base = str(tree.item(nodo)['values'][0])
            ci_sono = {}
            for f in figli:
                v = tree.item(f)['values']
                if v:
                    ci_sono[_k(str(v[0]))] = f
            volute = [(_k(os.path.join(base, n)), n, h) for n, h in nuove]
            vk = {x[0] for x in volute}
            for kk, f in ci_sono.items():
                if kk not in vk:
                    tree.delete(f)
            for pos, (kk, n, h) in enumerate(volute):
                if kk not in ci_sono:
                    ch = tree.insert(nodo, pos, text='📁 %s' % n, values=(os.path.join(base, n),))
                    if h:
                        tree.insert(ch, 'end', text='...')
            _log('albero: %s aggiornato (%d cartelle)' % (base, len(nuove)))

    _in_finestra(nella_finestra)


def _nodi(tree, kc, nodo=''):
    out = []
    for f in tree.get_children(nodo):
        v = tree.item(f)['values']
        if v and _k(str(v[0])) == kc:
            out.append(f)
        if tree.item(f, 'open'):
            out.extend(_nodi(tree, kc, f))
    return out


# ------------------------------------------------------------- il motore --

def _in_finestra(fn):
    with _tk_lock:
        _tk_coda.append(fn)


def _svuota_tk(lib):
    with _tk_lock:
        cose = list(_tk_coda)
        del _tk_coda[:]
    for fn in cose:
        try:
            fn()
        except Exception as e:
            _log('finestra: %s' % e)
    try:
        lib.parent.after(100, lambda: _svuota_tk(lib))
    except Exception:
        _st['tk'] = False


def _ripassa_sotto(kg):
    letti = _letti()
    for l in letti:
        if any(_sotto(l, a) for a in letti if a != l):
            continue
        if l == kg or _sotto(l, kg) or _sotto(kg, l):
            try:
                _aspetta_silenzio()
                a, r = _ripassa(l)
                _applica(a, r)
            except Exception as e:
                _log('recupero %s: %s' % (l, e))


def _motore():
    time.sleep(3)
    try:
        _sorveglia_guardiani()
    except Exception as e:
        _log('guardiani non partiti: %s' % e)

    def recupera():
        _aspetta_avvio()
        for k in list(_guardiani):
            _ripassa_sotto(k)
        _sveglia.set()
        while True:
            try:
                _nomi_allineati()
            except Exception as e:
                _log('nomi: %s' % e)
            time.sleep(600)
    threading.Thread(target=recupera, daemon=True, name='290-recupero').start()

    ultimo = time.time()
    while True:
        _sveglia.wait(30)
        _sveglia.clear()
        try:
            if time.time() - ultimo > 30:
                ultimo = time.time()
                for k in _sorveglia_guardiani():
                    _ripassa_sotto(k)
            fine = time.time() + 3
            while time.time() < fine:
                with _coda_lock:
                    n = len(_coda)
                time.sleep(0.4)
                with _coda_lock:
                    if len(_coda) == n:
                        break
            with _coda_lock:
                eventi = list(_coda)
                del _coda[:]
            if eventi:
                add, rem, albero, ripassa = _risolvi(eventi)
                _applica(add, rem, albero)
                for cart in ripassa:
                    _log('troppi cambi insieme in %s: la ripasso' % cart)
                    _ripassa_sotto(_k(cart))
            _lavora_memoria()
        except Exception as e:
            _log('giro: %s' % e)


def _parti(lib):
    _st['lib'] = lib
    if not _st['tk']:
        _st['tk'] = True
        try:
            lib.parent.after(100, lambda: _svuota_tk(lib))
        except Exception:
            _st['tk'] = False
    if not _st['motore']:
        _st['motore'] = True
        threading.Thread(target=_motore, daemon=True, name='290-motore').start()


def apply():
    if not _titolare():
        return False
    if _spenta():
        _log('spenta (patch_290=0)')
        return False
    try:
        import moduli.libreria as lib
    except Exception as e:
        _log('non attiva: %s' % e)
        return False
    C = getattr(lib, 'LibreriaSlider', None)
    if C is None or not hasattr(C, 'popola_albero'):
        return False
    if getattr(C, '_ver290', None) == _VER:
        return True
    pop0 = getattr(C, '_o290_popola', None) or C.popola_albero
    C._o290_popola = pop0

    def popola_albero(self, *a, **k):
        r = pop0(self, *a, **k)
        try:
            _parti(self)
        except Exception as e:
            _log('non partita: %s' % e)
        return r

    car0 = getattr(C, '_o290_carica', None) or C.carica_brani
    C._o290_carica = car0

    def carica_brani(self, cartella, forza=False, *a, **k):
        r = car0(self, cartella, forza, *a, **k)
        if forza:
            try:
                _parti(self)
                kc = _k(cartella)
                cache = getattr(self, '_pref_scan_cache', None) or {}
                giu = [c for c in list(cache) if _k(c) == kc or _sotto(_k(c), kc)]
                if not giu:
                    giu = [cartella]
                    cache[cartella] = []
                    self._pref_scan_cache = cache
                threading.Thread(target=lambda: [_albero_cambiato(c) for c in giu],
                                 daemon=True, name='290-albero').start()
                _log('aggiorna: rileggo anche le cartelle dell\'albero (%d)' % len(giu))
            except Exception as e:
                _log('aggiorna albero: %s' % e)
        return r

    rit0 = getattr(C, '_o290_ritrova', None) or getattr(C, '_ritrova_file_nei_preferiti', None)
    mem0 = getattr(C, '_o290_memorizza', None) or getattr(C, '_memorizza_nuovo_percorso', None)
    C._o290_ritrova, C._o290_memorizza = rit0, mem0

    def _ritrova_file_nei_preferiti(self, vecchio):
        try:
            p = _trova_nuovo(str(vecchio))
            if p:
                return p
        except Exception as e:
            _log('ritrova: %s' % e)
        return rit0(self, vecchio) if rit0 else None

    def _memorizza_nuovo_percorso(self, vecchio, nuovo):
        try:
            if _st['lib'] is None:
                _st['lib'] = self
            mp = {_k(str(vecchio)): nuovo}
            threading.Thread(target=lambda: _aggiorna_percorsi(mp), daemon=True, name='290-percorsi').start()
        except Exception as e:
            _log('memorizza: %s' % e)
            if mem0:
                return mem0(self, vecchio, nuovo)

    C._ritrova_file_nei_preferiti = _ritrova_file_nei_preferiti
    C._memorizza_nuovo_percorso = _memorizza_nuovo_percorso
    C.popola_albero = popola_albero
    C.carica_brani = carica_brani
    C._ver290 = _VER
    try:
        import gc
        for o in gc.get_objects():
            if isinstance(o, C) and getattr(o, 'tree', None) is not None:
                _parti(o)
                _log('agganciata a KaraDom gia\' aperto')
                break
    except Exception as e:
        _log('aggancio a caldo: %s' % e)
    _log('preferiti sempre aggiornati (Windows avvisa dei cambi)')
    return True


def revert():
    return False
