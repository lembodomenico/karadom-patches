# 282 - scatola nera: ogni riga di KaraDom subito sul disco del PC + risorse ogni minuto (cosa cresce)

import os
import sys
import time
import threading

_VER = 1

# [28-11-2026] Utente: "metti una spia per registrare qualsiasi cosa, anche se va in crescita, per evitare che
# perdiamo le righe come ieri". Il diario (025) tiene le righe in coda e le manda al server ogni 20 s: col crollo
# delle 22:33 del 27-11 si sono persi gli ultimi ~16 s. Qui:
#  1) OGNI riga stampata (print, errori, eccezioni dei fili) va SUBITO nel file, scritta col sistema (os.write su
#     file aperto in aggiunta): resta sul disco anche se KaraDom crolla un attimo dopo. Con l'ora al millesimo e
#     il nome del filo che l'ha scritta.
#  2) Ogni 60 s una riga [RISORSE]: memoria, maniglie (totale e per TIPO), maniglie di fili gia' MORTI e di
#     processi gia' CHIUSI (= dimenticate aperte), finestre/disegni (USER/GDI), fili. Ogni 10 min il confronto
#     con l'avvio: cosa e' cresciuto e di quanto.
# File: <cartella di KaraDom>\log\scatola_nera\AAAA-MM-GG.log (se non si puo' scrivere: %LOCALAPPDATA%\KaraDom\log\...),
# un file al giorno, oltre 100 MB se ne apre un altro, si tengono 14 giorni. Spegnibile: patch_282=0.

# stato UNICO per tutto il processo (la patch puo' essere caricata piu' volte come modulo diverso)
if not hasattr(sys, '_stato282'):
    sys._stato282 = {'fd': None, 'percorso': None, 'giorno': None, 'parte': 0, 'base': None, 't0': None, 'th': None,
                     'lock': threading.Lock()}
_STATO = sys._stato282
_LOCK = _STATO['lock']
MAX_FILE = 100 * 1024 * 1024
GIORNI = 14


def _spenta():
    try:
        from moduli.database import Database
        return str(Database.get_config('patch_282', '1')).strip() in ('0', 'no', 'off')
    except Exception:
        return False


def _cartella():
    cand = []
    try:
        cand.append(os.path.join(os.path.dirname(os.path.abspath(sys.executable)), 'log', 'scatola_nera'))
    except Exception:
        pass
    cand.append(os.path.join(os.environ.get('LOCALAPPDATA') or os.path.expanduser('~'), 'KaraDom', 'log', 'scatola_nera'))
    for d in cand:
        try:
            os.makedirs(d, exist_ok=True)
            prova = os.path.join(d, '.prova')
            with open(prova, 'w') as f:
                f.write('1')
            os.remove(prova)
            return d
        except Exception:
            continue
    return None


def _pulisci(d):
    limite = time.time() - GIORNI * 86400
    try:
        for n in os.listdir(d):
            p = os.path.join(d, n)
            if n.endswith('.log') and os.path.getmtime(p) < limite:
                os.remove(p)
    except Exception:
        pass


def _apri(d):
    giorno = time.strftime('%Y-%m-%d')
    parte = _STATO['parte'] if giorno == _STATO['giorno'] else 0
    while True:
        nome = giorno + ('' if parte == 0 else '_%d' % parte) + '.log'
        p = os.path.join(d, nome)
        if not os.path.exists(p) or os.path.getsize(p) < MAX_FILE:
            break
        parte += 1
    fd = os.open(p, os.O_WRONLY | os.O_CREAT | os.O_APPEND | getattr(os, 'O_BINARY', 0))
    vecchio = _STATO['fd']
    _STATO.update(fd=fd, percorso=p, giorno=giorno, parte=parte)
    if vecchio is not None:
        try:
            os.close(vecchio)
        except Exception:
            pass


def _scrivi(testo):
    """Scrive righe intere nel file, subito (niente memoria intermedia)."""
    fd = _STATO['fd']
    if fd is None:
        return
    try:
        ora = time.time()
        pref = time.strftime('%H:%M:%S', time.localtime(ora)) + '.%03d ' % int((ora % 1) * 1000)
        filo = threading.current_thread().name
        righe = [r for r in str(testo).splitlines() if r.strip()]
        if not righe:
            return
        dati = ''.join('%s[%s] %s\n' % (pref, filo, r[:4000]) for r in righe).encode('utf-8', 'replace')
        with _LOCK:
            if _STATO['giorno'] != time.strftime('%Y-%m-%d') or os.fstat(_STATO['fd']).st_size > MAX_FILE:
                _apri(os.path.dirname(_STATO['percorso']))
            os.write(_STATO['fd'], dati)
    except Exception:
        pass


class _Nera:
    """Avvolge stdout/stderr: il testo va dove andava prima E nella scatola nera. Non rompe mai una print."""

    _nera282 = True

    def __init__(self, vero, err=False):
        self._vero = vero
        self._err = err
        self._resto = ''

    def write(self, testo):
        try:
            if self._vero is not None:
                self._vero.write(testo)
        except Exception:
            pass
        try:
            t = self._resto + str(testo)
            if '\n' in t:
                pieni, self._resto = t.rsplit('\n', 1)
                _scrivi(('!! ' if self._err else '') + pieni if not self._err else '\n'.join('!! ' + r for r in pieni.splitlines()))
            else:
                self._resto = t
                if len(self._resto) > 8000:
                    _scrivi(self._resto)
                    self._resto = ''
        except Exception:
            pass
        return len(testo) if isinstance(testo, str) else 0

    def flush(self):
        try:
            if self._vero is not None:
                self._vero.flush()
        except Exception:
            pass

    def __getattr__(self, nome):
        return getattr(self._vero, nome)


# ----------------------------------------------------------------------------------------------------
#  risorse
# ----------------------------------------------------------------------------------------------------
def _risorse():
    import ctypes
    from ctypes import wintypes as W
    import collections
    k = ctypes.WinDLL('kernel32')
    u = ctypes.WinDLL('user32')
    nt = ctypes.WinDLL('ntdll')
    ps = ctypes.WinDLL('psapi')
    k.GetCurrentProcess.restype = W.HANDLE
    me = k.GetCurrentProcess()
    pid = os.getpid()

    class PMC(ctypes.Structure):
        _fields_ = [('cb', W.DWORD), ('PageFaultCount', W.DWORD), ('PeakWorkingSetSize', ctypes.c_size_t),
                    ('WorkingSetSize', ctypes.c_size_t), ('a', ctypes.c_size_t), ('b', ctypes.c_size_t),
                    ('c', ctypes.c_size_t), ('d', ctypes.c_size_t), ('PagefileUsage', ctypes.c_size_t),
                    ('PeakPagefileUsage', ctypes.c_size_t), ('PrivateUsage', ctypes.c_size_t)]

    class E(ctypes.Structure):
        _fields_ = [('Object', ctypes.c_void_p), ('Pid', ctypes.c_size_t), ('Handle', ctypes.c_size_t),
                    ('Access', ctypes.c_ulong), ('Back', ctypes.c_ushort), ('Creator', ctypes.c_ushort),
                    ('Type', ctypes.c_ushort), ('Attr', ctypes.c_ushort), ('Res', ctypes.c_ulong)]
    nt.NtQuerySystemInformation.argtypes = [ctypes.c_ulong, ctypes.c_void_p, ctypes.c_ulong, ctypes.POINTER(ctypes.c_ulong)]
    nt.NtQueryObject.argtypes = [W.HANDLE, ctypes.c_ulong, ctypes.c_void_p, ctypes.c_ulong, ctypes.POINTER(ctypes.c_ulong)]
    ps.GetProcessMemoryInfo.argtypes = [W.HANDLE, ctypes.c_void_p, W.DWORD]
    k.GetProcessHandleCount.argtypes = [W.HANDLE, ctypes.POINTER(W.DWORD)]
    u.GetGuiResources.argtypes = [W.HANDLE, W.DWORD]
    k.GetExitCodeThread.argtypes = [W.HANDLE, ctypes.POINTER(W.DWORD)]
    k.GetExitCodeProcess.argtypes = [W.HANDLE, ctypes.POINTER(W.DWORD)]
    k.GetProcessId.argtypes = [W.HANDLE]
    tipi = {}
    dim = [1 << 22]

    def nome_tipo(h, t):
        if t in tipi:
            return tipi[t]
        buf = ctypes.create_string_buffer(2048)
        n = ctypes.c_ulong()
        nome = 'tipo%d' % t
        try:
            if nt.NtQueryObject(W.HANDLE(h), 2, buf, 2048, ctypes.byref(n)) == 0:
                ln = ctypes.c_ushort.from_buffer(buf, 0).value
                p = ctypes.c_void_p.from_buffer(buf, 8).value
                if p:
                    nome = ctypes.wstring_at(p, ln // 2)
        except Exception:
            pass
        tipi[t] = nome
        return nome

    def mie():
        while True:
            buf = ctypes.create_string_buffer(dim[0])
            n = ctypes.c_ulong()
            st = nt.NtQuerySystemInformation(64, buf, dim[0], ctypes.byref(n)) & 0xffffffff
            if st == 0xC0000004 and dim[0] < (1 << 28):
                dim[0] = max(dim[0] * 2, n.value + (1 << 20))
                continue
            if st != 0:
                return []
            cnt = ctypes.c_size_t.from_buffer(buf, 0).value
            arr = (E * cnt).from_buffer(buf, 16)
            return [(e.Handle, e.Type) for e in arr if e.Pid == pid]

    def misura():
        m = PMC()
        m.cb = ctypes.sizeof(PMC)
        ps.GetProcessMemoryInfo(me, ctypes.byref(m), m.cb)
        hc = W.DWORD()
        k.GetProcessHandleCount(me, ctypes.byref(hc))
        per_tipo = collections.Counter()
        fili_morti = proc_chiusi = 0
        try:
            for h, t in mie():
                nm = nome_tipo(h, t)
                per_tipo[nm] += 1
                if nm == 'Thread':
                    c = W.DWORD()
                    if k.GetExitCodeThread(W.HANDLE(h), ctypes.byref(c)) and c.value != 259:
                        fili_morti += 1
                elif nm == 'Process':
                    c = W.DWORD()
                    if k.GetExitCodeProcess(W.HANDLE(h), ctypes.byref(c)) and c.value != 259 and k.GetProcessId(W.HANDLE(h)) != pid:
                        proc_chiusi += 1
        except Exception:
            pass
        return {'ram_mb': m.WorkingSetSize // (1024 * 1024), 'privata_mb': m.PrivateUsage // (1024 * 1024),
                'maniglie': hc.value, 'gdi': u.GetGuiResources(me, 0), 'user': u.GetGuiResources(me, 1),
                'fili_py': threading.active_count(), 'per_tipo': per_tipo,
                'fili_morti': fili_morti, 'processi_chiusi': proc_chiusi}

    giro = 0
    while True:
        try:
            r = misura()
            if _STATO['base'] is None and giro >= 2:          # base dopo 2 minuti (finito l'avvio)
                _STATO['base'] = r
            top = ', '.join('%s %d' % kv for kv in r['per_tipo'].most_common(8))
            _scrivi('[RISORSE] RAM %d MB (privata %d), maniglie %d (fili morti %d, processi chiusi %d), USER %d, GDI %d, '
                    'fili python %d | %s' % (r['ram_mb'], r['privata_mb'], r['maniglie'], r['fili_morti'],
                                             r['processi_chiusi'], r['user'], r['gdi'], r['fili_py'], top))
            b = _STATO['base']
            if b is not None and giro % 10 == 0:
                cresce = []
                for kk in set(r['per_tipo']) | set(b['per_tipo']):
                    d = r['per_tipo'][kk] - b['per_tipo'].get(kk, 0)
                    if abs(d) >= 20:
                        cresce.append('%s %+d' % (kk, d))
                mins = (time.time() - _STATO['t0']) / 60.0
                _scrivi('[CRESCITA] dopo %.0f min dall\'avvio: RAM %+d MB, maniglie %+d, USER %+d, GDI %+d, fili python %+d | '
                        'per tipo: %s' % (mins, r['ram_mb'] - b['ram_mb'], r['maniglie'] - b['maniglie'],
                                          r['user'] - b['user'], r['gdi'] - b['gdi'], r['fili_py'] - b['fili_py'],
                                          ', '.join(sorted(cresce)) or 'niente'))
                if r['maniglie'] - b['maniglie'] > 300:
                    nomi = collections.Counter((t.name.split('-')[0] if t.name.startswith('Thread-') else t.name)
                                               for t in threading.enumerate())
                    _scrivi('[CRESCITA] fili vivi: %s' % ', '.join('%s %d' % kv for kv in nomi.most_common(15)))
        except Exception as e:
            _scrivi('[RISORSE] errore: %s' % e)
        giro += 1
        time.sleep(60)


def apply():
    if _spenta():
        return False
    if _STATO['fd'] is not None:
        return True
    d = _cartella()
    if d is None:
        return False
    _pulisci(d)
    _apri(d)
    _STATO['t0'] = time.time()
    try:
        from moduli.versione import APP_VERSION as V
    except Exception:
        V = '?'
    _scrivi('===== AVVIO KaraDom %s (pid %d) =====' % (V, os.getpid()))
    if not getattr(sys.stdout, '_nera282', False):
        sys.stdout = _Nera(sys.stdout)
    if not getattr(sys.stderr, '_nera282', False):
        sys.stderr = _Nera(sys.stderr, err=True)
    # eccezioni non prese, anche nei fili: nel file con tutta la traccia
    try:
        import traceback
        vecchio = threading.excepthook

        def nei_fili(a):
            try:
                _scrivi('!! ECCEZIONE nel filo %s:\n%s' % (getattr(a.thread, 'name', '?'),
                                                          ''.join(traceback.format_exception(a.exc_type, a.exc_value, a.exc_traceback))))
            except Exception:
                pass
            return vecchio(a)
        threading.excepthook = nei_fili
    except Exception:
        pass
    if sys.platform == 'win32':
        th = threading.Thread(target=_risorse, daemon=True, name='scatola_nera_282')
        _STATO['th'] = th
        th.start()
    print('[282] scatola nera: ogni riga subito in %s + risorse ogni minuto' % _STATO['percorso'])
    return True


def revert():
    return False


try:
    apply()
except Exception as _e:
    print('patch 282: %s' % _e)
