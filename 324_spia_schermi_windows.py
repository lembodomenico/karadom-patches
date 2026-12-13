# 324 - Spia schermi e Windows: registra cio' che prima sfuggiva (pubblico fermo, schermi, scheda video, Windows)

_VER = 3
A_CALDO = True


import ctypes
import ctypes.wintypes as W
import os
import re
import subprocess
import sys
import threading
import time
import zlib

_u = ctypes.WinDLL('user32')
_g = ctypes.WinDLL('gdi32')
_PID = os.getpid()
_FERMO_S = 8.0
_st = {'fin': {}, 'schermi': None, 'impr': {}, 'fermo_dal': None, 'segnalato': False, 'eventi': set(),
       'ultimo_ev': 0.0}

_u.GetWindowTextW.argtypes = [W.HWND, W.LPWSTR, ctypes.c_int]
_u.GetClassNameW.argtypes = [W.HWND, W.LPWSTR, ctypes.c_int]
_u.GetWindowRect.argtypes = [W.HWND, ctypes.POINTER(W.RECT)]
_u.IsWindowVisible.argtypes = [W.HWND]
_u.IsIconic.argtypes = [W.HWND]
_u.IsHungAppWindow.argtypes = [W.HWND]
_u.GetWindowThreadProcessId.argtypes = [W.HWND, ctypes.POINTER(W.DWORD)]
_u.MonitorFromWindow.argtypes = [W.HWND, W.DWORD]
_u.MonitorFromWindow.restype = W.HANDLE
_u.GetDC.argtypes = [W.HWND]
_u.GetDC.restype = W.HDC
_u.ReleaseDC.argtypes = [W.HWND, W.HDC]
_g.CreateCompatibleDC.argtypes = [W.HDC]
_g.CreateCompatibleDC.restype = W.HDC
_g.CreateCompatibleBitmap.argtypes = [W.HDC, ctypes.c_int, ctypes.c_int]
_g.CreateCompatibleBitmap.restype = W.HBITMAP
_g.SelectObject.argtypes = [W.HDC, W.HGDIOBJ]
_g.SelectObject.restype = W.HGDIOBJ
_g.StretchBlt.argtypes = [W.HDC] + [ctypes.c_int] * 4 + [W.HDC] + [ctypes.c_int] * 4 + [W.DWORD]
_g.SetStretchBltMode.argtypes = [W.HDC, ctypes.c_int]
_g.GetDIBits.argtypes = [W.HDC, W.HBITMAP, W.UINT, W.UINT, ctypes.c_void_p, ctypes.c_void_p, W.UINT]
_g.DeleteObject.argtypes = [W.HGDIOBJ]
_g.DeleteDC.argtypes = [W.HDC]


class _MI(ctypes.Structure):
    _fields_ = [('cbSize', W.DWORD), ('rcMonitor', W.RECT), ('rcWork', W.RECT), ('dwFlags', W.DWORD),
                ('szDevice', W.WCHAR * 32)]


_u.GetMonitorInfoW.argtypes = [W.HANDLE, ctypes.POINTER(_MI)]


def _p(s, grave=False):
    riga = ('!! [324] ' if grave else '[324] ') + s
    try:
        print(riga, flush=True)
    except Exception:
        try:
            print(riga.encode('ascii', 'replace').decode('ascii'), flush=True)
        except Exception:
            pass


def _da_5312():
    for dove, come in (('moduli.versione', 'APP_VERSION'), ('moduli.ui', 'APP_VERSION'),
                       ('moduli.updater', 'CURRENT_VERSION')):
        try:
            v = str(getattr(__import__(dove, fromlist=[come]), come) or '')
            if v:
                return tuple(int(x) for x in v.strip().split('.')[:3] if x.isdigit()) >= (5, 3, 12)
        except Exception:
            continue
    return False


def _spenta():
    try:
        from moduli.database import Database
        return str(Database.get_config('patch_324', '1')).strip() in ('0', 'no', 'off')
    except Exception:
        return False


def _schermo(hmon):
    mi = _MI()
    mi.cbSize = ctypes.sizeof(_MI)
    if not hmon or not _u.GetMonitorInfoW(hmon, ctypes.byref(mi)):
        return '?'
    r = mi.rcMonitor
    return '%s %dx%d@%d,%d%s' % (mi.szDevice.replace('\\\\.\\', ''), r.right - r.left, r.bottom - r.top,
                                 r.left, r.top, ' princ' if mi.dwFlags & 1 else '')


def _schermi():
    out = []
    PROC = ctypes.WINFUNCTYPE(W.BOOL, W.HANDLE, W.HDC, ctypes.POINTER(W.RECT), W.LPARAM)

    def cb(h, dc, r, l):
        out.append(_schermo(h))
        return True
    _u.EnumDisplayMonitors(None, None, PROC(cb), 0)
    return out


def _finestre():
    trovate = {}
    PROC = ctypes.WINFUNCTYPE(W.BOOL, W.HWND, W.LPARAM)
    buf = ctypes.create_unicode_buffer(256)
    cls = ctypes.create_unicode_buffer(64)

    def cb(h, l):
        pid = W.DWORD()
        _u.GetWindowThreadProcessId(h, ctypes.byref(pid))
        if pid.value != _PID or not _u.IsWindowVisible(h):
            return True
        _u.GetClassNameW(h, cls, 64)
        if not cls.value.startswith('Tk'):
            return True
        _u.GetWindowTextW(h, buf, 256)
        r = W.RECT()
        _u.GetWindowRect(h, ctypes.byref(r))
        ridotta = bool(_u.IsIconic(h))
        if not ridotta and (r.right - r.left < 200 or r.bottom - r.top < 150):
            return True
        trovate[int(h)] = {'titolo': buf.value, 'r': (r.left, r.top, r.right, r.bottom),
                           'min': bool(_u.IsIconic(h)), 'hung': bool(_u.IsHungAppWindow(h)),
                           'schermo': _schermo(_u.MonitorFromWindow(h, 0))}
        return True
    _u.EnumWindows(PROC(cb), 0)
    return trovate


def _desc(h, f):
    r = f['r']
    return '"%s" %dx%d@%d,%d su %s%s%s' % (f['titolo'][:40], r[2] - r[0], r[3] - r[1], r[0], r[1], f['schermo'],
                                         ' RIDOTTA' if f['min'] else '', ' NON-RISPONDE' if f['hung'] else '')


def _impronta(f):
    """32x18 pixel della finestra presi dallo SCHERMO (cio' che vede il pubblico)."""
    l, t, r, b = f['r']
    sdc = _u.GetDC(None)
    if not sdc:
        return None
    mdc = _g.CreateCompatibleDC(sdc)
    bmp = _g.CreateCompatibleBitmap(sdc, 32, 18)
    vecchio = _g.SelectObject(mdc, bmp)
    try:
        _g.SetStretchBltMode(mdc, 3)
        _g.StretchBlt(mdc, 0, 0, 32, 18, sdc, l, t, r - l, b - t, 0x00CC0020)
        bi = (ctypes.c_uint32 * 10)(40, 32, (-18) & 0xFFFFFFFF, 0x200001, 0, 0, 0, 0, 0, 0)
        px = ctypes.create_string_buffer(32 * 18 * 4)
        _g.GetDIBits(mdc, bmp, 0, 18, px, bi, 0)
        return zlib.crc32(px.raw)
    finally:
        _g.SelectObject(mdc, vecchio)
        _g.DeleteObject(bmp)
        _g.DeleteDC(mdc)
        _u.ReleaseDC(None, sdc)


def _primo_piano():
    h = _u.GetForegroundWindow()
    buf = ctypes.create_unicode_buffer(256)
    _u.GetWindowTextW(h, buf, 256)
    pid = W.DWORD()
    _u.GetWindowThreadProcessId(h, ctypes.byref(pid))
    return '"%s" (%s)' % (buf.value[:50], 'KaraDom' if pid.value == _PID else 'pid %d' % pid.value)


def _giro_finestre():
    s = _schermi()
    if s != _st['schermi']:
        if _st['schermi'] is not None:
            _p('SCHERMI CAMBIATI: prima %d %s -> ora %d %s' % (len(_st['schermi']), _st['schermi'], len(s), s), True)
        else:
            _p('schermi: %d %s' % (len(s), s))
        _st['schermi'] = s
    fin = _finestre()
    vecchie = _st['fin']
    for h, f in fin.items():
        v = vecchie.get(h)
        if v is None:
            _p('finestra aperta: ' + _desc(h, f))
        elif (v['r'], v['min'], v['hung'], v['schermo']) != (f['r'], f['min'], f['hung'], f['schermo']):
            grave = f['hung'] or (v['schermo'] != f['schermo'] and not f['min'] and not v['min'])
            _p('finestra cambiata: ' + _desc(h, f), grave)
    for h, v in vecchie.items():
        if h not in fin:
            _p('finestra sparita: ' + _desc(h, v), True)
    _st['fin'] = fin
    princ = [h for h, f in fin.items() if 'karadom' in f['titolo'].lower() and not f['min']]
    pub = [h for h, f in fin.items() if 'monitor' in f['titolo'].lower() and h not in princ and not f['min']]
    stato = _stato_testo()
    if not pub or stato is None:
        _st['fermo_dal'] = None
        _st['segnalato'] = False
        _st['indietro_dal'] = None
        return
    hb = pub[0]
    idx_giusto, idx_pub = stato
    ib = _impronta(fin[hb])
    vb = _st['impr'].get('b')
    _st['impr'] = {'b': ib}
    ora = time.time()
    desc_p = _desc(princ[0], fin[princ[0]]) if princ else 'non visibile'
    if ib is not None and ib == vb:
        if _st['fermo_dal'] is None:
            _st['fermo_dal'] = ora
            _st['idx_fermo'] = idx_giusto
        passate = idx_giusto - _st.get('idx_fermo', idx_giusto)
        if ora - _st['fermo_dal'] >= _FERMO_S and passate >= 2 and not _st['segnalato']:
            _st['segnalato'] = True
            _p('PUBBLICO FERMO da %.0f s mentre il testo doveva andare avanti di %d sillabe | pubblico %s | '
               'principale %s | primo piano %s' % (ora - _st['fermo_dal'], passate, _desc(hb, fin[hb]), desc_p,
                                                   _primo_piano()), True)
    else:
        if _st['segnalato']:
            _p('pubblico ripartito dopo %.0f s' % (ora - (_st['fermo_dal'] or ora)), True)
        _st['fermo_dal'] = None
        _st['segnalato'] = False
    if idx_pub is not None and idx_giusto - idx_pub >= 2:
        if _st.get('indietro_dal') is None:
            _st['indietro_dal'] = ora
        elif ora - _st['indietro_dal'] >= 3 and not _st.get('indietro_segnalato'):
            _st['indietro_segnalato'] = True
            _p('TESTO PUBBLICO INDIETRO di %d sillabe da %.0f s' % (idx_giusto - idx_pub, ora - _st['indietro_dal']), True)
    else:
        if _st.get('indietro_segnalato'):
            _p('testo pubblico di nuovo al passo', True)
        _st['indietro_dal'] = None
        _st['indietro_segnalato'] = False


def _indice(data, t):
    if not data or t < data[0][1]:
        return -1
    lo, hi, r = 0, len(data) - 1, 0
    while lo <= hi:
        m = (lo + hi) // 2
        if data[m][1] <= t:
            r = m
            lo = m + 1
        else:
            hi = m - 1
    return r


def _stato_testo():
    """(sillaba giusta per l'audio, sillaba mostrata dal pubblico) se un brano con testo SUONA; se no None."""
    try:
        import tkinter
        r = getattr(tkinter, '_default_root', None)
        s = getattr(r, '_karadom_system', None) if r is not None else None
        if s is None or not getattr(s, 'is_playing', False) or getattr(s, 'is_paused', False):
            return None
        mp = getattr(s, 'monitor_pubblico', None)
        mon = getattr(mp, 'monitor_frame', None) if mp is not None else None
        dati = getattr(mon, 'syllables_data', None) if mon is not None else None
        if not dati:
            dati = getattr(getattr(s, 'monitor', None), 'syllables_data', None)
        if not dati:
            return None
        be = getattr(s, 'bass_engine', None)
        pos = None
        if be is not None and getattr(s, 'is_bass_audio', False):
            pos = be.get_position_ms()
        if pos is None:
            eng = getattr(s, 'engine', None)
            f = getattr(eng, 'get_time', None) or getattr(eng, 'get_position_ms', None)
            pos = f() if callable(f) else None
        if pos is None:
            return None
        cur = getattr(mon, 'current_index', None) if mon is not None else None
        return _indice(dati, pos), (cur if isinstance(cur, int) else None)
    except Exception:
        return None


_IGNORA = re.compile(r'DistributedCOM|Service Control Manager.*7023|Microsoft-Windows-Time-Service|'
                     r'Microsoft-Windows-DNS-Client|ESENT|SecurityCenter|Microsoft-Windows-Security-SPP|'
                     r'gupdate|edgeupdate|BraveUpdate|Microsoft-Windows-User Profiles', re.I)


def _giro_eventi():
    nuovi = {}
    for log in ('System', 'Application'):
        try:
            r = subprocess.run(['wevtutil', 'qe', log, '/rd:true', '/c:30', '/f:text',
                                '/q:*[System[(Level=1 or Level=2 or Level=3) and '
                                'TimeCreated[timediff(@SystemTime) <= 120000]]]'],
                               capture_output=True, text=True, timeout=20, creationflags=0x08000000,
                               encoding='utf-8', errors='replace')
        except Exception as e:
            _p('eventi %s: %s' % (log, e))
            continue
        for blocco in r.stdout.split('Event[')[1:]:
            campi = dict(re.findall(r'^\s+(Source|Date|Event ID|Level|Description):\s*(.*)$', blocco, re.M))
            desc = blocco.split('Description:', 1)[-1].strip().replace('\r', ' ').replace('\n', ' ')
            chiave = (campi.get('Source'), campi.get('Date'), campi.get('Event ID'))
            if chiave in _st['eventi']:
                continue
            _st['eventi'].add(chiave)
            testo = '%s %s id %s %s: %s' % (log, campi.get('Level', ''), campi.get('Event ID', ''),
                                           campi.get('Source', ''), desc[:300])
            if _IGNORA.search(testo):
                continue
            nuovi[testo] = nuovi.get(testo, 0) + 1
    for testo, n in nuovi.items():
        _p('WINDOWS ' + testo + (' (x%d negli ultimi 30 s)' % n if n > 1 else ''), True)


def _giro():
    time.sleep(5)
    try:
        _giro_eventi_silenzioso()
    except Exception:
        pass
    n = 0
    while True:
        try:
            _giro_finestre()
        except Exception as e:
            _p('finestre: %s' % e)
        n += 1
        if n % 30 == 0:
            try:
                _giro_eventi()
            except Exception as e:
                _p('eventi: %s' % e)
        time.sleep(1.0)


def _giro_eventi_silenzioso():
    vecchio = _p
    globals()['_p'] = lambda s, grave=False: None
    try:
        _giro_eventi()
    finally:
        globals()['_p'] = vecchio


def _ferma_vecchie():
    """Le copie gia' in giro (versione precedente) smettono di lavorare: girano a vuoto."""
    cornici = sys._current_frames()
    for t in threading.enumerate():
        if t.name != 'spia_schermi_324':
            continue
        f = cornici.get(t.ident)
        while f is not None:
            g = f.f_globals
            if '_giro_finestre' in g and g is not globals():
                g['_giro_finestre'] = lambda: None
                g['_giro_eventi'] = lambda: None
                g['_p'] = lambda s, grave=False: None
                break
            f = f.f_back


def apply():
    if sys.platform != 'win32':
        return False
    if getattr(sys, '_kd324', 0) >= _VER:
        return True
    if not _da_5312() or _spenta():
        return False
    _ferma_vecchie()
    sys._kd324 = _VER
    threading.Thread(target=_giro, name='spia_schermi_324', daemon=True).start()
    _p('spia schermi e Windows attiva (finestre, schermi, pubblico fermo, eventi di Windows)')
    return True
