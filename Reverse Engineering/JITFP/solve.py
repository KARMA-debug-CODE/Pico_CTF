#!/usr/bin/env python3
import os
import struct
import subprocess
import time
from collections import Counter

checker_offsets = {
    0x11d5:'a', 0x11f2:'b', 0x120f:'c', 0x122c:'d',
    0x1249:'e', 0x1266:'f', 0x1283:'g', 0x12a0:'h',
    0x12bd:'i', 0x12da:'j', 0x12f7:'k', 0x1314:'l',
    0x1331:'m', 0x134e:'n', 0x136b:'o', 0x1388:'p',
    0x13a5:'q', 0x13c2:'r', 0x13df:'s', 0x13fc:'t',
    0x1419:'u', 0x1436:'v', 0x1453:'w', 0x1470:'x',
    0x148d:'y', 0x14aa:'z', 0x14c7:'A', 0x14e4:'B',
    0x1501:'C', 0x151e:'D', 0x153b:'E', 0x1558:'F',
    0x1575:'G', 0x1592:'H', 0x15af:'I', 0x15cc:'J',
    0x15e9:'K', 0x1606:'L', 0x1623:'M', 0x1640:'N',
    0x165d:'O', 0x167a:'P', 0x1697:'Q', 0x16b4:'R',
    0x16d1:'S', 0x16ee:'T', 0x170b:'U', 0x1728:'V',
    0x1745:'W', 0x1762:'X', 0x177f:'Y', 0x179c:'Z',
    0x17b9:'0', 0x17d6:'1', 0x17f3:'2', 0x1810:'3',
    0x182d:'4', 0x184a:'5', 0x1867:'6', 0x1884:'7',
    0x18a1:'8', 0x18be:'9', 0x18db:'_', 0x18f8:'{',
    0x1915:'}'
}

valid_offsets = set(checker_offsets.keys())

int_table = [
    30,22,11,32,25,4,9,7,19,23,5,
    26,18,27,16,1,8,15,2,14,3,13,
    24,21,12,17,6,10,29,28,20,31,0
]

binary = os.path.expanduser('~/ad7e550b')

p = subprocess.Popen(
    [binary, 'A' * 33],
    stdout=subprocess.DEVNULL,
    stderr=subprocess.DEVNULL
)

pid = p.pid

base = None

while base is None:
    try:
        with open('/proc/%d/maps' % pid) as f:
            for line in f:
                if 'ad7e550b' in line:
                    addr = int(line.split('-')[0], 16)
                    if base is None or addr < base:
                        base = addr
    except:
        pass

fd = os.open('/proc/%d/mem' % pid, os.O_RDONLY)

flag = ['?'] * 33

time.sleep(0.2)
t_start = time.time()

for pos in range(33):

    slot = int_table[pos]
    votes = Counter()

    t_end = time.time() + 0.6

    while time.time() < t_end:
        try:
            os.lseek(
                fd,
                base + 0x4120 + slot * 8,
                os.SEEK_SET
            )

            raw = os.read(fd, 8)

            if len(raw) == 8:
                fp = struct.unpack_from('<Q', raw, 0)[0]
                off = fp - base

                if off in valid_offsets:
                    votes[checker_offsets[off]] += 1

        except:
            pass

    best = votes.most_common(1)[0][0] if votes else '?'
    flag[pos] = best

    print(
        'pos %2d slot %2d -> %s %s'
        % (pos, slot, best, votes.most_common(2)),
        flush=True
    )

    elapsed = time.time() - t_start - pos * 1.0
    remaining = 1.0 - elapsed

    if remaining > 0:
        time.sleep(remaining)

os.close(fd)
p.terminate()

print()
print('FLAG:', ''.join(flag))
