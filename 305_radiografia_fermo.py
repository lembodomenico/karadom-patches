# 305 - Radiografia del fermo: quando la finestra di KaraDom si ferma, si vede PERCHE'

_VER = 1
A_CALDO = True

# [06-12-2026] Karaoke MM 05-12 22:25 e 22:28: KaraDom "Non risponde" fino a Gestione attivita', la spia 251 diceva solo
# "stava facendo: mainloop" (pila Python del filo della finestra) -> il fermo era SOTTO Python (codice nativo) o
# dipendeva da un altro filo. Utente: "la scatola nera non doveva servire a dire il perche' dei problemi?".
# Ora, la prima volta che la finestra resta ferma oltre 3 s (e di nuovo a 15 s), si scrivono:
#  - la pila NATIVA del filo della finestra (moduli + funzioni: Tcl, Python, SDL, user32, ...), letta a filo sospeso
#    per pochi millisecondi (funzioni chiamate tenendo il GIL: il filo sospeso non puo' prenderlo nel frattempo);
#  - la CPU di ogni filo nell'ultimo secondo (chi gira a vuoto) e la pila nativa dei 2 fili piu' occupati;
#  - la pila Python di TUTTI i fili (chi tiene un lucchetto, chi lavora).
# Righe con "!! [305]": la 285 le manda subito al server, la 282 le tiene nella scatola nera.
# PREVIENE il pubblico fermo: spento il "fantasma" di Windows (copia ferma "Non risponde" messa sopra le finestre di un
# programma fermo): testo e video del pubblico li disegna il motore nel suo filo e restano a video vivi.
# Vale dalla 5.3.12 in poi. Spegnibile: patch_305=0.

import ctypes
import ctypes.wintypes as W
import os
import sys
import threading
import time
import traceback

_LIMITE = 3.0
_SECONDA = 15.0
_st = {'battito': time.time(), 'root': None, 'avviata': False, 'sym': None}


def _spenta():
    try:
        from moduli.database import Database
        return str(Database.get_config('patch_305', '1')).strip() in ('0', 'no', 'off')
    except Exception:
        return False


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


def _p(s):
    try:
        print('!! [305] ' + s, flush=True)
    except Exception:
        pass


# ---------------------------------------------------------------- Windows --
# PyDLL = la chiamata NON lascia il GIL: mentre il filo della finestra e' sospeso nessuno puo' prendere il GIL
# e restare congelato con lui in mano.
_k = ctypes.PyDLL('kernel32.dll')
_nt = ctypes.PyDLL('ntdll.dll')
_k.OpenThread.restype = W.HANDLE
_k.OpenThread.argtypes = [W.DWORD, W.BOOL, W.DWORD]
_k.SuspendThread.argtypes = [W.HANDLE]
_k.SuspendThread.restype = W.DWORD
_k.ResumeThread.argtypes = [W.HANDLE]
_k.ResumeThread.restype = W.DWORD
_k.GetThreadContext.argtypes = [W.HANDLE, ctypes.c_void_p]
_k.CloseHandle.argtypes = [W.HANDLE]
_k.GetThreadTimes.argtypes = [W.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p]
_k.CreateToolhelp32Snapshot.restype = W.HANDLE
_k.CreateToolhelp32Snapshot.argtypes = [W.DWORD, W.DWORD]
_k.Thread32First.argtypes = [W.HANDLE, ctypes.c_void_p]
_k.Thread32Next.argtypes = [W.HANDLE, ctypes.c_void_p]
_nt.RtlLookupFunctionEntry.restype = ctypes.c_void_p
_nt.RtlLookupFunctionEntry.argtypes = [ctypes.c_uint64, ctypes.POINTER(ctypes.c_uint64), ctypes.c_void_p]
_nt.RtlVirtualUnwind.restype = ctypes.c_void_p
_nt.RtlVirtualUnwind.argtypes = [W.DWORD, ctypes.c_uint64, ctypes.c_uint64, ctypes.c_void_p, ctypes.c_void_p,
                                 ctypes.POINTER(ctypes.c_void_p), ctypes.POINTER(ctypes.c_uint64), ctypes.c_void_p]

_CTX_DIM = 0x4D0
_CTX_FLAGS, _CTX_RSP, _CTX_RIP = 0x30, 0x98, 0xF8
_CONTEXT_FULL = 0x10000B


class _TE32(ctypes.Structure):
    _fields_ = [('dwSize', W.DWORD), ('cntUsage', W.DWORD), ('th32ThreadID', W.DWORD),
                ('th32OwnerProcessID', W.DWORD), ('tpBasePri', W.LONG), ('tpDeltaPri', W.LONG), ('dwFlags', W.DWORD)]


def _fili_nativi():
    pid = os.getpid()
    out = []
    h = _k.CreateToolhelp32Snapshot(0x4, 0)
    if not h or h == W.HANDLE(-1).value:
        return out
    try:
        te = _TE32()
        te.dwSize = ctypes.sizeof(te)
        ok = _k.Thread32First(h, ctypes.byref(te))
        while ok:
            if te.th32OwnerProcessID == pid:
                out.append(te.th32ThreadID)
            ok = _k.Thread32Next(h, ctypes.byref(te))
    finally:
        _k.CloseHandle(h)
    return out


def _tempi(tids):
    d = {}
    a, b, c, e = (ctypes.c_uint64() for _ in range(4))
    for t in tids:
        h = _k.OpenThread(0x0800, False, t)              # THREAD_QUERY_LIMITED_INFORMATION
        if not h:
            continue
        try:
            if _k.GetThreadTimes(h, ctypes.byref(a), ctypes.byref(b), ctypes.byref(c), ctypes.byref(e)):
                d[t] = c.value + e.value
        finally:
            _k.CloseHandle(h)
    return d


def _pila_nativa(tid, quanti=40):
    """Indirizzi di ritorno del filo tid, letti a filo sospeso. [] se non si puo'."""
    if tid == threading.get_native_id():
        return []
    h = _k.OpenThread(0x0002 | 0x0008 | 0x0040, False, tid)   # SUSPEND_RESUME | GET_CONTEXT | QUERY_INFORMATION
    if not h:
        return []
    raw = ctypes.create_string_buffer(_CTX_DIM + 16)
    base = (ctypes.addressof(raw) + 15) & ~15
    ctypes.c_uint32.from_address(base + _CTX_FLAGS).value = _CONTEXT_FULL
    rsp = ctypes.c_uint64.from_address(base + _CTX_RSP)
    rip = ctypes.c_uint64.from_address(base + _CTX_RIP)
    ib = ctypes.c_uint64()
    hd = ctypes.c_void_p()
    ef = ctypes.c_uint64()
    pila = [0] * quanti
    n = 0
    try:
        if _k.SuspendThread(h) == 0xFFFFFFFF:
            return []
        try:
            if not _k.GetThreadContext(h, base):
                return []
            while n < quanti:
                pc = rip.value
                if not pc:
                    break
                pila[n] = pc
                n += 1
                fe = _nt.RtlLookupFunctionEntry(pc, ctypes.byref(ib), None)
                if fe:
                    _nt.RtlVirtualUnwind(0, ib.value, pc, fe, base, ctypes.byref(hd), ctypes.byref(ef), None)
                else:                                          # funzione foglia: il ritorno e' in cima alla pila
                    sp = rsp.value
                    if not sp:
                        break
                    rip.value = ctypes.c_uint64.from_address(sp).value
                    rsp.value = sp + 8
        finally:
            _k.ResumeThread(h)
    except Exception:
        pass
    finally:
        _k.CloseHandle(h)
    return pila[:n]


def _nome(ind):
    """modulo!funzione+0x.. (funzione = esportazione piu' vicina) oppure modulo+0x.."""
    mod = ctypes.c_void_p()
    if not ctypes.windll.kernel32.GetModuleHandleExW(0x4 | 0x2, ctypes.c_void_p(ind), ctypes.byref(mod)):
        return hex(ind)
    b = ctypes.create_unicode_buffer(260)
    ctypes.windll.kernel32.GetModuleFileNameW(mod, b, 260)
    nm = os.path.splitext(os.path.basename(b.value))[0] or '?'
    try:
        sym = _simboli()
        if sym:
            dbg, proc, info, spost = sym
            if dbg.SymFromAddr(proc, ctypes.c_uint64(ind), ctypes.byref(spost), info):
                fn = bytes(info[0].Name[:info[0].NameLen]).decode('ascii', 'replace') if False else \
                    ctypes.string_at(ctypes.addressof(info[0]) + _SymInfo.Name.offset, info[0].NameLen).decode('ascii', 'replace')
                return '%s!%s+0x%x' % (nm, fn, spost.value)
    except Exception:
        pass
    return '%s+0x%x' % (nm, ind - (mod.value or 0))


class _SymInfo(ctypes.Structure):
    _fields_ = [('SizeOfStruct', ctypes.c_uint32), ('TypeIndex', ctypes.c_uint32), ('Reserved', ctypes.c_uint64 * 2),
                ('Index', ctypes.c_uint32), ('Size', ctypes.c_uint32), ('ModBase', ctypes.c_uint64),
                ('Flags', ctypes.c_uint32), ('Value', ctypes.c_uint64), ('Address', ctypes.c_uint64),
                ('Register', ctypes.c_uint32), ('Scope', ctypes.c_uint32), ('Tag', ctypes.c_uint32),
                ('NameLen', ctypes.c_uint32), ('MaxNameLen', ctypes.c_uint32), ('Name', ctypes.c_char * 1)]


def _simboli():
    # solo esportazioni dei moduli (niente file .pdb, niente rete): basta per capire dove si e' fermi
    if _st['sym'] is not None:
        return _st['sym'] or None
    try:
        dbg = ctypes.windll.dbghelp
        proc = ctypes.windll.kernel32.GetCurrentProcess()
        dbg.SymSetOptions(0x2 | 0x10 | 0x200 | 0x80000)      # UNDNAME | DEFERRED_LOADS | FAIL_CRITICAL | NO_PROMPTS
        dbg.SymInitializeW.argtypes = [W.HANDLE, W.LPCWSTR, W.BOOL]
        dbg.SymFromAddr.argtypes = [W.HANDLE, ctypes.c_uint64, ctypes.POINTER(ctypes.c_uint64), ctypes.c_void_p]
        if not dbg.SymInitializeW(proc, None, True):
            _st['sym'] = False
            return None
        buf = ctypes.create_string_buffer(ctypes.sizeof(_SymInfo) + 512)
        info = ctypes.cast(buf, ctypes.POINTER(_SymInfo))
        info[0].SizeOfStruct = ctypes.sizeof(_SymInfo)
        info[0].MaxNameLen = 500
        _st['sym'] = (dbg, proc, info, ctypes.c_uint64())
        _st['_buf'] = buf
    except Exception:
        _st['sym'] = False
    return _st['sym'] or None


# ------------------------------------------------------------- radiografia --

def _radiografia(da):
    t0 = time.time()
    main = threading.main_thread()
    nomi = {}
    for t in threading.enumerate():
        if getattr(t, 'native_id', None):
            nomi[t.native_id] = t.name
    tids = _fili_nativi()
    prima = _tempi(tids)
    pila_main = _pila_nativa(main.native_id)                  # subito, prima che il fermo finisca
    time.sleep(1.0)
    dopo = _tempi(tids)
    cpu = sorted(((dopo[t] - prima.get(t, dopo[t])) / 1e5, t) for t in dopo)   # 100 ns -> % di un core in 1 s
    cpu.reverse()
    _p('RADIOGRAFIA fermo da %.0fs (finestra ferma: il perche\' qui sotto)' % da)
    _p('filo della finestra (%s, %d) pila NATIVA: %s' % (main.name, main.native_id,
       ' < '.join(_nome(x) for x in pila_main) or 'non letta'))
    _p('CPU ultimo secondo per filo: ' + ', '.join(
        '%s %.0f%%' % (nomi.get(t, 'nativo-%d' % t), c) for c, t in cpu[:8] if c >= 1) or 'nessun filo lavora (tutti in attesa)')
    for c, t in cpu[:2]:
        if c >= 20 and t != main.native_id and t != threading.get_native_id():
            _p('filo occupato %s (%.0f%%) pila NATIVA: %s' % (nomi.get(t, 'nativo-%d' % t), c,
               ' < '.join(_nome(x) for x in _pila_nativa(t, 25)) or 'non letta'))
    pyn = {t.ident: t.name for t in threading.enumerate()}
    for ident, fr in sys._current_frames().items():
        if ident == threading.get_ident():
            continue
        st = traceback.extract_stack(fr)[-6:]
        _p('pila Python %s: %s' % (pyn.get(ident, ident), ' > '.join(
            '%s:%d %s' % (os.path.basename(f.filename), f.lineno, f.name) for f in st)))
    _p('radiografia fatta in %.1f s' % (time.time() - t0))


def _batti():
    _st['battito'] = time.time()
    try:
        _st['root'].after(200, _batti)
    except Exception:
        pass


def _guarda():
    fatto = 0                                                 # 0 niente, 1 a 3 s, 2 anche a 15 s
    while True:
        time.sleep(0.5)
        try:
            da = time.time() - _st['battito']
            if da < 1.0:
                fatto = 0
                continue
            if (fatto == 0 and da >= _LIMITE) or (fatto == 1 and da >= _SECONDA):
                fatto += 1
                _radiografia(da)
        except Exception as e:
            try:
                _p('errore radiografia: %s' % e)
            except Exception:
                pass


def _aggancia(giro=0):
    import tkinter
    r = getattr(tkinter, '_default_root', None)
    if r is None:
        if giro < 120:
            threading.Timer(1.0, _aggancia, (giro + 1,)).start()
        return
    _st['root'] = r
    try:
        r.after(0, _batti)
    except Exception:
        return
    if not _st['avviata']:
        _st['avviata'] = True
        threading.Thread(target=_guarda, daemon=True, name='305-radiografia').start()
        print('[305] radiografia dei fermi pronta', flush=True)


def _niente_fantasma():
    # [06-12-2026] Karaoke MM 22:28: col filo della finestra fermo Windows ha messo al posto del monitor pubblico la sua
    # copia "fantasma" ("Karaoke Monitor (Non risponde)") = immagine ferma, anche se testo e video li disegna il motore
    # in un filo suo e vanno avanti. Prova (prova\fantasma.py): figlia disegnata da un altro filo, Tk fermo 14 s + clic:
    # col fantasma resta ferma, senza fantasma continua. Si spegne per tutto KaraDom (vale subito).
    try:
        ctypes.windll.user32.DisableProcessWindowsGhosting()
        print('[305] fantasma di Windows spento: il monitor pubblico continua anche se la finestra si ferma', flush=True)
    except Exception as e:
        print('[305] fantasma: %s' % e, flush=True)


def apply():
    if sys.platform != 'win32' or ctypes.sizeof(ctypes.c_void_p) != 8:
        return False
    if not _da_5312() or _spenta():
        return False
    _niente_fantasma()
    _aggancia()
    return True
