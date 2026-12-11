# 323 - dipendenze per versione

import os
import sys
import threading
import time
import struct
import zlib
import urllib.request
from concurrent.futures import ThreadPoolExecutor

_VER = 1
A_CALDO = True
_BASE = "https://github.com/lembodomenico/KaraDom/releases/download/"
_ZIP_5311 = _BASE + "dipendenze-5.3.11/dipendenze.zip"
_ZIP_5312 = _BASE + "dipendenze/dipendenze.zip"
_FILI = 8


def _versione():
    for dove, come in (('moduli.versione', 'APP_VERSION'), ('moduli.ui', 'APP_VERSION'),
                       ('moduli.updater', 'CURRENT_VERSION')):
        try:
            v = str(getattr(__import__(dove, fromlist=[come]), come) or '')
            if v:
                return tuple(int(x) for x in v.strip().split('.')[:3] if x.isdigit())
        except Exception:
            continue
    return None


def _diario(riga):
    print("[323] %s" % riga)
    try:
        base = os.path.join(os.environ.get("LOCALAPPDATA") or os.path.expanduser("~"), "KaraDom")
        os.makedirs(base, exist_ok=True)
        with open(os.path.join(base, "dipendenze_log.txt"), "a", encoding="utf-8") as f:
            f.write("%s  [323] %s\n" % (time.strftime("%d/%m %H:%M:%S"), riga))
    except Exception:
        pass


def _scrivibile(d):
    try:
        os.makedirs(d, exist_ok=True)
        p = os.path.join(d, "_prova_323.tmp")
        with open(p, "wb") as f:
            f.write(b"x")
        os.remove(p)
        return True
    except Exception:
        return False


def _cartella_programma():
    return os.path.join(os.path.dirname(os.path.abspath(sys.argv[0] or sys.executable)), "dipendenze")


def _cartella_utente():
    return os.path.join(os.environ.get("LOCALAPPDATA") or os.path.expanduser("~"), "KaraDom", "dipendenze")


def _scarica(url, a=None, b=None, prove=3):
    for n in range(prove):
        try:
            q = urllib.request.Request(url, headers={"Range": "bytes=%d-%d" % (a, b)} if a is not None else {})
            with urllib.request.urlopen(q, timeout=60) as r:
                return r.read(), r.geturl()
        except Exception:
            if n == prove - 1:
                raise
            time.sleep(2 + n * 3)


def _elenco(url):
    q = urllib.request.Request(url, method="HEAD")
    with urllib.request.urlopen(q, timeout=30) as r:
        url = r.geturl()
        size = int(r.headers.get("Content-Length") or 0)
    if not size:
        raise OSError("lunghezza dello zip sconosciuta")
    coda, _ = _scarica(url, max(0, size - 66000), size - 1)
    i = coda.rfind(b"PK\x05\x06")
    if i < 0:
        raise OSError("fine dello zip non trovata")
    n_voci, cd_size, cd_off = struct.unpack("<HII", coda[i + 10:i + 20])
    if n_voci == 0xFFFF or cd_off == 0xFFFFFFFF:
        j = coda.rfind(b"PK\x06\x06")
        n_voci, cd_size, cd_off = struct.unpack("<QQQ", coda[j + 32:j + 56])
    cd, _ = _scarica(url, cd_off, cd_off + cd_size - 1)
    voci, p = [], 0
    while p + 46 <= len(cd) and cd[p:p + 4] == b"PK\x01\x02":
        metodo, = struct.unpack("<H", cd[p + 10:p + 12])
        crc, csize, usize = struct.unpack("<III", cd[p + 16:p + 28])
        ln, le, lc = struct.unpack("<HHH", cd[p + 28:p + 34])
        off, = struct.unpack("<I", cd[p + 42:p + 46])
        nome = cd[p + 46:p + 46 + ln].decode("utf-8", "replace")
        extra = cd[p + 46 + ln:p + 46 + ln + le]
        if 0xFFFFFFFF in (csize, usize, off):
            k = 0
            while k + 4 <= len(extra):
                tid, tl = struct.unpack("<HH", extra[k:k + 4])
                if tid == 1:
                    vals, q = [], k + 4
                    for campo in (usize, csize, off):
                        if campo == 0xFFFFFFFF:
                            vals.append(struct.unpack("<Q", extra[q:q + 8])[0]); q += 8
                        else:
                            vals.append(campo)
                    usize, csize, off = vals
                    break
                k += 4 + tl
        if not nome.endswith("/"):
            voci.append((nome, metodo, csize, usize, off, crc))
        p += 46 + ln + le + lc
    return url, voci


def _prendi(url, voce):
    nome, metodo, csize, usize, off, crc = voce
    blocco, _ = _scarica(url, off, off + 30 + 1024 + csize - 1)
    if blocco[:4] != b"PK\x03\x04":
        raise OSError("intestazione non valida")
    ln, le = struct.unpack("<HH", blocco[26:30])
    inizio = 30 + ln + le
    dati = blocco[inizio:inizio + csize]
    if len(dati) < csize:
        resto, _ = _scarica(url, off + inizio + len(dati), off + inizio + csize - 1)
        dati += resto
    if metodo == 8:
        dati = zlib.decompress(dati, -15)
    elif metodo != 0:
        raise OSError("compressione %d non gestita" % metodo)
    if len(dati) != usize or (zlib.crc32(dati) & 0xFFFFFFFF) != crc:
        raise OSError("file rovinato nello scaricamento")
    return dati


def _scrivi(percorso, dati):
    os.makedirs(os.path.dirname(percorso), exist_ok=True)
    tmp = percorso + ".part323"
    with open(tmp, "wb") as f:
        f.write(dati)
    os.replace(tmp, percorso)


def _presente(nome):
    rel = nome.replace("/", os.sep)
    return any(os.path.exists(os.path.join(d, rel)) for d in (_cartella_programma(), _cartella_utente()))


def _cartella_vlc():
    for d in (_cartella_programma(), _cartella_utente()):
        v = os.path.join(d, "vlc")
        if os.path.exists(os.path.join(v, "libvlc.dll")) and os.path.exists(os.path.join(v, "libvlccore.dll")):
            return v
    return None


def _vlc_funziona():
    m = sys.modules.get("moduli.vlc")
    try:
        return m is not None and getattr(m, "dll", None) is not None and hasattr(m, "Instance")
    except Exception:
        return False


def _aggancia_vlc():
    if _vlc_funziona():
        return False
    v = _cartella_vlc()
    if not v:
        return False
    prima = {k: os.environ.get(k) for k in ("PYTHON_VLC_LIB_PATH", "PYTHON_VLC_MODULE_PATH", "VLC_PLUGIN_PATH")}
    try:
        import ctypes
        try:
            os.add_dll_directory(v)
        except Exception:
            pass
        ctypes.CDLL(os.path.join(v, "libvlc.dll"))
        os.environ["PYTHON_VLC_LIB_PATH"] = os.path.join(v, "libvlc.dll")
        os.environ["PYTHON_VLC_MODULE_PATH"] = v
        os.environ["VLC_PLUGIN_PATH"] = os.path.join(v, "plugins")
        os.environ["PATH"] = v + os.pathsep + os.environ.get("PATH", "")
        for k in ("moduli.vlc", "vlc"):
            if k in sys.modules and not _vlc_funziona():
                sys.modules.pop(k, None)
        import importlib
        mod = importlib.import_module("moduli.vlc")
        if getattr(mod, "dll", None) is None:
            raise OSError("libvlc non caricata")
        sys.modules.setdefault("vlc", mod)
        try:
            import moduli
            moduli.vlc = mod
        except Exception:
            pass
        for nome in ("moduli.constants", "moduli.engine"):
            m = sys.modules.get(nome)
            if m is not None:
                if hasattr(m, "VLC_AVAILABLE"):
                    m.VLC_AVAILABLE = True
                if hasattr(m, "VLC_FOUND"):
                    m.VLC_FOUND = True
                if nome == "moduli.engine":
                    m.vlc = mod
        eng = sys.modules.get("moduli.engine")
        C = getattr(eng, "KaraokeTextEngine", None) if eng else None
        if C is not None and getattr(C, "_kd323_init", None) is None:
            C._kd323_init = C.__init__

            def __init__(self, *a, **k):
                C._kd323_init(self, *a, **k)
                if not getattr(self, "vlc_available", False) and _vlc_funziona():
                    self.vlc_available = True
            C.__init__ = __init__
        if C is not None:
            import gc
            for o in gc.get_objects():
                try:
                    if isinstance(o, C) and not getattr(o, "vlc_available", False):
                        o.vlc_available = True
                except Exception:
                    pass
        _diario("VLC agganciato da %s" % v)
        return True
    except BaseException as e:
        for k, val in prima.items():
            if val is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = val
        _diario("VLC non agganciato da %s: %s: %s" % (v, type(e).__name__, e))
        return False


def _completa(url_zip, dopo):
    try:
        dest = _cartella_programma()
        if not _scrivibile(dest):
            dest = _cartella_utente()
            _diario("cartella del programma non scrivibile: uso %s" % dest)
        url, voci = _elenco(url_zip)
        manca = [x for x in voci if not _presente(x[0])]
        if not manca:
            _diario("dipendenze complete (%d file)" % len(voci))
            dopo()
            return
        _diario("mancano %d file su %d da %s" % (len(manca), len(voci), url_zip.split("/download/")[-1]))
        fatti, errori, byte = [0], [0], [0]

        def uno(x):
            try:
                dati = _prendi(url, x)
                _scrivi(os.path.join(dest, x[0].replace("/", os.sep)), dati)
                fatti[0] += 1
                byte[0] += len(dati)
            except Exception as e:
                errori[0] += 1
                if errori[0] <= 5:
                    _diario("  %s non scaricato: %s" % (x[0], e))

        manca.sort(key=lambda x: (not x[0].lower().startswith("vlc/"), x[0]))
        with ThreadPoolExecutor(_FILI) as ex:
            list(ex.map(uno, manca))
        _diario("scaricati %d file (%.1f MB) in %s, non riusciti %d" % (fatti[0], byte[0] / 1048576.0, dest, errori[0]))
        dopo()
    except Exception as e:
        _diario("controllo dipendenze non riuscito: %s: %s" % (type(e).__name__, e))


def apply():
    if getattr(sys, "_kd323", 0) >= _VER:
        return True
    sys._kd323 = _VER
    v = _versione()
    if not v:
        _diario("versione non riconosciuta: niente da fare")
        return True
    vecchia = v < (5, 3, 12)
    if vecchia:
        _aggancia_vlc()
    url = _ZIP_5311 if vecchia else _ZIP_5312

    def dopo():
        if vecchia:
            _aggancia_vlc()

    def parti():
        time.sleep(20)
        _completa(url, dopo)
    threading.Thread(target=parti, name="dipendenze_323", daemon=True).start()
    return True
