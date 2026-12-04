#!/usr/bin/env python3
"""Black-box tests for the MP3 tag editor.

usage: python3 tests/test_mp3tag.py ./a.out

Every check builds a fresh sample MP3, runs the real program, and then reads the file back with an
independent ID3 parser written here in Python. The audio bytes after the tag must never change.
"""
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_sample_mp3 as mk

EXE = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else './a.out')
passed = failed = 0


def check(cond, what):
    global passed, failed
    if cond:
        passed += 1
    else:
        failed += 1
        print('FAIL:', what)


def parse(path):
    """independent reader: returns (tag_size, {frame_id: text}, audio_bytes)"""
    d = open(path, 'rb').read()
    assert d[:3] == b'ID3'
    size = ((d[6] & 127) << 21) | ((d[7] & 127) << 14) | ((d[8] & 127) << 7) | (d[9] & 127)
    pos, end, out = 10, 10 + size, {}
    while pos + 10 <= end and d[pos] != 0:
        fid, n = d[pos:pos + 4].decode(), int.from_bytes(d[pos + 4:pos + 8], 'big')
        body = d[pos + 10:pos + 10 + n]
        out[fid] = body[5:].decode('latin-1') if fid == 'COMM' else body[1:].decode('latin-1')
        pos += 10 + n
    return size, out, d[end:]


def run(cwd, *args):
    p = subprocess.run([EXE, *args], cwd=cwd, capture_output=True, text=True, timeout=20)
    return p.returncode, p.stdout


work = tempfile.mkdtemp()
try:
    song = os.path.join(work, 'song.mp3')
    open(song, 'wb').write(mk.build())
    size0, tags0, audio0 = parse(song)
    sha0 = hashlib.sha256(audio0).hexdigest()

    # --- view prints every field
    rc, out = run(work, '-v', 'song.mp3')
    check(rc == 0, 'view exit code')
    for want in ('ID3v2.3.0', 'ID3 Tag Size : %d bytes' % size0, 'Title : Believer', 'Artist : Imagine Dragons', 'Album : Evolve',
                 'Year : 2017', 'Genre : Rock', 'Comment : My Favourite Song'):
        check(want in out, 'view shows ' + want)

    # --- each option edits exactly its own frame, keeps the others, keeps the audio, keeps the size field honest
    options = {'-t': ('TIT2', 'Thunder Road Remix'), '-A': ('TPE1', 'Ajay'), '-a': ('TALB', 'Night Drive'),
               '-y': ('TYER', '2026'), '-c': ('TCON', 'Synthwave'), '-C': ('COMM', 'Made by me in C')}
    for flag, (fid, new) in options.items():
        for words in (new.split(), ['x'], ['a very much longer replacement text than any original value ' * 3]):
            open(song, 'wb').write(mk.build())
            rc, out = run(work, '-e', 'song.mp3', flag, *words)
            size, tags, audio = parse(song)
            joined = ' '.join(words)
            check(rc == 0 and 'Tag updated successfully' in out, '%s %r: success message' % (flag, joined[:20]))
            check(tags[fid] == joined, '%s %r: frame changed' % (flag, joined[:20]))
            check(all(tags[k] == v for k, v in tags0.items() if k != fid), '%s: other frames untouched' % flag)
            check(hashlib.sha256(audio).hexdigest() == sha0, '%s: audio bytes identical' % flag)
            check(os.path.getsize(song) == 10 + size + len(audio), '%s: size field matches the file' % flag)
            check(not os.path.exists(os.path.join(work, 'temp.mp3')), '%s: temp.mp3 removed' % flag)

    # --- all six edits in a row, then view
    open(song, 'wb').write(mk.build())
    for flag, (fid, new) in options.items():
        run(work, '-e', 'song.mp3', flag, *new.split())
    size, tags, audio = parse(song)
    check({k: tags[k] for k in ('TIT2', 'TPE1', 'TALB', 'TYER', 'TCON', 'COMM')} ==
          {'TIT2': 'Thunder Road Remix', 'TPE1': 'Ajay', 'TALB': 'Night Drive', 'TYER': '2026', 'TCON': 'Synthwave', 'COMM': 'Made by me in C'}, 'six edits in a row')
    check(hashlib.sha256(audio).hexdigest() == sha0, 'six edits: audio identical')
    rc, out = run(work, '-v', 'song.mp3')
    check('Title : Thunder Road Remix' in out and 'Comment : Made by me in C' in out, 'view after six edits')

    # --- error cases
    rc, out = run(work)
    check(rc == 1 and 'Invalid arguments' in out, 'no arguments')
    rc, out = run(work, '-v', 'missing.mp3')
    check('File not found' in out, 'missing file (view)')
    rc, out = run(work, '-e', 'missing.mp3', '-t', 'x')
    check('File not found' in out, 'missing file (edit)')
    open(os.path.join(work, 'junk.mp3'), 'wb').write(os.urandom(200))
    rc, out = run(work, '-v', 'junk.mp3')
    check('ID3 tag not found' in out, 'not an ID3 file (view)')
    before = open(os.path.join(work, 'junk.mp3'), 'rb').read()
    rc, out = run(work, '-e', 'junk.mp3', '-t', 'x')
    check('ID3 tag not found' in out and open(os.path.join(work, 'junk.mp3'), 'rb').read() == before, 'not an ID3 file (edit) left untouched')
    rc, out = run(work, '-e', 'song.mp3', '-z', 'hi')
    check('Invalid edit option' in out, 'unknown edit option')
    rc, out = run(work, '-e', 'song.mp3', '-t')
    check(rc == 1 and 'Usage' in out, 'edit without text')
    rc, out = run(work, '-v')
    check(rc == 1 and 'Usage' in out, 'view without a file name')
    rc, out = run(work, '-x')
    check('Invalid arguments' in out, 'unknown mode')
    for h in ('-h', '--h', '-help', '--help'):
        rc, out = run(work, h)
        check('MP3 TAG READER / EDITOR' in out, 'help via ' + h)

    # --- a file that has no TYER frame: "Tag not found" and the file is not changed
    import struct
    fr = mk.frame('TIT2', mk.text('Only Title'))
    open(os.path.join(work, 'noyear.mp3'), 'wb').write(b'ID3\x03\x00\x00' + mk.syncsafe(len(fr) + 32) + fr + b'\0' * 32 + b'\xff\xfb\x90\x00' * 50)
    before = open(os.path.join(work, 'noyear.mp3'), 'rb').read()
    rc, out = run(work, '-e', 'noyear.mp3', '-y', '2026')
    check('Tag not found' in out, 'missing frame message')
    check(open(os.path.join(work, 'noyear.mp3'), 'rb').read() == before, 'missing frame: file unchanged')
    check(not os.path.exists(os.path.join(work, 'temp.mp3')), 'missing frame: temp.mp3 removed')
finally:
    shutil.rmtree(work, ignore_errors=True)

print('%d of %d checks passed' % (passed, passed + failed))
sys.exit(0 if failed == 0 else 1)
