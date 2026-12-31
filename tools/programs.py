"""Factory programs: (name, changes from the defaults). Choice values are written by name."""
P = dict


def env(a, d, s, n=1):
    return {'a%d' % n: a, 'd%d' % n: d, 's%d' % n: s}


def osc(n, col=None, octv=None, tune=None):
    r = {}
    if col is not None:
        r['o%dcol' % n] = col
    if octv is not None:
        r['o%doct' % n] = octv
    if tune is not None:
        r['o%dtune' % n] = tune
    return r


def mx(dest, src, amt=100):
    return {'mx_' + dest: src, 'md_' + dest: amt}


def m(*parts, **kw):
    r = {}
    for p in parts:
        r.update(p)
    r.update(kw)
    return r


PROGRAMS = [
    ('Init', {}),
    ('Cellar Bass', m(**osc(2, .6, '-1'), **osc(3, .6, '-1'), **osc(4, 5, '-1'), **env(.6, 3.9, 1.1), **env(.6, 3.9, 8.0, 2),
                      m2=8.3, m3=10, m4=1.5, fcut=1.4, fres=.6, fmode=0, fc1=5, fkb=5, rate=5)),
    ('Tin Keys', m(**osc(2, 3.3, '+1'), **osc(3, 9.4, '0'), **osc(4, 0, '+1'), **env(1.1, 5.6, 1), **env(.6, 5, 0, 2),
                   m2=6.1, m3=6.7, m4=6.7, fcut=9.4, fres=1.1, fc1=2.8, fkb=2.2)),
    ('Round Brass', m(**osc(2, 8.9, '0'), **osc(3, 8.3, '0'), **osc(4, 9, '-1'), **env(1.7, 5, .6), **env(3.3, 5.6, .6, 2),
                      cm3='CM 2', m2=8.3, m3=8.3, m4=8.3, mnoise=1.1, fcut=6.7, fres=3.3, fc1=1.9, fkb=1.0, o3tune=.06)),
    ('Air Raid', m(**osc(2, 9.4, '+1'), **osc(3, 9.4, '+1'), **osc(4, 0, '+1'), **env(.6, 3.3, 8.3), **env(2.8, 3.9, 9.4, 2),
                   o1range='LO', o1tune=1.7, o1sens=8.3, mixup=-5, cm2='KB1+MIX', cm3='KB2+MIX',
                   m2=6.7, m3=6.7, fcut=3.3, fres=6.7, fc1=-5, fc2=-1.5, fkb=-2.5, vca='ENV 2')),
    # basses
    ('Basement Door', m(**osc(2, 6.7, '-1'), **osc(3, 3.3, '-1'), cm3='CM 2', o3tune=.08, fcut=3.6, fres=2.5, fc1=3, **env(0, 4.5, 3, 2),
                        **env(0, 5, 8), fkb=2)),
    ('Rubber Stair', m(**osc(2, 3.3, '-1'), **osc(3, 0, '-1'), cm3='CM 2', fcut=2.2, fres=6, fc1=3.6, **env(0, 3.6, 1, 2),
                       **env(0, 4.5, 6), glide=2.5, fkb=2.5)),
    ('Sub Kettle', m(**osc(2, 0, '-1'), **osc(3, 3.3, '-1'), cm3='CM 2', m3=4, fcut=3.4, fc1=1.5, **env(0, 5.5, 5, 2), **env(0, 6, 8))),
    ('Iron Pluck', m(**osc(2, 6.7, '-1'), **osc(3, 6.7, '0'), cm3='CM 2', fcut=2.4, fres=4, fc1=4, **env(0, 4.5, 0, 2), **env(0, 5.8, 1.5), preamp=4, extlv=4)),
    ('Drain Pipe', m(**osc(2, 10, '-1'), **osc(3, 3.3, '-1'), **osc(4, 0, '0'), cm3='CM 2', fcut=4.5, fres=5, modu=8.2, **env(0, 4.8, 5), **env(0, 4, 2, 2))),
    # leads
    ('Reed Lantern', m(**osc(2, 3.3, '0'), **osc(3, 6.7, '0'), cm3='CM 2', o3tune=.1, fcut=5.6, fres=4, fc1=1.8, **env(2, 5, 6, 2), **env(1.5, 5, 8),
                       glide=2, mx_o2cv='Osc 1', md_o2cv=3, o1range='LO', o1tune=8.2, o1wave='Tri')),
    ('Fifth Horn', m(**osc(2, 6.7, '0'), **osc(3, 6.7, '0'), cm3='CM 2', o3tune=7.02, fcut=4.8, fres=2.5, fc1=2.6, **env(3.6, 5, 6, 2),
                     **env(2.6, 5, 8), space=3, ssize=6)),
    ('Sharp Wire', m(**osc(2, 10, '0'), **osc(3, 8.3, '+1'), cm3='CM 2', o3tune=-.07, fcut=6.8, fres=5.5, fc1=1.5, glide=3, **env(0, 6, 8),
                     preamp=6, extlv=5)),
    ('Hollow Flute', m(**osc(2, 0, '+1'), **osc(3, 0, '0'), cm3='CM 2', m3=2, mnoise=1.4, fcut=5.2, fres=2, fc1=1, **env(3.5, 5, 7), **env(4, 5, 6, 2),
                       mx_o2cv='Osc 1', md_o2cv=1.5, o1range='LO', o1tune=7.9, o1wave='Tri', space=3)),
    ('Jaw Spring', m(**osc(2, 8.3, '-1'), **osc(3, 8.3, '-1'), cm3='CM 2', fcut=3, fres=8, fc1=4.5, **env(0, 5, 0, 2), **env(0, 5.8, 4))),
    # keys and bells
    ('Toy Clavier', m(**osc(2, 3.3, '+1'), **osc(3, 3.3, '+1'), cm3='CM 2', o3tune=12, fcut=7, fc1=1, **env(0, 5.8, 1.5), **env(0, 4.5, 0, 2))),
    ('Plectrum Box', m(**osc(2, 10, '0'), **osc(3, 3.3, '+1'), cm3='CM 2', fcut=5.5, fres=3, fc1=3, **env(0, 4.6, 0, 2), **env(0, 6, 1.5), rel='On', velamp=6)),
    ('Glass Chimes', m(**osc(2, 0, '+1'), **osc(3, 0, '+1'), **osc(4, 10, '+1'), cm3='CM 2', o3tune=6, o4tune=10, fcut=7.5, fc1=1, modu=7.4,
                       **env(0, 7.4, 1), **env(0, 5, 0, 2), space=4, ssize=7)),
    ('Ring Temple', m(**osc(2, 0, '0'), **osc(3, 3.3, '0'), **osc(4, 10, '0'), cm3='CM 2', o4tune=6.4, modu=7.5, fcut=6, fres=2, fc1=2,
                      **env(0, 7.4, 0), **env(0, 6, 0, 2), space=4.5, ssize=8)),
    ('Cracked Bell', m(**osc(2, 0, '0'), **osc(3, 0, '+1'), **osc(4, 10, '+1'), cm3='CM 2', o3tune=4.3, mx_o2cv='Osc 3', md_o2cv=16, fcut=7,
                       fc1=1.5, **env(0, 6.8, 0), **env(0, 5.5, 0, 2), space=3)),
    ('Anvil Choir', m(**osc(2, 3.3, '0'), **osc(3, 6.7, '0'), **osc(4, 0, '0'), o4tune=3.7, modu=7.2, fcut=5.8, fres=3.5, **env(4.5, 6, 6), **env(5, 6, 5, 2),
                      fc1=1.6, space=5, ssize=8)),
    # pads and drones
    ('Slow Harbour', m(**osc(2, 6.7, '0'), **osc(3, 6.7, '0'), o3tune=.09, fcut=3.8, fres=2, fc1=2, **env(6.5, 7, 8), **env(7.5, 7.5, 6, 2),
                       drift=4, space=5, ssize=8)),
    ('Two Sirens', m(**osc(2, 3.3, '0'), **osc(3, 3.3, '0'), o1range='LO', o1tune=2.6, o1wave='Tri', o1sens=2, mixup=-.9, cm2='KB1+MIX',
                     cm3='KB2+MIX', fcut=6.5, fres=3, fc1=1, **env(5, 6, 8), glide=5, space=4)),
    ('Cold Turbine', m(**osc(2, 8.3, '-1'), **osc(3, 8.3, '0'), **osc(4, 0, 'LO'), o3tune=.12, cm4='Manual', m4=0, fcut=4, fres=7, fc1=0, fc2=-1.6,
                       **env(6, 7, 9), modu=2.5, drift=5, space=5, ssize=9)),
    ('Tremolo Tide', m(**osc(2, 3.3, '0'), **osc(3, 6.7, '0'), **osc(4, 10, 'LO'), o4tune=2.6, cm4='Manual', modu=4.6, fcut=5.4, fc1=1,
                       **env(3, 6, 8), **env(3, 6, 6, 2), space=4)),
    ('Undertow', m(**osc(2, 6.7, '-1'), **osc(3, 6.7, '-1'), cm3='CM 2', o3tune=.11, mnoise=2, fcut=2.8, fres=6, fc1=-1.2, o1range='LO',
                   o1tune=2.0, o1wave='Tri', **env(5, 7, 9), space=4)),
    # sampler, noise and effects
    ('Staircase', m(**osc(2, 3.3, '0'), **osc(3, 3.3, '-1'), o1range='LO', o1tune=4.6, o1wave='Saw', mixlo=2.2, cm2='KB1+MIX', cm3='CM 2',
                    fcut=5.5, fres=4, fc1=1, sync='1/8', **env(0, 6, 8), space=3)),
    ('Burble Machine', m(**osc(2, 6.7, '-1'), **osc(3, 3.3, '0'), cm3='CM 2', o1range='HI', o1tune=2.1, o1wave='Tri', fc2=2.6, fcut=4.2, fres=7.5,
                         fc1=0, rate=7, **env(0, 6, 8), mx_shtrig='Internal')),
    ('Dice Melody', m(**osc(2, 3.3, '0'), **osc(3, 0, '+1'), o1range='HI', o1tune=4.3, o1wave='Tri', mixlo=1.2, cm2='KB1+MIX', cm3='CM 2',
                      sync='1/16', fcut=5, fres=5, fc1=2.5, **env(0, 3, 0, 2), **env(0, 5, 8), mx_env2trig='S&H Clock', space=4)),
    ('Surf Break', m(mnoise=9, m2=0, m3=0, fcut=4.4, fres=2.5, fc1=-4, o1range='LO', o1tune=1.3, o1wave='Tri', fkb=0, **env(6, 8, 8), space=5,
                     ssize=8)),
    ('Far Thunder', m(mnoise=10, m2=0, m3=0, fcut=1.1, fres=4, fc1=1.5, fc2=2.2, rate=7.5, fkb=0, **env(2, 8.5, 0), **env(1, 8, 0, 2), preamp=6,
                      extlv=6, space=6, ssize=9)),
    ('Tin Snare', m(**osc(2, 0, '0'), preamp=4, extlv=5, m2=5, m3=0, mnoise=10, cm3='CM 2', fcut=6.6, fres=2, fmode=5, fc1=1.5, **env(0, 5.2, 0), **env(0, 3.6, 0, 2), rel='On')),
    ('Skin Tom', m(**osc(2, 0, '-1'), m3=0, mnoise=2.5, fcut=4, fres=4, fc1=1.5, **env(0, 5.8, 0), **env(0, 3.8, 0, 2), mx_o2cv='Env 2', md_o2cv=30)),
    ('Feedback Animal', m(**osc(2, 6.7, '-1'), **osc(3, 3.3, '0'), fcut=3.6, fres=7, fc1=2.2, mx_fcvx='Filter Out', md_fcvx=45, mx_o3cv='Amp Out',
                          md_o3cv=25, **env(0, 6, 8), **env(1, 5.5, 3, 2), preamp=5, extlv=4)),
    ('Patch Storm', m(**osc(2, 3.3, '0'), **osc(3, 8.3, '0'), **osc(4, 0, '0'), mx_o4cv='Osc 1', md_o4cv=40, mx_modsrc='Osc 4', modu=6.8,
                      mx_vcacv='Env 1', o1range='HI', o1tune=3, mixlo=-1, cm2='KB1+MIX', fcut=6, fres=4, **env(0, 6, 7))),
    ('Seventeen Steps', m(**osc(2, 3.3, '0'), **osc(3, 6.7, '0'), cm3='CM 2', kpo=17, o3tune=.07, fcut=5.5, fres=3, fc1=2.4, **env(0, 5, 3, 2),
                          **env(0, 5.5, 7), space=3)),
]
