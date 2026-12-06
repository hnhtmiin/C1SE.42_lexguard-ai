"""Run PyMuPDF's Tesseract engine in a separate Python process."""

import sys

import pymupdf


def main() -> None:
    language, tessdata = sys.argv[1:]
    source = pymupdf.Pixmap(sys.stdin.buffer.read())
    pixmap = pymupdf.Pixmap(pymupdf.csRGB, source)
    pixmap.set_dpi(300, 300)
    pdf = pixmap.pdfocr_tobytes(language=language, tessdata=tessdata)
    with pymupdf.open(stream=pdf, filetype="pdf") as document:
        text = document[0].get_text().strip()
    sys.stdout.buffer.write(text.encode("utf-8"))


if __name__ == "__main__":
    main()
