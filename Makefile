.PHONY: all firmware pdfs

all: firmware pdfs

firmware:
	./build-firmware.sh

pdfs:
	./build-pdfs.sh
