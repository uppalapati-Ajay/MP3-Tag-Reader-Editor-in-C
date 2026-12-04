# MP3 Tag Reader / Editor  -  build with:  make      test with:  make test
TARGET := a.out
SRC    := main.c view.c edit.c
CFLAGS := -Wall -Wextra -pedantic -O2

all: $(TARGET)

$(TARGET): $(SRC) mp3.h
	gcc $(CFLAGS) $(SRC) -o $(TARGET)

# builds a throw-away sample MP3, runs every option, and checks the file with an independent Python ID3 reader
test: $(TARGET)
	python3 tests/test_mp3tag.py ./$(TARGET)

# makes song.mp3 so you can try  ./a.out -v song.mp3  without a real song
sample:
	python3 tests/make_sample_mp3.py song.mp3

clean:
	rm -f $(TARGET) temp.mp3 song.mp3

.PHONY: all test sample clean
