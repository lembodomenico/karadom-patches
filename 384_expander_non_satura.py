# 384 - expander livelli

_VER = 1
A_CALDO = True

import math

_SOGLIA = 1.0
_MASSIMO = 9.0


def _conf(k, d):
    try:
        from moduli.database import Database
        return str(Database.get_config(k, d)).strip()
    except Exception:
        return d


def _spenta():
    return _conf('patch_384', '1') in ('0', 'no', 'off')


def _soncini():
    try:
        import os
        if os.environ.get('COMPUTERNAME', '').upper() == 'LAPTOP-G5440392':
            return True
        from moduli.licensing import load_license
        return '5B75-42E5-BAE6-CA6B' in ' '.join(str(v) for v in (load_license() or {}).values()).upper()
    except Exception:
        return False


def carico(ev, tpb):
    t = 0.0
    pt = 0
    tempo = 500000
    N = 0.05
    vol = [100] * 16
    esp = [127] * 16
    on = {}
    diff = {}

    def chiudi(k, fine):
        a, e = on.pop(k)
        fine = min(fine, a + (0.25 if k[0] == 9 else 1.0))
        i = int(a / N)
        j = max(i + 1, int(math.ceil(fine / N)))
        diff[i] = diff.get(i, 0) + e
        diff[j] = diff.get(j, 0) - e

    for tick, _t, m in ev:
        t += (tick - pt) * tempo / 1e6 / tpb
        pt = tick
        y = m.type
        if y == 'set_tempo':
            tempo = m.tempo
        elif y == 'control_change':
            if m.control == 7:
                vol[m.channel] = m.value
            elif m.control == 11:
                esp[m.channel] = m.value
        elif y == 'note_on' or y == 'note_off':
            k = (m.channel, m.note)
            if k in on:
                chiudi(k, t)
            if y == 'note_on' and m.velocity and m.channel != 3:
                a = (m.velocity * vol[m.channel] * esp[m.channel] / 127.0 ** 3) ** 2
                if a > 0:
                    on[k] = (t, a * a)
    for k in list(on):
        chiudi(k, t)
    if not diff:
        return None
    s = 0.0
    v = []
    for i in range(max(diff) + 1):
        s += diff.get(i, 0)
        if s > 1e-9:
            v.append(s)
    if len(v) < 20:
        return None
    v.sort()
    return 10 * math.log10(v[int(len(v) * .99)])


def _fattore(player):
    player._f384 = 1.0
    player._da384 = set()
    try:
        if _spenta() or not getattr(player, 'is_expander', False):
            return
        c = carico(player._events, player.ticks_per_beat)
        if c is None:
            return
        try:
            soglia = float(_conf('patch_384_soglia', str(_SOGLIA)))
        except ValueError:
            soglia = _SOGLIA
        giu = max(0.0, min(_MASSIMO, c - soglia))
        player._f384 = 10 ** (-giu / 40.0)
        print('[384] carico %+.1f dB, canali giu di %.1f dB (x%.2f)' % (c, giu, player._f384))
    except Exception as e:
        print('[384] carico:', e)


def _scala(player, val):
    f = getattr(player, '_f384', 1.0)
    if f >= 1.0 or val <= 0:
        return val
    return max(1, int(round(val * f)))


def _azzera(dati):
    d = bytes(dati)
    if d[:1] == b'\xF0':
        d = d[1:]
    return (d[:1] == b'\x7E' and d[2:4] in (b'\x09\x01', b'\x09\x03')) or \
        (d[:1] == b'\x41' and d[4:7] == b'\x40\x00\x7F')


def apply():
    if _spenta() or not _soncini():
        return False
    import moduli.expander_midi as em
    import moduli.fluidsynth_player as fp
    S = em._SynthExpander
    P = fp.FluidSynthPlayer
    for C, n in ((S, 'cc'), (S, 'noteon'), (P, 'load')):
        if not hasattr(C, '_o384_' + n):
            setattr(C, '_o384_' + n, C.__dict__[n])
    o_cc, o_on, o_load = S._o384_cc, S._o384_noteon, P._o384_load

    def cc(self, ch, num, val):
        if num == 7:
            p = self.player
            da = getattr(p, '_da384', None)
            if da:
                da.discard(ch)
            val = _scala(p, val)
        return o_cc(self, ch, num, val)

    def noteon(self, ch, key, vel):
        da = getattr(self.player, '_da384', None)
        if da and ch in da:
            da.discard(ch)
            if not self.player.channel_muted[ch]:
                o_cc(self, ch, 7, _scala(self.player, self.player.channel_volumes[ch]))
        return o_on(self, ch, key, vel)

    def load(self, *a, **k):
        r = o_load(self, *a, **k)
        if r:
            _fattore(self)
        return r

    S.cc, S.noteon, P.load = cc, noteon, load

    U = em._UscitaMIDI
    if not hasattr(U, '_o384_sysex'):
        U._o384_sysex = U.__dict__['sysex']
    o_sx = U._o384_sysex

    def sysex(self, dati, istante=None):
        r = o_sx(self, dati, istante=istante)
        try:
            p = em._player
            if p is not None and getattr(p, 'out', None) is self and getattr(p, '_f384', 1.0) < 1.0 and _azzera(dati):
                p._da384 = set(range(16))
        except Exception:
            pass
        return r

    U.sysex = sysex
    print('[384] attiva')
    return True


def revert():
    pass


try:
    apply()
except Exception as _e:
    print('patch 384: %s' % _e)
