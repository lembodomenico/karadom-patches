# 309 - convertitore cdg

_VER = 1


def _versione_5312():
    for dove, come in (('moduli.versione', 'APP_VERSION'), ('moduli.ui', 'APP_VERSION'),
                       ('moduli.updater', 'CURRENT_VERSION')):
        try:
            v = str(getattr(__import__(dove, fromlist=[come]), come) or '')
            if v:
                return tuple(int(x) for x in v.strip().split('.')[:3] if x.isdigit()) >= (5, 3, 12)
        except Exception:
            continue
    return False


def _pulisci(self):
    for nome in ('cdg_path', 'mp3_path', 'out_dir', 'tess_path'):
        var = getattr(self, nome, None)
        if var is None:
            continue
        try:
            v = var.get()
            p = v.strip().strip('"').strip("'").strip()
            if p != v:
                var.set(p)
        except Exception:
            pass


def _on_start(self):
    _pulisci(self)
    import os
    try:
        outd = self.out_dir.get()
        if outd:
            os.makedirs(outd, exist_ok=True)
    except OSError:
        try:
            from tkinter import messagebox
            messagebox.showerror("Errore", "Cartella di uscita non valida: %s" % self.out_dir.get(),
                                 parent=self)
        except Exception:
            pass
        return
    return type(self)._o309_on_start(self)


def apply():
    if not _versione_5312():
        return False
    try:
        from moduli import cdg_to_sylt as M
    except Exception as e:
        print('[309] modulo non trovato: %s' % e)
        return False
    C = getattr(M, 'CdgToSyltWindow', None)
    if C is None or '_on_start' not in C.__dict__:
        print('[309] finestra non trovata')
        return False
    if getattr(C, '_ver309', None) != _VER:
        if '_o309_on_start' not in C.__dict__:
            C._o309_on_start = C.__dict__['_on_start']
        C._on_start = _on_start
        C._ver309 = _VER
    print('[309] percorsi senza virgolette')
    return True
