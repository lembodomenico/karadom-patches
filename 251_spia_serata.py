# 251 - spia serata
_VER = 1


def _spenta():
    try:
        from moduli.database import Database
        return str(Database.get_config('patch_251', '1')) == '0'
    except Exception:
        return False


FERMO = 1.0
PASSO_MS = 50
RUMORE_WIN = {10016, 10010, 7040, 7045, 16, 1014, 6062, 10154}


def _p(msg):
    try:
        print('[SPIA-SERATA] ' + msg)
    except Exception:
        pass


def _w():
    import ctypes
    from ctypes import wintypes
    u = ctypes.WinDLL('user32', use_last_error=True)
    k = ctypes.WinDLL('kernel32', use_last_error=True)
    return ctypes, wintypes, u, k


def _titolo(hwnd):
    if not hwnd:
        return ''
    ctypes, wintypes, u, k = _w()
    b = ctypes.create_unicode_buffer(256)
    u.GetWindowTextW(wintypes.HWND(hwnd), b, 256)
    c = ctypes.create_unicode_buffer(128)
    u.GetClassNameW(wintypes.HWND(hwnd), c, 128)
    return '"%s" (%s)' % (b.value[:80], c.value)


def _exe_di(hwnd):
    if not hwnd:
        return ''
    ctypes, wintypes, u, k = _w()
    pid = wintypes.DWORD()
    u.GetWindowThreadProcessId(wintypes.HWND(hwnd), ctypes.byref(pid))
    k.OpenProcess.restype = wintypes.HANDLE
    h = k.OpenProcess(0x1000, False, pid.value)
    nome = 'pid %d' % pid.value
    if h:
        b = ctypes.create_unicode_buffer(400)
        n = wintypes.DWORD(400)
        if k.QueryFullProcessImageNameW(wintypes.HANDLE(h), 0, b, ctypes.byref(n)):
            import os
            nome = os.path.basename(b.value)
        k.CloseHandle(wintypes.HANDLE(h))
    return nome


def _primo_piano():
    ctypes, wintypes, u, k = _w()
    u.GetForegroundWindow.restype = wintypes.HWND
    h = u.GetForegroundWindow()
    return '%s %s' % (_exe_di(h), _titolo(h))


def _gui_thread(tid):
    """Cosa sta facendo Windows con le finestre del thread di KaraDom (trascinamento, menu, mouse catturato)."""
    ctypes, wintypes, u, k = _w()

    class GTI(ctypes.Structure):
        _fields_ = [('cbSize', wintypes.DWORD), ('flags', wintypes.DWORD), ('hwndActive', wintypes.HWND),
                    ('hwndFocus', wintypes.HWND), ('hwndCapture', wintypes.HWND), ('hwndMenuOwner', wintypes.HWND),
                    ('hwndMoveSize', wintypes.HWND), ('hwndCaret', wintypes.HWND), ('rcCaret', wintypes.RECT)]
    g = GTI()
    g.cbSize = ctypes.sizeof(GTI)
    if not u.GetGUIThreadInfo(wintypes.DWORD(tid), ctypes.byref(g)):
        return 'stato finestre ?'
    pezzi = []
    if g.flags & 0x2:
        pezzi.append('FINESTRA TRASCINATA/RIDIMENSIONATA %s' % _titolo(g.hwndMoveSize))
    if g.flags & 0x4:
        pezzi.append('MENU APERTO %s' % _titolo(g.hwndMenuOwner))
    if g.flags & 0x10:
        pezzi.append('menu a tendina aperto')
    if g.flags & 0x8:
        pezzi.append('menu di sistema aperto')
    if g.hwndCapture:
        pezzi.append('mouse catturato da %s' % _titolo(g.hwndCapture))
    if g.hwndActive:
        pezzi.append('attiva %s' % _titolo(g.hwndActive))
    return ', '.join(pezzi) or 'nessuna finestra speciale'


def _mouse():
    ctypes, wintypes, u, k = _w()
    pt = wintypes.POINT()
    u.GetCursorPos(ctypes.byref(pt))
    tasti = [n for v, n in ((0x01, 'sinistro'), (0x02, 'destro'), (0x04, 'centrale')) if u.GetAsyncKeyState(v) & 0x8000]
    return 'mouse %d,%d%s' % (pt.x, pt.y, (' tasto %s PREMUTO' % '+'.join(tasti)) if tasti else '')


def _monitor():
    ctypes, wintypes, u, k = _w()
    elenco = []
    CB = ctypes.WINFUNCTYPE(ctypes.c_int, wintypes.HMONITOR, wintypes.HDC, ctypes.POINTER(wintypes.RECT), wintypes.LPARAM)

    def cb(h, dc, r, l):
        x = r.contents
        elenco.append('%dx%d@%d,%d' % (x.right - x.left, x.bottom - x.top, x.left, x.top))
        return 1
    u.EnumDisplayMonitors(None, None, CB(cb), 0)
    return elenco


def _dispositivi():
    """Uscite/ingressi audio e porte MIDI (mixer USB, expander, schede): nomi come li vede Windows."""
    ctypes, wintypes, u, k = _w()
    w = ctypes.WinDLL('winmm')

    def nomi(n_fun, caps_fun, dim, off):
        r = []
        try:
            for i in range(n_fun()):
                b = ctypes.create_string_buffer(dim)
                if caps_fun(i, b, dim) == 0:
                    r.append(ctypes.wstring_at(ctypes.addressof(b) + off))
        except Exception:
            pass
        return r
    return {'uscite audio': nomi(w.waveOutGetNumDevs, w.waveOutGetDevCapsW, 84, 8),
            'ingressi audio': nomi(w.waveInGetNumDevs, w.waveInGetDevCapsW, 80, 8),
            'MIDI uscita': nomi(w.midiOutGetNumDevs, w.midiOutGetDevCapsW, 84, 8),
            'MIDI ingresso': nomi(w.midiInGetNumDevs, w.midiInGetDevCapsW, 76, 8)}


def _dischi():
    ctypes, wintypes, u, k = _w()
    m = k.GetLogicalDrives()
    return [chr(65 + i) + ':' for i in range(26) if m & (1 << i)]


def _risorse():
    ctypes, wintypes, u, k = _w()
    k.GetCurrentProcess.restype = wintypes.HANDLE
    hp = k.GetCurrentProcess()

    class PMC(ctypes.Structure):
        _fields_ = [('cb', wintypes.DWORD), ('PageFaultCount', wintypes.DWORD), ('PeakWorkingSetSize', ctypes.c_size_t),
                    ('WorkingSetSize', ctypes.c_size_t), ('a', ctypes.c_size_t), ('b', ctypes.c_size_t),
                    ('c', ctypes.c_size_t), ('d', ctypes.c_size_t), ('PagefileUsage', ctypes.c_size_t),
                    ('PeakPagefileUsage', ctypes.c_size_t)]
    m = PMC()
    m.cb = ctypes.sizeof(PMC)
    hp = wintypes.HANDLE(hp)
    ctypes.WinDLL('psapi').GetProcessMemoryInfo(hp, ctypes.byref(m), m.cb)
    u.GetGuiResources.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    gdi = u.GetGuiResources(hp, 0)
    user = u.GetGuiResources(hp, 1)
    n = wintypes.DWORD()
    k.GetProcessHandleCount(hp, ctypes.byref(n))

    class MS(ctypes.Structure):
        _fields_ = [('dwLength', wintypes.DWORD), ('dwMemoryLoad', wintypes.DWORD), ('t', ctypes.c_ulonglong),
                    ('avail', ctypes.c_ulonglong), ('a', ctypes.c_ulonglong), ('b', ctypes.c_ulonglong),
                    ('c', ctypes.c_ulonglong), ('d', ctypes.c_ulonglong), ('e', ctypes.c_ulonglong)]
    ms = MS()
    ms.dwLength = ctypes.sizeof(MS)
    k.GlobalMemoryStatusEx(ctypes.byref(ms))
    import shutil
    try:
        lib = shutil.disk_usage('C:\\').free / 1e9
    except Exception:
        lib = -1
    return {'ram_mb': m.WorkingSetSize / 1e6, 'gdi': gdi, 'user': user, 'handle': n.value,
            'ram_pc': ms.dwMemoryLoad, 'disco_gb': lib}


def _alimentazione():
    ctypes, wintypes, u, k = _w()

    class SPS(ctypes.Structure):
        _fields_ = [('ac', ctypes.c_byte), ('flag', ctypes.c_byte), ('perc', ctypes.c_byte), ('s', ctypes.c_byte),
                    ('a', wintypes.DWORD), ('b', wintypes.DWORD)]
    s = SPS()
    if not k.GetSystemPowerStatus(ctypes.byref(s)):
        return '?'
    ac = {0: 'a batteria', 1: 'alla corrente'}.get(s.ac, '?')
    return ac + ('' if s.perc in (-1, 255) or s.perc < 0 else ' %d%%' % s.perc)


def _rete():
    import socket, time
    t = time.time()
    try:
        with socket.create_connection(('94.72.100.151', 443), timeout=4):
            pass
        return True, time.time() - t
    except Exception:
        return False, time.time() - t


def _eventi_windows(visti):
    import subprocess
    righe = []
    for log in ('System', 'Application'):
        try:
            p = subprocess.run(['wevtutil', 'qe', log, '/q:*[System[(Level=1 or Level=2 or Level=3) and '
                                'TimeCreated[timediff(@SystemTime) <= 130000]]]', '/f:text', '/c:30', '/rd:true'],
                               capture_output=True, timeout=20, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
            testo = p.stdout.decode('cp850', 'replace')
        except Exception:
            continue
        for blocco in testo.split('Event[')[1:]:
            d = {}
            descr = ''
            for r in blocco.splitlines():
                r = r.strip()
                if ':' in r and not descr:
                    a, _, b = r.partition(':')
                    d[a.strip().lower()] = b.strip()
                if r.lower().startswith(('description:', 'descrizione:')):
                    descr = ' '
                elif descr:
                    descr += r + ' '
            chiave = (log, d.get('event id') or d.get('id evento'), d.get('date') or d.get('data'))
            try:
                eid = int(chiave[1] or 0)
            except ValueError:
                eid = 0
            if chiave in visti or eid in RUMORE_WIN:
                continue
            visti.add(chiave)
            righe.append('%s %s id %s %s: %s' % (log, chiave[2], chiave[1], d.get('source') or d.get('origine') or '',
                                                 descr.strip()[:300]))
    return righe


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
    # [30-11-2026] patch solo per i PC del titolare (licenza Domenico Lembo)
    try:
        from moduli.licensing import load_license
        d = load_license() or {}
        return (str(d.get('nome', '')).strip().lower(),
                str(d.get('cognome', '')).strip().lower()) == ('domenico', 'lembo')
    except Exception:
        return False


def apply():
    if not _titolare():
        return False
    if _spenta():
        return False
    import threading
    vecchia = getattr(threading, '_spia_serata_251', None)
    if vecchia is not None and getattr(vecchia, 'ver', None) == _VER:
        return True
    if vecchia is not None:
        try:
            vecchia.set()
        except Exception:
            pass
    import os, sys, time, traceback, tkinter
    stop = threading.Event()
    stop.ver = _VER
    threading._spia_serata_251 = stop
    stato = {'battito': time.time(), 'root': None, 'hwnd': 0, 'errori': 0, 'fermi': 0, 'ultimi_err': {}}

    def _batti(root):
        stato['battito'] = time.time()
        if not stop.is_set():
            try:
                root.after(PASSO_MS, _batti, root)
            except Exception:
                pass

    vera = tkinter.Tk.mainloop

    def mainloop(self, n=0, _v=vera):
        if stato['root'] is None:
            stato['root'] = self
            try:
                ctypes, wintypes, u, k = _w()
                u.GetAncestor.restype = wintypes.HWND
                stato['hwnd'] = u.GetAncestor(wintypes.HWND(self.winfo_id()), 2) or 0
            except Exception:
                pass
            try:
                self.after(PASSO_MS, _batti, self)
            except Exception:
                pass
        return _v(self, n)

    tkinter.Tk.mainloop = mainloop

    def errore(dove, tipo, val, tb):
        try:
            testo = ''.join(traceback.format_exception(tipo, val, tb))
            chiave = (dove, str(tipo), str(val)[:200])
            ora = time.time()
            if ora - stato['ultimi_err'].get(chiave, 0) < 60:
                return
            stato['ultimi_err'][chiave] = ora
            stato['errori'] += 1
            righe = [r.strip() for r in testo.strip().splitlines() if r.strip()]
            _p('ERRORE in %s: %s | %s' % (dove, righe[-1][:300] if righe else '?', ' | '.join(righe[-12:-1])[-1500:]))
        except Exception:
            pass

    v_exc = sys.excepthook

    def excepthook(t, v, tb):
        errore('programma', t, v, tb)
        return v_exc(t, v, tb)
    sys.excepthook = excepthook

    v_th = threading.excepthook

    def th_hook(a):
        errore('thread %s' % (a.thread.name if a.thread else '?'), a.exc_type, a.exc_value, a.exc_traceback)
        return v_th(a)
    threading.excepthook = th_hook

    v_tk = tkinter.Tk.report_callback_exception

    def report(self, t, v, tb, _v=v_tk):
        errore('finestra (clic/timer)', t, v, tb)
        return _v(self, t, v, tb)
    tkinter.Tk.report_callback_exception = report

    def _pila(tid):
        fr = sys._current_frames().get(tid)
        st = traceback.extract_stack(fr) if fr is not None else []
        return ' > '.join('%s:%d %s' % (os.path.basename(x.filename), x.lineno, x.name)
                          for x in st if not x.filename.endswith(('threading.py', 'selectors.py')))[-1200:]

    def _cpu():
        ctypes, wintypes, u, k = _w()

        class FT(ctypes.Structure):
            _fields_ = [('lo', wintypes.DWORD), ('hi', wintypes.DWORD)]
        k.GetCurrentProcess.restype = wintypes.HANDLE
        c, e, kk, us = FT(), FT(), FT(), FT()
        k.GetProcessTimes(wintypes.HANDLE(k.GetCurrentProcess()), ctypes.byref(c), ctypes.byref(e), ctypes.byref(kk), ctypes.byref(us))
        return ((kk.hi << 32 | kk.lo) + (us.hi << 32 | us.lo)) / 1e7

    def _appesa():
        try:
            ctypes, wintypes, u, k = _w()
            return bool(stato['hwnd']) and bool(u.IsHungAppWindow(wintypes.HWND(stato['hwnd'])))
        except Exception:
            return False

    def guardia_fermi():
        main = threading.main_thread()
        tid_py, tid_nat = main.ident, getattr(main, 'native_id', 0)
        in_fermo, inizio, prossimo, cpu0 = False, 0.0, 0.0, 0.0
        while not stop.wait(0.1):
            try:
                if stato['root'] is None:
                    continue
                ora = time.time()
                ritardo = ora - stato['battito'] - PASSO_MS / 1000.0
                if ritardo > FERMO and not in_fermo:
                    in_fermo, inizio, prossimo, cpu0 = True, stato['battito'], ora + 5, _cpu()
                    _p('FERMO iniziato (finestra di KaraDom ferma da %.1fs) | Windows: %s | %s | in primo piano: %s | '
                       'KaraDom stava facendo: %s' % (ritardo, _gui_thread(tid_nat), _mouse(), _primo_piano(), _pila(tid_py) or 'aspettava Windows (niente codice)'))
                elif in_fermo and ritardo > FERMO and ora >= prossimo:
                    prossimo = ora + 5
                    _p('ANCORA FERMO da %.0fs%s | Windows: %s | %s | in primo piano: %s | CPU KaraDom %.0f%% | stava facendo: %s'
                       % (ora - inizio, ' (Windows: NON RISPONDE)' if _appesa() else '', _gui_thread(tid_nat), _mouse(),
                          _primo_piano(), 100 * (_cpu() - cpu0) / max(0.1, ora - inizio), _pila(tid_py) or 'aspettava Windows'))
                elif in_fermo and ritardo <= FERMO:
                    in_fermo = False
                    stato['fermi'] += 1
                    d = ora - inizio
                    _p('FERMO finito dopo %.1fs | CPU KaraDom nel fermo %.0f%% | %s | in primo piano: %s'
                       % (d, 100 * (_cpu() - cpu0) / max(0.1, d), _mouse(), _primo_piano()))
            except Exception:
                pass

    def guardia_mondo():
        prec = {}
        visti = set()
        t = {'disp': 0, 'mon': 0, 'fin': 0, 'rete': 0, 'win': 0, 'ris': 0, 'riep': time.time()}
        orologio = (time.time(), time.monotonic())
        rete_ok = None
        try:
            _eventi_windows(visti)
        except Exception:
            pass

        def cambia(nome, valore, testo):
            vecchio = prec.get(nome)
            prec[nome] = valore
            if vecchio is not None and vecchio != valore:
                _p(testo(vecchio, valore))
            return vecchio

        while not stop.wait(1.0):
            ora = time.time()
            try:
                salto = (ora - orologio[0]) - (time.monotonic() - orologio[1])
                if abs(salto) > 30:
                    _p('OROLOGIO: salto di %+.0fs (PC sospeso/ripreso o ora cambiata)' % salto)
                orologio = (ora, time.monotonic())
                if ora - t['disp'] >= 3:
                    t['disp'] = ora
                    for tipo, nomi in _dispositivi().items():
                        cambia(tipo, nomi, lambda a, b, tipo=tipo: 'DISPOSITIVI %s: %s%s' % (
                            tipo, ('STACCATO ' + ', '.join(x for x in a if x not in b)) if [x for x in a if x not in b] else '',
                            (' ATTACCATO ' + ', '.join(x for x in b if x not in a)) if [x for x in b if x not in a] else ''))
                    cambia('dischi', _dischi(), lambda a, b: 'DISCHI/CHIAVETTE: prima %s ora %s' % (' '.join(a), ' '.join(b)))
                    cambia('corrente', _alimentazione(), lambda a, b: 'ALIMENTAZIONE: %s -> %s' % (a, b))
                if ora - t['mon'] >= 3:
                    t['mon'] = ora
                    cambia('monitor', _monitor(), lambda a, b: 'MONITOR cambiati: prima %s, ora %s' % (', '.join(a), ', '.join(b)))
                if ora - t['fin'] >= 2 and stato['hwnd']:
                    t['fin'] = ora
                    ctypes, wintypes, u, k = _w()
                    h = wintypes.HWND(stato['hwnd'])
                    st = 'ridotta a icona' if u.IsIconic(h) else 'a tutto schermo' if u.IsZoomed(h) else 'normale'
                    cambia('finestra', st, lambda a, b: 'FINESTRA KaraDom: %s -> %s' % (a, b))
                    cambia('appesa', _appesa(), lambda a, b: 'WINDOWS dice che KaraDom %s' % ('NON RISPONDE' if b else 'risponde di nuovo'))
                    fg = _primo_piano()
                    cambia('primo', fg.split(' ')[0], lambda a, b, fg=fg: 'IN PRIMO PIANO: %s (prima %s)' % (fg, a))
                if ora - t['rete'] >= 30:
                    t['rete'] = ora
                    ok, dt = _rete()
                    if rete_ok is not None and ok != rete_ok:
                        _p('RETE: %s' % ('TORNATA' if ok else 'CADUTA (server karadom non raggiungibile)'))
                    elif ok and dt > 1.5:
                        _p('RETE lenta: %.1fs per collegarsi al server' % dt)
                    rete_ok = ok
                if ora - t['win'] >= 60:
                    t['win'] = ora
                    for r in _eventi_windows(visti):
                        _p('WINDOWS ' + r)
                if ora - t['ris'] >= 60:
                    t['ris'] = ora
                    r = _risorse()
                    v = prec.get('_ris')
                    if v is None or r['gdi'] > 6000 or r['user'] > 6000 or r['ram_pc'] >= 90 or r['disco_gb'] < 5 \
                            or abs(r['ram_mb'] - v['ram_mb']) > max(150, v['ram_mb'] * 0.2) or abs(r['gdi'] - v['gdi']) > 800:
                        _p('RISORSE: KaraDom RAM %.0f MB, GDI %d, USER %d, handle %d | PC RAM usata %d%%, disco C libero %.0f GB%s'
                           % (r['ram_mb'], r['gdi'], r['user'], r['handle'], r['ram_pc'], r['disco_gb'],
                              ' | ATTENZIONE: vicino al limite di Windows (10000)' if max(r['gdi'], r['user']) > 6000 else ''))
                        prec['_ris'] = r
                if ora - t['riep'] >= 600:
                    t['riep'] = ora
                    _p('riepilogo 10 min: fermi %d, errori %d, rete %s' % (stato['fermi'], stato['errori'],
                                                                          'ok' if rete_ok else 'giu' if rete_ok is False else '?'))
                    stato['fermi'] = stato['errori'] = 0
            except Exception as e:
                if ora - t.get('err', 0) > 300:
                    t['err'] = ora
                    _p('spia: %s' % e)

    threading.Thread(target=guardia_fermi, name='spia_serata_251_fermi', daemon=True).start()
    threading.Thread(target=guardia_mondo, name='spia_serata_251', daemon=True).start()
    try:
        d = _dispositivi()
        _p('accesa | monitor %s | %s | %s' % (', '.join(_monitor()), ' | '.join('%s: %s' % (a, ', '.join(b) or '-') for a, b in d.items()),
                                             _alimentazione()))
    except Exception as e:
        _p('accesa (%s)' % e)
    return True


def revert():
    import threading
    s = getattr(threading, '_spia_serata_251', None)
    if s is not None:
        s.set()


try:
    apply()
except Exception as _e:
    print('patch 251: %s' % _e)
