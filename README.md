# pdf2img

Convert PDF pages into small JPG or PNG images on macOS and Windows.

- **One dependency:** [PyMuPDF](https://pymupdf.readthedocs.io). You don't need Poppler, Ghostscript or ImageMagick.
- **Interactive:** it opens a small window. If Tk is missing, it asks its questions in the terminal instead.
- **Command line:** you can also run it from a terminal or a script.

## Quick start

1. Install Python 3.9 or newer from <https://www.python.org/downloads/>. On Windows, tick **"Add python.exe to PATH"**.
2. Double-click the launcher for your system:
   - macOS: `Start (Mac).command`. The first time, right-click it and choose **Open** to get past Gatekeeper.
   - Windows: `Start (Windows).bat`.

On first run, the launcher creates a local `.venv` and installs PyMuPDF. This takes about 10 seconds. Later runs start right away.

## Options

| Option | Default | Notes |
|---|---|---|
| Format | JPG | JPG gives the smallest files. PNG is lossless and good for sharp line art. |
| DPI | 150 | Use 72–100 for screen or web, 150 for good quality, 300 for print. |
| JPG quality | 75 | 60–80 is a good balance between size and quality. |
| Grayscale | off | Makes text documents much smaller. |
| Pages | all | Examples: `1-3,5` or `10-` |
| Pack into ZIP | off | Puts all the images into a single `.zip` file. |
| Output folder | next to the PDF | The images go into `<name>_images/`. |

## Command line

```bash
python pdf2img.py file.pdf                      # JPG, 150 DPI, quality 75
python pdf2img.py a.pdf b.pdf -d 100 -q 60 -g   # small grayscale images
python pdf2img.py ./folder -f png -p 1-3 -z     # PNG, pages 1-3, zipped
python pdf2img.py --help
```

## Notes

- **The window needs Tk.** Python from python.org includes it. Homebrew Python lacks Tk unless you run `brew install python-tk`, and Apple's built-in `/usr/bin/python3` has an old Tk that crashes on recent macOS. If Tk is missing or broken, the app detects this and uses the terminal wizard instead.
- **Dependency pin:** PyMuPDF is pinned to `<2`. Version 2.x also installs onnxruntime and numpy (about 270 MB), while 1.x installs only itself (about 70 MB).
- **Single app file (optional):** run `pip install pyinstaller`, then `pyinstaller --onefile --windowed pdf2img.py`. The result is in `dist/`. Build it on each OS you want to support.
