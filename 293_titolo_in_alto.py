# 293 - Titolo del brano in alto al centro, sulla riga dei menu e del nome utente

_VER = 1
A_CALDO = True

# [03-12-2026] Utente: "voglio che il titolo del brano non sia a lato della barra ma in alto al centro sulla stessa riga
# dei menu e del nome utente". Il codice e' quello di moduli/titolo_in_alto.py del sorgente (CODICE qui sotto).
# Spegnibile: patch_293=0.

import sys
import types

CODICE = '# -*- coding: utf-8 -*-\n# [03-12-2026] Utente: "il titolo del brano non sia a lato della barra ma in alto al centro sulla stessa riga dei menu\n# e del nome utente". Il titolo (monitor.filename_label) passa nella riga dei menu (Strumenti/Extra/About ... User),\n# centrato. Se e\' piu\' lungo dello spazio fra i menu e il nome utente si accorcia con "…". Quando la riga dei menu\n# non si vede (monitor a tutto schermo col doppio clic) il titolo torna al suo posto nella barra di sotto.\nimport tkinter as tk\nimport tkinter.font as tkfont\n\n\ndef _fondo():\n    try:\n        from moduli.theme import Theme\n        bg = Theme.get().menu_bg\n        if isinstance(bg, str) and bg:\n            return bg\n    except Exception:\n        pass\n    return \'#060c1c\'\n\n\ndef _font():\n    try:\n        from moduli.ui_scale import F\n        return F(\'Arial\', 14, \'bold\')\n    except Exception:\n        return (\'Arial\', 14, \'bold\')\n\n\ndef _margine():\n    try:\n        from moduli.ui_scale import S\n        return S(20)\n    except Exception:\n        return 20\n\n\nclass _Titolo(tk.Label):\n    """Etichetta del titolo nella riga dei menu: tiene il testo intero e mostra quello che ci sta."""\n\n    def configure(self, cnf=None, **kw):\n        if cnf and \'text\' in cnf:\n            kw[\'text\'] = cnf.pop(\'text\')\n        if \'text\' in kw:\n            self._pieno = str(kw[\'text\'])\n            kw[\'text\'] = self._adatta(self._pieno)\n            try:\n                self._vecchia.configure(text=self._pieno)     # la barra di sotto resta allineata\n            except Exception:\n                pass\n        return tk.Label.configure(self, cnf, **kw)\n\n    config = configure\n\n    def _spazio(self):\n        b = self.master\n        W = b.winfo_width()\n        if W < 50:\n            return 0\n        sx, dx = 0, W\n        tela = getattr(b, \'_canvas\', None)\n        for c in b.winfo_children():\n            if c is self or c is tela:\n                continue\n            try:\n                if not c.winfo_ismapped():\n                    continue\n                x, w = c.winfo_x(), c.winfo_width()\n            except Exception:\n                continue\n            if w >= W * 0.9:\n                continue\n            if x + w / 2.0 < W / 2.0:\n                sx = max(sx, x + w)\n            else:\n                dx = min(dx, x)\n        meta = min(W / 2.0 - sx, dx - W / 2.0) - _margine()\n        return max(0, int(2 * meta))\n\n    def _adatta(self, t):\n        if not t:\n            return t\n        lw = self._spazio()\n        if lw <= 0:\n            return t\n        f = tkfont.Font(root=self, font=self.cget(\'font\'))\n        if f.measure(t) <= lw:\n            return t\n        while t and f.measure(t + \'…\') > lw:\n            t = t[:-1]\n        return (t.rstrip() + \'…\') if t else \'\'\n\n    def rifai(self, *_):\n        try:\n            tk.Label.configure(self, text=self._adatta(getattr(self, \'_pieno\', \'\')))\n        except Exception:\n            pass\n\n\ndef metti(system):\n    """Sposta il titolo del brano nella riga dei menu. True se fatto (o gia\' fatto)."""\n    mon = getattr(system, \'monitor\', None)\n    barra = getattr(system, \'_menubar_frame\', None)\n    if mon is None or barra is None:\n        return False\n    if isinstance(getattr(mon, \'filename_label\', None), _Titolo) or getattr(mon, \'_titolo_in_alto\', False):\n        return True\n    vecchia = mon.filename_label\n    contenitore = vecchia.master\n    try:\n        info = contenitore.pack_info()\n    except Exception:\n        info = None\n    t = _Titolo(barra, text=\'\', bg=_fondo(), fg=\'white\', font=_font(), bd=0, padx=0, pady=0)\n    t._vecchia = vecchia\n    t._pieno = \'\'\n    t.place(relx=0.5, rely=0.5, anchor=\'center\')\n\n    def _riga_visibile(_e=None):\n        # riga dei menu a video: titolo in alto, barra di sotto senza titolo; se no al contrario\n        try:\n            if barra.winfo_ismapped():\n                contenitore.pack_forget()\n            elif info is not None and not contenitore.winfo_ismapped():\n                contenitore.pack(info)\n        except Exception:\n            pass\n\n    barra.bind(\'<Configure>\', lambda e: (t.rifai(), _riga_visibile()), add=\'+\')\n    barra.bind(\'<Map>\', _riga_visibile, add=\'+\')\n    barra.bind(\'<Unmap>\', _riga_visibile, add=\'+\')\n    mon.filename_label = t\n    mon._titolo_in_alto = True\n    t.configure(text=vecchia.cget(\'text\'))\n    _riga_visibile()\n    return True\n'


def _spenta():
    try:
        from moduli.database import Database
        return str(Database.get_config('patch_293', '1')).strip() in ('0', 'no', 'off')
    except Exception:
        return False


def _modulo():
    m = sys.modules.get('moduli.titolo_in_alto')
    if m is not None and hasattr(m, 'metti'):
        return m
    m = types.ModuleType('moduli.titolo_in_alto')
    m.__file__ = 'patch293_titolo_in_alto'
    exec(compile(CODICE, 'patch293_titolo_in_alto', 'exec'), m.__dict__)
    sys.modules['moduli.titolo_in_alto'] = m
    return m


def _prova(root, giro=0):
    try:
        s = getattr(root, '_karadom_system', None)
        if s is not None and getattr(s, '_menubar_frame', None) is not None:
            if _modulo().metti(s):
                print('[293] titolo del brano in alto al centro')
                return
    except Exception as e:
        print('[293] %s' % e)
        return
    if giro < 120:
        try:
            root.after(1000, _prova, root, giro + 1)
        except Exception:
            pass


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
    import tkinter
    _modulo()
    r = getattr(tkinter, '_default_root', None)
    if r is not None and getattr(r, '_karadom_system', None) is not None:
        _prova(r)                                   # a caldo: KaraDom gia' aperto
        return True
    vera = tkinter.Tk.mainloop
    if not getattr(vera, '_s293', False):
        def mainloop(self, n=0, _v=vera):
            try:
                self.after(1500, _prova, self, 0)
            except Exception:
                pass
            return _v(self, n)
        mainloop._s293 = True
        tkinter.Tk.mainloop = mainloop
    return True
