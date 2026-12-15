# 371 - testo

_VER = 1
A_CALDO = True

import sys
import time

_FONT = {}
_LARG = {}
_CONTA = {'n': 0, 's': 0.0}


def _spenta():
    try:
        from moduli.database import Database
        return str(Database.get_config('patch_371', '1')).strip() in ('0', 'no', 'off')
    except Exception:
        return False


def _soncini():
    try:
        import os
        if os.environ.get('COMPUTERNAME', '').upper() == 'LAPTOP-G5440392':
            return True
        from moduli.licensing import load_license
        return '5B75-42E5-BAE6-CA6B' in ' '.join(str(v) for v in (load_license() or {}).values()).upper()
    except Exception:
        return False


def _scala(w):
    try:
        return round(float(w.tk.call('tk', 'scaling')), 4)
    except Exception:
        return 0


def _misura(fam, size, scala, testo):
    k = (fam, size, scala, testo)
    v = _LARG.get(k)
    if v is None:
        import tkinter.font as tkFont
        t = time.perf_counter()
        f = _FONT.get(k[:3])
        if f is None:
            f = _FONT[k[:3]] = tkFont.Font(family=fam, size=size, weight='bold')
        v = f.measure(testo)
        if len(_LARG) > 20000:
            _LARG.clear()
        _LARG[k] = v
        _CONTA['n'] += 1
        _CONTA['s'] += time.perf_counter() - t
    return v


def _righe(result):
    lines = []
    cur = ''
    sp = []
    for i, (syl, _) in enumerate(result):
        if '\n' in syl:
            parts = syl.split('\n')
            lines.append((cur + parts[0], sp))
            cur = parts[-1]
            sp = [i] if cur.endswith(' ') else []
        else:
            cur += syl
            if syl.endswith(' '):
                sp.append(i)
    lines.append((cur, sp))
    return lines


def _larghezza(self):
    try:
        w = self.center_container.winfo_width()
        if w <= 1:
            self.center_container.update_idletasks()
            w = self.center_container.winfo_width()
    except Exception:
        w = 0
    if w <= 200:
        try:
            w = self.text_widget.winfo_screenwidth()
        except Exception:
            w = 0
    return w


def _a_capo(self, syllables):
    w = _larghezza(self)
    if w <= 200:
        return syllables
    maxw = w - (self.text_padx * 2) - 20
    fam, size, scala = self.font_family, self.font_size, _scala(self.text_widget)
    firma = tuple((s[0], s[1]) for s in syllables)
    chiave = (fam, size, scala, maxw)
    pronti = self.__dict__.setdefault('_pronti371', {})
    gia = pronti.get(chiave)
    if gia is not None and gia[0] == firma:
        return list(gia[1])
    n0, s0 = _CONTA['n'], _CONTA['s']
    result = [list(s) for s in firma]
    for _ in range(70 if maxw >= 200 else 30):
        fatto = False
        for testo, spazi in _righe(result):
            if not spazi or _misura(fam, size, scala, testo.rstrip()) <= maxw:
                continue
            at = spazi[len(spazi) // 2]
            old = result[at][0]
            s2 = old.rstrip(' ')
            if len(s2) < len(old):
                result[at][0] = s2 + '\n' + old[len(s2) + 1:]
                fatto = True
                break
        if not fatto:
            break
    out = [(r[0], r[1]) for r in result]
    if len(pronti) > 5:
        pronti.clear()
    pronti[chiave] = (firma, out)
    if _CONTA['n'] > n0:
        print('[371] %s: %d misure, %d ms, %s' % (getattr(self, 'monitor_type', '?'), _CONTA['n'] - n0,
                                                 (_CONTA['s'] - s0) * 1000, _corrente()))
    return list(out)


def _rewrap371(self, syllables):
    if not _spenta():
        try:
            return _a_capo(self, syllables)
        except Exception as e:
            print('[371] %s' % e)
    return type(self)._o371_rewrap(self, syllables)


def _riduci(self):
    w = self.center_container.winfo_width()
    t = self.text_widget
    for tag in getattr(self, '_shrink_tags', []):
        try:
            t.tag_remove(tag, '1.0', 'end')
            t.tag_delete(tag)
        except Exception:
            pass
    self._shrink_tags = []
    maxw = w - (self.text_padx * 2) - 20
    if w <= 200 or maxw < 200:
        return
    fam, base, scala = self.font_family, self.font_size, _scala(t)
    for n, riga in enumerate(t.get('1.0', 'end-1c').split('\n'), start=1):
        riga = riga.rstrip()
        if not riga or _misura(fam, base, scala, riga) <= maxw:
            continue
        size = base
        while size > 6:
            size -= 1
            if _misura(fam, size, scala, riga) <= maxw:
                break
        if size >= base:
            continue
        tag = '_shrink_%d' % n
        self._shrink_tags.append(tag)
        t.tag_configure(tag, font=(fam, size, 'bold'))
        t.tag_add(tag, '%d.0' % n, '%d.end' % n)
        t.tag_raise(tag, 'highlighted')
        t.tag_raise(tag, 'normal')


def _shrink371(self):
    if not _spenta():
        try:
            return _riduci(self)
        except Exception as e:
            print('[371] %s' % e)
    return type(self)._o371_shrink(self)


def _corrente():
    try:
        import ctypes

        class S(ctypes.Structure):
            _fields_ = [('ac', ctypes.c_ubyte), ('b', ctypes.c_ubyte), ('p', ctypes.c_ubyte), ('r', ctypes.c_ubyte),
                        ('t', ctypes.c_ulong), ('f', ctypes.c_ulong)]
        s = S()
        ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(s))
        return {0: 'batteria %d%%' % s.p, 1: 'corrente'}.get(s.ac, '?') + (', risparmio' if s.r == 1 else '')
    except Exception:
        return '?'


def _windows():
    import ctypes
    from ctypes import wintypes

    class P(ctypes.Structure):
        _fields_ = [('v', wintypes.ULONG), ('c', wintypes.ULONG), ('s', wintypes.ULONG)]
    k = ctypes.WinDLL('kernel32', use_last_error=True)
    k.GetCurrentProcess.restype = wintypes.HANDLE
    k.SetProcessInformation.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
    k.SetProcessInformation.restype = wintypes.BOOL
    k.SetPriorityClass.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    k.SetPriorityClass.restype = wintypes.BOOL
    h = k.GetCurrentProcess()
    build = sys.getwindowsversion().build
    p = P(1, 0x5 if build >= 22000 else 0x1, 0)
    a = bool(k.SetProcessInformation(h, 4, ctypes.byref(p), ctypes.sizeof(p)))
    b = bool(k.SetPriorityClass(h, 0x8000))
    c = ctypes.windll.winmm.timeBeginPeriod(1) == 0
    print('[371] Windows build %d: velocita %s, priorita %s, orologio %s, %s' % (
        build, 'ok' if a else 'no', 'ok' if b else 'no', 'ok' if c else 'no', _corrente()))


def apply():
    if _spenta() or not _soncini():
        return False
    try:
        from moduli.monitor import KaraokeMonitor as C
    except Exception as e:
        print('[371] %s' % e)
        return False
    if not hasattr(C, '_rewrap_syllables') or not hasattr(C, '_apply_line_shrink'):
        return False
    if C._rewrap_syllables.__name__ != '_rewrap371':
        C._o371_rewrap = C._rewrap_syllables
    if C._apply_line_shrink.__name__ != '_shrink371':
        C._o371_shrink = C._apply_line_shrink
    C._rewrap_syllables = _rewrap371
    C._apply_line_shrink = _shrink371
    try:
        _windows()
    except Exception as e:
        print('[371] %s' % e)
    print('[371] testo: attivo')
    return True


def revert():
    try:
        from moduli.monitor import KaraokeMonitor as C
        if hasattr(C, '_o371_rewrap'):
            C._rewrap_syllables = C._o371_rewrap
            C._apply_line_shrink = C._o371_shrink
    except Exception:
        pass
