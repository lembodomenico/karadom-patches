# 354 - menu Strumenti ed Extra riordinati

import os

_VER = 3
A_CALDO = True

_INGLESE = {'Impostazioni': 'Settings', 'Registratori': 'Recorders', 'Convertitori': 'Converters',
            'Aggiornamenti': 'Updates'}
_GRUPPI = (
    ('Registratori', ('Registratore Audio', 'Registratore Schermo')),
    ('Convertitori', ('Convertitore Video/Audio', 'MIDI/KAR -> MP3', 'CDG -> SYLT', 'Converti Testo in Maiuscolo')),
)
_AGGIORNA = ('Controlla aggiornamenti...', 'Cerca aggiornamenti...', 'Forza aggiornamento patch', 'Patch applicate...', 'Aggiorna')
_DEBUG = 'Riavvia con debug'
_VIA = ('Diretta iocanto', 'Sottofondo')
_VIA_WINDOWS = ('Spegni PC', 'Riavvia PC')


def _chi_si():
    try:
        from moduli.licensing import load_license
        d = load_license() or {}
        return (str(d.get('nome', '')).strip().lower(),
                str(d.get('cognome', '')).strip().lower()) in (('domenico', 'lembo'), ('marco', 'corradini'))
    except Exception:
        return False


def _versione_5312():
    return _versione_vera() and _chi_si()


def _versione_vera():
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
        return str(Database.get_config('patch_354', '1')).strip() in ('0', 'no', 'off')
    except Exception:
        return False


def _lingua():
    try:
        import moduli.i18n as I
        return str(getattr(I, '_current_language', 'it') or 'it')
    except Exception:
        return 'it'


def _tr(t):
    if _lingua() == 'it':
        return t
    if t in _INGLESE:
        return _INGLESE[t]
    try:
        from moduli.i18n import translate
        return translate(t)
    except Exception:
        return t


def _nomi(t):
    return (t, _tr(t))


def _voci(menu):
    fine = menu.index('end')
    r = []
    for i in range(0 if fine is None else fine + 1):
        tipo = menu.type(i)
        r.append((i, tipo, '' if tipo in ('separator', 'tearoff') else str(menu.entrycget(i, 'label'))))
    return r


def _cerca(menu, nome):
    for i, tipo, testo in _voci(menu):
        if testo in _nomi(nome) and tipo == 'command':
            return i
    return None


def _leva(menu, i):
    # non menu.delete(): quella cancella anche il comando, che puo' servire al sottomenu
    menu.tk.call(menu._w, 'delete', i)


def _sottomenu(menu):
    import tkinter as tk
    s = tk.Menu(menu, tearoff=0)
    for k in ('font', 'bg', 'fg', 'activebackground', 'activeforeground', 'disabledforeground', 'bd', 'relief'):
        try:
            s.configure(**{k: menu.cget(k)})
        except Exception:
            pass
    return s


def _opzioni(menu, i):
    op = {}
    for k in ('label', 'command', 'state', 'accelerator', 'foreground'):
        v = str(menu.entrycget(i, k))
        if v:
            op[k] = v
    return op


def _raggruppa(menu, nome, quali):
    posti = [(i, q) for i, q in ((_cerca(menu, q), q) for q in quali) if i is not None]
    if len(posti) < 2:
        return
    s = _sottomenu(menu)
    for i, _q in posti:
        s.tk.call((s._w, 'add', 'command') + s._options(_opzioni(menu, i)))
    dove = min(i for i, _q in posti)
    for i, _q in sorted(posti, reverse=True):
        _leva(menu, i)
    menu.insert_cascade(dove, label=_tr(nome), menu=s)


def _separatori(menu):
    prima = True
    i = 0
    while True:
        fine = menu.index('end')
        if fine is None or i > fine:
            break
        sep = menu.type(i) == 'separator'
        if sep and (prima or i == fine):
            _leva(menu, i)
            if i:
                i -= 1
                prima = menu.type(i) == 'separator' and i == 0
            continue
        prima = sep
        i += 1


def _strumenti(menu):
    return _cerca(menu, 'Riavvia KaraDom') is not None and \
        (_cerca(menu, 'Impostazioni') is not None or _cerca(menu, 'Opzioni') is not None)


def _extra(menu):
    return _cerca(menu, 'Tasti Rapidi') is not None and _cerca(menu, 'Lista Brani Eseguiti') is not None


def _debug(menu):
    """Riavvia con debug passa da Extra a Strumenti, sotto Riavvia KaraDom."""
    tutti = [m for m in menu.master.winfo_children() if m.winfo_class() == 'Menu']
    s = next((m for m in tutti if _strumenti(m)), None)
    e = next((m for m in tutti if _extra(m)), None)
    i = _cerca(e, _DEBUG) if e is not None else None
    if s is None or i is None:
        return
    if _cerca(s, _DEBUG) is None:
        s.tk.call((s._w, 'insert', _cerca(s, 'Riavvia KaraDom') + 1, 'command') + s._options(_opzioni(e, i)))
    _leva(e, i)


def _sistema(menu):
    """Si ripassa a ogni apertura: se e' gia' a posto non cambia niente."""
    if _strumenti(menu) or _extra(menu):
        _debug(menu)
    if _extra(menu):
        _raggruppa(menu, 'Aggiornamenti', _AGGIORNA)
        _separatori(menu)
        return
    i = _cerca(menu, 'Opzioni')
    if i is not None:
        menu.entryconfigure(i, label=_tr('Impostazioni'))
    if _cerca(menu, 'Riavvia KaraDom') is None or _cerca(menu, 'Impostazioni') is None:
        return
    for nome in _VIA + (_VIA_WINDOWS if os.name == 'nt' else ()):
        i = _cerca(menu, nome)
        if i is not None:
            _leva(menu, i)
    for nome, quali in _GRUPPI:
        _raggruppa(menu, nome, quali)
    _separatori(menu)


def _titolo():
    """La finestra che si apre porta lo stesso nome della voce."""
    import moduli.opzioni as O
    C = O.OpzioniWindow
    f = C.__init__
    if getattr(f, '_p354', None) == _VER:
        return
    vera = getattr(f, '_p354_vera', f)

    def __init__(self, *a, **k):
        r = vera(self, *a, **k)
        try:
            self.window.title(_tr('Impostazioni'))
        except Exception:
            pass
        return r
    __init__._p354, __init__._p354_vera = _VER, vera
    C.__init__ = __init__


def apply():
    if _spenta() or not _versione_5312():
        return False
    import tkinter as tk
    M = tk.Menu
    if getattr(M, '_ver354', None) == _VER:
        return True
    f = M.tk_popup
    vera = M.__dict__.get('_o354_popup') if getattr(f, '_p354', False) else f
    # resta fra gli attributi della classe: la 338 lo ritrova quando si aggiorna
    M._o354_popup = vera

    def tk_popup(self, x, y, entry=''):
        try:
            _sistema(self)
        except Exception as e:
            print('[354] menu: %s' % e)
        return M._o354_popup(self, x, y, entry)
    tk_popup._p354 = True
    M.tk_popup = tk_popup
    try:
        _titolo()
    except Exception as e:
        print('[354] titolo: %s' % e)
    M._ver354 = _VER
    print('[354] menu Strumenti riordinato (v%d)' % _VER)
    return True
