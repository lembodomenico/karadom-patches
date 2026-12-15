# 369 - testo al volo scandito: ogni sillaba si accende di scatto

A_CALDO = True
_VER = 1


def _spenta():
    try:
        from moduli.database import Database
        return str(Database.get_config('patch_369', '1')) == '0'
    except Exception:
        return False


def _chi_si():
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
                return tuple(int(x) for x in v.split('.')[:3]) >= (5, 3, 12)
        except Exception:
            continue
    return False


def _rosso_fino(self, ev, c, t_ms):
    """Fin dove la riga e' accesa: il pezzo cominciato e' acceso TUTTO, niente riempimento a scorrere."""
    if ev['stile'] == 'Cantata':
        return c['w']
    if ev['stile'] != 'Canta':
        return 0
    t = t_ms - ev['da'] - ev.get('ritardo', 0)
    if t < 0 or not c['xs']:
        return 0
    x = 0
    for (_, x1), (_, cs) in zip(c['xs'], ev['pezzi']):
        if t < 0:
            return int(x)
        x = x1
        t -= (cs or 0) * 10
    return c['w'] if t >= 0 else int(x)


def _in_sillabe(esito, dividi):
    """I testi col solo tempo della parola: la parola si divide, ogni sillaba col suo momento."""
    fuori = []
    for w in esito.get('parole') or []:
        w = dict(w)
        p = str(w.get('w', '')).strip()
        s = float(w.get('s', 0) or 0)
        sil = [x for x in (dividi(p) or [p]) if x] if p else [p]
        if ''.join(sil) != p:
            sil = [p]
        passo = min(max(0.0, float(w.get('e', s) or s) - s) / len(sil), 0.35)
        w['w'], w['sil'], w['ts'] = p, sil, [s + passo * i for i in range(len(sil))]
        if p:
            fuori.append(w)
    return dict(esito, esito='sillabe', parole=fuori)


def apply():
    if _spenta() or not _versione_5312():
        return False
    import moduli.karadom_engine as KE
    import moduli.system as ms
    A, C = KE._AssKaraoke, ms.KaraokeMonitorSystem
    if getattr(C, '_ver369', None) == _VER:
        return True
    A._rosso_fino = _rosso_fino
    if '_o369_scambio' not in C.__dict__:
        C._o369_scambio = C._testo_scambio

    def _testo_scambio(self, file_path):
        try:
            import json
            from moduli.syncro_text import _split_syllables
            for k, p in list((self.__dict__.get('_testo_pronto') or {}).items()):
                if p.get('esito') == 'righe' and p.get('sillabe') and not p.get('scandito'):
                    p['scandito'] = True
                    with open(self._testo_cache_file(k), encoding='utf-8') as f:
                        e = json.load(f)
                    if e.get('esito') == 'righe':
                        nuove = self._testo_sillabe(_in_sillabe(e, _split_syllables))
                        if len(nuove) >= len(p['sillabe']):
                            p['sillabe'] = nuove
        except Exception as e:
            print('[369] %s' % e)
        return C._o369_scambio(self, file_path)
    C._testo_scambio = _testo_scambio
    C._ver369 = _VER
    print('[369] testo scandito')
    return True


try:
    apply()
except Exception as _e:
    print('patch 369: %s' % _e)
