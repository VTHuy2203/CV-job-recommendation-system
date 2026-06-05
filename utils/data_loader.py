# -*- coding: utf-8 -*-
"""Data loading functions for Excel and PDF"""

import os
import glob
from pathlib import Path
import pandas as pd
import numpy as np

try:
    import fitz
    HAS_FITZ = True
except:
    HAS_FITZ = False

try:
    import pdfplumber
    HAS_PDFPLUMBER = True
except:
    HAS_PDFPLUMBER = False

try:
    import pytesseract
    HAS_OCR = True
except:
    HAS_OCR = False

from config import COL, OCR_DPI, OCR_LANG, FORCE_OCR, JOB_DATA_FILES

print(f"HAS_FITZ: {HAS_FITZ}")
print(f"HAS_PDFPLUMBER: {HAS_PDFPLUMBER}")
print(f"HAS_OCR: {HAS_OCR}")

def load_excel_file(file_path=None):
    """Load job data from Excel file"""
    if file_path is None:
        cand = []
        cand += glob.glob("*.xlsx")
        cand += glob.glob("/mnt/data/*.xlsx")
        cand += glob.glob("/kaggle/working/*.xlsx")
        if not cand:
            raise FileNotFoundError("No .xlsx file found. Place file in working directory.")
        file_path = cand[0]

    df_raw = pd.read_excel(file_path, engine='openpyxl').fillna("")
    df_raw.columns = [str(c).strip() for c in df_raw.columns]
    
    missing = [v for v in COL.values() if v not in df_raw.columns]
    if missing:
        raise ValueError(f"Missing columns in job file: {missing}")

    df = pd.DataFrame({
        "job_id": df_raw[COL["job_id"]].astype(str),
        "job_url": df_raw[COL["job_url"]].astype(str),
        "job_title": df_raw[COL["job_title"]].astype(str),
        "company": df_raw[COL["company"]].astype(str),
        "location": df_raw[COL["location"]].astype(str),
        "location_detail": df_raw[COL["location_detail"]].astype(str),
        "requirements": df_raw[COL["requirements"]].astype(str),
        "salary": df_raw[COL["salary"]].astype(str),
        "experience": df_raw[COL["experience"]].astype(str),
        "job_desc": df_raw[COL["job_desc"]].astype(str),
        "job_type": df_raw[COL["job_type"]].astype(str),
        "benefit": df_raw[COL["benefit"]].astype(str),
    }).reset_index(drop=True)

    return file_path, df

def discover_job_data_files(project_root="."):
    """Return configured job Excel files that exist under the project root."""
    root = Path(project_root)
    paths = []
    for file_name in JOB_DATA_FILES:
        path = root / file_name
        if path.exists():
            paths.append(path)
    return paths

def _make_unique_job_ids(df):
    """Keep job_id stable, but disambiguate duplicate IDs across sources."""
    df = df.copy()
    duplicated = df["job_id"].duplicated(keep=False)
    if duplicated.any():
        df.loc[duplicated, "job_id"] = (
            df.loc[duplicated, "source_file"].astype(str)
            + ":"
            + df.loc[duplicated, "job_id"].astype(str)
        )

    counts = {}
    unique_ids = []
    for job_id in df["job_id"].astype(str):
        seen = counts.get(job_id, 0)
        counts[job_id] = seen + 1
        unique_ids.append(job_id if seen == 0 else f"{job_id}#{seen + 1}")
    df["job_id"] = unique_ids
    return df

def load_job_database(project_root=".", file_paths=None):
    """Load and merge all configured job Excel sources.

    Returns:
        (paths, df, health)
    """
    if file_paths is None:
        paths = discover_job_data_files(project_root)
    else:
        paths = [Path(p) for p in file_paths if Path(p).exists()]

    if not paths:
        configured = ", ".join(JOB_DATA_FILES)
        raise FileNotFoundError(f"No configured job Excel files found: {configured}")

    frames = []
    source_rows = {}
    for path in paths:
        _, df = load_excel_file(str(path))
        source_name = path.name
        df["source_file"] = source_name
        df["source_job_id"] = df["job_id"].astype(str)
        frames.append(df)
        source_rows[source_name] = len(df)

    merged = pd.concat(frames, ignore_index=True)
    before_url_dedupe = len(merged)
    if "job_url" in merged.columns:
        merged = merged.drop_duplicates(subset=["job_url"], keep="first")

    merged = _make_unique_job_ids(merged.reset_index(drop=True))

    health = {
        "source_files": [str(path) for path in paths],
        "source_rows": source_rows,
        "rows_before_url_dedupe": before_url_dedupe,
        "rows_after_url_dedupe": len(merged),
        "unique_job_ids": int(merged["job_id"].nunique()),
    }
    return [str(path) for path in paths], merged, health

def extract_text_pymupdf(pdf_path, verbose=True):
    """Extract text from PDF using PyMuPDF"""
    if not HAS_FITZ:
        if verbose:
            print("PyMuPDF (fitz) not available")
        return ""

    try:
        doc = fitz.open(pdf_path)
        all_text = []

        for page_num, page in enumerate(doc):
            text1 = page.get_text("text")
            blocks = page.get_text("blocks")
            text3 = "\n".join([b[4] for b in blocks if b[6] == 0])

            page_texts = [text1, text3]
            best_text = max(page_texts, key=len) if page_texts else ""

            if best_text.strip():
                all_text.append(f"--- Page {page_num + 1} ---\n{best_text}")

        doc.close()
        result = "\n\n".join(all_text).strip()
        if verbose:
            print(f"PyMuPDF extracted {len(result)} characters from {len(doc)} pages")
        return result
    except Exception as e:
        if verbose:
            print(f"PyMuPDF error: {e}")
        return ""

def extract_text_pdfplumber(pdf_path, verbose=True):
    """Extract text from PDF using pdfplumber"""
    if not HAS_PDFPLUMBER:
        if verbose:
            print("pdfplumber not available")
        return ""

    try:
        all_text = []
        with pdfplumber.open(pdf_path) as pdf:
            for page_num, page in enumerate(pdf.pages):
                text = page.extract_text() or ""
                tables = page.extract_tables()
                table_text = ""
                for table in tables:
                    for row in table:
                        row_text = " | ".join([str(cell) if cell else "" for cell in row])
                        table_text += row_text + "\n"

                combined = text + "\n" + table_text
                if combined.strip():
                    all_text.append(combined)

        result = "\n\n".join(all_text).strip()
        if verbose:
            print(f"pdfplumber extracted {len(result)} characters")
        return result
    except Exception as e:
        if verbose:
            print(f"pdfplumber error: {e}")
        return ""

def ocr_pdf_all_pages(pdf_path, dpi=300, lang="vie+eng", verbose=True):
    """OCR all pages of PDF"""
    if not HAS_PDFPLUMBER or not HAS_OCR:
        if verbose:
            print("OCR requires pdfplumber and pytesseract")
        return ""

    # Check if tesseract binary is actually available in PATH
    import shutil
    if not shutil.which("tesseract"):
        if verbose:
            print("[WARNING] Tesseract binary not found in PATH. OCR will be skipped.")
        return ""

    out = []
    try:
        with pdfplumber.open(pdf_path) as pdf:
            total_pages = len(pdf.pages)
            if verbose:
                print(f"OCR scanning {total_pages} pages at {dpi} DPI...")

            for i, page in enumerate(pdf.pages):
                img = page.to_image(resolution=dpi).original
                pil = img.convert("RGB")

                try:
                    t = pytesseract.image_to_string(pil, lang=lang)
                except:
                    try:
                        t = pytesseract.image_to_string(pil, lang="eng")
                    except:
                        t = ""

                if t.strip():
                    out.append(f"--- OCR Page {i + 1} ---\n{t}")

                if verbose and (i + 1) % 5 == 0:
                    print(f"  Processed {i + 1}/{total_pages} pages...")

    except Exception as e:
        if verbose:
            print(f"OCR error: {e}")

    result = "\n\n".join(out).strip()
    if verbose:
        print(f"OCR extracted {len(result)} characters")
    return result

def extract_all_text_from_pdf(pdf_path, verbose=True):
    """Master function to extract text from PDF"""
    if verbose:
        print(f"\nExtracting text from: {pdf_path}")

    results = {}
    results['pymupdf'] = extract_text_pymupdf(pdf_path, verbose=verbose)
    results['pdfplumber'] = extract_text_pdfplumber(pdf_path, verbose=verbose)

    text_results = [results['pymupdf'], results['pdfplumber']]
    best_text = max(text_results, key=len) if text_results else ""

    MIN_TEXT_THRESHOLD = 100

    if len(best_text) < MIN_TEXT_THRESHOLD:
        if verbose:
            print(f"Text extraction got only {len(best_text)} chars. Trying OCR...")
        results['ocr'] = ocr_pdf_all_pages(pdf_path, dpi=OCR_DPI, lang=OCR_LANG, verbose=verbose)

        if len(results['ocr']) > len(best_text):
            best_text = results['ocr']

    if verbose:
        print(f"\nFINAL: Extracted {len(best_text)} characters total")
        print(f"   Methods tried: PyMuPDF ({len(results.get('pymupdf', ''))}), "
              f"pdfplumber ({len(results.get('pdfplumber', ''))}), "
              f"OCR ({len(results.get('ocr', ''))})")

    return best_text

def load_pdf_file(file_path=None):
    """Load CV from PDF file"""
    if file_path is None:
        cand = []
        cand += glob.glob("*.pdf")
        cand += glob.glob("/mnt/data/*.pdf")
        cand += glob.glob("/kaggle/working/*.pdf")
        if not cand:
            raise FileNotFoundError("No CV .pdf file found. Place file in working directory.")
        file_path = cand[0]

    return file_path
