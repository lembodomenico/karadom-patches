# 382 - pulizie senza blocco

A_CALDO = True
_VER = 1


def _spenta():
    try:
        from moduli.database import Database
        return str(Database.get_config('patch_382', '1')).strip() in ('0', 'no', 'off')
    except Exception:
        return False


def _versione_5312():
    for dove, come in (('moduli.versione', 'APP_VERSION'), ('moduli.ui', 'APP_VERSION'),
                       ('moduli.updater', 'CURRENT_VERSION')):
        try:
            v = str(getattr(__import__(dove, fromlist=[come]), come) or '')
            if v:
                return tuple(int(x) for x in v.split('.')[:3]) >= (5, 3, 12)
        except Exception:
            continue
    return False


def _butta(cosa, tk, nome, comandi=None):
    try:
        if cosa == 'variabile':
            if tk.getboolean(tk.call('info', 'exists', nome)):
                tk.globalunsetvar(nome)
            for c in comandi or ():
                tk.deletecommand(c)
        else:
            tk.call(cosa, 'delete', nome)
    except Exception:
        pass



def _titolare_1712():
    """PC del titolare e di Marco Corradini (licenza firmata)."""
    try:
        from moduli.licensing import load_license
        d = load_license() or {}
        return (str(d.get('nome', '')).strip().lower(), str(d.get('cognome', '')).strip().lower()) in (('domenico', 'lembo'), ('marco', 'corradini'))
    except Exception:
        return False


def apply():
    if not _titolare_1712():
        return False
    if _spenta() or not _versione_5312():
        return False
    import collections
    import threading
    import tkinter as tk
    import tkinter.font as tkf
    if getattr(tk, '_ver382', 0) == _VER:
        return True
    qui = threading.get_ident
    casa = threading.main_thread().ident
    fila = getattr(tk, '_fila382', None)
    if fila is None:
        fila = tk._fila382 = collections.deque()      # aggiungere non prende lucchetti

    def originale(K):
        if '_o382_del' not in K.__dict__:
            K._o382_del = K.__dict__['__del__']
        return K.__dict__['_o382_del']

    def variabile(K):
        o = originale(K)

        def __del__(self):
            if qui() == casa:
                return o(self)
            t, self._tk = getattr(self, '_tk', None), None
            if t is not None:
                fila.append(('variabile', t, self._name, self._tclCommands))
        K.__del__ = __del__

    def immagine(K):
        o = originale(K)

        def __del__(self):
            if qui() == casa:
                return o(self)
            n, self.name = getattr(self, 'name', None), None
            if n:
                fila.append(('image', self.tk, n))
        K.__del__ = __del__

    def foto(K):
        o = originale(K)
        campo = '_%s__photo' % K.__name__

        def __del__(self):
            if qui() == casa:
                return o(self)
            f = getattr(self, campo, None)
            n = getattr(f, 'name', None)
            if n:
                f.name = None
                fila.append(('image', f.tk, n))
        K.__del__ = __del__

    def carattere(K):
        o = originale(K)

        def __del__(self):
            if qui() == casa:
                return o(self)
            if getattr(self, 'delete_font', False):
                self.delete_font = False
                fila.append(('font', self._tk, self.name))
        K.__del__ = __del__

    fatti = []
    da_fare = [(variabile, tk.Variable), (immagine, tk.Image), (carattere, tkf.Font)]
    try:
        from PIL import ImageTk
        da_fare += [(foto, ImageTk.PhotoImage), (foto, ImageTk.BitmapImage)]
    except Exception:
        pass
    for f, K in da_fare:
        try:
            f(K)
            fatti.append(K.__name__)
        except Exception as e:
            print('[382] %s: %s' % (K, e))

    tk._giro382 = giro = object()

    def svuota():
        r = getattr(tk, '_default_root', None)
        if getattr(tk, '_giro382', None) is not giro or r is None:
            return
        n = 0
        while fila and n < 300:
            _butta(*fila.popleft())
            n += 1
        tk._buttati382 = getattr(tk, '_buttati382', 0) + n
        r.after(50 if fila else 500, svuota)

    def parti(prove=0):
        r = getattr(tk, '_default_root', None)
        if r is not None:
            r.after(500, svuota)
            return True
        return False
    if not parti():
        o_init = tk.Tk.__init__

        def __init__(self, *a, **k):
            o_init(self, *a, **k)
            tk.Tk.__init__ = o_init
            parti()
        tk.Tk.__init__ = __init__
    tk._ver382 = _VER
    print('[382] pulizie senza blocco (v%d): %s' % (_VER, ', '.join(fatti)))
    return True


def revert():
    return False


try:
    apply()
except Exception as _e:
    print('patch 382: %s' % _e)
