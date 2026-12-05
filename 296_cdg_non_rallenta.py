# 296 - CDG: niente piu' rallentamenti/blocchi mentre suona un brano MP3+CDG

_VER = 1
A_CALDO = True

# [05-12-2026] Utente: "in serata succede un forte rallentamento". Diario 04-12 22:44-22:49 (5.3.12, DOMMSI):
# parte Mariella Nava "Per Amore" (MP3 CDG) e KaraDom si ferma 6-12 s piu' volte, sempre in show_cdg_frame.
# Cause:
#  1) CDGDecoder.get_frame rifaceva l'immagine pixel per pixel in Python (300x216 = 64.800 giri) fino a 60 volte
#     al secondo, anche quando il CDG non era cambiato: rubava il processore alla finestra;
#  2) system._update_cdg_frame metteva in coda alla finestra un disegno a tutto schermo (principale + pubblico)
#     per OGNI fotogramma, senza aspettare che il precedente fosse finito: la coda cresceva e la finestra
#     restava indietro di secondi.
# Ora: immagine fatta in un colpo (tavolozza, ~1 ms) e solo se il CDG e' cambiato; alla finestra va sempre e solo
# l'ULTIMO fotogramma, uno alla volta; quello gia' a video non si ridisegna.
# Spegnibile: patch_296=0.

import time

_TAB = bytes(i & 0x0F for i in range(256))


def _spenta():
    try:
        from moduli.database import Database
        return str(Database.get_config('patch_296', '1')).strip() in ('0', 'no', 'off')
    except Exception:
        return False


def get_frame(self, time_ms):
    """Fotogramma CDG per il tempo dato (patch 296): rifatto solo se qualcosa e' cambiato."""
    try:
        from PIL import Image
    except ImportError:
        return None
    target = int(time_ms * 300 / 1000)
    start = max(0, self.last_rendered_packet + 1)
    if target < self.last_rendered_packet:
        self._reset()
        start = 0
        self._f296_img = None
    fine = min(target + 1, len(self.packets))
    for i in range(start, fine):
        self._process_packet(self.packets[i])
    self.last_rendered_packet = min(target, len(self.packets) - 1)
    img = getattr(self, '_f296_img', None)
    if img is not None and fine <= start:
        return img                                   # nessun pacchetto nuovo: stessa immagine
    dati = b''.join(bytes(r) for r in self.pixels).translate(_TAB)
    pal = []
    tr = self.transparent_color
    for k in range(16):
        c = (0, 0, 0) if k == tr else self.palette[k]
        pal.extend((int(c[0]) & 255, int(c[1]) & 255, int(c[2]) & 255))
    chiave = (dati, tuple(pal))
    if img is not None and getattr(self, '_f296_chiave', None) == chiave:
        return img                                   # pacchetti nuovi ma schermo identico
    p = Image.frombytes('P', (self.CDG_WIDTH, self.CDG_HEIGHT), dati)
    p.putpalette(pal + [0] * (768 - len(pal)))
    img = p.convert('RGB')
    self._f296_img = img
    self._f296_chiave = chiave
    return img


def _update_cdg_frame(self, time_ms):
    """Manda alla finestra solo l'ultimo fotogramma CDG, uno alla volta (patch 296)."""
    try:
        frame = self.engine.get_cdg_frame(time_ms)
        if not frame:
            return
        self._f296_frame = frame
        self._f296_gen = self._play_generation
        if getattr(self, '_f296_in_coda', False):
            # la finestra non ha ancora disegnato il precedente: prendera' questo; se resta bloccata
            # piu' di 1 s si rimanda comunque (una sola volta)
            if time.monotonic() - getattr(self, '_f296_t', 0) < 1.0:
                return
        self._f296_in_coda = True
        self._f296_t = time.monotonic()

        def update_ui():
            self._f296_in_coda = False
            try:
                fr = getattr(self, '_f296_frame', None)
                if fr is None or self._f296_gen != self._play_generation or self._seeking:
                    return
                if fr is getattr(self, '_f296_mostrato', None):
                    return                           # gia' a video
                self._f296_mostrato = fr
                self.monitor.show_cdg_frame(fr)
                if self.monitor_pubblico and self.monitor_pubblico.visible:
                    self.monitor_pubblico.monitor_frame.show_cdg_frame(fr)
            except Exception as e:
                print('[296] CDG a video: %s' % e)
        self.master.after(0, update_ui)
    except Exception as e:
        print('[296] CDG: %s' % e)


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


def apply():
    if not _versione_5312():
        return False                 # solo KaraDom 5.3.12
    if _spenta():
        return False
    try:
        from moduli import engine as E
        from moduli import system as S
    except Exception as e:
        print('[296] moduli non trovati: %s' % e)
        return False
    D = E.CDGDecoder
    if getattr(D, '_ver296', None) != _VER:
        if '_o296_get_frame' not in D.__dict__:
            D._o296_get_frame = D.__dict__['get_frame']
        D.get_frame = get_frame
        D._ver296 = _VER
    C = None
    for nome in dir(S):
        o = getattr(S, nome)
        if isinstance(o, type) and '_update_cdg_frame' in o.__dict__:
            C = o
            break
    if C is not None and getattr(C, '_ver296', None) != _VER:
        if '_o296_upd' not in C.__dict__:
            C._o296_upd = C.__dict__['_update_cdg_frame']
        C._update_cdg_frame = _update_cdg_frame
        C._ver296 = _VER
    print('[296] CDG: fotogramma fatto solo se cambia, alla finestra solo l\'ultimo (%s)'
          % ('ok' if C is not None else 'sistema non trovato'))
    return True
