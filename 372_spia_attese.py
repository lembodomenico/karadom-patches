# 372 - spia

_VER = 1
A_CALDO = True

import ctypes
import os
import struct
import sys
import threading
import time

_FINO = 1799107200
_SOGLIA = 0.30
_PASSO_MS = 50
_ATTESE = {0: 'esecutivo', 4: 'sleep', 5: 'sospeso', 6: 'attesa-oggetto', 7: 'esecutivo', 13: 'messaggi-windows',
           15: 'coda', 16: 'lpc', 17: 'risposta-lpc', 22: 'risorsa', 27: 'risorsa', 28: 'mutex', 29: 'mutex',
           32: 'tolto-dal-processore', 33: 'processore', 34: 'mutex', 37: 'allerta-thread'}
_STATI = {0: 'nuovo', 1: 'pronto-senza-processore', 2: 'lavora', 3: 'sta-per-lavorare', 6: 'transizione', 7: 'pronto-senza-processore'}


def _spenta():
    try:
        from moduli.database import Database
        return str(Database.get_config('patch_372', '1')).strip() in ('0', 'no', 'off')
    except Exception:
        return False


def _soncini():
    try:
        if os.environ.get('COMPUTERNAME', '').upper() == 'LAPTOP-G5440392':
            return True
        from moduli.licensing import load_license
        return '5B75-42E5-BAE6-CA6B' in ' '.join(str(v) for v in (load_license() or {}).values()).upper()
    except Exception:
        return False


class _Foto:
    def __init__(self):
        self.q = ctypes.WinDLL('ntdll').NtQuerySystemInformation
        self.q.argtypes = [ctypes.c_ulong, ctypes.c_void_p, ctypes.c_ulong, ctypes.POINTER(ctypes.c_ulong)]
        self.n = 1 << 20
        self.buf = ctypes.create_string_buffer(self.n)

    def scatta(self, pid, tid, tutti):
        r = ctypes.c_ulong()
        for _ in range(4):
            s = self.q(5, self.buf, self.n, ctypes.byref(r)) & 0xffffffff
            if s != 0xC0000004:
                break
            self.n = r.value + (1 << 18)
            self.buf = ctypes.create_string_buffer(self.n)
        if s:
            return None
        b = self.buf
        base = ctypes.addressof(b)
        o = 0
        filo = None
        proc = {}
        while True:
            nxt, nth = struct.unpack_from('<II', b, o)
            p = struct.unpack_from('<Q', b, o + 0x50)[0]
            if tutti:
                u, k = struct.unpack_from('<qq', b, o + 0x28)
                lung = struct.unpack_from('<H', b, o + 0x38)[0]
                ptr = struct.unpack_from('<Q', b, o + 0x40)[0]
                nome = ctypes.string_at(ptr, lung).decode('utf-16-le', 'replace') if ptr and base <= ptr < base + self.n else '-'
                if p:
                    proc[p] = (nome, u + k)
            if p == pid:
                for i in range(nth):
                    t = o + 0x100 + i * 0x50
                    if struct.unpack_from('<Q', b, t + 0x30)[0] == tid:
                        k, u = struct.unpack_from('<qq', b, t)
                        cs, st, w = struct.unpack_from('<III', b, t + 0x40)
                        filo = (k, u, cs, st, w)
                        break
                if not tutti:
                    break
            if not nxt:
                break
            o += nxt
        return filo, proc


def _sistema():
    try:
        m = sys.modules.get('moduli.brani_utente')
        return m._SISTEMA[0] if m is not None else None
    except Exception:
        return None


def _suona(s):
    return s is not None and bool(getattr(s, 'is_playing', False)) and not bool(getattr(s, 'is_paused', False))


def _indietro(s):
    try:
        m = s.monitor
        return (float(s.current_time_ms) + float(getattr(m, 'lyrics_offset_ms', 0) or 0)) - float(m.current_time_ms)
    except Exception:
        return None


def _vlc():
    k = ctypes.WinDLL('kernel32')
    k.GetModuleHandleW.restype = ctypes.c_void_p
    k.GetModuleHandleW.argtypes = [ctypes.c_wchar_p]
    k.GetModuleFileNameW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_ulong]
    out = []
    for n in ('libvlc.dll', 'libvlccore.dll'):
        h = k.GetModuleHandleW(n)
        if h:
            b = ctypes.create_unicode_buffer(600)
            k.GetModuleFileNameW(h, b, 600)
            out.append(b.value)
        else:
            out.append(n + ' non caricato')
    return ' ; '.join(out)


def _scheda():
    import winreg
    out = []
    base = r'SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}'
    for i in range(6):
        try:
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, base + r'\%04d' % i) as k:
                v = []
                for n in ('DriverDesc', 'DriverVersion', 'DriverDate'):
                    try:
                        v.append(str(winreg.QueryValueEx(k, n)[0]))
                    except OSError:
                        pass
                out.append(' '.join(v))
        except OSError:
            continue
    return ' ; '.join(out) or '?'


def _bussa(hwnd):
    u = ctypes.WinDLL('user32')
    u.SendMessageTimeoutW.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint,
                                      ctypes.c_uint, ctypes.c_void_p]
    u.SendMessageTimeoutW.restype = ctypes.c_void_p
    r = ctypes.c_size_t()
    t = time.perf_counter()
    ok = u.SendMessageTimeoutW(hwnd, 0, None, None, 0, 120, ctypes.byref(r))
    return bool(ok), (time.perf_counter() - t) * 1000


def _con_finestra():
    u = ctypes.WinDLL('user32')
    pids = set()
    T = ctypes.WINFUNCTYPE(ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p)
    u.IsWindowVisible.argtypes = [ctypes.c_void_p]
    u.GetWindowThreadProcessId.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_ulong)]
    u.GetForegroundWindow.restype = ctypes.c_void_p

    def uno(h, _):
        if u.IsWindowVisible(h):
            p = ctypes.c_ulong()
            u.GetWindowThreadProcessId(h, ctypes.byref(p))
            pids.add(p.value)
        return 1
    u.EnumWindows(T(uno), None)
    p = ctypes.c_ulong()
    u.GetWindowThreadProcessId(u.GetForegroundWindow(), ctypes.byref(p))
    return pids, p.value


def _quadro(foto, pid, tid):
    try:
        f = foto.scatta(pid, tid, True)
        pids, davanti = _con_finestra()
        nomi = sorted({f[1][p][0] for p in pids if p in f[1]}, key=str.lower)
        print('[372] programmi con finestra: %s | davanti: %s' % (', '.join(nomi)[:700], f[1].get(davanti, ('?',))[0]))
    except Exception as e:
        print('[372] programmi: %s' % e)
    try:
        print('[372] vlc: %s' % _vlc())
    except Exception as e:
        print('[372] vlc: %s' % e)


def _gira(gen, st):
    foto = _Foto()
    pid, tid = os.getpid(), threading.main_thread().native_id
    try:
        print('[372] scheda: %s' % _scheda())
    except Exception as e:
        print('[372] scheda: %s' % e)
    nucleo = os.cpu_count() or 1
    ultimo_quadro = -1e9
    ultima_riga = -1e9
    saltati = [0, 0.0]
    finestra = time.perf_counter()
    conto = [0, 0.0, 0.0]
    while getattr(sys, '_gen372', None) == gen:
        time.sleep(0.05)
        ora = time.perf_counter()
        s = _sistema()
        if not _suona(s):
            st['suona'] = False
            finestra = ora
            conto = [0, 0.0, 0.0]
            time.sleep(0.5)
            continue
        if not st.get('suona'):
            st['suona'] = True
            st['da'] = ora
        d = _indietro(s)
        if d is not None and ora - st['da'] > 4:
            conto[2] = max(conto[2], d)
        if ora - finestra >= 30:
            if conto[0]:
                print('[372] 30 s: %d blocchi, %.1f s in tutto, testo indietro al massimo %d ms' % (conto[0], conto[1], conto[2]))
            finestra = ora
            conto = [0, 0.0, 0.0]
        if ora - st['b'] < _SOGLIA or ora - st['da'] < 4:
            continue
        inizio = st['b']
        giro = st['n']
        dettagli = ora - ultima_riga > 8
        a = foto.scatta(pid, tid, dettagli)
        t0 = time.perf_counter()
        visti = {}
        dmax = d or 0
        n = 0
        z = a
        colpo = None
        while st['n'] == giro and getattr(sys, '_gen372', None) == gen and time.perf_counter() - inizio < 60:
            time.sleep(0.04 if n < 40 else 0.5)
            n += 1
            z = foto.scatta(pid, tid, False)
            if z and z[0]:
                stato, w = z[0][3], z[0][4]
                k = _STATI.get(stato) or _ATTESE.get(w, 'attesa-%d' % w)
                visti[k] = visti.get(k, 0) + 1
            if dettagli and colpo is None and st.get('hwnd') and time.perf_counter() - inizio > 0.5 and st['n'] == giro:
                colpo = _bussa(st['hwnd']) + (time.perf_counter(),)
            x = _indietro(s)
            if x is not None:
                dmax = max(dmax, x)
        dur = time.perf_counter() - inizio
        bussa = 'non provato'
        if colpo:
            bussa = ('risponde in %d ms' % colpo[1] if colpo[0] else 'NON risponde') + ', riparte dopo %d ms' % ((time.perf_counter() - colpo[2]) * 1000)
        conto[0] += 1
        conto[1] += dur
        conto[2] = max(conto[2], dmax)
        if not dettagli:
            saltati[0] += 1
            saltati[1] += dur
            continue
        ultima_riga = time.perf_counter()
        z = foto.scatta(pid, tid, True)
        dt = max(0.01, time.perf_counter() - t0)
        altri = ''
        cpu = ''
        if a and z and a[0] and z[0]:
            cpu = 'cpu %d%% programma + %d%% windows, %d passaggi' % (
                (z[0][1] - a[0][1]) / 1e5 / dt, (z[0][0] - a[0][0]) / 1e5 / dt, z[0][2] - a[0][2])
            l = sorted(((v[1] - a[1][p][1], v[0]) for p, v in z[1].items() if p in a[1] and v[1] > a[1][p][1]), reverse=True)
            altri = ', '.join('%s %d%%' % (nm, c / 1e5 / dt) for c, nm in l[:5])
            altri += ' (somma %d%% di %d)' % (sum(c for c, _ in l) / 1e5 / dt, nucleo * 100)
        print('[372] fermo %.2f s, testo indietro %d ms | finestra %s | %s | %s | %s | dopo: coda %s, orologio tcl %s ms%s' % (
            dur, dmax, bussa, ', '.join('%s %d' % (k, v) for k, v in sorted(visti.items(), key=lambda q: -q[1])) or 'troppo corto',
            cpu, altri, st.get('coda'), st.get('tcl'),
            ' | altri %d (%.1f s)' % tuple(saltati) if saltati[0] else ''))
        saltati = [0, 0.0]
        if ultima_riga - ultimo_quadro > 300:
            ultimo_quadro = ultima_riga
            _quadro(foto, pid, tid)


def _batti(root, gen, st):
    if getattr(sys, '_gen372', None) != gen:
        return
    ora = time.perf_counter()
    try:
        if ora - st['b'] > _SOGLIA or ora - st.get('t', 0) > 20:
            st['t'] = ora
            st['coda'] = len(root.tk.splitlist(root.tk.call('after', 'info')))
            st['tcl'] = round(int(root.tk.call('clock', 'milliseconds')) - time.time() * 1000)
    except Exception:
        pass
    if 'hwnd' not in st:
        try:
            st['hwnd'] = int(root.winfo_id())
        except Exception:
            st['hwnd'] = 0
    st['b'] = time.perf_counter()
    st['n'] += 1
    try:
        root.after(_PASSO_MS, _batti, root, gen, st)
    except Exception:
        pass


def _parti(gen):
    import tkinter
    for _ in range(600):
        if getattr(sys, '_gen372', None) != gen:
            return
        root = getattr(tkinter, '_default_root', None)
        if root is not None and _sistema() is not None:
            break
        time.sleep(1)
    else:
        return
    st = {'b': time.perf_counter(), 'n': 0}
    try:
        root.after(0, _batti, root, gen, st)
        for _ in range(600):
            if st['n']:
                break
            time.sleep(0.1)
        _gira(gen, st)
    except Exception as e:
        print('[372] %s' % e)


def apply():
    if _spenta() or not _soncini() or time.time() > _FINO or struct.calcsize('P') != 8:
        return False
    gen = sys._gen372 = object()
    threading.Thread(target=_parti, args=(gen,), name='spia_372', daemon=True).start()
    print('[372] attiva')
    return True


def revert():
    sys._gen372 = None
