# 310 - basi kdb

_VER = 3
A_CALDO = True

import ctypes
import hashlib
import hmac
import json
import os
import re
import sqlite3
import struct
import threading
import time
import zlib

_RE = re.compile(r'kdb:[\\/]*(b[0-9a-f]{20})', re.I)
_CARTELLA = os.path.join(os.environ.get('LOCALAPPDATA', os.path.expanduser('~')), 'KaraDom', 'dati')
_DB = os.path.join(_CARTELLA, 'kb.bin')
_PLUG = os.path.join(_CARTELLA, 'ko.bin')
_st = {'db': None, 'kpc': None, 'plug': False, 'ultima': None, 'lock': threading.Lock()}


def _p(s):
    try:
        print('[310] %s' % s, flush=True)
    except Exception:
        pass


def _spenta():
    try:
        from moduli.database import Database
        return str(Database.get_config('patch_310', '1')).strip() in ('0', 'no', 'off')
    except Exception:
        return False


def _versione_5312():
    for dove, come in (('moduli.versione', 'APP_VERSION'), ('moduli.ui', 'APP_VERSION'),
                       ('moduli.updater', 'CURRENT_VERSION')):
        try:
            v = str(getattr(__import__(dove, fromlist=[come]), come) or '')
            if v:
                n = tuple(int(x) for x in v.strip().split('.')[:3] if x.isdigit())
                return n >= (5, 3, 12)
        except Exception:
            continue
    return False


# ------------------------------------------------------------------ chiave e db
def _kpc():
    if _st['kpc'] is None:
        try:
            from moduli.requests_api_client import _credenziali_licenza
            from moduli.licensing import get_hardware_id, _get_pc_fingerprint
            _n, _c, serial, lic = _credenziali_licenza()
            if not (serial and lic):
                _st['kpc'] = b''
            else:
                hd, cs = get_hardware_id()
                hw, _pc = _get_pc_fingerprint(hd, cs)
                seme = ('%s|%s|%s' % (serial, hw, lic)).encode('utf-8')
                _st['kpc'] = hmac.new(b'KaraDom-KDB-pc-v1', seme, hashlib.sha256).digest()
        except Exception as e:
            _p('licenza: %s' % e)
            _st['kpc'] = b''
    return _st['kpc']


def _db():
    if _st['db'] is None:
        _nuovo = os.path.join(_CARTELLA, 'kb.new')
        if os.path.isfile(_nuovo):                    # aggiornamento arrivato mentre KaraDom era aperto
            try:
                os.replace(_nuovo, _DB)
            except OSError:
                pass
        if not os.path.isfile(_DB):
            return None
        _st['db'] = sqlite3.connect(_DB, check_same_thread=False, timeout=10)
    return _st['db']


def _attivo():
    return bool(_kpc()) and _db() is not None


def _decifra(chiave, blob, aad):
    from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
    d = Cipher(algorithms.AES(chiave), modes.GCM(blob[:12], blob[12:28])).decryptor()
    d.authenticate_additional_data(aad)
    return d.update(blob[28:]) + d.finalize()


def _apri(id_base):
    """(intestazione, id3, audio) dalla RAM; la base resta in memoria solo finche' serve."""
    u = _st['ultima']
    if u and u[0] == id_base:
        return u[1]
    with _st['lock']:
        r = _db().execute('SELECT b.dati, c.avvolta, c.scade FROM basi b JOIN chiavi c ON c.id=b.id WHERE b.id=?',
                          (id_base,)).fetchone()
    if not r:
        raise KeyError('base non disponibile')
    dati, avvolta, scade = r
    if time.time() > scade:
        raise PermissionError('licenza basi da rinnovare: collegati a internet')
    k = _decifra(_kpc(), bytes(avvolta), ('%s|%d' % (id_base, int(scade))).encode())
    d = _decifra(k, bytes(dati), id_base.encode())
    if d[:4] != b'KDB1':
        raise ValueError('base rovinata')
    n = struct.unpack('<I', d[4:8])[0]
    intest = json.loads(zlib.decompress(d[8:8 + n]).decode('utf-8'))
    p = 8 + n
    m = struct.unpack('<I', d[p:p + 4])[0]
    id3 = zlib.decompress(d[p + 4:p + 4 + m]) if m else b''
    ris = (intest, id3, d[p + 4 + m:])
    _st['ultima'] = (id_base, ris)
    return ris


def _id(percorso):
    try:
        m = _RE.search(str(percorso))
    except Exception:
        return None
    return m.group(1).lower() if m else None


def _esiste(id_base):
    try:
        with _st['lock']:
            return _db().execute('SELECT 1 FROM basi WHERE id=?', (id_base,)).fetchone() is not None
    except Exception:
        return False


# ------------------------------------------------------------------ ricerca
def _cerca(query, limite=60):
    if not _attivo():
        return []
    q = (query or '').strip().lower()
    if '*' in q:
        parti = [x.strip() for x in q.split('*') if x.strip()]
    else:
        parti = [x for x in q.split() if x]
    parole = [x for x in parti if not x.startswith('.')]
    est = [x[1:] for x in parti if x.startswith('.') and len(x) > 1]
    if est and 'kdb' not in est:
        return []
    if not parole:
        return []
    cond = " AND ".join(["(lower(artista) LIKE ? ESCAPE '!' OR lower(titolo) LIKE ? ESCAPE '!')"] * len(parole))
    val = []
    for w in parole:
        w = '%' + w.replace('!', '!!').replace('%', '!%').replace('_', '!_') + '%'
        val += [w, w]
    with _st['lock']:
        righe = _db().execute('SELECT id, artista, titolo FROM basi WHERE %s ORDER BY artista, titolo LIMIT ?' % cond,
                              val + [int(limite)]).fetchall()
    out = []
    for i, a, t in righe:
        nome = ('%s - %s' % (a, t)).strip(' -')
        nome = re.sub(r'[\\/:*?"<>|.]', '', nome).strip()          # a schermo senza estensione
        out.append({'nome': nome, 'nome_lower': nome.lower(), 'path': 'kdb://%s/%s' % (i, nome)})
    return out


# ------------------------------------------------------------------ sincronia dal server
_API = 'https://basi.karadom.it/api.php'
_OGNI = 6 * 3600
_MB_AL_SECONDO = 1.0


def _suona():
    try:
        with open(os.path.join(os.environ.get('LOCALAPPDATA', os.path.expanduser('~')), 'KaraDom',
                               'studio_bridge.json'), 'r', encoding='utf-8') as f:
            d = json.load(f)
        return bool(d.get('playing')) and time.time() - float(d.get('ts', 0)) < 3
    except Exception:
        return False


def _sfondo():
    try:
        k = ctypes.windll.kernel32
        k.SetThreadPriority(k.GetCurrentThread(), 0x00010000)
    except Exception:
        pass


def _attendi():
    while _suona():
        time.sleep(5)


def _piano(n):
    time.sleep(max(0.5, n / (_MB_AL_SECONDO * 1048576.0)))
_SCHEMA = ('CREATE TABLE IF NOT EXISTS basi(id TEXT PRIMARY KEY, titolo TEXT, artista TEXT, durata_ms INTEGER, '
           'versione INTEGER, sha TEXT, dimensione INTEGER, dati BLOB);'
           'CREATE INDEX IF NOT EXISTS basi_cerca ON basi(artista, titolo);'
           'CREATE TABLE IF NOT EXISTS chiavi(id TEXT PRIMARY KEY, avvolta BLOB, scade INTEGER);'
           'CREATE TABLE IF NOT EXISTS stato(nome TEXT PRIMARY KEY, valore TEXT);')


def _credenziali():
    from moduli.requests_api_client import _credenziali_licenza
    import moduli.licensing as L
    n, c, serial, lic = _credenziali_licenza()
    hd, cs = L.get_hardware_id()
    hw, pc = L._get_pc_fingerprint(hd, cs)
    d = {'nome': n, 'cognome': c, 'serial': serial, 'license_key': lic, 'hw_id': hw, 'pc_name': pc}
    for k, f in (('pc_id', '_id_pc'), ('chiavetta', '_chiavetta_usb_id')):
        try:
            v = getattr(L, f)()
            d[k] = (1 if v else 0) if k == 'chiavetta' else v
        except Exception:
            d[k] = '' if k == 'pc_id' else 0
    return d


def _chiama(azione, cred, id_base=None, timeout=60, api=None):
    import urllib.request
    u = (api or _API) + '?a=' + azione + ('&id=' + id_base if id_base else '')
    r = urllib.request.Request(u, data=json.dumps(cred).encode('utf-8'), method='POST',
                               headers={'Content-Type': 'application/json', 'User-Agent': 'KaraDom'})
    with urllib.request.urlopen(r, timeout=timeout) as x:
        return x.read()


def sincronizza(api=None, cred=None, db=None):
    """Porta il DB nascosto uguale al DB remoto: basi nuove/cambiate scaricate (cifrate), tolte quelle tolte,
    chiavi rinnovate per questo PC. Senza rete non cambia niente (le chiavi gia' avute restano valide fino a scadenza)."""
    cred = cred or _credenziali()
    if not (cred.get('serial') and cred.get('license_key')):
        return 'senza licenza'
    import urllib.error
    try:
        cat = json.loads(_chiama('catalogo', cred, api=api).decode('utf-8'))
    except urllib.error.HTTPError as e:
        if e.code == 403:                      # licenza senza basi online: le chiavi si tolgono, le basi no
            con = sqlite3.connect(db or _DB, timeout=30)
            con.executescript(_SCHEMA)
            con.execute('DELETE FROM chiavi')
            con.commit()
            con.close()
        return 'rifiutato %s' % e.code
    os.makedirs(_CARTELLA, exist_ok=True)
    plug = os.path.join(os.path.dirname(db or _DB), 'ko.bin')
    if not os.path.isfile(plug):
        try:
            dati = _chiama('plugin', cred, timeout=120, api=api)
            if len(dati) > 20000 and dati[:2] == b"MZ":
                open(plug + '.tmp', 'wb').write(dati)
                os.replace(plug + '.tmp', plug)
        except Exception as e:
            _p('plugin: %s' % e)
    con = sqlite3.connect(db or _DB, timeout=30)
    con.executescript(_SCHEMA)
    remoto = {b['id']: b for b in cat['basi']}
    locali = dict(con.execute('SELECT id, sha FROM basi').fetchall())
    tolte = [i for i in locali if i not in remoto]
    for i in tolte:
        con.execute('DELETE FROM basi WHERE id=?', (i,))
        con.execute('DELETE FROM chiavi WHERE id=?', (i,))
    con.commit()
    nuove = 0
    for i, b in remoto.items():
        if locali.get(i) == b['sha']:
            continue
        _attendi()
        try:
            blob = _chiama('base', cred, i, timeout=300, api=api)
        except Exception as e:
            _p('base %s: %s' % (i, e))
            continue
        if hashlib.sha256(blob).hexdigest() != b['sha']:
            continue
        con.execute('INSERT OR REPLACE INTO basi VALUES(?,?,?,?,?,?,?,?)',
                    (i, b['titolo'], b['artista'], int(b['durata_ms']), int(b['versione']), b['sha'],
                     len(blob), sqlite3.Binary(blob)))
        con.commit()
        nuove += 1
        _piano(len(blob))
    import base64
    sc = int(cat['scade'])
    for i, k in cat['chiavi'].items():
        con.execute('INSERT OR REPLACE INTO chiavi VALUES(?,?,?)', (i, sqlite3.Binary(base64.b64decode(k)), sc))
    con.execute("INSERT OR REPLACE INTO stato VALUES('sincronia', ?)", (str(int(time.time())),))
    con.commit()
    con.close()
    _st['ultima'] = None
    return 'basi %d (nuove %d, tolte %d)' % (len(remoto), nuove, len(tolte))


def _giro():
    _sfondo()
    time.sleep(20)
    while True:
        try:
            _p('sincronia: %s' % sincronizza())
        except Exception as e:
            _p('sincronia: %s' % e)
        time.sleep(_OGNI)


# ------------------------------------------------------------------ apply
def _rallenta_giro_vecchio():
    for t in threading.enumerate():
        if t.name != 'kdb-sincronia':
            continue
        g = getattr(getattr(t, '_target', None), '__globals__', None)
        if not g or g.get('_p310_lento'):
            continue
        vera = g.get('_chiama')
        if not vera:
            continue

        def lenta(azione, cred, id_base=None, timeout=60, api=None, _v=vera):
            if azione != 'base':
                return _v(azione, cred, id_base, timeout, api)
            _sfondo()
            _attendi()
            r = _v(azione, cred, id_base, timeout, api)
            _piano(len(r or b''))
            return r
        g['_chiama'] = lenta
        g['_p310_lento'] = True
        _p('scaricamento basi rallentato (1 MB/s, fermo mentre suona)')


def apply():
    if _spenta() or not _versione_5312():
        return False
    try:
        import moduli.engine as E
        import moduli.bass_engine as BE
        import moduli.carica_basi as CB
    except Exception as e:
        _p('moduli: %s' % e)
        return False
    if getattr(E, '_s310', 0) >= _VER:
        return True
    if getattr(E, '_s310', 0) >= 2:
        _rallenta_giro_vecchio()
        E._s310 = _VER
        return True

    # percorsi kdb:// "esistono" se la base e' nel DB
    _ex, _isf = os.path.exists, os.path.isfile

    def exists(p):
        if isinstance(p, str) and 'kdb:' in p[:80].lower():
            i = _id(p)
            if i and _attivo():
                return _esiste(i)
        return _ex(p)

    def isfile(p):
        if isinstance(p, str) and 'kdb:' in p[:80].lower():
            i = _id(p)
            if i and _attivo():
                return _esiste(i)
        return _isf(p)
    os.path.exists = exists
    os.path.isfile = isfile

    # ricerca: le basi del DB davanti agli archivi
    cerca_vera = CB.cerca_nei_db

    def cerca_nei_db(query, limite=200):
        try:
            mie = _cerca(query, min(60, limite))
        except Exception as e:
            _p('ricerca: %s' % e)
            mie = []
        try:
            altre = cerca_vera(query, limite)
        except Exception:
            altre = []
        return (mie + list(altre))[:max(limite, len(mie))]
    CB.cerca_nei_db = cerca_nei_db

    # testo e tempi: dal tag originale dentro la base, con lo stesso lettore SYLT di KaraDom
    K = E.KaraokeTextEngine
    extract_vero = K.extract

    def extract(self, file_path):
        i = _id(file_path) if isinstance(file_path, str) else None
        if not i:
            return extract_vero(self, file_path)
        try:
            intest, id3, _audio = _apri(i)
        except Exception as e:
            self.last_error = str(e)
            _p('apertura: %s' % e)
            return False
        self._current_file_path = file_path
        self.is_video = False
        for a in ('is_cdg', 'is_kfn', 'is_mkf', 'is_midi'):
            try:
                setattr(self, a, False)
            except Exception:
                pass
        self.syllables_data = []
        self.full_text = ''
        ok = False
        if id3 and b'SYLT' in id3:
            self._cached_file_data = id3
            try:
                ok = self.extract_sylt(file_path)
            except Exception as e:
                _p('testo: %s' % e)
        self._cached_file_data = None
        if ok and self.full_text:
            try:
                self._split_long_lines()
            except Exception:
                pass
        if not ok:
            self.syllables_data = []
            self.full_text = ''
        if intest.get('durata_ms'):
            self.total_duration_ms = int(intest['durata_ms'])
        if not getattr(self, 'title', ''):
            self.title = intest.get('titolo', '')
        _p('base %s: %s - %s, %d sillabe' % (i, intest.get('artista'), intest.get('titolo'), len(self.syllables_data)))
        return True
    K.extract = extract

    # audio: BASS legge dalla memoria (niente file in chiaro su disco)
    B = BE.BassEngine
    load_vero = B.load

    def _plugin():
        if _st['plug']:
            return True
        try:
            if not os.path.isfile(_PLUG):
                return False
            b = BE._lib.bass
            b.BASS_PluginLoad.restype = ctypes.c_uint
            b.BASS_PluginLoad.argtypes = [ctypes.c_wchar_p, ctypes.c_uint]
            _st['plug'] = bool(b.BASS_PluginLoad(_PLUG, 0x80000000))
        except Exception as e:
            _p('plugin: %s' % e)
        return _st['plug']

    def load(self, file_path):
        i = _id(file_path) if isinstance(file_path, str) else None
        if not i:
            r = load_vero(self, file_path)
            self._kdb_buf = None
            return r
        if not self.initialized and not self.initialize():
            return False
        try:
            intest, _id3, audio = _apri(i)
        except Exception as e:
            _p('audio: %s' % e)
            return False
        if intest.get('formato') == 'opus' and not _plugin():
            _p('plugin opus mancante')
            return False
        self._free_stream()
        buf = (ctypes.c_char * len(audio)).from_buffer_copy(audio)
        self._kdb_buf = buf
        b = BE._lib.bass
        vera_fn = b.BASS_StreamCreateFile
        vera_fn.restype = ctypes.c_uint
        vera_fn.argtypes = [ctypes.c_int, ctypes.c_void_p, ctypes.c_uint64, ctypes.c_uint64, ctypes.c_uint]
        mio = threading.get_ident()

        def finto(mem, f, off, ln, flags):
            if threading.get_ident() != mio:
                return vera_fn(mem, f, off, ln, flags)
            return vera_fn(1, ctypes.addressof(buf), 0, len(audio), int(flags) & 0x7FFFFFFF)
        self.is_midi = False
        self.current_file = file_path
        self._reset_channels()
        b.BASS_StreamCreateFile = finto
        try:
            ok = self._load_audio(file_path)
        finally:
            b.BASS_StreamCreateFile = vera_fn
        if ok:
            self._duration_ms = self._raw_duration_ms()
            try:
                self._apply_audio_rate()
            except Exception:
                pass
        return ok
    B.load = load

    threading.Thread(target=_giro, name='kdb-sincronia', daemon=True).start()
    E._s310 = _VER
    _p('basi dal DB attive (%s)' % ('DB presente' if os.path.isfile(_DB) else 'DB assente'))
    return True


def revert():
    return False


try:
    apply()
except Exception:
    pass
