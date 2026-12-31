"""Set each program's Volume so the loudest 400 ms of the check chord sits at the same level. Writes tools/gains.json.
Run after building the shim (python tests/test.py build). Volume law: amplitude ~ vol^2."""
import json
import sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tests'))
sys.path.insert(0, str(ROOT / 'tools'))
from lib import PROGRAMS, Syn, loud   # noqa: E402

AIM = -16.0
gains = {}
for k, (name, _) in enumerate(PROGRAMS):
    vol = 7.0
    for _ in range(4):
        s = Syn(program=k, vol=vol)
        s.run(0.1)
        s.on(36, 43, 48, 52, vel=100 / 127)
        l, r = s.run(8.0)
        L = loud((l + r) / 2)
        if L < -80:
            break
        err = AIM - L
        vol = float(np.clip(vol * 10 ** (err / 40), 0.5, 10))
    peak = max(np.abs(l).max(), np.abs(r).max())
    gains[name] = round(vol, 2)
    print('%-18s %6.1f dB  peak %.2f  vol %.2f' % (name, L, peak, vol))
(ROOT / 'tools' / 'gains.json').write_text(json.dumps(gains, indent=1) + '\n', newline='\n')
