# 291 - trova il brano ovunque nel PC (indice come Everything)

import os
import sys
import time
import struct
import sqlite3
import threading
import ctypes
from ctypes import wintypes

_VER = 3
A_CALDO = False


_EXT = {'.mp3', '.mp4', '.avi', '.mkv', '.flv', '.wav', '.flac', '.aac', '.ogg', '.wma', '.m4a', '.webm',
        '.mov', '.wmv', '.mpg', '.mpeg', '.mid', '.midi', '.kar', '.kfn', '.mkf', '.m4v', '.aiff', '.aif',
        '.opus', '.ape', '.m4b', '.mp2', '.ra', '.rm', '.mka', '.3gp', '.cdg', '.zip'}
_SALTA = {'$recycle.bin', 'system volume information', '$windows.~bt', '$windows.~ws', 'config.msi'}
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
_k32.OpenProcess.restype = wintypes.HANDLE
_k32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
_k32.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
_k32.CreateMutexW.restype = wintypes.HANDLE
_k32.CreateMutexW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR]
_INVALID = wintypes.HANDLE(-1).value
_st = {'pronti': set(), 'lavoro': None, 'avvio': time.time(), 'guardiani': {}, 'durante': {}, 'fuori': False}
_scrivi = threading.Lock()
_BLOCCO = 20000


def _spenta():
    try:
        from moduli.database import Database
        return str(Database.get_config('patch_291', '1')) == '0'
    except Exception:
        return False


def _log(msg):
    try:
        print('[291] %s' % msg)
    except Exception:
        pass


def _brano(nome):
    return os.path.splitext(nome)[1].lower() in _EXT


def _cartella_db():
    base = os.environ.get('LOCALAPPDATA') or os.path.expanduser('~')
    d = os.path.join(base, 'KaraDom', 'elenchi')
    os.makedirs(d, exist_ok=True)
    return d


def _file_db():
    return os.path.join(_cartella_db(), 'pc3.db')


def _con(sola_lettura=False):
    if sola_lettura:
        c = sqlite3.connect('file:%s?mode=ro' % _file_db().replace('\\', '/'), uri=True, timeout=10,
                            check_same_thread=False)
        return c
    c = sqlite3.connect(_file_db(), timeout=60, check_same_thread=False)
    c.execute('PRAGMA journal_mode=WAL')
    c.execute('PRAGMA synchronous=NORMAL')
    c.execute('CREATE TABLE IF NOT EXISTS vol (radice TEXT PRIMARY KEY, serie REAL, quando REAL, modo TEXT, '
              'cartelle INTEGER, file INTEGER, brani INTEGER)')
    return c


def _tc(r):
    return 'd_' + r[0].upper()


def _tf(r):
    return 'f_' + r[0].upper()


def _norm(nome):
    import re
    import unicodedata
    s = unicodedata.normalize('NFKD', os.path.splitext(nome)[0].lower())
    s = ''.join(ch for ch in s if not unicodedata.combining(ch))
    return ' '.join(re.findall(r'[0-9a-z]+', s))


def _riga_file(cid, nome):
    return (cid, nome, _norm(nome) if _brano(nome) else None)


def _dischi_pronti(c):
    ok = {x[0] for x in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    return [r[0] for r in c.execute('SELECT radice FROM vol') if _tc(r[0]) in ok and _tf(r[0]) in ok]


def _crea(c, tc, tf, sig):
    c.execute('CREATE TABLE %s (id INTEGER PRIMARY KEY, path TEXT)' % tc)
    c.execute('CREATE TABLE %s (cart INTEGER, nome TEXT, norm TEXT)' % tf)


def _indici(c, r, tc, tf, sig):
    c.execute('CREATE INDEX i_dp_%s_%d ON %s (path COLLATE NOCASE)' % (r[0], sig, tc))
    c.execute('CREATE INDEX i_fc_%s_%d ON %s (cart)' % (r[0], sig, tf))
    c.execute('CREATE INDEX i_fn_%s_%d ON %s (nome COLLATE NOCASE)' % (r[0], sig, tf))
    c.execute('CREATE INDEX i_fm_%s_%d ON %s (norm) WHERE norm IS NOT NULL' % (r[0], sig, tf))


def _dischi():
    out = []
    mask = _k32.GetLogicalDrives()
    for i in range(26):
        if not mask & (1 << i):
            continue
        r = '%s:\\' % chr(65 + i)
        if _k32.GetDriveTypeW(r) in (2, 3):
            out.append(r)
    return out


def _info(r):
    serie = wintypes.DWORD()
    fs = ctypes.create_unicode_buffer(64)
    if _k32.GetVolumeInformationW(r, None, 0, ctypes.byref(serie), None, None, fs, 64):
        return float(serie.value), fs.value.upper()
    return None, ''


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
    """Dentro KaraDom: 10 ms di lavoro e 20 di pausa, fermo mentre suona. Nel processo a parte: quasi niente
    (ha la priorita' bassa e non tiene il GIL di KaraDom)."""
    _resp['n'] += 1
    if _resp['n'] % ogni:
        return
    ora = time.perf_counter()
    if _st['fuori']:
        if ora - _resp['t'] >= 0.200:
            time.sleep(0.005)
            _resp['t'] = time.perf_counter()
            while _suona():
                time.sleep(1.0)
        return
    if ora - _resp['t'] >= 0.010:
        time.sleep(0.020)
        _resp['t'] = time.perf_counter()
        while _suona():
            time.sleep(1.0)


class _MED(ctypes.Structure):
    _fields_ = [('start', ctypes.c_uint64), ('low', ctypes.c_int64), ('high', ctypes.c_int64)]


def _giro_mft(h, fa):
    """Scorre tutta la MFT; per ogni voce fa(frn, padre, attributi, nome). False se Windows rifiuta."""
    med = _MED(0, 0, 0x7FFFFFFFFFFFFFFF)
    dim = 1 << 20
    buf = ctypes.create_string_buffer(dim)
    ret = wintypes.DWORD()
    unp = struct.unpack_from
    while True:
        if not _k32.DeviceIoControl(h, 0x000900B3, ctypes.byref(med), ctypes.sizeof(med), buf, dim,
                                    ctypes.byref(ret), None):
            return ctypes.get_last_error() == 38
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
            fa(frn & 0xFFFFFFFFFFFF, par & 0xFFFFFFFFFFFF, att, raw[off + no:off + no + nl])
            off += ln
        _respira(4)


def _mft(r, c, tc, tf):
    """Riempie tc/tf leggendo la MFT del disco r. (cartelle, file, brani) o None se non si puo'."""
    h = _k32.CreateFileW('\\\\.\\' + r[:2], 0x80000000, 0x3, None, 3, 0, None)
    if not h or h == _INVALID:
        return None
    try:
        cartelle = {}

        def solo_cartelle(frn, par, att, nb):
            if att & 0x10:
                cartelle[frn] = (par, nb.decode('utf-16-le', 'replace'))
        if not _giro_mft(h, solo_cartelle):
            return None
        memo = {5: r.rstrip('\\')}

        def via(frn):
            giro = []
            while frn not in memo:
                v = cartelle.get(frn)
                if v is None or len(giro) > 300:
                    for f, _nm in giro:
                        memo[f] = None
                    return None
                giro.append((frn, v[1]))
                frn = v[0]
            p = memo[frn]
            for f, nm in reversed(giro):
                if p is not None:
                    low = nm.lower()
                    p = None if (low in _SALTA or low.startswith('$')) and p.count('\\') == 0 else p + '\\' + nm
                memo[f] = p
            return p
        ids = {}
        righe = [(1, r.rstrip('\\') + '\\')]
        ids[5] = 1
        prossimo = 2
        for frn in cartelle:
            p = via(frn)
            if p:
                ids[frn] = prossimo
                righe.append((prossimo, p))
                prossimo += 1
                if len(righe) >= _BLOCCO:
                    with c:
                        c.executemany('INSERT INTO %s VALUES (?,?)' % tc, righe)
                    righe = []
                    _respira(1)
        if righe:
            with c:
                c.executemany('INSERT INTO %s VALUES (?,?)' % tc, righe)
        n_cart = prossimo - 1
        del memo
        cartelle.clear()
        conta = {'f': 0, 'b': 0, 'righe': []}

        def file_(frn, par, att, nb):
            if att & 0x10:
                return
            cid = ids.get(par)
            if cid is None:
                return
            nome = nb.decode('utf-16-le', 'replace')
            riga = _riga_file(cid, nome)
            if riga[2] is not None:
                conta['b'] += 1
            conta['righe'].append(riga)
            if len(conta['righe']) >= _BLOCCO:
                with c:
                    c.executemany('INSERT INTO %s VALUES (?,?,?)' % tf, conta['righe'])
                conta['f'] += len(conta['righe'])
                conta['righe'] = []
        if not _giro_mft(h, file_):
            return None
        if conta['righe']:
            with c:
                c.executemany('INSERT INTO %s VALUES (?,?,?)' % tf, conta['righe'])
            conta['f'] += len(conta['righe'])
        return n_cart, conta['f'], conta['b']
    finally:
        _k32.CloseHandle(h)


def _cammina(radice, c, tc, tf, primo_id=None):
    """Scansione delle cartelle sotto radice (dischi non NTFS, o cartella nuova vista dal guardiano).
    primo_id None = tabella nuova (id da 1); altrimenti le cartelle si aggiungono a quelle che ci sono."""
    n_cart = n_file = n_brani = 0
    cart_righe, file_righe = [], []
    if primo_id is None:
        prossimo = 1
    else:
        prossimo = (c.execute('SELECT MAX(id) FROM %s' % tc).fetchone()[0] or 0) + 1

    def nuovo_id(p):
        nonlocal prossimo, n_cart
        if primo_id is not None:
            v = c.execute('SELECT id FROM %s WHERE path=? COLLATE NOCASE' % tc, (p,)).fetchone()
            if v:
                return v[0]
        i = prossimo
        prossimo += 1
        n_cart += 1
        cart_righe.append((i, p))
        return i
    rad = radice if len(radice) > 3 else radice.rstrip('\\') + '\\'
    stack = [(radice, nuovo_id(rad if len(radice) <= 3 else radice.rstrip('\\')))]
    while stack:
        d, did = stack.pop()
        try:
            with os.scandir(d) as it:
                for e in it:
                    _respira()
                    try:
                        if e.is_dir(follow_symlinks=False):
                            low = e.name.lower()
                            if len(d) <= 3 and (low in _SALTA or low.startswith('$')):
                                continue
                            stack.append((e.path, nuovo_id(e.path)))
                        else:
                            riga = _riga_file(did, e.name)
                            n_file += 1
                            if riga[2] is not None:
                                n_brani += 1
                            file_righe.append(riga)
                    except Exception:
                        continue
        except Exception:
            continue
        if len(file_righe) >= _BLOCCO or len(cart_righe) >= _BLOCCO:
            with c:
                c.executemany('INSERT INTO %s VALUES (?,?)' % tc, cart_righe)
                c.executemany('INSERT INTO %s VALUES (?,?,?)' % tf, file_righe)
            cart_righe, file_righe = [], []
    with c:
        c.executemany('INSERT INTO %s VALUES (?,?)' % tc, cart_righe)
        c.executemany('INSERT INTO %s VALUES (?,?,?)' % tf, file_righe)
    return n_cart, n_file, n_brani


def _indicizza(r, forza=False):
    serie, fs = _info(r)
    if serie is None:
        return
    with _scrivi:
        _st['durante'][r] = []
    t = time.time()
    try:
        sig = int(time.time() * 1000)
        tc, tf = _tc(r), _tf(r)
        nc, nf = tc + '_nuova', tf + '_nuova'
        c = _con()
        try:
            c.execute('DROP TABLE IF EXISTS %s' % nc)
            c.execute('DROP TABLE IF EXISTS %s' % nf)
            _crea(c, nc, nf, sig)
            quanti, modo = (_mft(r, c, nc, nf), 'mft') if fs == 'NTFS' else (None, '')
            if quanti is None:
                c.execute('DELETE FROM %s' % nc)
                c.execute('DELETE FROM %s' % nf)
                c.commit()
                quanti, modo = _cammina(r, c, nc, nf), 'cartelle'
            _indici(c, r, nc, nf, sig)
            with _scrivi:
                with c:
                    c.execute('DROP TABLE IF EXISTS %s' % tc)
                    c.execute('DROP TABLE IF EXISTS %s' % tf)
                    c.execute('ALTER TABLE %s RENAME TO %s' % (nc, tc))
                    c.execute('ALTER TABLE %s RENAME TO %s' % (nf, tf))
                    c.execute('INSERT OR REPLACE INTO vol VALUES (?,?,?,?,?,?,?)',
                              (r, serie, time.time(), modo) + tuple(quanti))
                rifare = _st['durante'].pop(r, [])
        finally:
            c.close()
        for add, rem in rifare:
            _cambi(r, add, rem)
        _st['pronti'].add(r)
        _log('%s indicizzato (%s): %d cartelle, %d file (%d brani) in %.1f s'
             % ((r, modo) + tuple(quanti) + (time.time() - t,)))
    finally:
        with _scrivi:
            _st['durante'].pop(r, None)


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
                if n.value == 0:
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
        time.sleep(0.15)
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


def _id_cartella(c, tc, p, crea):
    p = p.rstrip('\\') if len(p) > 3 else p[:2] + '\\'
    v = c.execute('SELECT id FROM %s WHERE path=? COLLATE NOCASE' % tc, (p,)).fetchone()
    if v:
        return v[0]
    if not crea:
        return None
    su = os.path.dirname(p)
    if su and su != p:
        _id_cartella(c, tc, su, True)
    c.execute('INSERT INTO %s (path) VALUES (?)' % tc, (p,))
    return c.execute('SELECT last_insert_rowid()').fetchone()[0]


def _cambi(r, add, rem):
    with _scrivi:
        d = _st['durante'].get(r)
        if d is not None:
            d.append((list(add), list(rem)))
            return
        tc, tf = _tc(r), _tf(r)
        c = _con()
        try:
            if tc not in {x[0] for x in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}:
                return
            rem = list(rem) + [p for p in add if os.path.isdir(p)]
            with c:
                for p in rem:
                    cid = _id_cartella(c, tc, os.path.dirname(p), False)
                    if cid is not None:
                        c.execute('DELETE FROM %s WHERE cart=? AND nome=? COLLATE NOCASE' % tf,
                                  (cid, os.path.basename(p)))
                    pre = p.rstrip('\\') + '\\'
                    sotto = [x[0] for x in c.execute('SELECT id FROM %s WHERE path=? COLLATE NOCASE OR '
                                                     '(path>=? AND path<?)' % tc,
                                                     (p.rstrip('\\'), pre, pre + '\uffff'))]
                    for i in range(0, len(sotto), 500):
                        pezzo = sotto[i:i + 500]
                        segni = ','.join('?' * len(pezzo))
                        c.execute('DELETE FROM %s WHERE cart IN (%s)' % (tf, segni), pezzo)
                        c.execute('DELETE FROM %s WHERE id IN (%s)' % (tc, segni), pezzo)
            for p in add:
                if os.path.isdir(p):
                    with c:
                        _id_cartella(c, tc, os.path.dirname(p), True)
                    _cammina(p, c, tc, tf, primo_id=True)
                elif os.path.isfile(p):
                    with c:
                        cid = _id_cartella(c, tc, os.path.dirname(p), True)
                        nome = os.path.basename(p)
                        c.execute('DELETE FROM %s WHERE cart=? AND nome=? COLLATE NOCASE' % tf, (cid, nome))
                        c.execute('INSERT INTO %s VALUES (?,?,?)' % tf, _riga_file(cid, nome))
        finally:
            c.close()


def _lavora():
    threading.Thread(target=_lavora_cambi, daemon=True, name='291-cambi').start()
    while time.time() - _st['avvio'] < 45:
        time.sleep(3)
    try:
        vecchio = os.path.join(_cartella_db(), 'pc.db')
        for suf in ('', '-wal', '-shm'):
            try:
                os.remove(vecchio + suf)
            except Exception:
                pass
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
                    g = _Guardiano(r)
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
        time.sleep(30)


def _servizio(pid_karadom):
    """pythonw 291_...py --indicizza <pid>: costruisce e tiene aggiornato pc3.db finche' KaraDom e' aperto."""
    _st['fuori'] = True
    m = _k32.CreateMutexW(None, False, 'Local\\KaraDomIndice291')
    if ctypes.get_last_error() == 183:
        return
    try:
        sys.stdout = sys.stderr = open(os.path.join(_cartella_db(), 'indice.log'), 'a', encoding='utf-8',
                                       buffering=1)
    except Exception:
        pass
    _log('indicizzatore acceso (KaraDom %s)' % pid_karadom)
    threading.Thread(target=_lavora, daemon=True, name='291-indice').start()
    h = _k32.OpenProcess(0x00100000, False, int(pid_karadom))
    if h:
        _k32.WaitForSingleObject(h, 0xFFFFFFFF)
    else:
        while True:
            time.sleep(60)
    _log('KaraDom chiuso: indicizzatore spento')
    os._exit(0)


def _python_a_parte():
    for base in (os.path.dirname(sys.executable or ''), os.getcwd(),
                 os.path.join(os.environ.get('ProgramFiles', r'C:\Program Files'), 'KaraDom')):
        p = os.path.join(base, 'dipendenze', 'pyserver', 'pythonw.exe')
        if os.path.isfile(p):
            return p
    return None


def _avvia_fuori():
    """True se l'indicizzatore gira in un processo a parte."""
    py = _python_a_parte()
    me = globals().get('__file__')
    if not py or not me or not os.path.isfile(me):
        return False
    try:
        import subprocess
        subprocess.Popen([py, '-I', '-B', me, '--indicizza', str(os.getpid())],
                         creationflags=0x08000000 | 0x00004000,
                         close_fds=True, cwd=_cartella_db())
        _log('indicizzatore in un processo a parte: %s' % py)
        return True
    except Exception as e:
        _log('processo a parte non partito (%s): indice dentro KaraDom' % e)
        return False


def _somiglia(vecchio, candidati):
    pv = vecchio.lower().replace('/', '\\').split('\\')[:-1]

    def punti(p):
        pc = p.lower().split('\\')[:-1]
        n = 0
        while n < min(len(pv), len(pc)) and pv[-1 - n] == pc[-1 - n]:
            n += 1
        return n
    return max(candidati, key=punti)


def _unisci(cartella, nome):
    return (cartella if cartella.endswith('\\') else cartella + '\\') + nome


def trova(vecchio):
    v = str(vecchio).replace('/', os.sep)
    nome = os.path.basename(v)
    if not nome or not os.path.exists(_file_db()):
        return None
    t = time.perf_counter()
    q = _norm(nome)
    parole = q.split()
    est = os.path.splitext(nome)[1].lower()
    c = _con(True)
    try:
        dischi = _dischi_pronti(c)

        def cerca(dove, arg):
            out = []
            for r in dischi:
                sql = 'SELECT d.path, f.nome FROM %s f JOIN %s d ON d.id=f.cart WHERE %s LIMIT 300' % (
                    _tf(r), _tc(r), dove)
                out += [_unisci(a, b) for a, b in c.execute(sql, arg) if _brano(b)]
            return [p for p in out if os.path.isfile(p)]
        cand, come = cerca('f.nome=? COLLATE NOCASE', (nome,)), 'stesso nome'
        if not cand and len(parole) >= 4:
            cand, come = cerca('f.norm=?', (q,)), 'stesse parole'
            if not cand:
                cand, come = cerca('f.norm>? AND f.norm<?', (q + ' ', q + ' ~')), 'nome con aggiunta'
                cand = [p for p in cand if len(_norm(os.path.basename(p)).split()) - len(parole) <= 3]
            k = len(parole) - 1
            minimo = max(3, min(len(parole) - 3, (len(parole) * 7 + 9) // 10))
            while not cand and k >= minimo:
                cand, come = cerca('f.norm=?', (' '.join(parole[:k]),)), 'nome piu corto'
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


def elenco_cartella(cartella, estensioni=None):
    """Tutti i file sotto cartella (sottocartelle comprese), ordinati per percorso; estensioni = filtro ('.mp3', ...).
    None se il disco non e' nell'indice (chi chiama legge il disco)."""
    p = os.path.normpath(str(cartella))
    if len(p) < 2 or p[1] != ':' or not os.path.exists(_file_db()):
        return None
    r = p[0].upper() + ':\\'
    c = _con(True)
    try:
        if r not in _dischi_pronti(c):
            return None
        base = p.rstrip('\\') if len(p) > 3 else r
        pre = base.rstrip('\\') + '\\'
        sql = ('SELECT d.path, f.nome FROM %s d JOIN %s f ON f.cart=d.id '
               'WHERE d.path=? COLLATE NOCASE OR (d.path>=? COLLATE NOCASE AND d.path<? COLLATE NOCASE) '
               'ORDER BY d.path COLLATE NOCASE, f.nome COLLATE NOCASE' % (_tc(r), _tf(r)))
        out = []
        for a, b in c.execute(sql, (base, pre, pre + '\uffff')):
            if estensioni is None or os.path.splitext(b)[1].lower() in estensioni:
                out.append(_unisci(a, b))
        return out
    finally:
        c.close()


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
        return False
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
    sys.kd_indice291 = sys.modules.get(__name__) or type(sys)('kd_indice291')
    for n in ('elenco_cartella', 'trova'):
        setattr(sys.kd_indice291, n, globals()[n])
    if not _st['lavoro']:
        if _avvia_fuori():
            _st['lavoro'] = True
        else:
            _st['lavoro'] = threading.Thread(target=_lavora, daemon=True, name='291-indice')
            _st['lavoro'].start()
    _log('brani spostati: cercati in tutto il PC (indice di tutti i file, come Everything)')
    return True


def revert():
    return False


if __name__ == '__main__' and '--indicizza' in sys.argv:
    _servizio(sys.argv[sys.argv.index('--indicizza') + 1])
