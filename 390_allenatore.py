# 390 - allenatore

A_CALDO = True
_VER = 16

# [17-12-2026] Utente: "un programma in KaraDom solo per me che mi misura durante la canzone, mi faccia vedere
# graficamente se sono in carreggiata: se sono intonato, se tengo le note come si deve e tutto il resto, ma con parole
# semplici" + "le devo vedere MENTRE canto, non dopo".
# Ascolta la voce che KaraDom gia' registra (traccia 'voce' della registrazione ASIO) e la confronta col brano:
# - INTONAZIONE: quanto ogni nota sta vicino alla nota giusta (centesimi di semitono, accordatura della base);
# - NOTE TENUTE: se la nota lunga sta ferma, trema, o cala/sale alla fine;
# - CON LA MUSICA: se la nota cantata e' fra quelle che la base suona in quel momento (accordi del file);
# - VOLUME: se stai cantando molto piu' piano o piu' forte del tuo solito nel brano.
# Finestra sul monitor principale, aggiornata 10 volte al secondo; a fine brano due righe di riassunto, salvate anche
# accanto alla registrazione (allenatore.txt). Solo sui PC del titolare. patch_390=0 la spegne.

import math
import os
import re
import threading
import time
from collections import deque

SR = 16000
FRAME = 1024
HOP = 320                      # 20 ms
NOMI = ('Do', 'Do#', 'Re', 'Mib', 'Mi', 'Fa', 'Fa#', 'Sol', 'Lab', 'La', 'Sib', 'Si')
GIUSTA, QUASI = 20.0, 35.0     # centesimi
RECENTI_S = 4.0                # il giudizio guarda gli ultimi 4 secondi di canto
FERMO_S = 3.0                  # una parola resta almeno 3 secondi: si legge con calma
FINESTRA_S = 10.0              # secondi visibili nel grafico


def _titolare():
    try:
        from moduli.licensing import load_license
        d = load_license() or {}
        return (str(d.get('nome', '')).strip().lower(), str(d.get('cognome', '')).strip().lower()) == ('domenico', 'lembo')
    except Exception:
        return False


def _file_acceso():
    return os.path.join(os.environ.get('LOCALAPPDATA') or os.path.expanduser('~'), 'KaraDom', 'allenatore.json')


def acceso():
    """[v2] bottone accanto all'orologio: acceso/spento, ricordato."""
    try:
        import json
        return bool(json.load(open(_file_acceso(), encoding='utf-8')).get('on', True))
    except Exception:
        return True


def _geometria(g=None):
    """Posizione e grandezza della finestra: si ricordano (anche dopo la chiusura di KaraDom)."""
    import json
    f = os.path.join(os.environ.get('LOCALAPPDATA') or os.path.expanduser('~'), 'KaraDom', 'allenatore_finestra.json')
    try:
        if g is None:
            d = json.load(open(f, encoding='utf-8'))
            return d.get('g') if d.get('v') == 6 else None          # finestra larga di prima: si riparte stretta
        json.dump({'g': g, 'v': 6}, open(f, 'w', encoding='utf-8'))
    except Exception:
        return None


def _ricorda_aperta(v=None):
    import json
    f = os.path.join(os.environ.get('LOCALAPPDATA') or os.path.expanduser('~'), 'KaraDom', 'allenatore_aperta.json')
    try:
        if v is None:
            return bool(json.load(open(f, encoding='utf-8')).get('aperta', True))
        json.dump({'aperta': bool(v)}, open(f, 'w', encoding='utf-8'))
    except Exception:
        return True


def modo():
    """[v10] 'finestra' = finestra a parte; 'dentro' = dentro KaraDom, sopra le parole."""
    try:
        import json
        return json.load(open(_file_acceso(), encoding='utf-8')).get('modo', 'finestra')
    except Exception:
        return 'finestra'


def _metti_modo(m):
    import json
    try:
        json.dump({'on': True, 'modo': m, 't': time.time()}, open(_file_acceso(), 'w', encoding='utf-8'))
    except Exception as e:
        _log('modo: %s' % e)


def _metti_acceso(on):
    import json
    try:
        json.dump({'on': bool(on), 'modo': modo(), 't': time.time()}, open(_file_acceso(), 'w', encoding='utf-8'))
    except Exception as e:
        _log('bottone: %s' % e)


def _spenta():
    if not acceso():
        return True
    try:
        from moduli.database import Database
        return str(Database.get_config('patch_390', '1')).strip() in ('0', 'no', 'off')
    except Exception:
        return False


def _log(t):
    print('[390] ' + t, flush=True)


# ------------------------------------------------------------------ altezza della voce (YIN, solo numpy)
def yin(x, sr=SR, fmin=70.0, fmax=800.0, soglia=0.15):
    """-> (frequenza Hz o 0, aperiodicita' 0..1)."""
    import numpy as np
    n = len(x)
    w = n // 2
    tmax, tmin = min(w - 1, int(sr / fmin)), int(sr / fmax)
    x = x.astype(np.float64)
    a = x[:w]
    L = 1 << int(math.ceil(math.log2(2 * n)))
    corr = np.fft.irfft(np.fft.rfft(x, L) * np.conj(np.fft.rfft(a, L)), L)[:tmax + 2]
    q = np.concatenate([[0.0], np.cumsum(x * x)])
    t = np.arange(tmax + 2)
    e_t = q[np.minimum(t + w, n)] - q[t]
    d = q[w] + e_t - 2.0 * corr
    d[0] = 0.0
    c = np.cumsum(d[1:])
    cm = np.ones_like(d)
    cm[1:] = d[1:] * np.arange(1, len(d)) / np.maximum(c, 1e-12)
    sotto = np.flatnonzero(cm[tmin:tmax] < soglia)
    if sotto.size:
        k = tmin + sotto[0]
        while k + 1 < tmax and cm[k + 1] < cm[k]:
            k += 1
    else:
        k = tmin + int(np.argmin(cm[tmin:tmax]))
        if cm[k] > 0.35:
            return 0.0, float(cm[k])
    if 1 <= k < len(cm) - 1:
        s0, s1, s2 = cm[k - 1], cm[k], cm[k + 1]
        den = s0 - 2 * s1 + s2
        k = k + max(-0.5, min(0.5, 0.5 * (s0 - s2) / den if abs(den) > 1e-12 else 0.0))
    return float(sr / k), float(cm[min(len(cm) - 1, int(round(k)))])


# ------------------------------------------------------------------ accordi della base (croma ogni 0,1 s)
def croma_base(path, ton=0):
    """-> (array [frame, 12] 0..1 col massimo = 1, passo s, accordatura in semitoni) o None."""
    import subprocess
    import numpy as np
    try:
        from moduli.normalizzazione import _get_ffmpeg_path
        ff = _get_ffmpeg_path()
    except Exception:
        ff = 'ffmpeg'
    sr = 11025
    r = subprocess.run([ff, '-hide_banner', '-nostats', '-vn', '-i', path, '-ac', '1', '-ar', str(sr), '-f', 's16le', '-'],
                       capture_output=True, timeout=60, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    y = np.frombuffer(r.stdout, dtype=np.int16).astype(np.float32) / 32768.0
    if len(y) < sr * 5:
        return None
    N, passo = 4096, int(0.1 * sr)
    f = np.fft.rfftfreq(N, 1.0 / sr)
    sel = (f >= 80) & (f <= 2000)
    midi = 69 + 12 * np.log2(f[sel] / 440.0)
    win = np.hanning(N).astype(np.float32)
    n = 1 + (len(y) - N) // passo
    C = np.zeros((n, 12), np.float32)
    fine = np.zeros(sel.sum())
    for i in range(0, n, 256):                                    # a blocchi: poca memoria
        j = min(n, i + 256)
        idx = (np.arange(i, j) * passo)[:, None] + np.arange(N)[None, :]
        S = np.abs(np.fft.rfft(y[idx] * win, axis=1))[:, sel] ** 2
        fine += S.sum(0)
        pc = np.round(midi).astype(int) % 12
        for k in range(12):
            C[i:j, k] = S[:, pc == k].sum(1)
    # accordatura della base: dove cade l'energia rispetto ai semitoni (media circolare)
    ang = 2 * np.pi * (midi - np.round(midi))
    acc = float(np.angle(np.sum(fine * np.exp(1j * ang))) / (2 * np.pi))
    C = np.roll(C, int(ton), axis=1)
    C /= np.maximum(C.max(1, keepdims=True), 1e-12)
    return C, 0.1, acc


# ------------------------------------------------------------------ l'ascolto di un brano
class Ascolto:
    def __init__(self, brano='', croma=None, passo_croma=0.1, accordatura=0.0):
        import numpy as np
        self.np = np
        self.brano = brano
        self.croma, self.passo_croma, self.acc = croma, passo_croma, accordatura
        self.buf = np.zeros(0, np.float32)
        self.resto = np.zeros(0, np.float32)
        self.campioni = 0                    # campioni a 16 kHz analizzati
        self.scarto_t = None                 # posizione nel brano - tempo della registrazione
        self.punti = deque(maxlen=int(FINESTRA_S * SR / HOP) + 50)   # (t, midi o None, colore)
        self.rms_storia = deque(maxlen=1500)
        self.fondo = -60.0
        self.nota = []                       # frame della nota in corso: (t, midi, rms)
        self.ultimi = deque(maxlen=7)
        self.note = []                       # note finite: dict
        self.cantato = []                    # rms dei frame cantati
        self.ora = {'into': None, 'tenuta': None, 'musica': None, 'volume': None}
        self.subito = []                     # [v10] (ora, voce, testo, colore): un giudizio per nota, appena finita
        self.lock = threading.Lock()
        self.lock_buf = threading.Lock()
        self.finito = False

    # --- audio in arrivo (dal filo della registrazione: deve costare poco)
    def dai(self, x, sr_in):
        np = self.np
        x = np.asarray(x, np.float32).reshape(-1)
        if sr_in == 48000:
            x = np.concatenate([self.resto, x])
            m = len(x) // 3 * 3
            self.resto = x[m:]
            x = x[:m].reshape(-1, 3).mean(1)
        elif sr_in != SR:
            n = int(len(x) * SR / sr_in)
            x = np.interp(np.arange(n) * sr_in / SR, np.arange(len(x)), x).astype(np.float32)
        with self.lock_buf:
            self.buf = np.concatenate([self.buf, x])

    def passo(self, pos_brano=None):
        """Analizza quello che e' arrivato. pos_brano = posizione del brano adesso (s), se si sa."""
        np = self.np
        if pos_brano is not None:
            s = pos_brano - (self.campioni + len(self.buf) + FRAME - HOP) / SR
            self.scarto_t = s if self.scarto_t is None else self.scarto_t * 0.9 + s * 0.1
        with self.lock_buf:
            buf, self.buf = self.buf, self.buf[:0]
        n = 0
        while len(buf) - n >= FRAME:
            t = (self.campioni + FRAME / 2) / SR
            self._frame(buf[n:n + FRAME], t)
            self.campioni += HOP
            n += HOP
        with self.lock_buf:
            self.buf = np.concatenate([buf[n:], self.buf])

    def _tempo_brano(self, t):
        return t + (self.scarto_t or 0.0)

    def _frame(self, fr, t):
        np = self.np
        rms = 20 * math.log10(float(np.sqrt(np.mean(fr * fr))) + 1e-9)
        self.rms_storia.append(rms)
        if len(self.rms_storia) > 100:
            self.fondo = float(np.percentile(np.array(self.rms_storia), 10))
        f, ap = (0.0, 1.0)
        if rms > max(-70.0, self.fondo + 10.0):
            f, ap = yin(fr)
        midi = 69 + 12 * math.log2(f / 440.0) - self.acc if f > 0 and ap < 0.25 else None
        colore, c = None, None
        if midi is not None:
            self.ultimi.append(midi)
            v = sorted(self.ultimi)[len(self.ultimi) // 2] if len(self.ultimi) >= 3 else midi
            c = (v - round(v)) * 100
            colore = 'verde' if abs(c) <= GIUSTA else 'giallo' if abs(c) <= QUASI else 'rosso'
            self.cantato.append(rms)
        with self.lock:
            self.punti.append((t, midi, colore, c))
        # una nota = altezza che resta entro 0,6 semitoni
        if midi is None:
            self.ultimi.clear()
        if midi is not None and self.nota and abs(midi - np.median([p[1] for p in self.nota[-15:]])) < 0.6:
            self.nota.append((t, midi, rms))
        else:
            self._chiudi_nota()
            self.nota = [(t, midi, rms)] if midi is not None else []

    def _chiudi_nota(self):
        np = self.np
        nf = self.nota
        if len(nf) * HOP / SR < 0.2:
            return
        m = np.array([p[1] for p in nf])
        a, z = len(m) // 5, max(len(m) // 5 + 1, len(m) * 4 // 5)
        centro = float(np.median(m[a:z]))
        giusta = round(centro)
        cents = (centro - giusta) * 100
        durata = len(nf) * HOP / SR
        t0 = nf[0][0]
        n = {'t': t0, 'durata': durata, 'nota': giusta, 'cents': cents,
             'rms': float(np.median([p[2] for p in nf]))}
        if durata >= 0.6:                                   # nota tenuta: ferma? cala alla fine?
            mezzo = m[len(m) // 4: len(m) * 2 // 3]
            coda = m[len(m) * 2 // 3:]
            liscia = np.convolve(mezzo, np.ones(12) / 12, mode='valid') if len(mezzo) >= 16 else mezzo
            n['trema'] = float(np.std((liscia - np.median(liscia)) * 100)) if len(liscia) > 3 else 0.0
            n['deriva'] = float((np.median(coda) - np.median(mezzo)) * 100) if len(coda) > 3 else 0.0
        if self.croma is not None:
            tb = self._tempo_brano(t0 + durata / 2)
            i = int(tb / self.passo_croma)
            if 0 <= i < len(self.croma):
                a2, z2 = max(0, i - 3), min(len(self.croma), i + 4)
                v = self.croma[a2:z2].mean(0)
                n['musica'] = float(v[giusta % 12] / max(float(v.max()), 1e-9))
        self.note.append(n)
        self._giudica(n)
        self._subito(n)

    def _subito(self, n):
        """[v10] Il giudizio della nota appena cantata, uno solo: quello che conta di piu'."""
        c = n['cents']
        if abs(c) <= GIUSTA:
            into = ('giusta', 'verde')
        elif abs(c) <= QUASI:
            into = ('un po\' calante' if c < 0 else 'un po\' crescente', 'giallo')
        else:
            into = ('calante' if c < 0 else 'crescente', 'rosso')
        self.ora['into'] = into
        scelta = ('Intonazione', into)
        ten = self.ora.get('tenuta') if 'trema' in n else None
        if into[1] == 'verde' and ten:
            scelta = ('Nota tenuta', ten)
        if into[1] == 'verde' and not ten and 'musica' in n and n['musica'] < 0.2:
            scelta = ('Con la musica', ('fuori dalla musica', 'rosso'))
        if into[1] == 'verde' and scelta[0] == 'Intonazione' and self.ora.get('volume') and self.ora['volume'][1] != 'verde':
            scelta = ('Volume', self.ora['volume'])
        if 'musica' in n:
            self.ora['musica'] = ('sei con la musica', 'verde') if n['musica'] >= 0.35 else \
                ('quasi con la musica', 'giallo') if n['musica'] >= 0.2 else ('fuori dalla musica', 'rosso')
        lista = self.__dict__.setdefault('subito', [])
        lista.append((time.time(), scelta[0], scelta[1][0], scelta[1][1]))
        del lista[:-20]

    def _giudica(self, n):
        np = self.np
        rec = [x for x in self.note if x['t'] >= n['t'] + n['durata'] - RECENTI_S]
        d = np.array([x['durata'] for x in rec])
        cc = np.array([x['cents'] for x in rec])
        w = d / d.sum()
        giuste = float(np.sum(w * (abs(cc) <= GIUSTA)))
        quasi = float(np.sum(w * (abs(cc) <= QUASI)))
        c = float(np.sum(w * cc))
        if giuste >= 0.6:
            into = ('giusta', 'verde')
        elif quasi >= 0.6:
            into = (('un po\' calante' if c < -5 else 'un po\' crescente' if c > 5 else 'quasi giusta'), 'giallo')
        else:
            into = (('calante' if c < -8 else 'crescente' if c > 8 else 'incerta'), 'rosso')
        self.ora['into'] = into
        if 'trema' in n:
            if n['deriva'] < -25:
                ten = ('cala alla fine', 'rosso' if n['deriva'] < -40 else 'giallo')
            elif n['deriva'] > 25:
                ten = ('sale alla fine', 'rosso' if n['deriva'] > 40 else 'giallo')
            elif n['trema'] > 35:
                ten = ('la nota balla', 'rosso')
            elif n['trema'] > 20:
                ten = ('trema un po\'', 'giallo')
            else:
                ten = ('ferma, bene', 'verde')
            self.ora['tenuta'] = ten
        mus = [x['musica'] for x in rec if 'musica' in x]
        if mus:
            n = dict(n, musica=float(np.median(mus)))
        if 'musica' in n:
            self.ora['musica'] = ('sei con la musica', 'verde') if n['musica'] >= 0.35 else \
                ('quasi con la musica', 'giallo') if n['musica'] >= 0.2 else ('fuori dalla musica', 'rosso')
        if len(self.cantato) > 200:
            med = float(np.median(self.cantato[-3000:]))
            d = n['rms'] - med
            self.ora['volume'] = ('molto forte', 'giallo') if d > 6 else ('troppo piano', 'giallo') if d < -8 else \
                ('giusto', 'verde')

    # --- numeri per la finestra e per il riassunto
    def conti(self):
        np = self.np
        note = list(self.note)
        if not note:
            return None
        d = np.array([x['durata'] for x in note])
        c = np.array([x['cents'] for x in note])
        w = d / d.sum()
        out = {'note': len(note), 'giuste': float(np.sum(w * (abs(c) <= GIUSTA))),
               'quasi': float(np.sum(w * (abs(c) <= QUASI))), 'tendenza': float(np.sum(w * c)),
               'medio': float(np.sum(w * abs(c)))}
        lunghe = [x for x in note if 'trema' in x]
        if lunghe:
            out['lunghe'] = len(lunghe)
            out['ferme'] = sum(1 for x in lunghe if x['trema'] <= 20 and abs(x['deriva']) <= 25) / len(lunghe)
            out['calano'] = sum(1 for x in lunghe if x['deriva'] < -25) / len(lunghe)
        mus = [x for x in note if 'musica' in x]
        if mus:
            dm = np.array([x['durata'] for x in mus])
            out['musica'] = float(np.sum(dm * (np.array([x['musica'] for x in mus]) >= 0.35)) / dm.sum())
        peg = sorted(note, key=lambda x: -abs(x['cents']) * x['durata'])[:4]
        out['peggiori'] = sorted(peg, key=lambda x: x['t'])
        return out

    def resoconto(self):
        """Il resoconto di fine brano: tutto, in parole semplici."""
        np = self.np
        k = self.conti()
        if not k or k['note'] < 8:
            return 'Ho sentito troppo poco canto per dirti com\'e\' andata.'
        note = list(self.note)
        r = []
        g = k['giuste']
        voto = 'molto bene' if g >= 0.6 else 'bene' if g >= 0.45 else 'cosi\' cosi\'' if g >= 0.3 else 'male'
        r.append('INTONAZIONE: %s. Su 100 note, %d giuste e %d quasi giuste.' % (voto, round(100 * g), round(100 * k['quasi'])))
        t = k['tendenza']
        r.append('Tendenza: ' + ('canti un po\' sotto la nota (calante): appoggiati di piu\' sul fiato.' if t < -6 else
                                'canti un po\' sopra la nota (crescente): rilassa la gola.' if t > 6 else
                                'non cali e non cresci, sei in centro.'))
        meta = note[len(note) // 2]['t']
        def quota(xs):
            if not xs:
                return None
            d = np.array([x['durata'] for x in xs])
            return float(np.sum(d * (abs(np.array([x['cents'] for x in xs])) <= GIUSTA)) / d.sum())
        q1, q2 = quota([x for x in note if x['t'] < meta]), quota([x for x in note if x['t'] >= meta])
        if q1 is not None and q2 is not None:
            r.append('Prima meta\' %d giuste su 100, seconda meta\' %d: %s' % (round(100 * q1), round(100 * q2),
                     'verso la fine sei calato, forse stanchezza o fiato.' if q2 < q1 - 0.07 else
                     'verso la fine sei migliorato.' if q2 > q1 + 0.07 else 'costante dall\'inizio alla fine.'))
        if 'lunghe' in k:
            r.append('NOTE TENUTE: %d note lunghe, %d su 100 ferme%s.' % (k['lunghe'], round(100 * k['ferme']),
                     (', %d su 100 calano alla fine: tieni il fiato fino in fondo' % round(100 * k['calano'])) if k['calano'] >= 0.15 else ''))
        if 'musica' in k:
            m = k['musica']
            r.append('CON LA MUSICA: %d note su 100 stanno negli accordi della base%s.' % (round(100 * m),
                     ' (bene)' if m >= 0.5 else ' (ascolta di piu\' la base)' if m < 0.35 else ''))
        rms = np.array([x['rms'] for x in note])
        med = float(np.median(rms))
        piano, forte = float(np.mean(rms < med - 8)), float(np.mean(rms > med + 6))
        r.append('VOLUME: ' + ('regolare.' if piano < 0.1 and forte < 0.1 else
                              '%d note su 100 troppo piano e %d troppo forti rispetto al tuo solito.' % (round(100 * piano), round(100 * forte))))
        if k['peggiori']:
            r.append('DA RIASCOLTARE: ' + ', '.join('%d:%02d %s %s' % (x['t'] // 60, x['t'] % 60, NOMI[x['nota'] % 12],
                                                    'calante' if x['cents'] < 0 else 'crescente') for x in k['peggiori']) + '.')
        cal = {}
        for x in note:
            if x['cents'] < -QUASI:
                cal[x['nota'] % 12] = cal.get(x['nota'] % 12, 0) + x['durata']
        if cal:
            n_, d_ = max(cal.items(), key=lambda z: z[1])
            if d_ >= 1.5:
                r.append('La nota che ti scappa di piu\': il %s, ti esce calante.' % NOMI[n_])
        return '\n'.join(r)

    def riassunto(self):
        k = self.conti()
        if not k:
            return 'Non ho sentito abbastanza canto per dirti qualcosa.'
        r = []
        g = k['giuste']
        r.append('Intonazione: %s. Note giuste %d su 100, quasi giuste %d su 100.'
                 % ('molto bene' if g >= 0.6 else 'bene' if g >= 0.45 else 'da curare' if g >= 0.3 else 'difficile',
                    round(100 * g), round(100 * k['quasi'])))
        t = k['tendenza']
        r.append('In generale ' + ('tendi a calare un po\'.' if t < -6 else 'tendi a crescere un po\'.' if t > 6
                                   else 'non cali e non cresci: sei in centro.'))
        if 'lunghe' in k:
            r.append('Note lunghe: %d, ferme %d su 100%s.' % (k['lunghe'], round(100 * k['ferme']),
                     (', calano alla fine %d su 100' % round(100 * k['calano'])) if k['calano'] >= 0.15 else ''))
        if 'musica' in k:
            r.append('Con la musica: %d note su 100 stanno negli accordi della base.' % round(100 * k['musica']))
        if k['peggiori']:
            r.append('Da riascoltare: ' + ', '.join('%d:%02d %s %s' % (x['t'] // 60, x['t'] % 60, NOMI[x['nota'] % 12],
                                                    'calante' if x['cents'] < 0 else 'crescente') for x in k['peggiori']) + '.')
        return '\n'.join(r)


# ------------------------------------------------------------------ la finestra (solo dal filo di Tk)
_ST = {'ascolto': None, 'win': None, 'poller': False, 'brano': None, 'sistema': None, 'cartella': None, 'gen': 0}
COLORI = {'verde': '#3ddc84', 'giallo': '#ffd21f', 'rosso': '#ff4d4d', None: '#555c66'}


class Finestra:
    def __init__(self, root):
        import tkinter as tk
        self.tk = tk
        self.w = tk.Toplevel(root)
        self.w.title('Allenatore')
        self.w.configure(bg='#0e1116')
        sw, sh = self.w.winfo_screenwidth(), self.w.winfo_screenheight()
        self.w.resizable(True, True)                                    # [v2] spostabile e allargabile
        self.w.minsize(360, 420)
        g = _geometria()
        self.w.geometry(g or '%dx%d+%d+%d' % (int(sw * 0.30), int(sh * 0.80), int(sw * 0.02), int(sh * 0.08)))
        self.w.bind('<Configure>', self._mossa)
        try:
            self.w.attributes('-topmost', True)
        except Exception:
            pass
        self.w.protocol('WM_DELETE_WINDOW', self.chiudi_tu)
        f = ('Segoe UI', 14)
        self.titolo = tk.Label(self.w, text='Allenatore', bg='#0e1116', fg='white', font=('Segoe UI', 13, 'bold'), anchor='w')
        self.titolo.pack(fill='x', padx=14, pady=(10, 4))
        self.fondo = tk.Label(self.w, text='', bg='#0e1116', fg='white', font=('Segoe UI', 12), justify='left', anchor='w',
                              wraplength=1060)
        self.fondo.pack(side='bottom', fill='x', padx=14, pady=(6, 10))
        corpo = tk.Frame(self.w, bg='#0e1116')
        corpo.pack(fill='both', expand=True, padx=10)
        sotto = tk.Frame(corpo, bg='#0e1116')                         # [v6] le scritte SOTTO la strada
        sotto.pack(side='bottom', fill='x', pady=(8, 0))
        self.cv = tk.Canvas(corpo, width=420, height=300, bg='#151a21', highlightthickness=0)
        self.cv.pack(side='top', fill='both', expand=True)
        sotto.columnconfigure(0, weight=1)
        sotto.columnconfigure(1, weight=1)
        self.righe = {}
        for i, (k, nome) in enumerate((('into', 'Intonazione'), ('tenuta', 'Note tenute'), ('musica', 'Con la musica'),
                                       ('volume', 'Volume'))):
            r = tk.Frame(sotto, bg='#0e1116')
            r.grid(row=i // 2, column=i % 2, sticky='w', padx=4, pady=3)
            tk.Label(r, text=nome, bg='#0e1116', fg='white', font=('Segoe UI', 10), anchor='w').pack(anchor='w')
            riga = tk.Frame(r, bg='#0e1116')
            riga.pack(anchor='w')
            pal = tk.Canvas(riga, width=20, height=20, bg='#0e1116', highlightthickness=0)
            pal.pack(side='left')
            o = pal.create_oval(2, 2, 18, 18, fill=COLORI[None], outline='')
            lb = tk.Label(riga, text='...', bg='#0e1116', fg='white', font=('Segoe UI', 14, 'bold'), anchor='w')
            lb.pack(side='left', padx=6)
            self.righe[k] = (pal, o, lb)
        self.conto = tk.Label(sotto, text='', bg='#0e1116', fg='white', font=('Segoe UI', 11), justify='left', anchor='w')
        self.conto.grid(row=2, column=0, columnspan=2, sticky='w', padx=4, pady=(4, 0))
        self.centro = None

    def _mossa(self, e):
        if e.widget is not self.w:
            return
        g = self.w.geometry()
        if g != self.__dict__.get('g_salvata'):
            self.g_salvata = g
            self.fondo.configure(wraplength=max(300, self.w.winfo_width() - 40))
            _geometria(g)

    def chiudi_tu(self):
        """Chiusa dall'utente (X): solo cosi' resta chiusa."""
        _ricorda_aperta(False)
        self.nascondi()

    def nascondi(self):
        try:
            self.w.withdraw()
        except Exception:
            pass

    def mostra(self):
        try:
            self.w.deiconify()
            self.w.lift()
        except Exception:
            pass

    def vivo(self):
        try:
            return bool(self.w.winfo_exists())
        except Exception:
            return False

    def disegna_note(self, a):
        cv = self.cv
        W, H = max(200, cv.winfo_width()), max(200, cv.winfo_height())
        cv.delete('d')
        with a.lock:
            punti = list(a.punti)
        if not punti:
            cv.create_text(W / 2, H / 2, text='Canta: ti ascolto', fill='white', font=('Segoe UI', 18), tags='d')
            return
        adesso = punti[-1][0]
        voce = [p[1] for p in punti if p[1] is not None]
        if voce:
            import statistics
            c = statistics.median(voce[-400:])
            self.centro = c if self.centro is None else self.centro * 0.95 + c * 0.05
        centro = round(self.centro if self.centro is not None else 57)
        basso, alto = centro - 9, centro + 9
        y = lambda m: H - 20 - (m - basso) / (alto - basso) * (H - 40)
        x = lambda t: 50 + (t - (adesso - FINESTRA_S)) / FINESTRA_S * (W - 60)
        # accordi della base: le note che la musica suona, a fasce verdi tenui
        if a.croma is not None and a.scarto_t is not None:      # una fascia per ogni tratto continuo (pochi disegni)
            pc = a.passo_croma
            i0, i1 = int((adesso - FINESTRA_S + a.scarto_t) / pc), int((adesso + a.scarto_t) / pc)
            for m in range(basso, alto + 1):
                da = None
                for i in range(i0, i1 + 2):
                    on = 0 <= i < len(a.croma) and i <= i1 and a.croma[i][m % 12] >= 0.45
                    if on and da is None:
                        da = i
                    elif not on and da is not None:
                        cv.create_rectangle(x(da * pc - a.scarto_t), y(m + 0.5), x(i * pc - a.scarto_t), y(m - 0.5),
                                            fill='#1f3a2a', outline='', tags='d')
                        da = None
        if self.__dict__.get('fisse') != (basso, W, H):
            self.fisse = (basso, W, H)
            cv.delete('s')
            for m in range(basso, alto + 1):
                yy = y(m)
                cv.create_line(50, yy, W - 10, yy, fill='#2a313b', tags='s')
                cv.create_text(26, yy, text=NOMI[m % 12], fill='white', font=('Segoe UI', 9), tags='s')
        cv.tag_lower('d')
        tratto, col0 = [], None                              # la voce: una linea per tratto dello stesso colore
        def chiudi():
            if len(tratto) >= 4:
                cv.create_line(*tratto, fill=COLORI[col0], width=4, tags='d')
        prima = None
        for t, m, col, _c in punti:
            if t < adesso - FINESTRA_S or m is None or (prima is not None and abs(m - prima) >= 1.0) or col != col0:
                chiudi()
                tratto, col0 = [], col
            if m is not None and t >= adesso - FINESTRA_S:
                tratto += [x(t), y(m)]
            prima = m
        chiudi()
        # la nota che stai cantando ora, grande
        ult = next(((t, m, c) for t, m, c, _c in reversed(punti) if m is not None and adesso - t < 0.3), None)
        if ult:
            cv.create_oval(x(ult[0]) - 7, y(ult[1]) - 7, x(ult[0]) + 7, y(ult[1]) + 7, fill=COLORI[ult[2]], outline='white', tags='d')
            cv.create_text(W - 70, 24, text=NOMI[round(ult[1]) % 12], fill='white', font=('Segoe UI', 22, 'bold'), tags='d')

    def resoconto(self, a):
        """[v6] A fine brano, al posto della strada: il resoconto generale, grande e con parole semplici."""
        cv = self.cv
        W, H = max(300, cv.winfo_width()), max(250, cv.winfo_height())
        if self.__dict__.get('reso') == (id(a), W, H):
            return
        self.reso = (id(a), W, H)
        cv.delete('all')
        self.fisse = self.fisse_strada = None
        cv.create_rectangle(0, 0, W, H, fill='#0b0f14', outline='')
        cv.create_text(16, 16, anchor='nw', text='COM\'E\' ANDATA', fill='#ffd21f', font=('Segoe UI', 16, 'bold'))
        cv.create_text(16, 52, anchor='nw', width=W - 32, text=a.resoconto(), fill='white', font=('Segoe UI', 12))

    def disegna(self, a):
        """La carreggiata: la strada dritta davanti a te che scorre verso di te. Il pallino in fondo e' la tua voce:
        al centro = nota giusta, a sinistra = calante, a destra = crescente. Dietro, la scia degli ultimi secondi."""
        cv = self.cv
        W, H = max(300, cv.winfo_width()), max(250, cv.winfo_height())
        cv.delete('d')
        with a.lock:
            punti = list(a.punti)
        adesso = punti[-1][0] if punti else time.time()
        vy, base_y = H * 0.04, H - 24                       # orizzonte e bordo vicino
        K = 7.0                                             # profondita': quanto la strada si stringe
        SEC = 9.0                                           # secondi di scia visibili (v9: piu' lenta)
        mezza = W * 0.40                                    # mezza larghezza della strada vicino a te (= 50 centesimi)

        def zeta(d):                                        # d = 0 vicino .. 1 lontano
            return 1.0 + K * d

        def P(cents, d):
            z = zeta(d)
            return W / 2 + max(-1.6, min(1.6, cents / 50.0)) * mezza / z, vy + (base_y - vy) / z

        if self.__dict__.get('fisse_strada') != (W, H):
            self.fisse_strada = (W, H)
            cv.delete('s')
            cv.create_rectangle(0, 0, W, H, fill='#0b0f14', outline='', tags='s')
            def banda(c1, c2, col):
                cv.create_polygon(*P(c1, 0), *P(c2, 0), *P(c2, 1), *P(c1, 1), fill=col, outline='', tags='s')
            banda(-75, 75, '#3a1d1d')                       # fuori strada: rosso scuro
            banda(-50, 50, '#3b3420')                       # quasi: giallo scuro
            banda(-QUASI, QUASI, '#3b3420')
            banda(-GIUSTA, GIUSTA, '#1d3b29')               # giusto: verde
            for c in (-50, 50):                             # i bordi della carreggiata
                cv.create_line(*P(c, 0), *P(c, 1), fill='white', width=3, tags='s')
            cv.create_text(W * 0.09, base_y - 14, text='calante', fill='white', font=('Segoe UI', 13, 'bold'), tags='s')
            cv.create_text(W * 0.91, base_y - 14, text='crescente', fill='white', font=('Segoe UI', 13, 'bold'), tags='s')
        # la riga di mezzo tratteggiata che corre verso di te: si vede che vai avanti
        fase = (adesso % 2.5) / 2.5
        k = 0
        while True:
            d1 = (k + fase) / 6.0
            d0 = d1 - 0.035
            k += 1
            if d0 > 1:
                break
            if d1 < 0:
                continue
            x0, y0 = P(0, max(0.0, d0))
            x1, y1 = P(0, min(1.0, d1))
            cv.create_line(x0, y0, x1, y1, fill='#d9dde3', width=max(1, int(6 / zeta(max(0.0, d0)))), tags='d')
        # la scia: ogni nota cantata e' una striscia dritta lungo la strada (come il segno di una ruota), messa dove
        # cadeva rispetto alla nota giusta; lunga quanto l'hai tenuta. Piu' lontana = piu' vecchia.
        note = [x for x in list(a.note)[-40:] if adesso - (x['t'] + x['durata']) < SEC]
        if a.nota and len(a.nota) * HOP / SR >= 0.12:                     # la nota che stai cantando ora
            m_ = sorted(p[1] for p in a.nota[-25:])[len(a.nota[-25:]) // 2]
            note.append({'t': a.nota[0][0], 'durata': adesso - a.nota[0][0], 'cents': (m_ - round(m_)) * 100})
        for x in note:
            c = x['cents']
            col = 'verde' if abs(c) <= GIUSTA else 'giallo' if abs(c) <= QUASI else 'rosso'
            d0 = max(0.0, (adesso - x['t'] - x['durata']) / SEC)
            d1 = min(1.0, (adesso - x['t']) / SEC)
            if d1 <= d0:
                continue
            (xa, ya), (xb, yb) = P(c, d0), P(c, d1)
            lw = W * 0.018
            cv.create_polygon(xa - lw / zeta(d0), ya, xa + lw / zeta(d0), ya, xb + lw / zeta(d1), yb, xb - lw / zeta(d1), yb,
                              fill=COLORI[col], outline='', tags='d')
        # [v9] la pallina c'e' SEMPRE: mentre canti scivola (morbida) verso dove sei; quando taci resta ferma
        #      dov'eri, grigia col bordo del colore dell'ultima nota. Cosi' vedi sempre dove sei e dove andare.
        ult = next(((t, c, col) for t, m, col, c in reversed(punti) if c is not None and adesso - t < 0.3), None)
        pc = self.__dict__.get('palla_c', 0.0)
        if ult:
            pc += (ult[1] - pc) * 0.25
            self.palla_col = 'verde' if abs(pc) <= GIUSTA else 'giallo' if abs(pc) <= QUASI else 'rosso'
        self.palla_c = pc
        col = self.__dict__.get('palla_col')
        x, y = P(pc, 0)
        r = max(14, int(W * 0.035))
        y -= r + 2                                          # tutta dentro il quadro
        if ult:
            cv.create_oval(x - r, y - r, x + r, y + r, fill=COLORI[col], outline='white', width=3, tags='d')
        else:
            cv.create_oval(x - r, y - r, x + r, y + r, fill='#5a616b', outline=COLORI[col] if col else 'white', width=4, tags='d')
        # la freccia: da che parte spostarti per tornare al centro
        if abs(pc) > GIUSTA:
            verso = -1 if pc > 0 else 1
            xa = x + verso * (r + 8)
            cv.create_polygon(xa, y - 9, xa + verso * 16, y, xa, y + 9, fill='white', outline='', tags='d')
            t_ = cv.create_text(W / 2, H * 0.62, text='scendi un po\'' if pc > 0 else 'sali un po\'', fill='white',
                                font=('Segoe UI', 15, 'bold'), tags='d')
            bb = cv.bbox(t_)
            cv.tag_lower(cv.create_rectangle(bb[0] - 8, bb[1] - 3, bb[2] + 8, bb[3] + 3, fill='#0b0f14', outline='', tags='d'), t_)
        nota = next((m for t, m, col_, c in reversed(punti) if m is not None), None)
        if nota is not None:
            cv.create_text(W - 60, 34, text=NOMI[round(nota) % 12], fill='white' if ult else '#8a919b',
                           font=('Segoe UI', 26, 'bold'), tags='d')
        if not punti:
            cv.create_text(W / 2, H * 0.55, text='Canta: ti ascolto', fill='white', font=('Segoe UI', 18), tags='d')

    def aggiorna(self, a):
        self.titolo.configure(text='Allenatore  -  ' + (a.brano or ''))
        if a.finito and not a.__dict__.get('attesa'):
            self.resoconto(a)
        else:
            if self.__dict__.get('reso'):
                self.reso = None
                self.cv.delete('all')
                self.fisse = self.fisse_strada = None
            self.disegna(a)
        adesso = time.time()
        mostrati = self.__dict__.setdefault('mostrati', {})
        for k, (pal, o, lb) in self.righe.items():
            v = a.ora.get(k)
            prima = mostrati.get(k)
            if v and (prima is None or (v != prima[0] and adesso - prima[1] >= 0.4)):
                mostrati[k] = (v, adesso)
                pal.itemconfigure(o, fill=COLORI[v[1]])
                lb.configure(text=v[0])
        kk = a.conti() if time.time() - self.__dict__.get('t_conto', 0) >= FERMO_S else None
        if kk and adesso - self.__dict__.get('t_conto', 0) >= FERMO_S:
            self.t_conto = adesso
            self.conto.configure(text='Finora: note giuste %d su 100, quasi giuste %d su 100.'
                                 % (round(100 * kk['giuste']), round(100 * kk['quasi'])))
        self.fondo.configure(text='')


class _Striscia:
    """[v10] Dentro KaraDom, in fondo sotto le parole: solo la pallina, e lungo il bordo
    un giudizio alla volta, appena finita la nota."""
    H = 74

    def __init__(self, m):
        import tkinter as tk
        self.m = m
        for w in m.winfo_children():                 # strisce rimaste da versioni di prima: via
            try:
                if getattr(w, '_allenatore390', False) or (w.winfo_class() == 'Canvas' and int(float(w.cget('height'))) == self.H):
                    w.destroy()
            except Exception:
                pass
        self.cv = tk.Canvas(m, height=self.H, bg='#0b0f14', highlightthickness=0)
        self.cv._allenatore390 = True
        self.fondo_y = None
        # [v12] appoggiata in fondo al monitor, SOPRA a tutto (anche allo sfondo col logo): le parole di
        # KaraDom non si toccano, restano grandi e al loro posto come sempre.
        self.metti()

    def bordo_visibile(self):
        """[v13] Dove finisce la parte del monitor che si vede (sotto c'e' la Playlist appoggiata sopra)."""
        m = self.m
        mio = str(m)
        x0, y0 = m.winfo_rootx(), m.winfo_rooty()
        x1, y1 = x0 + m.winfo_width(), y0 + m.winfo_height()
        bordo = y1
        chi = None
        pila = [m.winfo_toplevel()]
        while pila:
            w = pila.pop()
            sw = str(w)
            if sw == mio or sw.startswith(mio + '.'):
                continue                                  # le cose del monitor (parole, sfondo, striscia)
            try:
                if w.winfo_viewable() and w.winfo_manager() == 'place':
                    wx, wy = w.winfo_rootx(), w.winfo_rooty()
                    largo = min(x1, wx + w.winfo_width()) - max(x0, wx)
                    if largo > (x1 - x0) * 0.5 and y0 + 150 < wy < bordo and wy + w.winfo_height() >= y1 - 2:
                        bordo, chi = wy, sw            # appoggiato sopra al fondo del monitor (la Playlist)
                pila.extend(w.winfo_children())
            except Exception:
                pass
        if chi is None and self.__dict__.get('bordo_buono') is not None:
            return self.bordo_buono                       # la Playlist non l'ho vista adesso: resta dov'era
        if chi is not None:
            self.bordo_buono = bordo - y0
        if chi != self.__dict__.get('chi_log'):
            self.chi_log = chi
            _log('striscia: monitor %dx%d, coperto da %s, bordo a %d' % (x1 - x0, y1 - y0, chi, bordo - y0))
        return bordo - y0

    def metti(self):
        fy = self.bordo_visibile()
        if fy != self.fondo_y:
            self.fondo_y = fy
            self.cv.place(in_=self.m, x=0, y=fy, relwidth=1.0, anchor='sw', height=self.H)
        self.cv.tk.call('raise', self.cv._w)
        self.pc, self.col, self.W = 0.0, None, None
        self.cv.bind('<Configure>', lambda e: self._fondo())

    def vivo(self):
        try:
            return bool(self.cv.winfo_exists())
        except Exception:
            return False

    def togli(self):
        try:
            self.cv.destroy()
        except Exception:
            pass

    def X(self, c):
        W = max(300, self.cv.winfo_width())
        return W / 2 + max(-1.0, min(1.0, c / 75.0)) * W * 0.42

    def _fondo(self):
        cv = self.cv
        W = max(300, cv.winfo_width())
        self.W = W
        cv.delete('all')
        y0, y1 = 36, 70
        for c1, c2, col in ((-75, 75, '#3a1d1d'), (-QUASI, QUASI, '#3b3420'), (-GIUSTA, GIUSTA, '#1d3b29')):
            cv.create_rectangle(self.X(c1), y0, self.X(c2), y1, fill=col, outline='')
        cv.create_line(self.X(-75), y0, self.X(75), y0, fill='#6b727c')          # il bordo della barra
        cv.create_line(W / 2, y0, W / 2, y1, fill='white', width=2)
        cv.create_text(self.X(-75) - 8, (y0 + y1) / 2, anchor='e', text='calante', fill='#c9ced6', font=('Segoe UI', 11, 'bold'))
        cv.create_text(self.X(75) + 8, (y0 + y1) / 2, anchor='w', text='crescente', fill='#c9ced6', font=('Segoe UI', 11, 'bold'))
        r = 14
        self.r = r
        self.palla = cv.create_oval(W / 2 - r, 53 - r, W / 2 + r, 53 + r, fill=COLORI[None], outline='white', width=3)
        # [v11] le 4 voci in fila lungo la barra, ognuna al suo posto
        x0, x1 = self.X(-75), self.X(75)
        passo = (x1 - x0) / 4.0
        self.voci = {}
        for i, (k, nome) in enumerate((('into', 'Intonazione'), ('tenuta', 'Note tenute'), ('musica', 'Con la musica'),
                                       ('volume', 'Volume'))):
            xs = x0 + i * passo + 6
            lume = cv.create_rectangle(xs - 4, 3, xs + passo - 8, 33, fill='', outline='')
            pal = cv.create_oval(xs, 11, xs + 14, 25, fill=COLORI[None], outline='')
            et = cv.create_text(xs + 20, 18, anchor='w', text=nome + ':', fill='#aab1bb', font=('Segoe UI', 11))
            vb = cv.create_text(xs + 20, 18, anchor='w', text='...', fill='white', font=('Segoe UI', 13, 'bold'))
            self.voci[k] = (lume, pal, et, vb, nome)
        cv.update_idletasks()
        for k, (lume, pal, et, vb, nome) in self.voci.items():
            bb = cv.bbox(et)
            cv.coords(vb, bb[2] + 6, 18)
        self.nota = cv.create_text(x1 + 8, 18, anchor='w', text='', fill='white', font=('Segoe UI', 17, 'bold'))
        self.mostrate = {}

    def aggiorna(self, a):
        cv = self.cv
        if self.W is None:
            self._fondo()
        with a.lock:
            punti = list(a.punti)[-20:]
        adesso = punti[-1][0] if punti else 0
        ult = next(((t, c, col) for t, m, col, c in reversed(punti) if c is not None and adesso - t < 0.3), None)
        if ult:
            self.pc += (ult[1] - self.pc) * 0.3
            self.col = 'verde' if abs(self.pc) <= GIUSTA else 'giallo' if abs(self.pc) <= QUASI else 'rosso'
        x, r = self.X(self.pc), self.r
        cv.coords(self.palla, x - r, 53 - r, x + r, 53 + r)
        if ult:
            cv.itemconfigure(self.palla, fill=COLORI[self.col], outline='white')
        else:
            cv.itemconfigure(self.palla, fill='#5a616b', outline=COLORI[self.col] if self.col else 'white')
        nota = next((m for t, m, col, c in reversed(punti) if m is not None), None)
        cv.itemconfigure(self.nota, text=NOMI[round(nota) % 12] if nota is not None else '',
                         fill='white' if ult else '#8a919b')
        sub = a.__dict__.get('subito') or []
        nuova = sub[-1][1] if sub and time.time() - sub[-1][0] < 1.5 else None
        chiave = {'Intonazione': 'into', 'Nota tenuta': 'tenuta', 'Con la musica': 'musica', 'Volume': 'volume'}
        for k, (lume, pal, et, vb, nome) in self.voci.items():
            v = a.ora.get(k)
            if v and self.mostrate.get(k) != v:
                self.mostrate[k] = v
                cv.itemconfigure(pal, fill=COLORI[v[1]])
                cv.itemconfigure(vb, text=v[0], fill=COLORI[v[1]])
            acceso_ = nuova is not None and chiave.get(nuova) == k
            cv.itemconfigure(lume, fill='#243042' if acceso_ else '')


def _giro_striscia():
    """Pallina della striscia: 12 volte al secondo, solo spostamenti (niente ridisegni)."""
    st = _ST.get('striscia')
    try:
        a = _ST.get('ascolto')
        if st is not None and st.vivo() and a is not None and not a.finito:
            st.aggiorna(a)
    except Exception as e:
        if str(e) != _ST.get('err_st'):
            _ST['err_st'] = str(e)
            _log('striscia: %s' % e)
    if st is not None and st.vivo():
        _ST['n_st'] = _ST.get('n_st', 0) + 1
        if _ST['n_st'] % 12 == 0:
            try:
                st.metti()                           # segue il bordo della Playlist e resta sopra allo sfondo
            except Exception:
                pass
        st.cv.after(80, _giro_striscia)
    else:
        _ST['giro_st'] = False


def _metti_striscia():
    """Modo 'dentro': striscia nel monitor principale (mai sul pubblico); modo finestra o spento: via."""
    st = _ST.get('striscia')
    vuole = acceso() and modo() == 'dentro'
    if not vuole:
        if st is not None:
            st.togli()
            _ST['striscia'] = None
        return
    if st is not None and st.vivo():
        if not _ST.get('giro_st'):
            _ST['giro_st'] = True
            st.cv.after(80, _giro_striscia)
        return
    m = _monitor_principale()
    if m is None:
        return
    _ST['striscia'] = _Striscia(m)
    _ST['giro_st'] = True
    _ST['striscia'].cv.after(80, _giro_striscia)
    _log('allenatore DENTRO KaraDom (striscia sopra le parole)')


def _filo_tk():
    return threading.current_thread() is threading.main_thread()


# ------------------------------------------------------------------ [v2] il bottone accanto all'orologio
def _monitor_principale():
    import gc
    for o in gc.get_objects():
        try:
            if hasattr(o, 'time_label') and getattr(o, 'monitor_type', None) != 'pub' and o.time_label.winfo_exists():
                return o
        except Exception:
            pass
    return None


def _colora(b):
    on = acceso()
    b.configure(text='\U0001F3A4 ALLENA' + (' \u25BE' if not on else ' \u25A3' if modo() == 'dentro' else ' \u25A2'),
                bg='#1f7a3d' if on else '#3a3f47', fg='white')
    _ST['b_on'] = on


def _menu(e=None):
    """[v10] Clic su ALLENA: dove vederlo (finestra a parte / dentro KaraDom) o spegnerlo."""
    import tkinter as tk
    b = _ST.get('bottone')
    mn = tk.Menu(b, tearoff=0, bg='#1b2028', fg='white', activebackground='#1f7a3d', font=('Segoe UI', 11))
    ora = modo() if acceso() else 'spento'
    v = tk.StringVar(master=b, value=ora)
    _ST['var_menu'] = v
    mn.add_radiobutton(label='Finestra a parte', variable=v, value='finestra', command=lambda: _scegli('finestra'))
    mn.add_radiobutton(label='Dentro KaraDom (parole + pallina)', variable=v, value='dentro', command=lambda: _scegli('dentro'))
    mn.add_separator()
    mn.add_radiobutton(label='Spento', variable=v, value='spento', command=lambda: _scegli('spento'))
    try:
        mn.tk_popup(b.winfo_rootx(), b.winfo_rooty() + b.winfo_height())
    finally:
        mn.grab_release()


def _scegli(m):
    if m == 'spento':
        if acceso():
            _premi_spegni()
        return
    _metti_modo(m)
    b = _ST.get('bottone')
    if b is not None:
        _colora(b)
    w = _ST.get('win')
    if m == 'dentro':
        if w is not None:
            w.nascondi()
        if _ST.get('ascolto') is None:
            _ST['ascolto'] = Ascolto('in attesa del brano')
            _ST['ascolto'].attesa = True
        _aggancia_in_corso()
        _metti_striscia()
    else:
        _premi_apri()
    _log('allenatore: %s' % ('dentro KaraDom' if m == 'dentro' else 'finestra a parte'))


def _premi_apri():
    _aggancia_in_corso()
    if _ST.get('ascolto') is None:
        _ST['ascolto'] = Ascolto('in attesa del brano')
        _ST['ascolto'].attesa = True
    _ST['mostra'] = True
    _metti_striscia()


def _premi_spegni():
    _metti_acceso(False)
    b = _ST.get('bottone')
    if b is not None:
        _colora(b)
    a = _ST.get('ascolto')
    if a is not None:
        a.finito = True
    _ST['ascolto'] = None
    w = _ST.get('win')
    if w is not None:
        w.nascondi()
    o = _ST.get('orecchio')
    if o is not None:
        o.chiudi()
        _ST['orecchio'] = None
    _metti_striscia()
    _log('allenatore SPENTO')


def _premi(_e=None):
    w = _ST.get('win')
    aperta = False
    try:
        aperta = w is not None and w.vivo() and w.w.state() == 'normal'
    except Exception:
        pass
    if acceso() and not aperta:                    # [v5] acceso ma finestra chiusa: il clic la apre
        _aggancia_in_corso()
        if _ST.get('ascolto') is None:
            _ST['ascolto'] = Ascolto('in attesa del brano')
            _ST['ascolto'].attesa = True
        _ST['mostra'] = True
        _log('finestra aperta col bottone')
        return
    on = not acceso()
    _metti_acceso(on)
    b = _ST.get('bottone')
    if b is not None:
        _colora(b)
    if not on:
        a = _ST.get('ascolto')
        if a is not None:
            a.finito = True
        _ST['ascolto'] = None
        w = _ST.get('win')
        if w is not None:
            w.nascondi()
    else:
        _aggancia_in_corso()                       # [v3] brano gia' partito: si ascolta da adesso
        if _ST.get('ascolto') is None:
            _ST['ascolto'] = Ascolto('in attesa del brano')
            _ST['ascolto'].attesa = True
        _ST['mostra'] = True                       # la finestra si apre SUBITO
    _log('allenatore %s col bottone' % ('ACCESO' if on else 'SPENTO'))


def _bottone():
    """Mette (o rimette, se il monitor e' stato rifatto) il bottone subito a sinistra dell'orologio."""
    import tkinter as tk
    b = _ST.get('bottone')
    try:
        if b is not None and b.winfo_exists():
            if _ST.get('b_on') != acceso():
                _colora(b)
            return
    except Exception:
        pass
    if time.time() - _ST.get('t_cerca', 0) < 5:
        return
    _ST['t_cerca'] = time.time()
    m = _monitor_principale()
    if m is None:
        return
    orologio = m.time_label
    b = tk.Label(orologio.master, text='', font=('Segoe UI', 10, 'bold'), cursor='hand2', padx=8, pady=3)
    _colora(b)
    b.bind('<Button-1>', _menu)
    orologio.pack_forget()
    b.pack(side='left', padx=(0, 8), pady=4)
    orologio.pack(side='left', pady=4)
    _ST['bottone'] = b
    try:
        m._add_tooltip(b, 'Allenatore: ti misura mentre canti (verde = acceso, grigio = spento)')
    except Exception:
        pass
    _log('bottone messo accanto all\'orologio')


def _fine_brano(a):
    try:
        time.sleep(0.1)
        a.passo()
        a._chiudi_nota()
    except Exception:
        pass
    a.finito = True
    _log('fine brano: ' + a.riassunto().replace('\n', ' | '))


def _sorveglia():
    """[v6] Ogni secondo: registrazione nuova partita? (si aggancia) Registrazione finita? (resoconto)"""
    if time.time() - _ST.get('t_sorv', 0) < 1.0:
        return
    _ST['t_sorv'] = time.time()
    if not acceso():
        return
    a, r, o = _ST.get('ascolto'), _ST.get('rec'), _ST.get('orecchio')
    s = _ST.get('sistema')
    suona = bool(s is not None and getattr(s, 'is_playing', False))
    pausa = bool(s is not None and getattr(s, 'is_paused', False))
    if a is not None and not a.finito and not a.__dict__.get('attesa') and r is not None \
            and not getattr(r, 'is_recording', False):
        _fine_brano(a)
        return
    if o is not None and _ST.get('ascolto') is o.a:
        if not suona and not pausa:
            _ST['fermo'] = _ST.get('fermo', 0) + 1
            if _ST['fermo'] >= 2:                         # brano finito
                o.chiudi()
                _ST['orecchio'] = None
                if not o.a.finito:
                    _fine_brano(o.a)
            return
        _ST['fermo'] = 0
        if o.muto():                                      # il REC si e' preso il canale
            if _aggancia_in_corso(riusa=o.a):
                o.chiudi(rilascia=False)
                _ST['orecchio'] = None
        return
    if suona and (a is None or a.finito or a.__dict__.get('attesa')) and time.time() - _ST.get('t_load', 0) > 1.5:
        if _Orecchio.canale_occupato():                  # c'e' il REC: si usa la sua traccia voce
            if _aggancia_in_corso():
                _ST['mostra'] = True
        elif _ST.get('t_orecchio', 0) < _ST.get('t_load', 1):
            _ST['t_orecchio'] = time.time()             # una volta per brano
            _ST['fermo'] = 0
            threading.Thread(target=_apri_orecchio, daemon=True, name='allenatore390apri').start()


def _poller():
    """Gira nel filo di Tk: crea, aggiorna e mostra la finestra."""
    try:
        _sorveglia()
    except Exception as e:
        if str(e) != _ST.get('err_s'):
            _ST['err_s'] = str(e)
            _log('sorveglia: %s' % e)
    try:
        _metti_striscia()
    except Exception as e:
        if str(e) != _ST.get('err_m'):
            _ST['err_m'] = str(e)
            _log('striscia: %s' % e)
    try:
        _bottone()
    except Exception as e:
        if str(e) != _ST.get('err_b'):
            _ST['err_b'] = str(e)
            _log('bottone: %s' % e)
    try:
        import tkinter as tk
        root = tk._default_root
        a = _ST['ascolto']
        if a is not None and root is not None:
            w = _ST['win']
            if w is None or not w.vivo():
                w = _ST['win'] = Finestra(root)
            dentro = modo() == 'dentro'
            if dentro:
                _ST['mostra'] = False
                fine = a.finito and not a.__dict__.get('attesa')
                try:
                    if fine and w.w.state() != 'normal' and not a.__dict__.get('reso_visto'):
                        a.reso_visto = True
                        w.mostra()                       # a fine brano: il resoconto
                    elif not fine and w.w.state() == 'normal' and a.__dict__.get('nuovo_dentro') is None:
                        a.nuovo_dentro = True
                        w.nascondi()                     # mentre canti: c'e' la striscia
                except Exception:
                    pass
            if _ST.get('mostra'):
                _ST['mostra'] = False
                w.mostra()
                _ricorda_aperta(True)
            vecchia = _ST.pop('da_chiudere', None)
            if vecchia is not None:
                try:
                    root.update_idletasks()
                    vecchia.w.destroy()
                except Exception:
                    pass
            w.aggiorna(a)
            if a.finito and not a.__dict__.get('salvato') and not a.__dict__.get('attesa'):
                a.salvato = True
                _salva(a)
    except Exception as e:
        if str(e) != _ST.get('err'):
            _ST['err'] = str(e)
            _log('finestra: %s' % e)
    try:
        import tkinter as tk
        tk._default_root.after(200, _poller)
    except Exception:
        _ST['poller'] = False


def _ascolta(a):
    """Filo dell'analisi: la voce arrivata, ogni 50 ms, con la posizione del brano per gli accordi."""
    while not a.finito and _ST.get('ascolto') is a:
        pos = None
        s = _ST.get('sistema')
        try:
            be = getattr(s, 'bass_engine', None) if s is not None else None
            if be is not None and getattr(s, 'is_playing', False) and not getattr(s, 'is_paused', False):
                pos = be.get_position_ms() / 1000.0
        except Exception:
            pos = None
        try:
            a.passo(pos)
        except Exception as e:
            if str(e) != _ST.get('err_a'):
                _ST['err_a'] = str(e)
                _log('ascolto: %s' % e)
        time.sleep(0.05)


def _avvia_poller():
    if _ST['poller'] or not _filo_tk():
        return
    try:
        import tkinter as tk
        if tk._default_root is None:
            return
        tk._default_root.after(100, _poller)
        _ST['poller'] = True
    except Exception as e:
        _log('poller: %s' % e)


def _salva(a):
    try:
        if _ST.get('cartella'):
            nome = 'allenatore.txt' if _ST.get('rec') is not None else (time.strftime('%Y-%m-%d %H.%M ') + re.sub(r'[\\/:*?"<>|]', '_', a.brano or 'brano') + '.txt')
            with open(os.path.join(_ST['cartella'], nome), 'w', encoding='utf-8') as f:
                f.write((a.brano or '') + '\n\n' + a.resoconto() + '\n')
    except Exception as e:
        _log('salva: %s' % e)


def _nuovo_brano(path, sistema):
    _ST['brano'], _ST['sistema'], _ST['t_load'] = path, sistema, time.time()
    o = _ST.get('orecchio')
    if o is not None:
        o.chiudi()
        _ST['orecchio'] = None
        if not o.a.finito:
            _fine_brano(o.a)
    _ST['gen'] += 1
    g = _ST['gen']
    _ST['croma'] = None
    ton = int(getattr(sistema, 'current_pitch', 0) or 0)

    def lavora():
        try:
            c = croma_base(path, ton)
            if g == _ST['gen']:
                _ST['croma'] = c
                a = _ST.get('ascolto')
                if a is not None and c is not None and a.brano == os.path.splitext(os.path.basename(path))[0]:
                    a.croma, a.passo_croma, a.acc = c
        except Exception as e:
            _log('accordi della base: %s' % e)
    if path and '://' not in str(path) and os.path.isfile(str(path)):
        threading.Thread(target=lavora, daemon=True, name='allenatore390base').start()


class _Spia:
    """Al posto del file della traccia voce: scrive come prima e passa la voce all'allenatore."""
    def __init__(self, f, a, sr):
        self._f, self._a, self._sr = f, a, sr

    def write(self, block):
        r = self._f.write(block)
        try:
            self._a.dai(block[:, 0] if getattr(block, 'ndim', 1) > 1 else block, self._sr)
        except Exception:
            pass
        return r

    def __getattr__(self, k):
        return getattr(self._f, k)


class _Orecchio:
    """[v7] Ascolta il microfono (ingresso ASIO 0, come la traccia 'voce' del REC) SENZA registrare.
    Se poi parte il REC, il registratore si prende il canale e l'allenatore passa sulla sua traccia voce."""
    CANALE = 0
    SR_IN = 48000

    def __init__(self, a):
        from collections import deque
        self.a, self.q, self.vivo, self.mio = a, deque(), False, False
        self.t_dato = time.time()

    @staticmethod
    def _lib():
        import moduli.registratore_asio as ra
        if not ra._cg.guida._ensure_asio():
            return None, ra
        return ra._cg._asio_lib.asio, ra

    @classmethod
    def canale_occupato(cls):
        """Il canale del microfono e' gia' acceso da qualcun altro (il REC)?"""
        try:
            import ctypes
            import moduli.registratore_asio as ra
            a = ra._cg._asio_lib.asio
            a.BASS_ASIO_ChannelIsActive.restype = ctypes.c_ulong
            a.BASS_ASIO_ChannelIsActive.argtypes = [ctypes.c_int, ctypes.c_ulong]
            return int(a.BASS_ASIO_ChannelIsActive(True, cls.CANALE)) != 0
        except Exception:
            return False

    def apri(self):
        import ctypes
        lib, ra = self._lib()
        if lib is None:
            _log('orecchio: ASIO non pronto')
            return False
        lib.BASS_ASIO_ChannelEnable.restype = ctypes.c_bool
        lib.BASS_ASIO_ChannelEnable.argtypes = [ctypes.c_int, ctypes.c_ulong, ra.ASIOPROC, ctypes.c_void_p]
        lib.BASS_ASIO_ChannelSetFormat.restype = ctypes.c_bool
        lib.BASS_ASIO_ChannelSetFormat.argtypes = [ctypes.c_int, ctypes.c_ulong, ctypes.c_ulong]
        lib.BASS_ASIO_ChannelGetFormat.restype = ctypes.c_int
        lib.BASS_ASIO_ChannelGetFormat.argtypes = [ctypes.c_int, ctypes.c_ulong]
        lib.BASS_ASIO_ChannelSetRate.restype = ctypes.c_bool
        lib.BASS_ASIO_ChannelSetRate.argtypes = [ctypes.c_int, ctypes.c_ulong, ctypes.c_double]

        def cb(inp, ch, buf, n, u):
            try:
                if self.vivo and n:
                    self.q.append(ctypes.string_at(buf, n))
            except Exception:
                pass
            return n
        self.proc = ra.ASIOPROC(cb)                    # tenerlo vivo
        self.ra = ra
        acceso = bool(lib.BASS_ASIO_IsStarted())
        if acceso:
            lib.BASS_ASIO_Stop()
        ok = bool(lib.BASS_ASIO_ChannelEnable(True, self.CANALE, self.proc, None))
        if ok:
            lib.BASS_ASIO_ChannelSetFormat(True, self.CANALE, ra.BASS_ASIO_FORMAT_FLOAT)
            self.fmt = int(lib.BASS_ASIO_ChannelGetFormat(True, self.CANALE))
            lib.BASS_ASIO_ChannelSetRate(True, self.CANALE, float(self.SR_IN))
            self.vivo = self.mio = True
            self.t_dato = time.time()
        lib.BASS_ASIO_Start(0, 0)
        if not ok:
            _log('orecchio: canale %d non aperto (err %s)' % (self.CANALE, lib.BASS_ASIO_ErrorGetCode()))
            return False
        threading.Thread(target=self._gira, daemon=True, name='allenatore390orecchio').start()
        _log('ti ascolto dal microfono (senza REC): %s' % self.a.brano)
        return True

    def _gira(self):
        while self.vivo:
            if not self.q:
                time.sleep(0.01)
                continue
            pezzi = []
            while self.q:
                pezzi.append(self.q.popleft())
            try:
                x = self.ra._in_float(b''.join(pezzi), self.fmt)
                self.a.dai(x, self.SR_IN)
                self.t_dato = time.time()
            except Exception as e:
                if str(e) != _ST.get('err_o'):
                    _ST['err_o'] = str(e)
                    _log('orecchio: %s' % e)

    def muto(self):
        return self.vivo and time.time() - self.t_dato > 1.5

    def chiudi(self, rilascia=True):
        self.vivo = False
        if rilascia and self.mio and not self.canale_preso():
            try:
                lib, ra = self._lib()
                lib.BASS_ASIO_ChannelReset(True, self.CANALE, ra.BASS_ASIO_RESET_ENABLE | ra.BASS_ASIO_RESET_JOIN)
            except Exception as e:
                _log('orecchio chiudi: %s' % e)
        self.mio = False

    def canale_preso(self):
        """Il REC ci ha tolto il canale (non arrivano piu' dati a noi)."""
        return any(getattr(r, 'is_recording', False) for r in _ST.get('recs', ()))


def _apri_orecchio():
    path = _ST.get('brano') or ''
    a = Ascolto(os.path.splitext(os.path.basename(str(path)))[0] if path else 'brano')
    c = _ST.get('croma')
    if c is not None:
        a.croma, a.passo_croma, a.acc = c
    o = _Orecchio(a)
    _ST['ascolto'], _ST['rec'], _ST['mostra'] = a, None, True
    _ST['cartella'] = os.path.join(os.environ.get('LOCALAPPDATA') or os.path.expanduser('~'), 'KaraDom', 'allenatore')
    os.makedirs(_ST['cartella'], exist_ok=True)
    threading.Thread(target=_ascolta, args=(a,), daemon=True, name='allenatore390').start()
    _ST['orecchio'] = o
    if not o.apri():
        _ST['orecchio'] = None


def _aggancia_in_corso(riusa=None):
    """Registrazione gia' partita (patch accesa a brano iniziato, o bottone premuto durante il brano)."""
    import gc
    for r in gc.get_objects():
        try:
            if type(r).__name__ != 'RegistratoreASIO' or not getattr(r, 'is_recording', False):
                continue
            voce = next((e for e in r._files if e['name'] == 'voce'), None) or (r._files[0] if r._files else None)
            if voce is None or isinstance(voce['file'], _Spia):
                continue
            path = _ST.get('brano') or ''
            a = riusa or Ascolto(os.path.splitext(os.path.basename(str(path)))[0] if path else 'brano in corso')
            c = _ST.get('croma')
            if c is not None and riusa is None:
                a.croma, a.passo_croma, a.acc = c
            voce['file'] = _Spia(voce['file'], a, r.samplerate)
            _ST['ascolto'], _ST['cartella'], _ST['mostra'], _ST['rec'] = a, os.path.dirname(voce.get('path', '')) or None, True, r
            if riusa is None:
                threading.Thread(target=_ascolta, args=(a,), daemon=True, name='allenatore390').start()
            _ricorda_rec(r)
            _log('agganciato alla registrazione gia\' in corso (%s)' % a.brano)
            return True
        except Exception as e:
            _log('in corso: %s' % e)
    return False


def _ricorda_rec(r):
    import weakref
    _ST.setdefault('recs', weakref.WeakSet()).add(r)


def _classi_registratore():
    """KaraDom puo' avere piu' copie della classe (modulo vero e copia riportata): si prendono tutte."""
    import gc
    out = []
    try:
        import moduli.registratore_asio as ra
        out.append(ra.RegistratoreASIO)
    except Exception:
        pass
    for o in gc.get_objects():
        try:
            if isinstance(o, type) and o.__name__ == 'RegistratoreASIO' and o not in out:
                out.append(o)
        except Exception:
            pass
    return out


def _aggancia_registratore():
    ok = False
    for R in _classi_registratore():
        try:
            ok = _aggancia_classe(R) or ok
        except Exception as e:
            _log('registratore: %s' % e)
    return ok


def _aggancia_classe(R):
    if getattr(R, '_ver390', None) == _VER:
        return True
    start0 = getattr(R, '_o390_start', None) or R.start
    stop0 = getattr(R, '_o390_stop', None) or R.stop
    R._o390_start, R._o390_stop = start0, stop0

    def start(self, output_folder, base_name):
        ok = start0(self, output_folder, base_name)
        try:
            if ok and not _spenta():
                voce = next((e for e in self._files if e['name'] == 'voce'), None) or (self._files[0] if self._files else None)
                _ricorda_rec(self)
                o = _ST.get('orecchio')
                if voce is not None:
                    path = _ST.get('brano') or ''
                    a = Ascolto(os.path.splitext(os.path.basename(str(path)))[0] if path else os.path.basename(output_folder))
                    if o is not None and o.vivo and _ST.get('ascolto') is o.a:
                        o.chiudi(rilascia=False)         # il canale ora e' del REC
                        a = o.a
                        _ST['orecchio'] = None
                    c = _ST.get('croma')
                    if c is not None:
                        a.croma, a.passo_croma, a.acc = c
                    voce['file'] = _Spia(voce['file'], a, self.samplerate)
                    _ST['ascolto'], _ST['cartella'], _ST['mostra'], _ST['rec'] = a, output_folder, True, self
                    if not any(t.name == 'allenatore390' and t.is_alive() for t in threading.enumerate()):
                        threading.Thread(target=_ascolta, args=(a,), daemon=True, name='allenatore390').start()
                    _log('ascolto la voce di %s (%s)' % (voce['name'], a.brano))
        except Exception as e:
            _log('aggancio voce: %s' % e)
        _avvia_poller()
        return ok

    def stop(self):
        a = _ST.get('ascolto')
        r = stop0(self)
        if a is not None and not a.finito:
            _fine_brano(a)
        return r
    R.start, R.stop = start, stop
    R._ver390 = _VER
    return True


def _aggancia_sistema():
    try:
        import moduli.system as ms
    except Exception as e:
        _log('sistema: %s' % e)
        return False
    S = ms.KaraokeMonitorSystem
    if getattr(S, '_ver390', None) == _VER:
        return True
    load0 = getattr(S, '_o390_load', None) or S.load_file
    S._o390_load = load0

    def load_file(self, *a, **k):
        r = load0(self, *a, **k)
        try:
            a2 = list(a)
            path = getattr(self, '_original_file', None) or getattr(self, 'current_file', None) or (a2[0] if a2 else k.get('file_path'))
            if path and not getattr(self, '_bu_carica_sottofondo', False) and not k.get('solo_audio'):
                _nuovo_brano(str(path), self)
        except Exception as e:
            _log('brano: %s' % e)
        _avvia_poller()
        return r
    S.load_file = load_file
    S._ver390 = _VER
    return True


def _ferma_vecchie():
    """[v4] Una versione caricata a caldo prima di questa: niente piu' bottone ne' finestra sua (se no ne restano due)."""
    import gc
    mie = globals()
    for f in gc.get_objects():
        try:
            if type(f).__name__ != 'function' or f.__name__ != '_poller' or f.__globals__ is mie:
                continue
            g = f.__globals__
            if 'Ascolto' not in g or '_ST' not in g:
                continue
            g['_bottone'] = lambda: None
            g['_sorveglia'] = lambda: None
            g['_metti_striscia'] = lambda: None
            g['_giro_striscia'] = lambda: None
            st = g['_ST']
            # [v8] la finestra NON si chiude: la versione nuova si prende brano in corso e finestra aperta
            a_vecchio = st.get('ascolto')
            if a_vecchio is not None and _ST.get('ascolto') is None:
                _ST['ascolto'] = a_vecchio
                for k in ('rec', 'cartella', 'brano', 'sistema', 'croma', 'orecchio', 'recs', 't_load'):
                    if st.get(k) is not None:
                        _ST[k] = st[k]
            st['ascolto'] = None
            wv = st.get('win')
            if wv is not None:
                _ST['da_chiudere'] = wv                 # si chiude solo DOPO che la nuova e' gia' al suo posto
            st['win'] = None
            st['orecchio'] = None
            for k in ('bottone', 'striscia'):
                w = st.get(k)
                if w is not None:
                    try:
                        (w.togli if hasattr(w, 'togli') else w.destroy)()
                    except Exception:
                        pass
                st[k] = None
        except Exception:
            pass


def _riapri_se_era_aperta():
    if acceso() and _ricorda_aperta() and _ST.get('ascolto') is None:
        _ST['ascolto'] = Ascolto('in attesa del brano')
        _ST['ascolto'].attesa = True
    if acceso() and _ricorda_aperta():
        _ST['mostra'] = True


def apply():
    if not _titolare():
        return False
    _ferma_vecchie()
    _riapri_se_era_aperta()
    try:
        from moduli.database import Database
        if str(Database.get_config('patch_390', '1')).strip() in ('0', 'no', 'off'):
            return False
    except Exception:
        pass
    ok = _aggancia_registratore() and _aggancia_sistema()
    if acceso():
        _aggancia_in_corso()
    _avvia_poller()
    _log('allenatore attivo (v%d): ti ascolto mentre canti' % _VER)
    return ok


if __name__.startswith('moduli.'):
    try:
        apply()
    except Exception as _e:
        print('patch 390: %s' % _e)
