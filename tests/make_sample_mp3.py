#!/usr/bin/env python3
"""Write a small synthetic MP3 with an ID3v2.3 tag, so the tag editor can be tried without a real song.

usage: python3 tests/make_sample_mp3.py [output.mp3]      (default: song.mp3)

The file holds the six frames the editor understands (TIT2 TPE1 TALB TYER TCON COMM),
64 bytes of padding, and 40 fake MPEG audio frames (they are only bytes, not real sound).
"""
import struct
import sys


def syncsafe(n):
    """4 bytes, 7 bits each (the same maths as view.c and edit.c)"""
    return bytes([(n >> 21) & 127, (n >> 14) & 127, (n >> 7) & 127, n & 127])


def frame(frame_id, data):
    """frame = 4-byte id + 4-byte size (all 8 bits) + 2 flag bytes + data"""
    return frame_id.encode() + struct.pack('>I', len(data)) + b'\0\0' + data


def text(s):
    return b'\0' + s.encode('latin-1')            # first byte 0 = ISO-8859-1 text


def build(title='Believer', artist='Imagine Dragons', album='Evolve', year='2017', genre='Rock', comment='My Favourite Song'):
    frames = (frame('TIT2', text(title)) + frame('TPE1', text(artist)) + frame('TALB', text(album)) +
              frame('TYER', text(year)) + frame('TCON', text(genre)) +
              frame('COMM', b'\0eng\0' + comment.encode('latin-1')))        # comment = encoding, language, 0, text
    padding = b'\0' * 64
    header = b'ID3\x03\x00\x00' + syncsafe(len(frames) + len(padding))      # ID3, version 2.3.0, flags, size
    audio = b''.join(b'\xff\xfb\x90\x00' + bytes([i % 251]) * 413 for i in range(40))
    return header + frames + padding + audio


if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else 'song.mp3'
    with open(out, 'wb') as fh:
        fh.write(build())
    print('wrote', out)
