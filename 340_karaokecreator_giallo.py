# 340 - Extra: KaraokeCreator e Separazione Stem in giallo

_VER = 2
A_CALDO = True
_VOCE = 'KaraokeCreator'
_GIALLO = '#FFD21F'
_INDIRIZZO = 'https://karaokecreator.karadom.it/'
_VOCE_STEM = 'Separazione Stem'
_INDIRIZZO_STEM = 'https://stem.karadom.it/'


def _chi_si():
    import os
    if (os.environ.get('COMPUTERNAME', '') or '').upper() == 'LAPTOP-G5440392':
        return True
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
        return str(Database.get_config('patch_340', '1')).strip() in ('0', 'no', 'off')
    except Exception:
        return False


def _apri(indirizzo=None):
    try:
        import webbrowser
        webbrowser.open(indirizzo or _INDIRIZZO)
    except Exception as e:
        print('[340] %s' % e)


def _apri_stem():
    _apri(_INDIRIZZO_STEM)


def _nomi(voce):
    n = {voce}
    try:
        from moduli.i18n import _ as tr
        n.add(str(tr(voce)))
    except Exception:
        pass
    return n


def _tradotta(voce):
    try:
        from moduli.i18n import _ as tr
        return str(tr(voce))
    except Exception:
        return voce


def _sistema(menu):
    try:
        if getattr(menu, '_v340', None) == _VER:
            return
        ultimo = menu.index('end')
        if ultimo is None:
            return
        nomi, stem = _nomi(_VOCE), _nomi(_VOCE_STEM)
        dove, gia = None, None
        for i in range(ultimo + 1):
            if menu.type(i) != 'command':
                continue
            t = str(menu.entrycget(i, 'label'))
            if t in nomi:
                dove = i
            elif t in stem:
                gia = i
        if dove is None:
            return
        menu.entryconfig(dove, foreground=_GIALLO, activeforeground=_GIALLO, command=_apri)
        if gia is None:
            menu.insert_command(dove + 1, label=_tradotta(_VOCE_STEM), command=_apri_stem,
                                foreground=_GIALLO, activeforeground=_GIALLO)
        else:
            menu.entryconfig(gia, foreground=_GIALLO, activeforeground=_GIALLO, command=_apri_stem)
        menu._v340 = _VER
    except Exception as e:
        print('[340] %s' % e)


def apply():
    if _spenta() or not _versione_5312():
        return False
    import tkinter as tk
    M = tk.Menu
    if getattr(M, '_ver340', None) == _VER:
        return True
    if '_o340_popup' not in M.__dict__:
        M._o340_popup = M.tk_popup

    def tk_popup(self, x, y, entry=''):
        if getattr(M, '_ver340', None) is not None:
            _sistema(self)
        return M._o340_popup(self, x, y, entry)

    tk_popup._p340 = True
    if getattr(M.tk_popup, '_p340', False) or not getattr(M, '_g340', False):
        M.tk_popup = tk_popup
        M._g340 = True
    mio = globals()
    for vecchio in list(vars(M).values()) + [M.tk_popup]:
        try:
            g = getattr(vecchio, '__globals__', None)
            if getattr(vecchio, '_p340', False) and g is not None and g is not mio:
                g.update(dict((k, v) for k, v in mio.items() if not k.startswith('__')))
        except Exception as e:
            print('[340] %s' % e)
    M._ver340 = _VER
    print('[340] KaraokeCreator e Separazione Stem in giallo (v%d)' % _VER)
    return True
