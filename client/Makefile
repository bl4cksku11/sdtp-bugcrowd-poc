CWD := $(shell pwd)

UID := $(shell id -u)
GID := $(shell id -g)

GOOS?= linux
GOARCH?= amd64
GITTAG := $(shell git describe --abbrev=0 --tags)
SDTPTAG := sdtp-$(GITTAG)

GOSRC := $(shell find src/sdtp -name '*.go')

PANDOC = docker run --rm -v $(CWD):/work -w /work --user=$(UID):$(GID) pandoc/latex pandoc

bin: bin/sdtp

all: bin doc

bin/sdtp: $(GOSRC)
	cd src/sdtp && \
        CGO_ENABLED=0 GOPATH=$(CWD) GO111MODULE=on \
        go install -v -ldflags "-s -X 'main.VERSION=$(GITTAG)'" .

bin/windows_amd64/sdtp.exe: $(GOSRC)
	cd src/sdtp && \
        CGO_ENABLED=0 GOPATH=$(CWD) GO111MODULE=on GOOS=windows \
        go install -v -ldflags "-s -X 'main.VERSION=$(GITTAG)'" .

doc/%.1.md: man/man1/%.1
	$(PANDOC) $< -o $@

doc/%.1.pdf: man/man1/%.1
	groff -Tps -man $< | ps2pdf - $@

doc/%.1.docx: man/man1/%.1
	$(PANDOC) $< -o $@

doc/%.1.txt: man/man1/%.1
	groff -Tutf8 -man $< | col -bx > $@

doc: doc/sdtp.1.md doc/sdtp.1.pdf doc/sdtp.1.docx doc/sdtp.1.txt

dist:
	rm -fr $(SDTPTAG)
	mkdir $(SDTPTAG)
	mkdir $(SDTPTAG)/bin
	if [ -e bin/sdtp ];						\
		then cp bin/sdtp $(SDTPTAG)/bin;			\
	fi
	if [ -e bin/$(GOOS)_$(GOARCH)/sdtp ];				\
		then cp bin/$(GOOS)_$(GOARCH)/sdtp $(SDTPTAG)/bin;	\
	fi
	cp -r man $(SDTPTAG)
	cp doc/sdtp.1.txt $(SDTPTAG)/README
	cp doc/sdtp.1.pdf $(SDTPTAG)
	cp LICENSE.pdf $(SDTPTAG)
	tar cvzf $(SDTPTAG)-$(GOOS)-$(GOARCH).tar.gz $(SDTPTAG)
	rm -fr $(SDTPTAG)

windows-dist:
	rm -f $(SDTPTAG)-windows-$(GOARCH).zip
	rm -fr $(SDTPTAG)
	mkdir $(SDTPTAG)
	cp bin/windows_$(GOARCH)/sdtp.exe doc/sdtp.1.pdf $(SDTPTAG)
	cp doc/sdtp.1.txt $(SDTPTAG)/README
	cp LICENSE.pdf $(SDTPTAG)
	zip -rp $(SDTPTAG)-windows-$(GOARCH).zip $(SDTPTAG)
	rm -fr $(SDTPTAG)
