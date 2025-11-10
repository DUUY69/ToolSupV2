"""
PDF to Markdown Converter
Adapted from Tool_suppost/PdfToMD.py
"""
import os
from pathlib import Path
from typing import Optional
try:
    import fitz  # PyMuPDF
except ImportError:
    try:
        import pymupdf as fitz  # Alternative import
    except ImportError:
        raise ImportError("PyMuPDF not installed. Run: pip install pymupdf")

def convert_pdf_to_md(pdf_path: Path, output_path: Optional[Path] = None) -> Path:
    """
    Convert PDF file to Markdown format
    
    Args:
        pdf_path: Path to PDF file
        output_path: Optional output path (default: same name with .md extension)
        
    Returns:
        Path to created Markdown file
    """
    if not pdf_path.exists():
        raise FileNotFoundError(f"PDF file not found: {pdf_path}")
    
    if output_path is None:
        output_path = pdf_path.with_suffix('.md')
    
    try:
        # Open PDF
        doc = fitz.open(pdf_path)
        
        # Extract text from all pages
        md_content = []
        
        for page_num in range(len(doc)):
            page = doc[page_num]
            text = page.get_text()
            
            # Add page separator (optional)
            if page_num > 0:
                md_content.append("\n---\n")
            
            md_content.append(text)
        
        doc.close()
        
        # Write to Markdown file
        md_text = "\n".join(md_content)
        
        # Clean up text
        md_text = clean_markdown_text(md_text)
        
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(md_text)
        
        print(f"✅ Converted: {pdf_path.name} → {output_path.name}")
        return output_path
        
    except Exception as e:
        raise Exception(f"Error converting PDF to MD: {e}")

def clean_markdown_text(text: str) -> str:
    """
    Clean up text for better Markdown formatting
    
    Args:
        text: Raw text from PDF
        
    Returns:
        Cleaned text
    """
    # Remove excessive whitespace
    lines = text.split('\n')
    cleaned_lines = []
    
    for line in lines:
        line = line.strip()
        if line:
            cleaned_lines.append(line)
        elif cleaned_lines and cleaned_lines[-1]:  # Add blank line only if previous line is not blank
            cleaned_lines.append('')
    
    # Remove multiple consecutive blank lines
    result = []
    prev_blank = False
    for line in cleaned_lines:
        is_blank = not line.strip()
        if not (is_blank and prev_blank):
            result.append(line)
        prev_blank = is_blank
    
    return '\n'.join(result)

