"""
Search and download academic papers using arXiv or Semantic Scholar.

Usage examples:
  python search_papers.py --query "federated learning on edge" --source arxiv --top 5
  python search_papers.py -q "graph neural networks" -s semanticscholar -n 3

Downloads PDFs into Folder_Download/ and optionally converts to MD by running process_downloads.py.
"""
import sys
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

import argparse
from pathlib import Path
import sys
import os

# Add lib to path
BASE_DIR = Path(__file__).parent.absolute()
LIB_DIR = BASE_DIR / "lib"
if str(LIB_DIR) not in sys.path:
    sys.path.insert(0, str(LIB_DIR))

from lib.academic_apis import AcademicAPIs  # type: ignore


def ensure_dirs():
    download_dir = BASE_DIR / "Folder_Download"
    download_dir.mkdir(parents=True, exist_ok=True)
    return download_dir


def save_pdf(bytes_data: bytes, out_path: Path) -> Path:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "wb") as f:
        f.write(bytes_data)
    return out_path


def pick_filename(title: str, year: str | int | None, source_tag: str) -> str:
    # Build a safe filename like: P - <Title> (<Year>) [src].pdf
    title_clean = title.strip() or "Unknown Title"
    # Replace forbidden characters for Windows paths
    title_clean = (
        title_clean
        .replace("/", "-")
        .replace("\\", "-")
        .replace(":", " - ")
        .replace("*", "-")
        .replace("?", "")
        .replace("\"", "'")
        .replace("<", "(")
        .replace(">", ")")
        .replace("|", "-")
    )
    year_str = str(year) if year else ""
    suffix = f" ({year_str})" if year_str else ""
    src = f" [{source_tag}]" if source_tag else ""
    return f"P - {title_clean}{suffix}{src}.pdf"


def search_and_download(query: str, source: str, top_n: int, auto_convert: bool) -> None:
    api = AcademicAPIs()
    download_dir = ensure_dirs()

    source_norm = source.lower()
    if source_norm in ["arxiv", "arx"]:
        print(f"🔎 Searching arXiv: '{query}' (top {top_n})...")
        results = api.search_arxiv(query, max_results=top_n)
        if not results:
            print("❌ No results from arXiv")
            return
        print(f"✅ Found {len(results)} results from arXiv")

        downloaded = 0
        for idx, p in enumerate(results, start=1):
            arxiv_id = p.get('arxiv_id') or ''
            title = p.get('title') or ''
            year = None
            try:
                published = p.get('published') or ''
                if published and len(published) >= 4:
                    year = int(published[:4])
            except Exception:
                year = None
            if not arxiv_id:
                print(f"   [{idx}] Skip: missing arXiv ID")
                continue
            print(f"   [{idx}] Downloading arXiv:{arxiv_id} → '{title[:80]}...'")
            pdf_bytes = api.download_arxiv_paper(arxiv_id)
            if not pdf_bytes:
                print("      ✖ Download failed")
                continue
            filename = pick_filename(title, year, "arXiv")
            out_path = download_dir / filename
            save_pdf(pdf_bytes, out_path)
            print(f"      ✅ Saved: {out_path.name}")
            downloaded += 1
        print(f"📥 Downloaded {downloaded} PDF(s) to {download_dir}")

    elif source_norm in ["semanticscholar", "s2", "semantic", "scholar"]:
        print(f"🔎 Searching Semantic Scholar: '{query}' (top {top_n})...")
        results = api.search_semantic_scholar(query, limit=top_n)
        if not results:
            print("❌ No results from Semantic Scholar")
            return
        print(f"✅ Found {len(results)} results from Semantic Scholar")

        downloaded = 0
        for idx, p in enumerate(results, start=1):
            title = p.get('title') or ''
            year = p.get('year')
            pdf_url = p.get('pdf_url')
            if not pdf_url:
                print(f"   [{idx}] Skip (no open-access PDF): '{title[:80]}...'")
                continue
            print(f"   [{idx}] Downloading PDF → '{title[:80]}...'\n        URL: {pdf_url}")
            try:
                import requests
                resp = requests.get(pdf_url, timeout=60)
                if resp.status_code != 200:
                    print(f"      ✖ Download failed (status {resp.status_code})")
                    continue
                filename = pick_filename(title, year, "S2")
                out_path = download_dir / filename
                save_pdf(resp.content, out_path)
                print(f"      ✅ Saved: {out_path.name}")
                downloaded += 1
            except Exception as e:
                print(f"      ✖ Error: {e}")
        print(f"📥 Downloaded {downloaded} PDF(s) to {download_dir}")
    else:
        print("❌ Invalid --source. Use 'arxiv' or 'semanticscholar'.")
        return

    if auto_convert:
        print("\n🔁 Converting downloads to Markdown (process_downloads.py)...")
        try:
            import subprocess
            subprocess.run([sys.executable, str(BASE_DIR / "process_downloads.py")], check=False, cwd=str(BASE_DIR))
        except Exception as e:
            print(f"⚠️ Could not run process_downloads.py automatically: {e}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Search and download academic PDFs")
    parser.add_argument("--query", "-q", type=str, required=True, help="Search query text")
    parser.add_argument("--source", "-s", type=str, default="arxiv", choices=["arxiv", "semanticscholar"], help="Data source")
    parser.add_argument("--top", "-n", type=int, default=5, help="Number of results to download")
    parser.add_argument("--convert", action="store_true", help="Convert downloaded PDFs to MD immediately")
    return parser.parse_args()


if __name__ == "__main__":
    try:
        args = parse_args()
        search_and_download(args.query, args.source, args.top, args.convert)
    except KeyboardInterrupt:
        print("\n⚠️ Stopped by user")


