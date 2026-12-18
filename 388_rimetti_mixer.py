# 388 - rimetti mixer

A_CALDO = True
_VER = 2

# Dopo l'accensione dell'XR18 non funziona niente finche' non si spegne e si riaccende ogni cosa dal programma.
# Bottone tondo a sinistra di UNLOAD (riquadro comandi della 353): spegne tutto quello che deve essere acceso
# (il Main per primo) e lo riaccende (il Main per ultimo). Non cambia volumi, guadagni, phantom.
# Solo sui PC del titolare. patch_388=0 la spegne.

import json
import os
import socket
import struct
import threading
import time

_CARTELLA = os.path.join(os.environ.get('LOCALAPPDATA', '.'), 'KaraDom')
_LOG = os.path.join(_CARTELLA, 'rimetti_mixer.log')
_ELENCO = os.path.join(_CARTELLA, 'rimetti_mixer_accesi.json')
_IP = os.path.join(_CARTELLA, 'rimetti_mixer_ip.txt')
_MAIN = '/lr/mix/on'

# fotografia del 17-12-2026 15:20: tutto quello che era acceso con il mixer che funzionava
_ACCESI = [
    '/ch/01/mix/on', '/ch/01/preamp/hpon', '/ch/01/eq/on',
    '/ch/02/mix/on', '/ch/02/preamp/hpon', '/ch/02/eq/on', '/ch/02/dyn/on', '/ch/02/gate/on',
    '/ch/03/mix/on', '/ch/03/preamp/hpon', '/ch/03/eq/on', '/ch/03/dyn/on', '/ch/03/gate/on',
    '/ch/04/mix/on', '/ch/04/preamp/hpon', '/ch/04/eq/on', '/ch/04/dyn/on', '/ch/04/gate/on',
    '/ch/05/mix/on', '/ch/05/preamp/hpon', '/ch/05/eq/on', '/ch/05/dyn/on', '/ch/05/gate/on',
    '/ch/06/mix/on', '/ch/06/preamp/hpon', '/ch/06/eq/on', '/ch/06/dyn/on', '/ch/06/gate/on',
    '/ch/07/eq/on', '/ch/07/dyn/on', '/ch/07/gate/on', '/ch/08/eq/on', '/ch/08/dyn/on', '/ch/08/gate/on',
    '/ch/09/preamp/rtnsw', '/ch/09/eq/on', '/ch/09/dyn/on', '/ch/09/gate/on',
    '/ch/10/preamp/rtnsw', '/ch/10/eq/on', '/ch/10/dyn/on', '/ch/10/gate/on',
    '/ch/11/eq/on', '/ch/11/dyn/on', '/ch/11/gate/on', '/ch/12/eq/on', '/ch/12/dyn/on', '/ch/12/gate/on',
    '/ch/13/eq/on', '/ch/13/dyn/on', '/ch/13/gate/on', '/ch/14/eq/on', '/ch/14/dyn/on', '/ch/14/gate/on',
    '/ch/15/mix/on', '/ch/15/preamp/rtnsw', '/ch/15/preamp/hpon', '/ch/15/eq/on',
    '/ch/16/mix/on', '/ch/16/preamp/rtnsw', '/ch/16/preamp/hpon', '/ch/16/eq/on',
    '/rtn/aux/eq/on', '/rtn/1/eq/on', '/rtn/2/mix/on', '/rtn/2/eq/on', '/rtn/3/mix/on', '/rtn/3/eq/on',
    '/rtn/4/mix/on', '/rtn/4/eq/on',
    '/bus/1/mix/on', '/bus/1/eq/on', '/bus/2/mix/on', '/bus/2/eq/on', '/bus/3/mix/on', '/bus/3/eq/on',
    '/bus/4/mix/on', '/bus/4/eq/on', '/bus/5/mix/on', '/bus/5/eq/on', '/bus/6/mix/on', '/bus/6/eq/on',
    '/fxsend/1/mix/on', '/fxsend/2/mix/on', '/fxsend/3/mix/on', '/fxsend/4/mix/on',
    '/lr/mix/on', '/lr/eq/on', '/lr/dyn/on', '/lr/insert/on',
]

_STATO = {'lavora': False, 'esito': ''}


def _scrivi(s):
    try:
        with open(_LOG, 'a', encoding='utf-8') as f:
            f.write(time.strftime('%d-%m %H:%M:%S ') + s + '\n')
    except Exception:
        pass


def _titolare():
    """PC del titolare e di Marco Corradini (licenza firmata)."""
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

def _spenta():
    try:
        from moduli.database import Database
        return str(Database.get_config('patch_388', '1')).strip() in ('0', 'no', 'off')
    except Exception:
        return False


def _inglese():
    try:
        from moduli.database import Database
        return str(Database.get_config('language', 'it')).lower().startswith('en')
    except Exception:
        return False


def _p(it, en):
    return en if _inglese() else it


# ---------------------------------------------------------------- mixer (OSC)
def _pad(b):
    b += b'\0'
    return b + b'\0' * ((4 - len(b) % 4) % 4)


class _Mixer(object):
    def __init__(self, ip):
        self.ip = ip
        self.s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.s.settimeout(0.5)

    def leggi(self, a):
        for _ in range(3):
            self.s.sendto(_pad(a.encode()) + _pad(b','), self.ip)
            for _ in range(6):
                try:
                    d, _ = self.s.recvfrom(4096)
                except socket.timeout:
                    break
                i = d.index(b'\0')
                if d[:i].decode('latin-1') != a:
                    continue                                  # risposta di un'altra domanda
                j = (i // 4 + 1) * 4
                t = d[j:d.index(b'\0', j)]
                k = (d.index(b'\0', j) // 4 + 1) * 4
                if t == b',i':
                    return struct.unpack('>i', d[k:k + 4])[0]
                if t == b',f':
                    return struct.unpack('>f', d[k:k + 4])[0]
                return d[k:d.index(b'\0', k)].decode('latin-1')
        return None

    def metti(self, a, v):
        self.s.sendto(_pad(a.encode()) + _pad(b',i') + struct.pack('>i', int(v)), self.ip)

    def chiudi(self):
        try:
            self.s.close()
        except Exception:
            pass


def _trova():
    """l'ultimo indirizzo buono, quello della regia, oppure lo si cerca in rete (/xinfo)"""
    prove = []
    if os.environ.get('KD388_IP'):
        h, p = os.environ['KD388_IP'].split(':')
        return (h, int(p))
    try:
        prove.append(open(_IP).read().strip())
    except OSError:
        pass
    for ip in prove:
        m = _Mixer((ip, 10024))
        ok = m.leggi(_MAIN) is not None
        m.chiudi()
        if ok:
            return (ip, 10024)
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
    s.settimeout(0.3)
    reti = {'255.255.255.255', '169.254.255.255'}
    try:
        for ip in socket.gethostbyname_ex(socket.gethostname())[2]:
            reti.add('.'.join(ip.split('.')[:3]) + '.255')
    except OSError:
        pass
    try:
        for _ in range(5):
            for r in reti:
                try:
                    s.sendto(_pad(b'/xinfo'), (r, 10024))
                except OSError:
                    pass
            fine = time.time() + 1.0
            while time.time() < fine:
                try:
                    d, (ip, _) = s.recvfrom(4096)
                except socket.timeout:
                    continue
                except OSError:
                    break
                if d.startswith(b'/xinfo'):
                    try:
                        open(_IP, 'w').write(ip)
                    except OSError:
                        pass
                    return (ip, 10024)
    finally:
        s.close()
    return None


def _elenco():
    try:
        e = json.load(open(_ELENCO, encoding='utf-8'))
        if isinstance(e, list) and e:
            return e
    except Exception:
        pass
    return list(_ACCESI)


def rimetti():
    """Spegne e riaccende tutto. Rende (va bene, messaggio)."""
    accesi = _elenco()
    ip = _trova()
    if ip is None:
        return False, _p('Mixer non trovato: e\' acceso e collegato al PC?', 'Mixer not found: is it on and connected?')
    m = _Mixer(ip)
    try:
        resto = [a for a in accesi if a != _MAIN]
        m.metti(_MAIN, 0)                                     # silenzio prima di tutto: niente botti
        time.sleep(0.2)
        for a in resto:
            m.metti(a, 0)
            time.sleep(0.01)
        time.sleep(0.8)
        for a in resto:
            m.metti(a, 1)
            time.sleep(0.01)
        time.sleep(0.3)
        if _MAIN in accesi:
            m.metti(_MAIN, 1)                                 # il Main per ultimo
        time.sleep(0.5)
        no = [a for a in accesi if m.leggi(a) != 1]
        for a in no:
            m.metti(a, 1)
            time.sleep(0.02)
        no = [a for a in no if m.leggi(a) != 1]
    finally:
        m.chiudi()
    if no:
        _scrivi('%s: %d non riaccese: %s' % (ip[0], len(no), ', '.join(no)))
        return False, _p('Non si sono riaccese %d cose (vedi rimetti_mixer.log)', '%d items did not come back on (see rimetti_mixer.log)') % len(no)
    _scrivi('%s: %d cose spente e riaccese, tutte accese' % (ip[0], len(accesi)))
    return True, _p('Mixer rimesso: %d cose spente e riaccese', 'Mixer reset: %d items switched off and on') % len(accesi)


# ---------------------------------------------------------------- bottone nel riquadro comandi (353)
def _vai(c):
    if _STATO['lavora']:
        return
    _STATO['lavora'] = True
    _STATO['esito'] = _p('Sto rimettendo il mixer...', 'Resetting the mixer...')
    _lampo(c, True)

    def lavoro():
        try:
            ok, msg = rimetti()
        except Exception as e:
            ok, msg = False, 'ERRORE: %s' % e
            _scrivi(msg)
        _STATO['esito'], _STATO['lavora'] = msg, False
        try:
            c.cv.after(0, lambda: _lampo(c, False, ok))
        except Exception:
            pass
    threading.Thread(target=lavoro, daemon=True, name='kd388').start()


def _lampo(c, acceso, ok=True):
    """durante il lavoro il bottone resta premuto; alla fine il suggerimento dice com'e' andata"""
    z = getattr(c, '_g388_zona', None)
    if z is None:
        return
    try:
        c.cv.itemconfigure(z['i'], image=c._tasto_img(z['d'], z['glifo'], False, 2 if acceso else 0))
        if not acceso:
            c._mostra_tip(z) if c.su is z else None
            if not ok:
                c.cv.bell()
    except Exception as e:
        print('[388] %s' % e)


def _aggiungi(c):
    if getattr(c, '_g388', None) == _VER:
        return
    c._g388 = _VER
    if getattr(c, '_g388_zona', None) is not None:            # bottone gia' messo da una versione prima
        return
    u, S, cv = c.u, c.S, c.cv
    X, D, y = S + u(14), u(32), u(77)
    i = cv.create_image(X, y, image=c._tasto_img(D, 'faders', False, 0))
    z = dict(nome='mixer388', box=(X - D // 2, y - D // 2, X + D // 2, y + D // 2), i=i, d=D, glifo='faders', forte=False)
    c.zone.append(z)
    c._g388_zona = z


def _aggancia(C):
    if getattr(C, '_g388_ver', None) == _VER:
        return
    o_init = C.__dict__.get('_o388_init') or C.__init__
    o_premi = C.__dict__.get('_o388_premi') or C.premi
    o_frase = C.__dict__.get('_o388_frase') or C._frase
    o_vesti = C.__dict__.get('_o388_vesti') or C._vesti
    C._o388_init, C._o388_premi, C._o388_frase, C._o388_vesti = o_init, o_premi, o_frase, o_vesti

    def __init__(self, *a, **k):
        o_init(self, *a, **k)
        try:
            _aggiungi(self)
        except Exception as e:
            print('[388] bottone: %s' % e)

    def premi(self, nome):
        if nome == 'mixer388':
            return _vai(self)
        return o_premi(self, nome)

    def _frase(self, nome):
        if nome == 'mixer388':
            t = _p('Rimetti mixer: spegne e riaccende tutto quello che deve essere acceso',
                   'Reset mixer: switches off and on everything that must be on')
            return t + ('\n' + _STATO['esito'] if _STATO['esito'] else '')
        return o_frase(self, nome)

    def _vesti(self, z):
        if z.get('nome') == 'mixer388' and _STATO['lavora']:
            return                                            # resta premuto finche' lavora
        return o_vesti(self, z)
    C.__init__, C.premi, C._frase, C._vesti = __init__, premi, _frase, _vesti
    C._g388_ver = _VER


def _istanze(w, out):
    c = getattr(w, '_g353_centro', None)
    if c is not None:
        out.append(c)
    for f in w.winfo_children():
        _istanze(f, out)
    return out


def _classe():
    """La classe del riquadro comandi della 353, anche prima che la finestra esista."""
    try:
        import moduli.glow_button as gb
        return getattr(gb.GlowButton._draw, '__globals__', {}).get('_Centro')
    except Exception:
        return None


def _radice():
    import tkinter as tk
    r = getattr(tk, '_default_root', None)
    return r


def apply():
    if _spenta() or not _titolare():
        return False
    C = _classe()
    if C is not None:
        _aggancia(C)                                          # i riquadri creati da qui in poi hanno il bottone
    r = _radice()
    if r is None:
        return C is not None
    giri = {'n': 0}

    def prova():
        giri['n'] += 1
        try:
            tutti = _istanze(r, [])
            for c in tutti:
                _aggancia(type(c))
                _aggiungi(c)
            if tutti:
                _scrivi('bottone messo (v%d)' % _VER)
                return
        except Exception as e:
            print('[388] %s' % e)
        if giri['n'] < 120:
            r.after(1000, prova)                              # il riquadro della 353 puo' arrivare dopo
    r.after(0, prova)
    return True


if __name__.startswith('moduli.'):
    try:
        apply()
    except Exception as _e:
        print('patch 388: %s' % _e)
