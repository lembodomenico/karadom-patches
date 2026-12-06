# 306 - accesso

_VER = 1

import json
import sys
import urllib.request
from datetime import date
from email.utils import parsedate_to_datetime


def _t(s):
    try:
        from moduli.i18n import _
        return _(s)
    except Exception:
        return s


def _p(s):
    try:
        print('[306] %s' % s, flush=True)
    except Exception:
        pass


def _impronta():
    try:
        from moduli.licensing import get_hardware_id, generate_serial
        hd, cs = get_hardware_id()
        serial = generate_serial(hd, cs)
    except Exception:
        return '', '', ''
    hw, pc = '', ''
    try:
        from moduli.licensing import _get_pc_fingerprint
        hw, pc = _get_pc_fingerprint(hd, cs)
    except Exception:
        pass
    return serial, hw, pc


def _versione():
    for come in ('moduli.versione', 'versione'):
        try:
            return __import__(come, fromlist=['APP_VERSION']).APP_VERSION
        except Exception:
            continue
    return ''


def _chiedi(serial, hw, pc):
    sp = sys.modules.get('moduli.splash')
    url = getattr(sp, 'REGISTRA_URL', None) or 'https://karadom.it/api/registra_app.php'
    corpo = json.dumps({'serial': serial, 'hw_id': hw, 'pc_name': pc,
                        'richiesta': 'stato', 'solo_stato': True,
                        'versione': _versione()}).encode('utf-8')
    try:
        req = urllib.request.Request(url, data=corpo, method='POST',
                                     headers={'Content-Type': 'application/json',
                                              'User-Agent': 'KaraDom/stato'})
        with urllib.request.urlopen(req, timeout=12) as r:
            oggi = None
            try:
                oggi = parsedate_to_datetime(r.headers.get('Date')).date()
            except Exception:
                pass
            d = json.loads(r.read().decode('utf-8', 'replace'))
    except Exception as e:
        _p('server non raggiungibile: %s' % e)
        return None
    if not isinstance(d, dict):
        return None
    d['_oggi'] = oggi or date.today()
    return d


def _scaduta(d):
    s = str(d.get('prova_scadenza') or '').strip()[:10]
    if not s:
        return True
    try:
        a, m, g = s.split('-')
        return date(int(a), int(m), int(g)) < d['_oggi']
    except Exception:
        return True


def _verdetto(d):
    if d is None:
        return 'rete'
    if not d.get('registrato'):
        return 'non_registrato'
    lic = d.get('licenza') or {}
    if d.get('stato') == 'licenza' and lic.get('chiave'):
        return 'licenza'
    if d.get('stato') == 'bloccato':
        return 'scaduta'
    if _scaduta(d):
        return 'scaduta'
    return 'prova'


_MSG = {
    'rete': "Per entrare in KaraDom senza licenza serve la connessione a internet.\n\nCollegati e riapri il programma.",
    'non_registrato': "Per usare KaraDom devi prima registrarti.\n\nInserisci Nome, Cognome ed Email e premi «Registrati».",
    'scaduta': "Il periodo di prova su questo computer è terminato.\n\nPer continuare acquista una licenza su karadom.it.",
}


def _segna(serial, d):
    try:
        sp = sys.modules.get('moduli.splash')
        dati = dict(d.get('dati') or {})
        dati['stato'] = d.get('stato')
        dati['prova_scadenza'] = d.get('prova_scadenza')
        sp._segna_registrazione(serial, dati)
    except Exception:
        pass


def _salva_licenza(serial, d):
    try:
        from moduli.licensing import save_license, set_edition
        lic = d.get('licenza') or {}
        dati = d.get('dati') or {}
        ed = (lic.get('edizione') or 'pro').lower()
        ed = ed if ed in ('pro', 'home') else 'pro'
        if save_license(lic['chiave'], dati.get('nome', ''), dati.get('cognome', ''), serial, edition=ed):
            try:
                set_edition(ed)
            except Exception:
                pass
            return True
    except Exception as e:
        _p('licenza non salvata: %s' % e)
    return False


def _trova(w, cond):
    try:
        figli = w.winfo_children()
    except Exception:
        return None
    for c in figli:
        try:
            if cond(c):
                return c
        except Exception:
            pass
        r = _trova(c, cond)
        if r is not None:
            return r
    return None


def _testo(c):
    try:
        return str(c.cget('text'))
    except Exception:
        return ''


def _sistema_finestra(self):
    import tkinter as tk
    try:
        from moduli.ui_scale import S, F
    except Exception:
        S = lambda x: x
        F = lambda *a: a
    if getattr(self, 'btn_registra', None) is None:
        try:
            cornice = self.entry_serial.master
            self.btn_registra = tk.Button(cornice, text=_t("✋ Registrati"), font=F('Arial', 9, 'bold'),
                                          bg='#0078D7', fg='white', relief='flat', cursor='hand2',
                                          padx=S(12), command=self._registra_dialogo)
            self.btn_registra.pack(side='right', padx=(S(8), 0), ipady=S(4))
        except Exception as e:
            _p('bottone registrati: %s' % e)
    if getattr(self, 'btn_trial', None) is None:
        self.btn_trial = _trova(self.root, lambda c: isinstance(c, tk.Button) and '60' in _testo(c))
    if getattr(self, 'lbl_sotto_trial', None) is None and self.btn_trial is not None:
        self.lbl_sotto_trial = _trova(self.btn_trial.master,
                                      lambda c: isinstance(c, tk.Label) and '\n' in _testo(c))
    if getattr(self, 'lbl_trial', None) is None and self.btn_trial is not None:
        self.lbl_trial = _trova(self.btn_trial.master,
                                lambda c: isinstance(c, tk.Label) and '?' in _testo(c))
    self.gia_registrato = False
    if self.btn_trial is not None:
        try:
            self.btn_trial.config(state='disabled', bg='#555566', fg='#999999', cursor='arrow',
                                  command=self._start_trial)
            self.btn_trial.bind('<Enter>', lambda e: self.gia_registrato and self.btn_trial.config(bg='#d35400'))
            self.btn_trial.bind('<Leave>', lambda e: self.gia_registrato and self.btn_trial.config(bg='#e67e22'))
        except Exception:
            pass
    if getattr(self, 'lbl_sotto_trial', None) is not None:
        try:
            self.lbl_sotto_trial.config(text=_t("Registrati per entrare:\nsenza registrazione non si accede"))
        except Exception:
            pass


def _avvisa(self, chiave):
    try:
        from tkinter import messagebox
        self.root.after(400, lambda: messagebox.showwarning(_t("KaraDom"), _t(_MSG[chiave]), parent=self.root))
    except Exception:
        pass


def apply():
    try:
        import moduli.splash as sp
    except Exception as e:
        _p('splash non trovato: %s' % e)
        return False
    if getattr(sp, '_s306', 0) >= _VER:
        return True
    K = sp.SplashScreen
    crea_vera = K.__dict__.get('_crea_contenuto') or getattr(K, '_crea_contenuto')
    init_vera = K.__init__

    def _crea_contenuto(self, _v=crea_vera):
        _v(self)
        try:
            _sistema_finestra(self)
        except Exception as e:
            _p('finestra: %s' % e)

    def __init__(self, *a, _v=init_vera, **k):
        _v(self, *a, **k)
        try:
            if getattr(self, 'root', None) is not None:
                ch = getattr(sp, '_v306', None)
                if ch in _MSG and ch != 'non_registrato':
                    _avvisa(self, ch)
        except Exception:
            pass

    def _start_trial(self):
        from tkinter import messagebox
        serial, hw, pc = _impronta()
        d = _chiedi(serial or getattr(self, 'serial', ''), hw, pc)
        v = _verdetto(d)
        if v == 'licenza' and _salva_licenza(serial, d):
            try:
                self.root.destroy()
            except Exception:
                pass
            self.on_continue()
            return
        if v != 'prova':
            self.gia_registrato = False
            try:
                self.btn_trial.config(state='disabled', bg='#555566', fg='#999999', cursor='arrow')
            except Exception:
                pass
            messagebox.showwarning(_t("KaraDom"), _t(_MSG.get(v, _MSG['non_registrato'])), parent=self.root)
            return
        try:
            from moduli.updater import check_device_status
            st = check_device_status(serial)
            if st and st.get('action') == 'block':
                messagebox.showerror(_t("Accesso negato"), st.get('message') or
                                     _t("Questa copia è stata bloccata. Contatta l'assistenza."), parent=self.root)
                return
        except Exception:
            pass
        _segna(serial, d)
        self.root.destroy()
        self.on_trial()

    def show_splash(on_continue, on_trial, email_dest="registrazione@karadom.it"):
        try:
            from moduli.licensing import is_licensed
            valido = is_licensed()[0]
        except Exception:
            valido = False
        if valido:
            on_continue()
            return
        serial, hw, pc = _impronta()
        d = _chiedi(serial, hw, pc) if serial else None
        v = _verdetto(d)
        _p('accesso senza licenza: %s' % v)
        if v == 'licenza' and _salva_licenza(serial, d):
            on_continue()
            return
        if v == 'prova':
            _segna(serial, d)
            on_trial()
            return
        sp._v306 = v
        s = sp.SplashScreen(on_continue, on_trial, email_dest)
        s.run()

    K._crea_contenuto = _crea_contenuto
    K.__init__ = __init__
    K._start_trial = _start_trial
    if hasattr(K, '_conto_alla_rovescia'):
        K._conto_alla_rovescia = lambda self, quanti: None
    sp.show_splash = show_splash
    sp._s306 = _VER
    _p('registrazione obbligatoria attiva')
    return True


def revert():
    return False


try:
    apply()
except Exception:
    pass
