# 325 - python di YouTube a richiesta

_VER = 1
A_CALDO = True

import atexit
import os
import subprocess
import sys
import threading
import time
import urllib.request


def _p(s):
    try:
        print('[325] ' + s, flush=True)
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
        return str(Database.get_config('patch_325', '1')).strip() in ('0', 'no', 'off')
    except Exception:
        return False


import ctypes
import ctypes.wintypes as W
_k = ctypes.windll.kernel32
_k.OpenProcess.restype = W.HANDLE
_k.OpenProcess.argtypes = [W.DWORD, W.BOOL, W.DWORD]
_k.QueryFullProcessImageNameW.argtypes = [W.HANDLE, W.DWORD, W.LPWSTR, ctypes.POINTER(W.DWORD)]
_k.CloseHandle.argtypes = [W.HANDLE]
_k.CreateJobObjectW.restype = W.HANDLE
_k.CreateJobObjectW.argtypes = [ctypes.c_void_p, W.LPCWSTR]
_k.SetInformationJobObject.argtypes = [W.HANDLE, ctypes.c_int, ctypes.c_void_p, W.DWORD]
_k.AssignProcessToJobObject.argtypes = [W.HANDLE, W.HANDLE]


def _percorso(pid):
    h = _k.OpenProcess(0x1000, False, int(pid))
    if not h:
        return ''
    try:
        buf = ctypes.create_unicode_buffer(1024)
        n = W.DWORD(1024)
        return buf.value if _k.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(n)) else ''
    finally:
        _k.CloseHandle(h)


def _pid_server(yl):
    """PID di chi ascolta sulla porta del server, solo se e' il python di pyserver."""
    try:
        out = subprocess.run(['netstat', '-ano', '-p', 'TCP'], capture_output=True, text=True, timeout=10,
                             creationflags=0x08000000).stdout
    except Exception:
        return []
    pids = {r.split()[-1] for r in out.splitlines() if (':%d ' % yl._SRV_PORT) in r and 'LISTEN' in r.upper()}
    return [p for p in pids if p.isdigit() and int(p) != os.getpid() and 'pyserver' in _percorso(p).lower()]


class _LIMIT(ctypes.Structure):
    _fields_ = [('a', ctypes.c_int64), ('b', ctypes.c_int64), ('LimitFlags', W.DWORD), ('c', ctypes.c_size_t),
                ('d', ctypes.c_size_t), ('e', W.DWORD), ('f', ctypes.c_size_t), ('g', W.DWORD), ('h', W.DWORD)]


class _EXT(ctypes.Structure):
    _fields_ = [('basic', _LIMIT), ('io', ctypes.c_uint64 * 6), ('pm', ctypes.c_size_t), ('jm', ctypes.c_size_t),
                ('ppm', ctypes.c_size_t), ('pjm', ctypes.c_size_t)]


_lavoro = {'job': None, 'legati': set(), 'uso': 0.0}


def _lega_a_karadom(yl):
    """Il server muore con KaraDom anche se KaraDom crolla (Job di Windows 'uccidi alla chiusura')."""
    try:
        if _lavoro['job'] is None:
            j = _k.CreateJobObjectW(None, None)
            info = _EXT()
            info.basic.LimitFlags = 0x2000 | 0x800
            _k.SetInformationJobObject(j, 9, ctypes.byref(info), ctypes.sizeof(info))
            _lavoro['job'] = j
        for p in _pid_server(yl):
            if p in _lavoro['legati']:
                continue
            h = _k.OpenProcess(0x0001 | 0x0100, False, int(p))
            if h:
                ok = _k.AssignProcessToJobObject(_lavoro['job'], h)
                _k.CloseHandle(h)
                if ok:
                    _lavoro['legati'].add(p)
                    _p('python di YouTube (pid %s) legato a KaraDom: si chiude con lui' % p)
    except Exception as e:
        _p('lega: %s' % e)


def _occupato(yl):
    try:
        if any(t.is_alive() for t in list(getattr(yl, '_pre_jobs', {}).values())):
            return True
    except Exception:
        pass
    try:
        if yl._srv_lock.locked():
            return True
    except Exception:
        pass
    try:
        import moduli.yt2mp3 as Y
        pan = getattr(Y, '_PANEL', None)
        pr = getattr(pan, '_prog', None)
        if pr is not None and pr.winfo_exists():
            return True
    except Exception:
        pass
    return False


_ferma_lock = threading.Lock()


def ferma_server(perche, aspetta=True):
    try:
        import moduli.youtube_local as yl
    except Exception:
        return
    if not _ferma_lock.acquire(blocking=False):
        return
    try:
        if aspetta:
            fine = time.time() + 600
            while _occupato(yl) and time.time() < fine:
                time.sleep(2)
            try:
                import moduli.yt2mp3 as Y
                pan = getattr(Y, '_PANEL', None)
                if pan is not None and pan.is_visible():
                    return
            except Exception:
                pass
        if not yl._porta_occupata():
            return
        try:
            urllib.request.urlopen('http://127.0.0.1:%d/shutdown' % yl._SRV_PORT, timeout=2).read()
        except Exception:
            pass
        for _ in range(10):
            if not yl._porta_occupata():
                break
            time.sleep(0.3)
        if yl._porta_occupata():
            for p in _pid_server(yl):
                subprocess.run(['taskkill', '/F', '/PID', p], capture_output=True, timeout=10,
                               creationflags=0x08000000)
        yl._SRV_STARTED = False
        _p('python di YouTube chiuso (%s)' % perche)
    except Exception as e:
        _p('chiusura: %s' % e)
    finally:
        _ferma_lock.release()


def _applica():
    import moduli.youtube_local as yl
    import moduli.yt2mp3 as Y
    if getattr(yl, '_kd325', 0) >= _VER:
        return
    if not hasattr(yl, '_orig325_avvia'):
        yl._orig325_avvia = yl.avvia_server_yt
    yl.avvia_server_yt = lambda: None
    if not hasattr(yl, '_orig325_ensure'):
        yl._orig325_ensure = yl._ensure_server

    def _ensure_server(*a, **k):
        _lavoro['uso'] = time.time()
        r = yl._orig325_ensure(*a, **k)
        _lavoro['uso'] = time.time()
        if r:
            _lega_a_karadom(yl)
        return r
    yl._ensure_server = _ensure_server
    C = Y.YoutubePanel
    if not hasattr(C, '_orig325_open'):
        C._orig325_open = C.open
        C._orig325_close = C.close

    def open(self, *a, **k):
        r = C._orig325_open(self, *a, **k)
        try:
            threading.Thread(target=yl._ensure_server, name='yt325_avvia', daemon=True).start()
        except Exception:
            pass
        return r

    def close(self, *a, **k):
        r = C._orig325_close(self, *a, **k)
        threading.Thread(target=ferma_server, args=('pannello YouTube chiuso',), name='yt325_ferma',
                         daemon=True).start()
        return r
    C.open = open
    C.close = close
    yl._kd325 = _VER
    _p('python di YouTube: parte con il pannello, si chiude con il pannello e con KaraDom')


def _guardiano():
    """Acceso per un brano YouTube a pannello chiuso: dopo 2 minuti senza uso si spegne."""
    import moduli.youtube_local as yl
    import moduli.yt2mp3 as Y
    while True:
        time.sleep(30)
        try:
            pan = getattr(Y, '_PANEL', None)
            if pan is not None and pan.is_visible():
                continue
            if time.time() - _lavoro['uso'] < 120 or _occupato(yl) or not yl._porta_occupata():
                continue
            ferma_server('2 minuti senza uso, pannello chiuso')
        except Exception:
            pass


def _all_uscita():
    ferma_server('KaraDom chiuso', aspetta=False)


def _quando_pronti():
    fine = time.time() + 120
    while time.time() < fine:
        if 'moduli.youtube_local' in sys.modules and 'moduli.yt2mp3' in sys.modules:
            break
        time.sleep(0.5)
    try:
        _applica()
    except Exception as e:
        _p('aggancio: %s' % e)
        return
    threading.Thread(target=_guardiano, name='yt325_guardiano', daemon=True).start()


def apply():
    if sys.platform != 'win32':
        return False
    if getattr(sys, '_kd325', 0) >= _VER:
        return True
    if not _da_5312() or _spenta():
        return False
    sys._kd325 = _VER
    try:
        import moduli.youtube_local, moduli.yt2mp3
        _applica()
        threading.Thread(target=_quando_pronti, name='yt325', daemon=True).start()
    except Exception:
        threading.Thread(target=_quando_pronti, name='yt325', daemon=True).start()
    atexit.register(_all_uscita)
    return True
