<div align="center">

<img src="assets/banner.svg" alt="MP3 Tag Reader and Editor in C" width="100%"/>

### Read and edit the **song information hidden inside an MP3**, in pure C, **without touching the audio**.

![language](https://img.shields.io/badge/language-C-19e3ff?style=for-the-badge&logo=c&logoColor=white)
![format](https://img.shields.io/badge/tags-ID3v2.3-b36bff?style=for-the-badge)
![tests](https://img.shields.io/badge/automated%20checks-136%20passed-3dffb5?style=for-the-badge)
![audio](https://img.shields.io/badge/audio%20bytes%20changed-0-ffb21f?style=for-the-badge)
![license](https://img.shields.io/badge/license-MIT-97ca00?style=for-the-badge)
![interface](https://img.shields.io/badge/interface-command%20line-ff2fa8?style=for-the-badge)

[**Live demo**](#-live-demo) · [**Options**](#-options) · [**Inside an MP3**](#-inside-an-mp3) · [**Tag size**](#-tag-size) · [**Editing**](#-editing) · [**How -v works**](#-how--v-works) · [**Build and run**](#-build-and-run) · [**Next steps**](#-next-steps)

</div>

<p align="center"><img src="assets/divider.svg" alt="" width="100%"/></p>

<sub>Every picture on this page is an animated SVG that loops by itself (no video, no JavaScript). View this page on github.com in a normal browser to see them move.</sub>

<p align="center"><img src="assets/features.svg" alt="MP3 tag editor features: view tags, edit tags, binary file input and output, ID3 size decoding, audio untouched, clear errors" width="100%"/></p>


<p align="center"><img src="assets/h-demo.svg" alt="01 Live demo" width="100%"/></p>

<a id="-live-demo"></a>

Real commands, real output. This terminal shows what the program printed when I ran it on a test file.

<p align="center"><img src="assets/terminal.svg" alt="Animated terminal: viewing tags, editing the title, editing the other tags, the result, bad input and help" width="100%"/></p>

```console
$ ./a.out -v song.mp3

================================
       MP3 TAG INFORMATION
================================
ID3 Version : ID3v2.3.0
ID3 Tag Size : 188 bytes
--------------------------------
Title : Believer
Artist : Imagine Dragons
Album : Evolve
Year : 2017
Genre : Rock
Comment : My Favourite Song

$ ./a.out -e song.mp3 -t Thunder Road Remix
Tag updated successfully
```

> **No song handy?** `make sample` writes a small test file, `song.mp3`, with a real ID3v2.3 tag and fake audio bytes. It is only for trying the tool, it does not play.

<p align="center"><img src="assets/divider.svg" alt="" width="100%"/></p>


<p align="center"><img src="assets/h-options.svg" alt="02 Options" width="100%"/></p>

<a id="-options"></a>

<p align="center"><img src="assets/options.svg" alt="Six options: -t title TIT2, -A artist TPE1, -a album TALB, -y year TYER, -c genre TCON, -C comment COMM" width="100%"/></p>

| Command | What it does |
|---|---|
| `./a.out -v song.mp3` | **View** all six tags |
| `./a.out -e song.mp3 -t New Title` | **Edit** the title (frame `TIT2`) |
| `./a.out -e song.mp3 -A New Artist` | Edit the artist (`TPE1`) |
| `./a.out -e song.mp3 -a New Album` | Edit the album (`TALB`) |
| `./a.out -e song.mp3 -y 2026` | Edit the year (`TYER`) |
| `./a.out -e song.mp3 -c Rock` | Edit the genre (`TCON`) |
| `./a.out -e song.mp3 -C New Comment` | Edit the comment (`COMM`) |
| `./a.out --help` | Show help (`-h`, `--h` and `-help` work too) |

Several words after an option are joined with spaces, so no quotes are needed.

<p align="center"><img src="assets/divider.svg" alt="" width="100%"/></p>


<p align="center"><img src="assets/h-anatomy.svg" alt="03 Inside an MP3" width="100%"/></p>

<a id="-inside-an-mp3"></a>

An MP3 starts with an **ID3 tag**, and the song itself (the MPEG audio frames) comes after it. The tag is a 10-byte header followed by **frames**. Each frame has a 4-letter name, a size, two flag bytes and its data.

<p align="center"><img src="assets/anatomy.svg" alt="Animated map of an MP3: the ID3 tag, its 10-byte header, and the TIT2 frame, byte by byte" width="100%"/></p>

| Part | Bytes | Meaning |
|---|---|---|
| Header: signature | `49 44 33` | the letters `ID3` |
| Header: version | `03 00` | ID3v2.3.0 |
| Header: flags | `00` | none used |
| Header: size | `00 00 01 3C` | the tag is 188 bytes (see the next section) |
| Frame: ID | `54 49 54 32` | `TIT2`, the title |
| Frame: size | `00 00 00 09` | 9 bytes of data |
| Frame: flags | `00 00` | none used |
| Frame: data | `00` + `42 65 6C 69 65 76 65 72` | encoding byte `0`, then the text `Believer` |

<p align="center"><img src="assets/divider.svg" alt="" width="100%"/></p>


<p align="center"><img src="assets/h-size.svg" alt="04 Tag size" width="100%"/></p>

<a id="-tag-size"></a>

The size in the header is stored in a special way: **4 bytes, but only 7 bits of each byte count**. The first bit is always 0. `view.c` and `edit.c` decode it by shifting each byte and adding:

```c
size = (b[0] & 127) << 21 | (b[1] & 127) << 14 | (b[2] & 127) << 7 | (b[3] & 127);
/* 00 00 01 3C  ->  0 + 0 + 128 + 60  =  188 */
```

<p align="center"><img src="assets/size.svg" alt="Animated: the bytes 00 00 01 3C are shifted by 21, 14, 7 and 0 bits and added to give 188" width="100%"/></p>

Frame sizes are different: they use all 8 bits, so `00 00 00 09` is simply 9. When an edit changes the tag, `edit.c` runs the same maths in reverse to write the new size back into the header.

<p align="center"><img src="assets/divider.svg" alt="" width="100%"/></p>


<p align="center"><img src="assets/h-edit.svg" alt="05 Editing" width="100%"/></p>

<a id="-editing"></a>

An MP3 tag cannot simply grow in place, because the audio sits right behind it. So an edit **rebuilds the file**:

<p align="center"><img src="assets/edit.svg" alt="Animated: every frame is copied into temp.mp3, the chosen frame is replaced, the header size is rewritten, song.mp3 is removed and temp.mp3 is renamed" width="100%"/></p>

1. Open `song.mp3` for reading and `temp.mp3` for writing.
2. Copy the header, then walk through the frames. The frame you asked for is written again with the new text. Every other frame is copied unchanged.
3. Copy the padding and **every audio byte** as they are.
4. Go back and write the new tag size into the header.
5. `remove()` the old file and `rename()` the new one to the old name.

If something goes wrong before step 5 (no such frame, no ID3 tag), the original file is left exactly as it was. The program creates `temp.mp3` in the **current folder** while it works.

<p align="center"><img src="assets/stats.svg" alt="MP3 tag editor by the numbers: 649 lines of C, 6 tag fields, 0 audio bytes changed, 0 Valgrind errors, 136 automated checks" width="100%"/></p>

<p align="center"><img src="assets/divider.svg" alt="" width="100%"/></p>


<p align="center"><img src="assets/h-how.svg" alt="06 How -v works" width="100%"/></p>

<a id="-how--v-works"></a>

<p align="center"><img src="assets/pipeline.svg" alt="Animated flow of viewing tags: open, read the header, decode the size, read frames, match frame IDs, print" width="100%"/></p>

```text
mp3-tag-reader-editor-in-c/
├── main.c      reads the command line and calls view or edit
├── mp3.h       the two public functions: view_mp3_tags(), edit_mp3_tag()
├── view.c      get_size(), print_text(), print_comment(), view_mp3_tags()
├── edit.c      get_size_edit(), put_size(), put_tag_size(), copy_bytes(), edit_mp3_tag()
├── Makefile    make, make test, make sample
├── tests/      sample-MP3 generator and the automated test
└── assets/     the animated pictures on this page
```

The same list of frame names is used for viewing and editing: `TIT2`, `TPE1`, `TALB`, `TYER`, `TCON` and `COMM` (the comment has a language field and a short description before the text, and `print_comment()` skips both).

<p align="center"><img src="assets/divider.svg" alt="" width="100%"/></p>


<p align="center"><img src="assets/h-build.svg" alt="07 Build and run" width="100%"/></p>

<a id="-build-and-run"></a>

```bash
git clone https://github.com/uppalapati-Ajay/MP3-Tag-Reader-Editor-in-C.git
cd MP3-Tag-Reader-Editor-in-C

make                         # builds ./a.out  (gcc main.c view.c edit.c -o a.out)
make sample                  # writes song.mp3, a test file with a real ID3v2.3 tag
./a.out -v song.mp3          # view
./a.out -e song.mp3 -t "Hello"   # edit

make test                    # 136 automated checks
```

**How it is tested.** `tests/test_mp3tag.py` builds a fresh sample MP3 for every check, runs the real program, and reads the result back with a **separate ID3 reader written in Python**. It checks that:

- all six options change only their own frame, with short, multi-word and very long text;
- every other frame is untouched and the **audio bytes have the same SHA-256** before and after;
- the size field in the header matches the real file size, and `temp.mp3` is cleaned up;
- every error path prints its message and leaves the file unchanged: no arguments, missing file, a file without an ID3 tag, an unknown option, a missing text, a missing frame.

Seven runs (views, edits and error cases) under `valgrind --leak-check=full` reported **0 errors**.

<p align="center"><img src="assets/divider.svg" alt="" width="100%"/></p>


<p align="center"><img src="assets/h-next.svg" alt="08 Next steps" width="100%"/></p>

<a id="-next-steps"></a>

<p align="center"><img src="assets/roadmap.svg" alt="Roadmap: done items and the next ideas" width="100%"/></p>

What it does not do yet:

- **Only existing frames can be edited.** If a file has no `TYER` frame, `-y` prints `Tag not found` and changes nothing. Creating the missing frame is the next step.
- **ID3v2.3 text only.** Text is read as single-byte characters, so tags stored as UTF-16 (common in ID3v2.4 files) are not decoded.
- **Frames over 10,000 bytes** (album art, for example) are skipped when viewing and copied unchanged when editing. That is safe, but they cannot be shown or edited.
- **Compiler notes.** Building with `-Wall -Wextra` prints 7 warnings, all about ignoring the return value of `fread`. Checking those would also catch a file that ends too early.
- **The help text says `./a.out`**, so build to that name (`make` does).

Ideas and pull requests are welcome.

## License

MIT, see [LICENSE](LICENSE).

<p align="center"><img src="assets/footer.svg" alt="Made by Ajay Chowdary Uppalapati, github.com/uppalapati-Ajay" width="100%"/></p>
