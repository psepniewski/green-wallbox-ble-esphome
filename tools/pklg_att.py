#!/usr/bin/env python3
"""Wypisuje ruch GATT (ATT) z logu Bluetooth iPhone'a (plik .pklg z sysdiagnose).

Użycie:
    python3 pklg_att.py bluetoothd-hci-latest.pklg

Pokazuje zapisy (WRITE_REQ/CMD), powiadomienia (NOTIFY), odczyty i błędy,
z treścią jako tekst, gdy to JSON/ASCII. Uchwyt 0x002f to zwykle komendy (1403),
0x0031 odpowiedzi (1404), 0x002c pomiary (1402) – w innych urządzeniach może się różnić.
"""
import datetime
import struct
import sys

OPS = {0x01: 'ERROR', 0x0a: 'READ_REQ', 0x0b: 'READ_RSP', 0x0d: 'READ_BLOB_RSP',
       0x12: 'WRITE_REQ', 0x13: 'WRITE_RSP', 0x16: 'PREP_WRITE_REQ', 0x18: 'EXEC_WRITE_REQ',
       0x1b: 'NOTIFY', 0x1d: 'INDICATE', 0x52: 'WRITE_CMD'}


def records(path):
    d = open(path, 'rb').read()
    i = 0
    while i + 13 <= len(d):
        ln = struct.unpack('>I', d[i:i + 4])[0]
        if ln < 9 or i + 4 + ln > len(d):
            break
        ts = struct.unpack('>Q', d[i + 4:i + 12])[0]
        yield ts, d[i + 12], d[i + 13:i + 4 + ln]
        i += 4 + ln


def fmt_ts(ts):
    sec, usec = ts >> 32, ts & 0xffffffff
    return datetime.datetime.fromtimestamp(sec).strftime('%H:%M:%S') + '.%03d' % (usec // 1000)


def att_pdus(path):
    bufs = {}
    for ts, typ, data in records(path):
        if typ not in (2, 3) or len(data) < 4:   # 2 = ACL wysłane, 3 = ACL odebrane
            continue
        hdr, length = struct.unpack('<HH', data[:4])
        handle, pb = hdr & 0xfff, (hdr >> 12) & 3
        key = (typ, handle)
        payload = data[4:4 + length]
        if pb in (0, 2):
            bufs[key] = bytearray(payload)
        elif key in bufs:
            bufs[key] += payload
        else:
            continue
        b = bufs[key]
        if len(b) < 4:
            continue
        l2len, cid = struct.unpack('<HH', b[:4])
        if len(b) < 4 + l2len:
            continue
        pdu = bytes(b[4:4 + l2len])
        del bufs[key]
        if cid == 4 and pdu:
            yield ts, 'TX' if typ == 2 else 'RX', pdu


def main():
    for path in sys.argv[1:]:
        for ts, direction, pdu in att_pdus(path):
            op = pdu[0]
            if op not in OPS:
                continue
            has_handle = op not in (0x0b, 0x0d, 0x13, 0x19)
            handle = struct.unpack('<H', pdu[1:3])[0] if has_handle and len(pdu) >= 3 else None
            val = pdu[5:] if op == 0x16 else (pdu[3:] if has_handle else pdu[1:])
            printable = sum(32 <= c < 127 for c in val)
            text = val.decode('ascii', 'replace') if val and printable > 0.7 * len(val) else val.hex()
            h = 'h=0x%04x' % handle if handle is not None else ''
            print(fmt_ts(ts), direction, OPS[op], h, text[:400])


if __name__ == '__main__':
    main()
