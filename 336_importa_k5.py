# 336 - Opzioni > Playlist: importazione da Karaoke 5

import sys
import types

_VER = 1
A_CALDO = True


_CODICE_MODULO = '# -*- coding: utf-8 -*-\n"""Importa in KaraDom le PLAYLIST e le SCALETTE di Karaoke 5 (K5).\n\n[12-12-2026] Dove le tiene K5 (cartella del programma, es. C:\\\\Program Files\\\\Karaoke5):\n  * Play.str      = TUTTE le playlist: ogni riga ha \'Lista\' (nome del set = nome playlist),\n                    \'Alias\' (nome mostrato), \'Canzone\' (file), \'Percorso\' (cartella SENZA\n                    lettera del disco, es. "\\\\Basi\\\\A\\\\"), \'Tone\' (semitoni), \'posi\' (ordine).\n  * Scaletta.str  = la Scaletta Artisti: \'Lista\' (set), \'Ordine\', \'Artista\' (chi canta),\n                    \'Alias\', \'Canzone\', \'Percorso\', \'Tone\'.\n  * ScalettaG.str = la Scaletta Fantasma: \'Lista\', \'Ordine\', \'Canzone\', \'Percorso\'.\n  * Drive.str     = i dischi/cartelle radice dove K5 cerca le basi (\'Path\', es. "C:\\\\").\n  * _karaoke5_backup_\\\\backupN.zip = copie di tutti questi file (si possono importare anche quelle).\nIl formato e\' lo stream binario di Delphi (firma TPF0): definizione dei campi e poi le righe,\nognuna LISTA + stato + per ogni campo (False + valore) oppure (True = vuoto).\n\nSi usa da Opzioni -> Playlist -> "Importazione da Karaoke 5": "Importa da Karaoke 5" legge la\ncartella del programma (tutto insieme); "Scegli un file" prende un .str o un backup .zip (anche\ncopiato da un altro PC):\n  * playlist  -> una playlist di KaraDom per ogni set di K5 (nome in maiuscolo);\n  * scaletta  -> i brani del set scelto vanno IN FONDO alla scaletta di KaraDom\n                 (chi canta = \'Artista\'); un cantante gia\' in scaletta non si raddoppia;\n  * fantasma  -> una playlist "SCALETTA FANTASMA K5 - <set>".\n"""\n\nimport io\nimport os\nimport re\nimport string\nimport struct\nimport threading\nimport zipfile\n\ntry:\n    from .i18n import _\nexcept Exception:  # pragma: no cover\n    try:\n        from moduli.i18n import _\n    except Exception:\n        def _(s):\n            return s\n\n_TIPI = {\'String\', \'WideString\', \'Integer\', \'SmallInt\', \'Word\', \'Blob\', \'Boolean\', \'Float\',\n         \'Memo\', \'WideMemo\', \'DateTime\', \'Date\', \'Time\', \'LargeInt\', \'Currency\', \'AutoInc\',\n         \'FixedChar\', \'FixedWideChar\', \'Bytes\', \'VarBytes\', \'Graphic\'}\n_NOMI_FILE = (\'play.str\', \'scaletta.str\', \'scalettag.str\', \'drive.str\')\n_CARTELLE_K5 = (r\'C:\\Program Files\\Karaoke5\', r\'C:\\Program Files (x86)\\Karaoke5\', r\'C:\\Karaoke5\')\n\n\n# ------------------------------------------------------------------ lettura dello stream TPF0\ndef _gettoni(b):\n    if b[:4] != b\'TPF0\':\n        raise ValueError(\'non e\\\' un file di Karaoke 5\')\n    i, n, out = 4, len(b), []\n    while i < n:\n        t = b[i]\n        i += 1\n        if t == 0:\n            out.append((\'E\', None))\n        elif t == 1:\n            out.append((\'L\', None))\n        elif t == 2:\n            out.append((\'I\', struct.unpack_from(\'<b\', b, i)[0])); i += 1\n        elif t == 3:\n            out.append((\'I\', struct.unpack_from(\'<h\', b, i)[0])); i += 2\n        elif t == 4:\n            out.append((\'I\', struct.unpack_from(\'<i\', b, i)[0])); i += 4\n        elif t == 0x13:\n            out.append((\'I\', struct.unpack_from(\'<q\', b, i)[0])); i += 8\n        elif t == 5:\n            out.append((\'X\', None)); i += 10\n        elif t == 0x0F:\n            out.append((\'X\', None)); i += 4\n        elif t in (0x10, 0x11):\n            out.append((\'X\', None)); i += 8\n        elif t in (6, 7):\n            k = b[i]; i += 1\n            out.append((\'S\', b[i:i + k].decode(\'cp1252\', \'replace\'))); i += k\n        elif t == 8:\n            out.append((\'F\', None))\n        elif t == 9:\n            out.append((\'T\', None))\n        elif t == 0x0D:\n            out.append((\'N\', None))\n        elif t in (0x0A, 0x0C, 0x14):\n            k = struct.unpack_from(\'<i\', b, i)[0]; i += 4\n            if t == 0x0A:\n                out.append((\'X\', None))\n            else:\n                out.append((\'S\', b[i:i + k].decode(\'cp1252\' if t == 0x0C else \'utf-8\', \'replace\')))\n            i += k\n        elif t == 0x12:\n            k = struct.unpack_from(\'<i\', b, i)[0]; i += 4\n            out.append((\'S\', b[i:i + 2 * k].decode(\'utf-16-le\', \'replace\'))); i += 2 * k\n        else:\n            raise ValueError(\'valore sconosciuto 0x%02x al byte %d\' % (t, i - 1))\n    return out\n\n\ndef leggi_tabella(dati):\n    """bytes di un .str di K5 -> (campi, righe) ; righe = lista di dict campo->valore."""\n    t = _gettoni(dati)\n    campi = []\n    for k in range(len(t) - 3):\n        if (t[k][0] == \'S\' and t[k + 1][0] == \'S\' and t[k + 1][1] in _TIPI\n                and t[k + 3] == (\'S\', t[k][1]) and t[k][1] not in campi):\n            campi.append(t[k][1])\n    righe, k, n = [], 0, len(campi)\n    while n and k < len(t) - 2:\n        if t[k][0] == \'L\' and t[k + 1][0] == \'I\' and t[k + 2][0] in (\'F\', \'T\'):\n            j, r = k + 2, []\n            while j < len(t) and t[j][0] in (\'F\', \'T\') and len(r) < n:\n                if t[j][0] == \'T\':\n                    r.append(None); j += 1\n                else:\n                    r.append(t[j + 1][1] if j + 1 < len(t) else None); j += 2\n            if len(r) == n and j < len(t) and t[j][0] == \'E\':\n                righe.append(dict(zip(campi, r)))\n                k = j + 1\n                continue\n        k += 1\n    return campi, righe\n\n\ndef tipo_tabella(campi):\n    c = set(campi)\n    if {\'Lista\', \'Canzone\', \'Percorso\', \'posi\'} <= c:\n        return \'playlist\'\n    if {\'Lista\', \'Canzone\', \'Percorso\', \'Eseguito\'} <= c:\n        return \'fantasma\'\n    if {\'Lista\', \'Canzone\', \'Percorso\', \'Ordine\'} <= c:\n        return \'scaletta\'\n    if {\'Path\'} <= c and \'Canzone\' not in c:\n        return \'drive\'\n    return \'\'\n\n\ndef carica(percorso):\n    """Legge la cartella di K5 (tutto), un suo .str (solo quello, + Drive.str accanto) o un backup .zip.\n    Ritorna {\'scelto\': tipo del file scelto (o \'tutto\' per lo zip),\n             \'playlist\'/\'scaletta\'/\'fantasma\': righe, \'radici\': [...]}"""\n    ris = {\'scelto\': \'\', \'playlist\': [], \'scaletta\': [], \'fantasma\': [], \'radici\': []}\n    file_letti = {}\n    if os.path.isdir(percorso):\n        for nome in os.listdir(percorso):\n            if nome.lower() in _NOMI_FILE:\n                with open(os.path.join(percorso, nome), \'rb\') as f:\n                    file_letti[nome.lower()] = f.read()\n        ris[\'scelto\'] = \'tutto\'\n    elif percorso.lower().endswith(\'.zip\'):\n        with zipfile.ZipFile(percorso) as z:\n            for nome in z.namelist():\n                if os.path.basename(nome).lower() in _NOMI_FILE:\n                    file_letti[os.path.basename(nome).lower()] = z.read(nome)\n        ris[\'scelto\'] = \'tutto\'\n    else:\n        with open(percorso, \'rb\') as f:\n            file_letti[\'__scelto__\'] = f.read()\n        drv = os.path.join(os.path.dirname(percorso), \'Drive.str\')\n        if os.path.isfile(drv):\n            try:\n                with open(drv, \'rb\') as f:\n                    file_letti[\'drive.str\'] = f.read()\n            except Exception:\n                pass\n    for chiave, dati in file_letti.items():\n        try:\n            campi, righe = leggi_tabella(dati)\n        except Exception as e:\n            if chiave == \'__scelto__\':\n                raise\n            print(\'[K5] %s non letto: %s\' % (chiave, e))\n            continue\n        tipo = tipo_tabella(campi)\n        if chiave == \'__scelto__\':\n            ris[\'scelto\'] = tipo\n        if tipo == \'drive\':\n            ris[\'radici\'] += [str(r.get(\'Path\') or \'\').strip() for r in righe if r.get(\'Path\')]\n        elif tipo:\n            ris[tipo] = righe\n    return ris\n\n\n# ------------------------------------------------------------------ percorsi\ndef _dischi():\n    """Lettere dei dischi locali e rimovibili (niente unita\' di rete, possono essere lente)."""\n    out = []\n    try:\n        import ctypes\n        maschera = ctypes.windll.kernel32.GetLogicalDrives()\n        for i, l in enumerate(string.ascii_uppercase):\n            if maschera & (1 << i):\n                r = l + \':\\\\\'\n                if ctypes.windll.kernel32.GetDriveTypeW(r) in (2, 3):\n                    out.append(r)\n    except Exception:\n        out = [l + \':\\\\\' for l in \'CDEFG\' if os.path.exists(l + \':\\\\\')]\n    return out\n\n\nclass Risolutore:\n    """Percorso K5 senza lettera ("\\\\Basi\\\\A\\\\" + file) -> percorso vero sul PC."""\n\n    def __init__(self, radici):\n        visti, self.radici = set(), []\n        for r in list(radici) + _dischi():\n            r = (r or \'\').strip()\n            if not r:\n                continue\n            if len(r) == 2 and r[1] == \':\':\n                r += \'\\\\\'\n            if r.upper() not in visti:\n                visti.add(r.upper())\n                self.radici.append(r)\n        if not self.radici:\n            self.radici = [\'C:\\\\\']\n        self._cartelle = {}\n\n    def __call__(self, cartella, nome):\n        cartella = (cartella or \'\').strip().replace(\'/\', \'\\\\\')\n        nome = (nome or \'\').strip()\n        if re.match(r\'^[A-Za-z]:\\\\\', cartella) or cartella.startswith(\'\\\\\\\\\'):\n            return os.path.join(cartella, nome)\n        rel = cartella.lstrip(\'\\\\\')\n        for r in self.radici:\n            chiave = (r.upper(), rel.upper())\n            ok = self._cartelle.get(chiave)\n            if ok is None:\n                ok = self._cartelle[chiave] = os.path.isdir(os.path.join(r, rel))\n            if ok:\n                p = os.path.join(r, rel, nome)\n                if os.path.exists(p):\n                    return p\n        return os.path.join(self.radici[0], rel, nome)\n\n\ndef _artista_titolo(nome_file):\n    base = os.path.splitext(os.path.basename(nome_file or \'\'))[0].strip()\n    if \' - \' in base:\n        a, t = base.split(\' - \', 1)\n        return a.strip(), t.strip()\n    return \'\', base\n\n\ndef _tono(v):\n    try:\n        return str(int(v or 0))\n    except Exception:\n        return \'0\'\n\n\ndef _per_set(righe, chiave_ordine):\n    insiemi = {}\n    for r in righe:\n        if not (r.get(\'Canzone\') or \'\').strip():\n            continue\n        nome = (r.get(\'Lista\') or \'\').strip() or \'K5\'\n        insiemi.setdefault(nome, []).append(r)\n    for nome in insiemi:\n        insiemi[nome].sort(key=lambda r: (r.get(chiave_ordine) is None, r.get(chiave_ordine) or 0))\n    return insiemi\n\n\ndef brani_playlist(righe, risolvi, chiave_ordine=\'posi\'):\n    """{nome set: [brani nel formato delle playlist di KaraDom]}"""\n    out = {}\n    for nome, rr in _per_set(righe, chiave_ordine).items():\n        lista = []\n        for r in rr:\n            canzone = r.get(\'Canzone\') or \'\'\n            path = risolvi(r.get(\'Percorso\'), canzone)\n            artista, titolo = _artista_titolo(r.get(\'Alias\') or canzone)\n            lista.append({\'artista\': artista, \'titolo\': titolo, \'path\': path,\n                          \'ext\': os.path.splitext(canzone)[1][1:].upper(),\n                          \'tonalita\': _tono(r.get(\'Tone\'))})\n        out[nome] = lista\n    return out\n\n\ndef righe_scaletta(righe, risolvi):\n    """{nome set: [(cantante, brano, tonalita, path)]}"""\n    out = {}\n    for nome, rr in _per_set(righe, \'Ordine\').items():\n        lista = []\n        for r in rr:\n            canzone = r.get(\'Canzone\') or \'\'\n            brano = os.path.splitext(os.path.basename(r.get(\'Alias\') or canzone))[0].strip()\n            cantante = (r.get(\'Artista\') or \'\').strip()\n            lista.append((cantante, brano, _tono(r.get(\'Tone\')), risolvi(r.get(\'Percorso\'), canzone)))\n        out[nome] = lista\n    return out\n\n\n# ------------------------------------------------------------------ finestra\ndef cartella_iniziale():\n    for c in _CARTELLE_K5:\n        if os.path.isdir(c):\n            return c\n    return os.path.expanduser(\'~\')\n\n\ndef _scegli_set(parent, titolo, insiemi):\n    """Finestrella con l\'elenco dei set: ritorna il nome scelto o None."""\n    import tkinter as tk\n    nomi = list(insiemi)\n    if len(nomi) == 1:\n        return nomi[0]\n    scelto = {\'v\': None}\n    w = tk.Toplevel(parent)\n    w.title(titolo)\n    w.configure(bg=\'#1a1a1a\')\n    w.transient(parent)\n    tk.Label(w, text=_("Quale scaletta di Karaoke 5 metto in scaletta?"), bg=\'#1a1a1a\', fg=\'white\',\n             font=(\'Segoe UI\', 11, \'bold\')).pack(padx=14, pady=(12, 6))\n    lb = tk.Listbox(w, bg=\'#2b2b2b\', fg=\'white\', font=(\'Segoe UI\', 11), height=min(12, len(nomi)),\n                    width=40, selectbackground=\'#6f42c1\', activestyle=\'none\')\n    for n in nomi:\n        lb.insert(\'end\', \'%s  (%d)\' % (n, len(insiemi[n])))\n    lb.selection_set(0)\n    lb.pack(padx=14, pady=4, fill=\'both\', expand=True)\n\n    def ok(*_a):\n        s = lb.curselection()\n        if s:\n            scelto[\'v\'] = nomi[s[0]]\n        w.destroy()\n    lb.bind(\'<Double-Button-1>\', ok)\n    lb.bind(\'<Return>\', ok)\n    f = tk.Frame(w, bg=\'#1a1a1a\')\n    f.pack(pady=(6, 12))\n    tk.Button(f, text=_("Importa"), bg=\'#6f42c1\', fg=\'white\', relief=\'flat\', width=12,\n              command=ok).pack(side=\'left\', padx=6)\n    tk.Button(f, text=_("Annulla"), bg=\'#444444\', fg=\'white\', relief=\'flat\', width=12,\n              command=w.destroy).pack(side=\'left\', padx=6)\n    w.grab_set()\n    lb.focus_set()\n    parent.wait_window(w)\n    return scelto[\'v\']\n\n\ndef _metti_in_scaletta(lib, righe):\n    """In fondo alla scaletta, come fa KaraDom quando ricarica quella salvata.\n    Un cantante gia\' presente non si raddoppia (KaraDom tiene una riga per cantante)."""\n    presenti = set()\n    for r in getattr(lib, \'righe\', None) or []:\n        try:\n            c = r[\'cantante\'].get().strip().upper()\n        except Exception:\n            c = \'\'\n        if c:\n            presenti.add(c)\n    messi, saltati = 0, 0\n    lib._batch_loading = True\n    try:\n        for cantante, brano, ton, path in righe:\n            cu = cantante.strip().upper()\n            if cu and cu in presenti:\n                saltati += 1\n                continue\n            if cu:\n                presenti.add(cu)\n            lib.crea_riga(cantante, brano, ton, path, from_playlist=True)\n            messi += 1\n    finally:\n        lib._batch_loading = False\n    try:\n        lib._sc_redraw_all()\n    except Exception as e:\n        print(\'[K5] ridisegno scaletta: %s\' % e)\n    try:\n        lib._sc_update_scroll()\n    except Exception:\n        pass\n    try:\n        lib.salva_righe()\n    except Exception as e:\n        print(\'[K5] salvataggio scaletta: %s\' % e)\n    return messi, saltati\n\n\ndef cartella_k5():\n    """Cartella del programma Karaoke 5 se c\'e\' (con almeno Play.str o Scaletta.str), se no None."""\n    for c in _CARTELLE_K5:\n        if os.path.isfile(os.path.join(c, \'Play.str\')) or os.path.isfile(os.path.join(c, \'Scaletta.str\')):\n            return c\n    return None\n\n\ndef importa(lib, percorso, parent=None):\n    """Importa da K5: percorso = cartella del programma, un suo .str o un backup .zip.\n    lib = la libreria di KaraDom (system.libreria): serve per la scaletta e per ridisegnare le playlist."""\n    from tkinter import messagebox\n    from .database import Database\n    parent = parent or getattr(lib, \'parent\', None)\n    try:\n        dati = carica(percorso)\n    except Exception as e:\n        messagebox.showerror(_("Errore"), _("Il file non e\' di Karaoke 5 o non si legge:\\n{e}").format(e=e),\n                             parent=parent)\n        return\n    scelto = dati[\'scelto\']\n    voglio_pl = scelto in (\'playlist\', \'tutto\')\n    voglio_sc = scelto in (\'scaletta\', \'tutto\')\n    voglio_fa = scelto in (\'fantasma\', \'tutto\')\n    if not ((voglio_pl and dati[\'playlist\']) or (voglio_sc and dati[\'scaletta\'])\n            or (voglio_fa and dati[\'fantasma\'])):\n        messagebox.showwarning(_("Attenzione"), _("In questo file di Karaoke 5 non ci sono brani da importare."),\n                               parent=parent)\n        return\n    try:\n        parent.config(cursor=\'watch\')\n        parent.update_idletasks()\n    except Exception:\n        pass\n    risolvi = Risolutore(dati[\'radici\'])\n    esito = {}\n\n    def lavoro():\n        try:\n            esito[\'pl\'] = brani_playlist(dati[\'playlist\'], risolvi) if voglio_pl else {}\n            fa = brani_playlist(dati[\'fantasma\'], risolvi, \'Ordine\') if voglio_fa else {}\n            esito[\'pl\'].update({\'SCALETTA FANTASMA K5 - %s\' % n: b for n, b in fa.items()})\n            esito[\'sc\'] = righe_scaletta(dati[\'scaletta\'], risolvi) if voglio_sc else {}\n        except Exception as e:\n            esito[\'errore\'] = e\n    th = threading.Thread(target=lavoro, daemon=True, name=\'ImportaK5\')\n    th.start()\n    while th.is_alive():\n        try:\n            parent.update()\n        except Exception:\n            pass\n        th.join(0.05)\n    try:\n        parent.config(cursor=\'\')\n    except Exception:\n        pass\n    if \'errore\' in esito:\n        messagebox.showerror(_("Errore"), _("Errore durante l\'importazione:\\n{e}").format(e=esito[\'errore\']),\n                             parent=parent)\n        return\n\n    resoconto = []\n    playlist = {n.strip().upper(): b for n, b in esito[\'pl\'].items() if b}\n    if playlist:\n        esistenti = {p[\'nome\'].upper() for p in (Database.get_playlist_standalone_list() or [])}\n        doppie = sorted(n for n in playlist if n in esistenti)\n        sovrascrivi = True\n        if doppie:\n            sovrascrivi = messagebox.askyesno(\n                _("Playlist esistente"),\n                _("Queste playlist ci sono gia\' in KaraDom:\\n\\n{nomi}\\n\\n"\n                  "Si\' = le sostituisco con quelle di Karaoke 5\\nNo = le lascio come sono").format(\n                    nomi=\'\\n\'.join(doppie[:15]) + (\'\\n...\' if len(doppie) > 15 else \'\')),\n                parent=parent)\n        fatte, brani_tot = 0, 0\n        for nome, brani in playlist.items():\n            if nome in esistenti and not sovrascrivi:\n                continue\n            if Database.save_playlist_standalone(nome, brani):\n                fatte += 1\n                brani_tot += len(brani)\n        try:\n            if lib is not None:\n                lib.carica_lista_playlist()\n        except Exception:\n            pass\n        resoconto.append(_("Playlist importate: {n} ({b} brani)").format(n=fatte, b=brani_tot))\n        print(\'📥 [K5] playlist importate: %d (%d brani) da %s\' % (fatte, brani_tot, percorso))\n\n    sc = {n: r for n, r in esito[\'sc\'].items() if r}\n    if sc and lib is None:\n        resoconto.append(_("La scaletta non si puo\' importare adesso: riapri KaraDom e riprova."))\n        sc = {}\n    if sc:\n        nome = _scegli_set(parent, _("Scaletta di Karaoke 5"), sc)\n        if nome:\n            messi, saltati = _metti_in_scaletta(lib, sc[nome])\n            t = _("In scaletta: {n} brani da \'{nome}\'").format(n=messi, nome=nome)\n            if saltati:\n                t += \'\\n\' + _("{n} saltati: cantante gia\' in scaletta").format(n=saltati)\n            resoconto.append(t)\n            print(\'📥 [K5] scaletta %r: %d messi, %d saltati\' % (nome, messi, saltati))\n\n    trovati = sum(1 for b in playlist.values() for x in b if os.path.exists(x[\'path\']))\n    trovati += sum(1 for r in sc.values() for x in r if os.path.exists(x[3]))\n    tutti = sum(len(b) for b in playlist.values()) + sum(len(r) for r in sc.values())\n    if tutti and trovati < tutti:\n        resoconto.append(_("{n} brani non trovati sul disco: KaraDom li cerca quando partono.").format(\n            n=tutti - trovati))\n    if resoconto:\n        messagebox.showinfo(_("Importazione completata"), \'\\n\\n\'.join(resoconto), parent=parent)\n'


def _log(s):
    try:
        print('[336] %s' % s, flush=True)
    except Exception:
        pass


_PC_IN_PIU = ('LAPTOP-G5440392',)


def _da_5312():
    import os
    if (os.environ.get('COMPUTERNAME', '') or '').upper() in _PC_IN_PIU:
        return True
    for dove, come in (('moduli.versione', 'APP_VERSION'), ('moduli.ui', 'APP_VERSION'),
                       ('moduli.updater', 'CURRENT_VERSION')):
        try:
            v = str(getattr(__import__(dove, fromlist=[come]), come) or '')
            if v:
                return tuple(int(x) for x in v.strip().split('.')[:3] if x.isdigit()) >= (5, 3, 12)
        except Exception:
            continue
    return False


def _modulo():
    m = sys.modules.get('moduli.importa_k5')
    if m is not None and getattr(m, '_ver327', None) == _VER:
        return m
    m = types.ModuleType('moduli.importa_k5')
    m.__package__ = 'moduli'
    m.__file__ = __file__ if '__file__' in globals() else '336_importa_k5.py'
    exec(compile(_CODICE_MODULO, 'moduli/importa_k5.py', 'exec'), m.__dict__)
    m._ver327 = _VER
    sys.modules['moduli.importa_k5'] = m
    try:
        import moduli
        moduli.importa_k5 = m
    except Exception:
        pass
    return m


def _importa_k5(self, scegli=False):
    from tkinter import filedialog
    K = _modulo()
    _ = K._
    percorso = None if scegli else K.cartella_k5()
    if not percorso:
        percorso = filedialog.askopenfilename(
            title=_("Importazione da Karaoke 5"),
            filetypes=[(_("Karaoke 5 (Play.str, Scaletta.str, backup .zip)"), "*.str *.zip")],
            initialdir=K.cartella_iniziale(), parent=self.window)
    if not percorso:
        return
    K.importa(getattr(self.system, 'libreria', None), percorso, parent=self.window)


def _aggiungi_riquadro(self, notebook):
    import tkinter as tk
    import moduli.opzioni as O
    K = _modulo()
    _ = K._
    S = getattr(O, 'S', lambda v: v)
    F = getattr(O, 'F', lambda *a: a)
    tab = notebook.nametowidget(notebook.tabs()[-1])
    wrap = tab.winfo_children()[0]
    col = wrap.winfo_children()[0]
    for c in col.winfo_children():
        if getattr(c, '_k5_327', False):
            return
    c = tk.Frame(col, bg='#3a1550', highlightbackground='#4a2d63', highlightthickness=1)
    c._k5_327 = True
    c.pack(fill='x', pady=S(9))
    k = tk.Frame(c, bg='#3a1550')
    k.pack(fill='x', padx=S(20), pady=S(16))
    tk.Label(k, text=_("Importazione da Karaoke 5"), bg='#3a1550', fg='white',
             font=F('Arial', 13, 'bold')).pack(anchor='w')
    tk.Label(k, text=_("Playlist (ogni set diventa una playlist) e scaletta artisti di Karaoke 5."),
             bg='#3a1550', fg='#e8dff2', font=F('Arial', 9), justify='left').pack(anchor='w', pady=(S(2), S(12)))
    riga_k5 = tk.Frame(k, bg='#3a1550')
    riga_k5.pack(anchor='w')
    tk.Button(riga_k5, text=_("📥  Importa da Karaoke 5"),
              command=lambda: _importa_k5(self), bg='#8B5CF6', fg='white',
              font=F('Arial', 12, 'bold'), relief='flat', padx=S(24), pady=S(11),
              cursor='hand2').pack(side='left')
    tk.Button(riga_k5, text=_("📂  Scegli un file…"),
              command=lambda: _importa_k5(self, scegli=True), bg='#5b3a78', fg='white',
              font=F('Arial', 10, 'bold'), relief='flat', padx=S(14), pady=S(11),
              cursor='hand2').pack(side='left', padx=(S(10), 0))


def apply():
    if not _da_5312():
        return False
    try:
        import moduli.opzioni as O
    except Exception as e:
        _log('opzioni non trovate: %s' % e)
        return False
    C = getattr(O, 'OpzioniWindow', None)
    if C is None or not hasattr(C, 'create_tab_playlist'):
        return False
    _modulo()
    if getattr(C, '_k5_327', None) == _VER:
        return True
    orig = getattr(C, '_o327_tab', None)
    if orig is None:
        orig = C.create_tab_playlist
        C._o327_tab = orig

    def create_tab_playlist(self, notebook, *a, **k):
        r = orig(self, notebook, *a, **k)
        if not hasattr(self, '_importa_k5'):
            try:
                _aggiungi_riquadro(self, notebook)
            except Exception as e:
                _log('riquadro: %s' % e)
        return r

    C.create_tab_playlist = create_tab_playlist
    C._k5_327 = _VER
    _log('Importazione da Karaoke 5 in Opzioni > Playlist (v%d)' % _VER)
    return True


def revert():
    try:
        import moduli.opzioni as O
        C = O.OpzioniWindow
        o = getattr(C, '_o327_tab', None)
        if o is not None:
            C.create_tab_playlist = o
        C._k5_327 = None
    except Exception:
        pass
