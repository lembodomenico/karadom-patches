# 283 - aggiorna a caldo: una patch NUOVA messa nella cartella parte subito, senza chiudere KaraDom

import os
import sys
import time
import threading

_VER = 2

# [28-11-2026] Utente: "dobbiamo trovare il modo per aggiornare in tempo reale, senza necessariamente chiudere
# KaraDom". La 002 lo fa gia' per le patch SCARICATE; quelle installate sul PC (PROVA_IN_LOCALE) partivano solo al
# riavvio. Qui un filo guarda la cartella delle patch ogni 10 s:
#  - patch NUOVA con firma valida -> applicata subito (hotfix.apply_one, stessi controlli dell'avvio), nel filo
#    della finestra e solo FRA un brano e l'altro (mai mentre suona: il brano in corso non si tocca);
#  - patch gia' attiva ma CAMBIATA -> NON si riesegue (avvolgerebbe se stessa, come dice la 002): resta scritto
#    nel registro che vale dal prossimo avvio.
# Spegnibile: patch_283=0.

_OGNI = float(os.environ.get('P283_OGNI', '10'))


def _spenta():
    try:
        from moduli.database import Database
        return str(Database.get_config('patch_283', '1')).strip() in ('0', 'no', 'off')
    except Exception:
        return False


def _impronta(p):
    try:
        st = os.stat(p)
        s = os.stat(p + '.sig')
        return (st.st_size, int(st.st_mtime), s.st_size, int(s.st_mtime))
    except Exception:
        return None


def _suona():
    try:
        m = sys.modules.get('moduli.brani_utente')
        s = m._SISTEMA[0] if m is not None else None
        if s is None:
            return False
        return bool(getattr(s, 'is_playing', False)) and not bool(getattr(s, 'is_paused', False))
    except Exception:
        return False


def _ricaricabile(p):
    """Una patch puo' ripartire a caldo da CAMBIATA solo se lo dice lei (riga 'A_CALDO = True'): vuol dire che
    avvolge sempre l'ORIGINALE salvato la prima volta, non se stessa, quindi rifarla non crea giri."""
    try:
        with open(p, 'rb') as f:
            return b'\nA_CALDO = True' in f.read()
    except Exception:
        return False


def _guarda():
    import moduli.hotfix as H
    d = H.patches_dir()
    visti = {}
    for n in os.listdir(d):
        if n.endswith('.py'):
            visti[n] = _impronta(os.path.join(d, n))
    avvisate = set()
    while True:
        time.sleep(_OGNI)
        try:
            if _spenta():
                continue
            nuove = []
            for n in sorted(os.listdir(d)):
                if not n.endswith('.py'):
                    continue
                p = os.path.join(d, n)
                imp = _impronta(p)
                if imp is None:
                    continue                          # firma non ancora arrivata: si riprova
                if visti.get(n) == imp:
                    continue                          # uguale a com'era all'avvio (o all'ultimo tentativo)
                if n in H.APPLICATE:
                    if _ricaricabile(p):
                        nuove.append((n, p, imp))     # scritta per ripartire da sola: si rifa' a caldo
                        continue
                    visti[n] = imp
                    if n not in avvisate:
                        avvisate.add(n)
                        print('[283] %s e\' cambiata: la nuova versione vale dal prossimo avvio di KaraDom' % n)
                    continue
                nuove.append((n, p, imp))
            if not nuove:
                continue
            if _suona():
                continue                              # si aspetta la fine del brano
            root = None
            try:
                import tkinter
                root = tkinter._default_root
            except Exception:
                pass
            for n, p, imp in nuove:
                fatto = threading.Event()
                esito = {}

                def lavoro(p=p, n=n, esito=esito, fatto=fatto):
                    try:
                        if n in H.APPLICATE:
                            H.APPLICATE.discard(n)    # versione nuova di una patch RICARICABILE
                        esito['ok'] = H.apply_one(p)
                    except Exception as e:
                        esito['ok'] = False
                        print('[283] %s: %s' % (os.path.basename(p), e))
                    finally:
                        fatto.set()
                if root is not None:
                    root.after(0, lavoro)             # nel filo della finestra, come all'avvio
                    fatto.wait(30)
                else:
                    lavoro()
                visti[n] = imp
                if esito.get('ok'):
                    print('[283] patch applicata a caldo, senza riavviare: %s' % n)
                elif n not in H.APPLICATE:
                    avvisate.add(n)
                    print('[283] %s non applicata a caldo (vedi riga [HOTFIX] sopra): riprovo solo se cambia' % n)
        except Exception as e:
            print('[283] errore: %s' % e)


def apply():
    if _spenta():
        return False
    if getattr(sys, '_v283', None) == _VER:
        return True
    try:
        import moduli.hotfix as H
        if not hasattr(H, 'apply_one') or not hasattr(H, 'APPLICATE') or not hasattr(H, 'patches_dir'):
            return False
    except Exception:
        return False
    sys._v283 = _VER
    threading.Thread(target=_guarda, daemon=True, name='aggiorna_a_caldo_283').start()
    print('[283] aggiorna a caldo: una patch nuova nella cartella parte da sola, fra un brano e l\'altro')
    return True


def revert():
    return False


try:
    apply()
except Exception as _e:
    print('patch 283: %s' % _e)
