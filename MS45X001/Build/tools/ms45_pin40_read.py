#!/usr/bin/env python3
"""Liest die vom Testpatch kopierten Register ueber K-Line und zeigt gekippte Bits.
Aufruf: python3 ms45_pin40_read.py COM3     (pip install pyserial; Patch-Datei im selben Ordner)
NICHT am Fahrzeug erprobt."""
import sys, time
from ms45_pin40_test_patch import layout, CNT

def frame(data):
    f = bytes([0xB8, 0x12, 0xF1, len(data)]) + bytes(data)
    x = 0
    for v in f: x ^= v
    return f + bytes([x])

def request(port, data):
    port.reset_input_buffer()
    f = frame(data); port.write(f)
    if port.read(len(f)) != f: raise IOError("kein K-Line-Echo")
    head = port.read(4)
    if len(head) < 4: raise IOError("keine Antwort")
    body = port.read(head[3] + 1)
    x = 0
    for v in head + body: x ^= v
    if len(body) != head[3] + 1 or x: raise IOError("Antwort fehlerhaft")
    if body[0] != data[0] + 0x40: raise IOError("abgelehnt: " + body[:-1].hex())
    return body[:-1]

ITEMS = [(n, p, w) for n, _, w, p in layout()] + [("Zaehler", CNT, 2)]

def define():
    d, pos = [0x2C, 0xF0], 1
    for _, adr, w in ITEMS:
        d += [0x03, pos, w, adr >> 16, (adr >> 8) & 0xFF, adr & 0xFF]; pos += w
    return d

def read(port):
    r, out, i = request(port, [0x21, 0xF0])[2:], {}, 0
    for n, _, w in ITEMS:
        out[n] = int.from_bytes(r[i:i + w], "big"); i += w
    return out

def main(name):
    import serial
    port = serial.Serial(name, 9600, parity="E", timeout=1)
    request(port, define())
    def sample():
        s = []
        for _ in range(10):
            s.append(read(port)); time.sleep(0.05)
        noisy = {n: 0 for n, _, _ in ITEMS}
        for v in s:
            for n in noisy: noisy[n] |= v[n] ^ s[0][n]
        return s[-1], noisy
    input("Pin 40 OHNE Spannung, Zuendung ein, dann Enter ")
    a, na = sample()
    input("12 V an Pin 40 anlegen, dann Enter ")
    b, nb = sample()
    input("12 V wieder weg, dann Enter ")
    c, nc = sample()
    if a["Zaehler"] == c["Zaehler"]: print("WARNUNG: Zaehler steht, laeuft der Patch?")
    found = False
    for n, _, _ in ITEMS[:-1]:
        m = (a[n] ^ b[n]) & ~(a[n] ^ c[n]) & ~(na[n] | nb[n] | nc[n])
        if m:
            found = True
            print("%-14s Maske 0x%X  ohne: 0x%X  mit 12 V: 0x%X" % (n, m, a[n], b[n]))
            idx = [x[0] for x in ITEMS].index(n)
            for bit in range(32):
                if m >> bit & 1:
                    print("   XDF: c_lpg_port_idx = %d, c_lpg_port_mask = 0x%08X, c_lpg_pin_act = %d"
                          % (idx, 1 << bit, b[n] >> bit & 1))
    if not found: print("Kein Bit folgt der Spannung.")

if __name__ == "__main__":
    if len(sys.argv) != 2: sys.exit(__doc__)
    main(sys.argv[1])
