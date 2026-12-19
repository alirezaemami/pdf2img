#!/usr/bin/env python3
"""pdf2img - convert PDF pages to compressed images.

Only dependency: PyMuPDF (pip install pymupdf).

Usage:
    python pdf2img.py                 # interactive (GUI if Tk is available, else terminal wizard)
    python pdf2img.py file.pdf [...]  # command line, see --help
"""
from __future__ import annotations

import argparse
import os
import sys
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Optional

try:
    import pymupdf  # PyMuPDF >= 1.24
except ImportError:  # older PyMuPDF
    try:
        import fitz as pymupdf  # type: ignore
    except ImportError:
        sys.exit("PyMuPDF is missing. Install it with:  pip install pymupdf")

FORMATS = ("jpg", "png")


@dataclass
class Options:
    fmt: str = "jpg"          # jpg (small) or png (lossless)
    dpi: int = 150            # 72 = screen, 150 = good, 300 = print
    quality: int = 75         # JPEG quality 1-100
    grayscale: bool = False   # smaller files for text documents
    pages: str = ""           # "" = all, or e.g. "1-3,5"
    out_dir: str = ""         # "" = folder next to the PDF
    make_zip: bool = False    # pack images of each PDF into one .zip


def parse_pages(spec: str, count: int) -> list[int]:
    """'1-3,5,8-' -> zero-based page indexes."""
    if not spec.strip():
        return list(range(count))
    result: list[int] = []
    for part in spec.replace(" ", "").split(","):
        if not part:
            continue
        if "-" in part:
            a, b = part.split("-", 1)
            start = int(a) if a else 1
            end = int(b) if b else count
        else:
            start = end = int(part)
        for p in range(max(1, start), min(count, end) + 1):
            if p - 1 not in result:
                result.append(p - 1)
    if not result:
        raise ValueError(f"No valid pages in '{spec}' (document has {count} pages)")
    return result


def human(n: float) -> str:
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024:
            return f"{n:.0f} {unit}" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1024
    return f"{n:.1f} TB"


def convert(
    pdf_path: str,
    opt: Options,
    log: Callable[[str], None] = print,
    progress: Optional[Callable[[int, int], None]] = None,
) -> Path:
    """Convert one PDF. Returns the output folder (or zip file)."""
    src = Path(pdf_path)
    fmt = opt.fmt.lower().replace("jpeg", "jpg")
    if fmt not in FORMATS:
        raise ValueError(f"Format must be one of {FORMATS}")

    base_dir = Path(opt.out_dir) if opt.out_dir else src.parent
    out_dir = base_dir / f"{src.stem}_images"
    out_dir.mkdir(parents=True, exist_ok=True)

    doc = pymupdf.open(src)
    if doc.needs_pass:
        raise ValueError(f"{src.name} is password protected")
    pages = parse_pages(opt.pages, doc.page_count)
    width = len(str(doc.page_count))
    colorspace = pymupdf.csGRAY if opt.grayscale else pymupdf.csRGB
    zoom = opt.dpi / 72
    matrix = pymupdf.Matrix(zoom, zoom)

    written: list[Path] = []
    total_bytes = 0
    for i, idx in enumerate(pages, 1):
        pix = doc[idx].get_pixmap(matrix=matrix, colorspace=colorspace, alpha=False)
        out = out_dir / f"{src.stem}_p{idx + 1:0{width}d}.{fmt}"
        if fmt == "jpg":
            pix.save(out, jpg_quality=max(1, min(100, opt.quality)))
        else:
            pix.save(out)
        written.append(out)
        total_bytes += out.stat().st_size
        if progress:
            progress(i, len(pages))
    doc.close()

    result = out_dir
    if opt.make_zip:
        zip_path = base_dir / f"{src.stem}_images.zip"
        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
            for f in written:
                zf.write(f, f.name)
        for f in written:
            f.unlink()
        try:
            out_dir.rmdir()
        except OSError:
            pass
        result = zip_path
        total_bytes = zip_path.stat().st_size

    log(f"✔ {src.name}: {len(written)} page(s), {human(total_bytes)} "
        f"(PDF was {human(src.stat().st_size)}) → {result}")
    return result


# --------------------------------------------------------------------------- GUI
def run_gui() -> None:
    import threading
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk

    root = tk.Tk()
    root.title("PDF → Image")
    root.minsize(520, 460)
    pad = {"padx": 8, "pady": 4}

    files: list[str] = []
    v_fmt = tk.StringVar(value="jpg")
    v_dpi = tk.IntVar(value=150)
    v_q = tk.IntVar(value=75)
    v_gray = tk.BooleanVar(value=False)
    v_zip = tk.BooleanVar(value=False)
    v_pages = tk.StringVar(value="")
    v_out = tk.StringVar(value="")

    frm = ttk.Frame(root, padding=10)
    frm.pack(fill="both", expand=True)
    frm.columnconfigure(1, weight=1)

    # Files
    ttk.Label(frm, text="PDF files:").grid(row=0, column=0, sticky="nw", **pad)
    lst = tk.Listbox(frm, height=5)
    lst.grid(row=0, column=1, sticky="nsew", **pad)
    btns = ttk.Frame(frm)
    btns.grid(row=0, column=2, sticky="n", **pad)

    def add_files() -> None:
        for f in filedialog.askopenfilenames(filetypes=[("PDF", "*.pdf"), ("All", "*.*")]):
            if f not in files:
                files.append(f)
                lst.insert("end", os.path.basename(f))

    def clear_files() -> None:
        files.clear()
        lst.delete(0, "end")

    ttk.Button(btns, text="Add…", command=add_files).pack(fill="x")
    ttk.Button(btns, text="Clear", command=clear_files).pack(fill="x", pady=4)

    # Format
    ttk.Label(frm, text="Format:").grid(row=1, column=0, sticky="w", **pad)
    ff = ttk.Frame(frm)
    ff.grid(row=1, column=1, sticky="w", **pad)
    ttk.Radiobutton(ff, text="JPG (smallest)", value="jpg", variable=v_fmt).pack(side="left")
    ttk.Radiobutton(ff, text="PNG (lossless)", value="png", variable=v_fmt).pack(side="left", padx=10)

    # DPI
    ttk.Label(frm, text="Resolution (DPI):").grid(row=2, column=0, sticky="w", **pad)
    ttk.Combobox(frm, textvariable=v_dpi, values=[72, 100, 150, 200, 300], width=8).grid(
        row=2, column=1, sticky="w", **pad)

    # Quality
    ttk.Label(frm, text="JPG quality:").grid(row=3, column=0, sticky="w", **pad)
    qf = ttk.Frame(frm)
    qf.grid(row=3, column=1, sticky="ew", **pad)
    q_lbl = ttk.Label(qf, text="75", width=4)
    scale = ttk.Scale(qf, from_=10, to=100, orient="horizontal",
                      command=lambda v: (v_q.set(int(float(v))), q_lbl.config(text=str(int(float(v))))))
    scale.set(75)
    scale.pack(side="left", fill="x", expand=True)
    q_lbl.pack(side="left")

    # Pages
    ttk.Label(frm, text="Pages:").grid(row=4, column=0, sticky="w", **pad)
    pf = ttk.Frame(frm)
    pf.grid(row=4, column=1, sticky="w", **pad)
    ttk.Entry(pf, textvariable=v_pages, width=16).pack(side="left")
    ttk.Label(pf, text="  empty = all, e.g. 1-3,5", foreground="gray").pack(side="left")

    # Options
    of = ttk.Frame(frm)
    of.grid(row=5, column=1, sticky="w", **pad)
    ttk.Checkbutton(of, text="Grayscale (smaller)", variable=v_gray).pack(side="left")
    ttk.Checkbutton(of, text="Pack into ZIP", variable=v_zip).pack(side="left", padx=10)

    # Output
    ttk.Label(frm, text="Output folder:").grid(row=6, column=0, sticky="w", **pad)
    ttk.Entry(frm, textvariable=v_out).grid(row=6, column=1, sticky="ew", **pad)
    ttk.Button(frm, text="Browse…",
               command=lambda: v_out.set(filedialog.askdirectory() or v_out.get())).grid(
        row=6, column=2, **pad)
    ttk.Label(frm, text="(empty = same folder as the PDF)", foreground="gray").grid(
        row=7, column=1, sticky="w", padx=8)

    # Progress + log
    bar = ttk.Progressbar(frm, mode="determinate")
    bar.grid(row=8, column=0, columnspan=3, sticky="ew", **pad)
    logbox = tk.Text(frm, height=6, state="disabled", wrap="word")
    logbox.grid(row=9, column=0, columnspan=3, sticky="nsew", **pad)
    frm.rowconfigure(9, weight=1)

    def log(msg: str) -> None:
        def _do() -> None:
            logbox.config(state="normal")
            logbox.insert("end", msg + "\n")
            logbox.see("end")
            logbox.config(state="disabled")
        root.after(0, _do)

    def set_progress(i: int, n: int) -> None:
        root.after(0, lambda: bar.config(maximum=n, value=i))

    run_btn = ttk.Button(frm, text="Convert")
    run_btn.grid(row=10, column=0, columnspan=3, pady=8)

    def worker(opt: Options, todo: list[str]) -> None:
        for f in todo:
            try:
                convert(f, opt, log=log, progress=set_progress)
            except Exception as e:  # keep going with other files
                log(f"✘ {os.path.basename(f)}: {e}")
        log("Done.")
        root.after(0, lambda: run_btn.config(state="normal"))

    def start() -> None:
        if not files:
            messagebox.showinfo("PDF → Image", "Add at least one PDF file first.")
            return
        try:
            dpi = int(v_dpi.get())
        except (tk.TclError, ValueError):
            messagebox.showerror("PDF → Image", "DPI must be a number.")
            return
        opt = Options(fmt=v_fmt.get(), dpi=dpi, quality=v_q.get(), grayscale=v_gray.get(),
                      pages=v_pages.get(), out_dir=v_out.get(), make_zip=v_zip.get())
        run_btn.config(state="disabled")
        threading.Thread(target=worker, args=(opt, list(files)), daemon=True).start()

    run_btn.config(command=start)
    root.mainloop()


# ---------------------------------------------------------------- terminal wizard
def ask(prompt: str, default: str) -> str:
    ans = input(f"{prompt} [{default}]: ").strip()
    return ans or default


def ask_int(prompt: str, default: int, lo: int, hi: int) -> int:
    while True:
        try:
            v = int(ask(prompt, str(default)))
            if lo <= v <= hi:
                return v
        except ValueError:
            pass
        print(f"  Please enter a number between {lo} and {hi}.")


def run_wizard() -> None:
    print("=== PDF → Image (terminal mode) ===")
    print("Tip: drag & drop PDF files into this window, separate several with spaces.\n")
    raw = input("PDF file(s) or a folder: ").strip()
    paths = split_paths(raw)
    pdfs = expand_inputs(paths)
    if not pdfs:
        print("No PDF files found.")
        return
    opt = Options()
    opt.fmt = "png" if ask("Format jpg/png", "jpg").lower().startswith("p") else "jpg"
    opt.dpi = ask_int("Resolution DPI (72/150/300)", 150, 30, 1200)
    if opt.fmt == "jpg":
        opt.quality = ask_int("JPG quality 10-100", 75, 1, 100)
    opt.grayscale = ask("Grayscale? y/n", "n").lower().startswith("y")
    opt.pages = ask("Pages (empty = all, e.g. 1-3,5)", "")
    opt.make_zip = ask("Pack into ZIP? y/n", "n").lower().startswith("y")
    opt.out_dir = ask("Output folder (empty = next to PDF)", "")
    print()
    for f in pdfs:
        try:
            convert(str(f), opt)
        except Exception as e:
            print(f"✘ {f.name}: {e}")


def split_paths(raw: str) -> list[str]:
    """Split drag-and-dropped paths (handles quotes and macOS '\\ ' escapes)."""
    import shlex
    if os.name == "nt":
        import re
        return [a or b for a, b in re.findall(r'"([^"]+)"|(\S+)', raw)]
    try:
        return shlex.split(raw)
    except ValueError:
        return [raw]


def expand_inputs(items: list[str]) -> list[Path]:
    out: list[Path] = []
    for item in items:
        p = Path(item).expanduser()
        if p.is_dir():
            out.extend(sorted(p.glob("*.pdf")) + sorted(p.glob("*.PDF")))
        elif p.is_file():
            out.append(p)
        else:
            print(f"Not found: {item}")
    return out


# ------------------------------------------------------------------------- main
def gui_available() -> bool:
    """Probe Tk in a subprocess: a broken Tk (e.g. Apple's old Tk 8.5 on new
    macOS) aborts the whole process, which try/except cannot catch."""
    import subprocess
    probe = "import tkinter as t; r = t.Tk(); r.withdraw(); r.update(); r.destroy()"
    try:
        return subprocess.run([sys.executable, "-c", probe], capture_output=True,
                              timeout=15).returncode == 0
    except Exception:
        return False


def main() -> None:
    if len(sys.argv) == 1:
        if gui_available():
            run_gui()
        else:
            run_wizard()
            if os.name == "nt":
                input("\nPress Enter to close…")
        return

    ap = argparse.ArgumentParser(description="Convert PDF pages to compressed images.")
    ap.add_argument("inputs", nargs="+", help="PDF files or folders")
    ap.add_argument("-f", "--format", default="jpg", choices=FORMATS)
    ap.add_argument("-d", "--dpi", type=int, default=150)
    ap.add_argument("-q", "--quality", type=int, default=75, help="JPG quality 1-100")
    ap.add_argument("-g", "--gray", action="store_true", help="grayscale output")
    ap.add_argument("-p", "--pages", default="", help="e.g. 1-3,5 (default: all)")
    ap.add_argument("-o", "--out", default="", help="output folder")
    ap.add_argument("-z", "--zip", action="store_true", help="pack images into a zip")
    a = ap.parse_args()

    opt = Options(fmt=a.format, dpi=a.dpi, quality=a.quality, grayscale=a.gray,
                  pages=a.pages, out_dir=a.out, make_zip=a.zip)
    failed = 0
    for f in expand_inputs(a.inputs):
        try:
            convert(str(f), opt)
        except Exception as e:
            failed += 1
            print(f"✘ {f.name}: {e}", file=sys.stderr)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
