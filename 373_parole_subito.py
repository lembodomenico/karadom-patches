# 373 - parole subito

A_CALDO = True
_VER = 1
_URL = 'https://lyrics.karadom.it/testo_al_volo/testo'


def _spenta():
    try:
        from moduli.database import Database
        return str(Database.get_config('patch_373', '1')) == '0'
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


def _indirizzo():
    try:
        from moduli.database import Database
        return str(Database.get_config('testo_al_volo_url', _URL)).strip() or _URL
    except Exception:
        return _URL


def _testate(tipo):
    return {'Content-Type': tipo, 'X-KaraDom-Testo': 'kdTesto_9wQ4mZ2rX7', 'User-Agent': 'KaraDom'}


def _mp3(self, sorgente):
    import os
    import subprocess
    r = subprocess.run([self._voce_ffmpeg(), '-v', 'error', '-i', sorgente, '-vn', '-ac', '1', '-ar', '22050',
                        '-b:a', '64k', '-f', 'mp3', '-'], capture_output=True, stdin=subprocess.DEVNULL, timeout=120,
                       creationflags=(0x08000000 | 0x00008000) if os.name == 'nt' else 0)
    return r.stdout


def _manda(self, chiave, sorgente, file_giu, artista, titolo, nome):
    import json
    import time
    import urllib.request
    import uuid
    t0 = time.time()
    mp3 = _mp3(self, sorgente)
    durata = len(mp3) * 8 / 64000.0
    if durata < 20:
        raise RuntimeError('audio troppo corto')
    t1 = time.time()
    yt = self._testo_dati_youtube(chiave)
    c = uuid.uuid4().hex
    campi = [('artista', artista), ('titolo', titolo), ('durata', '%.1f' % durata), ('nome', nome or ''),
             ('testo_dato', ''), ('audio', 'originale')] + sorted(yt.items())
    corpo = ''.join('--%s\r\nContent-Disposition: form-data; name="%s"\r\n\r\n%s\r\n' % (c, k, v)
                    for k, v in campi).encode('utf-8')
    corpo += ('--%s\r\nContent-Disposition: form-data; name="voce"; filename="voce.mp3"\r\n'
              'Content-Type: audio/mpeg\r\n\r\n' % c).encode('utf-8') + mp3 + ('\r\n--%s--\r\n' % c).encode('utf-8')
    self._voce_log('testo: chiedo subito al server "%s" (audio pronto in %.1f s, %d KB)'
                   % (nome or titolo, t1 - t0, len(mp3) // 1024))
    with urllib.request.urlopen(urllib.request.Request(
            _indirizzo(), data=corpo, method='POST',
            headers=_testate('multipart/form-data; boundary=' + c)), timeout=100) as r:
        esito = json.loads(r.read().decode('utf-8'))
    self._voce_log('testo: risposta in %.0f s: %s%s' % (time.time() - t0, esito.get('esito'),
                   (' da ' + str(esito.get('fonte'))) if esito.get('fonte') else ''))
    if esito.get('esito') in ('sillabe', 'righe'):
        try:
            with open(self._testo_cache_file(chiave), 'w', encoding='utf-8') as f:
                json.dump(esito, f, ensure_ascii=False)
        except Exception:
            pass
    return esito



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
    import moduli.system as ms
    C = ms.KaraokeMonitorSystem
    if getattr(C, '_ver373', None) == _VER:
        return True
    for n in ('_testo_chiedi_ora', '_testo_tieni', '_testo_dati_youtube'):
        if not hasattr(C, n):
            return False
    if '_o373_chiedi' not in C.__dict__:
        C._o373_chiedi = C._testo_chiedi_ora

    def _testo_chiedi_ora(self, chiave, sorgente, file_giu, artista, titolo, nome='', originale=False, testo_dato=''):
        if not originale or testo_dato:
            return C._o373_chiedi(self, chiave, sorgente, file_giu, artista, titolo, nome, originale, testo_dato)
        volo = self.__dict__.setdefault('_testo_in_volo_262', set())
        k = (chiave, True)
        if k in volo:
            return None
        volo.add(k)
        try:
            esito = _manda(self, chiave, sorgente, file_giu, artista, titolo, nome)
        except Exception as e:
            self._voce_log('testo: il server non risponde (%s): riprovo con la voce' % str(e)[:120])
            return None
        finally:
            volo.discard(k)
        self._testo_tieni(chiave, esito, file_giu, da='server')

    C._testo_chiedi_ora = _testo_chiedi_ora
    C._ver373 = _VER
    print('[373] parole subito')
    return True


try:
    apply()
except Exception as _e:
    print('patch 373: %s' % _e)
