from __future__ import annotations

import argparse
from pathlib import Path
import sys
import pandas as pd
import csv
import json


FALLBACK_ENCODINGS = (
    "utf-8-sig",
    "utf-8",
    # Prefer cp1252/latin1 before cp1258 for this dataset
    "cp1252",   # Western (Windows)
    "latin1",   # ISO-8859-1
    "cp1258",   # Vietnamese (Windows)
)


def try_read_csv_multi(path: Path, sep_candidates, encodings=FALLBACK_ENCODINGS):
    last_err = None
    best = None
    best_cols = -1
    # Iterate in defined order; use order as a tiebreaker when ncols are equal
    for idx, enc in enumerate(encodings):
        for sep in sep_candidates:
            try:
                df = pd.read_csv(path, sep=sep, encoding=enc, engine="python", on_bad_lines="skip")
                ncols = df.shape[1]
                if ncols > best_cols:
                    best = (df, enc, sep, idx)
                    best_cols = ncols
                elif ncols == best_cols and best is not None:
                    # Keep earlier encoding in the provided order
                    if idx < best[3]:
                        best = (df, enc, sep, idx)
            except Exception as e:
                last_err = e
                continue
    if best is None:
        raise RuntimeError(f"Failed to read {path} with fallbacks: {last_err}")
    df, enc, sep, _ = best
    return df, enc, sep


def default_mapping_path(root: Path) -> Path | None:
    # Prefer mapping/ if present, otherwise search recursively
    candidates = []
    mapping_dir = root / "mapping"
    if mapping_dir.is_dir():
        # Prefer CSV first, but also consider XLSX
        # candidates.extend(mapping_dir.glob("bctc_mapping(Sheet1).csv"))
        candidates.extend(mapping_dir.glob("bctc_mapping.xlsx"))
    if not candidates:
        # candidates.extend(root.rglob("bctc_mapping(Sheet1).csv"))
        candidates.extend(root.rglob("bctc_mapping.xlsx"))
    return candidates[0] if candidates else None


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Convert CSV/XLSX to UTF-8 CSV, optionally change delimiter + fix Vietnamese mojibake")
    p.add_argument(
        "--path",
        type=Path,
        default=None,
        help="Path to mapping CSV/XLSX (defaults to mapping/bctc_mapping(Sheet1).csv or first match found)",
    )
    p.add_argument(
        "--sheet",
        default=None,
        help="For XLSX input: sheet name or index (default: first sheet)",
    )
    p.add_argument(
        "--in-encoding",
        dest="in_encoding",
        default=None,
        help="Force a specific input encoding (e.g. cp1252, cp1258). Overrides auto-detect.",
    )
    p.add_argument(
        "--in-sep",
        dest="in_sep",
        default=None,
        help="Input delimiter (default: auto-detect among ';' and ',')",
    )
    p.add_argument(
        "--out-sep",
        dest="out_sep",
        default=",",
        help="Output delimiter (default: ',')",
    )
    p.add_argument(
        "--out",
        type=Path,
        default=None,
        help="Output path (defaults to <input_basename>.utf8.csv alongside input)",
    )
    p.add_argument(
        "--preview",
        action="store_true",
        help="Print a small preview of columns and exit without writing",
    )
    p.add_argument(
        "--vn-fixes",
        action="store_true",
        help="Apply common Vietnamese text corrections (best-effort; non-destructive)",
    )
    p.add_argument(
        "--replace-file",
        type=Path,
        default=None,
        help="JSON or CSV file containing replacements to apply across all text fields (format: from,to)",
    )
    args = p.parse_args(argv)

    root = Path.cwd()
    in_path = args.path or default_mapping_path(root)
    if in_path is None or not in_path.exists():
        print("Could not locate mapping CSV. Try passing --path explicitly.", file=sys.stderr)
        return 2

    ext = in_path.suffix.lower()
    if ext in {".xlsx", ".xlsm", ".xls"}:
        # Excel path: read as Unicode directly (no encoding issue)
        try:
            sheet = args.sheet
            if sheet is not None and sheet.isdigit():
                sheet = int(sheet)
            df = pd.read_excel(in_path, sheet_name=(sheet if sheet is not None else 0))
        except ImportError as e:
            print("Reading Excel requires openpyxl. Install with: pip install openpyxl", file=sys.stderr)
            return 3
        enc = "xlsx"
        detected_sep = args.in_sep or ","
        print(f"Read: {in_path} (Excel, sheet={sheet if sheet is not None else 0}, shape: {df.shape})")
    else:
        sep_candidates = [args.in_sep] if args.in_sep else [';', ',']
        if args.in_encoding:
            # Honor explicit encoding
            df = pd.read_csv(in_path, sep=sep_candidates[0] if len(sep_candidates)==1 else None,
                             encoding=args.in_encoding, engine="python", on_bad_lines="skip")
            enc = args.in_encoding
            # If sep wasn't specified, re-read with best of two common seps to infer columns
            if args.in_sep is None:
                # Try both and pick larger column count
                best_df, best_sep, best_cols = None, None, -1
                for sep in [';', ',']:
                    try:
                        df_try = pd.read_csv(in_path, sep=sep, encoding=args.in_encoding, engine="python", on_bad_lines="skip")
                        if df_try.shape[1] > best_cols:
                            best_df, best_sep, best_cols = df_try, sep, df_try.shape[1]
                    except Exception:
                        continue
                if best_df is None:
                    raise RuntimeError("Failed to parse with forced encoding and common delimiters")
                df, detected_sep = best_df, best_sep
            else:
                detected_sep = args.in_sep
        else:
            df, enc, detected_sep = try_read_csv_multi(in_path, sep_candidates)
        print(f"Read: {in_path} (encoding: {enc}, sep: '{detected_sep}', shape: {df.shape})")
    print("Columns:", list(df.columns)[:10])

    # Optionally apply Vietnamese text corrections
    if args.vn_fixes or args.replace_file:
        repl_pairs = []
        if args.vn_fixes:
            # Targeted, conservative replacements to avoid overcorrection
            repl_pairs.extend([
                ("Vi?t", "Việt"),
                ("vi?t", "việt"),
                ("n??c", "nước"),
                ("N??c", "Nước"),
                ("Ngân hàng nhà n??c", "Ngân hàng nhà nước"),
                ("c?a", "của"),
                ("C?a", "Của"),
                ("phi?u", "phiếu"),
                ("Phi?u", "Phiếu"),
                ("Ti?n ", "Tiền "),
                ("g?i", "gửi"),
                (" t?i ", " tại "),
                ("T?i s?n", "Tài sản"),
                ("Doanh nghi?p", "Doanh nghiệp"),
                ("T?ng", "Tổng"),
                ("ch? ", "chữ "),
            ])
        if args.replace_file and args.replace_file.exists():
            if args.replace_file.suffix.lower() == ".json":
                data = json.loads(args.replace_file.read_text(encoding="utf-8"))
                if isinstance(data, dict):
                    repl_pairs.extend(list(data.items()))
                elif isinstance(data, list):
                    # Expect list of {from:..., to:...} or [from,to]
                    for item in data:
                        if isinstance(item, dict) and "from" in item and "to" in item:
                            repl_pairs.append((item["from"], item["to"]))
                        elif isinstance(item, (list, tuple)) and len(item) == 2:
                            repl_pairs.append((item[0], item[1]))
            else:
                # CSV with two columns: from,to (no header required)
                import csv as _csv
                with args.replace_file.open("r", encoding="utf-8") as fh:
                    reader = _csv.reader(fh)
                    for row in reader:
                        if not row:
                            continue
                        if len(row) >= 2:
                            repl_pairs.append((row[0], row[1]))

        if repl_pairs:
            obj_cols = df.select_dtypes(include="object").columns
            for col in obj_cols:
                s = df[col].astype(str)
                for src, dst in repl_pairs:
                    if src:
                        s = s.str.replace(src, dst, regex=False)
                df[col] = s
            # Report remaining '?' characters as a proxy for unrecoverable spots
            qmarks = sum(df[c].astype(str).str.contains("\\?").sum() for c in obj_cols)
            print(f"Applied {len(repl_pairs)} replacements. Remaining '?' occurrences across text columns: {qmarks}")

    if args.preview:
        print(df.head(3))
        return 0

    out_path = args.out
    if out_path is None:
        out_path = in_path.with_name(in_path.stem + ".utf8.csv")

    # Ensure parent exists
    out_path.parent.mkdir(parents=True, exist_ok=True)

    # Write using UTF-8 with requested delimiter (default comma like BigQuery)
    df.to_csv(
        out_path,
        sep=(args.out_sep or detected_sep),
        index=False,
        encoding="utf-8",
        quoting=csv.QUOTE_MINIMAL,
    )
    print(f"Wrote UTF-8 file: {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
