"""
PDF Text Extraction Module
Handles PDF text extraction with multiple fallback methods
"""

import PyPDF2
import pdfplumber
from pathlib import Path

def extract_text_from_pdf(pdf_path):
    """Extract text from PDF with multiple fallback methods"""
    text = ""
    pdf_path = Path(pdf_path)
    
    if not pdf_path.exists():
        raise FileNotFoundError(f"PDF file not found: {pdf_path}")
    
    # Method 1: PyPDF2
    try:
        with open(pdf_path, 'rb') as file:
            pdf_reader = PyPDF2.PdfReader(file)
            for page in pdf_reader.pages:
                page_text = page.extract_text()
                if page_text:
                    text += page_text + "\n"
        if len(text.strip()) > 100:  # If we got substantial text
            return text.strip()
    except Exception as e:
        print(f"⚠️ PyPDF2 failed for {pdf_path.name}: {e}")
    
    # Method 2: pdfplumber
    try:
        text = ""  # Reset text for second attempt
        with pdfplumber.open(pdf_path) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text += page_text + "\n"
        if len(text.strip()) > 100:
            return text.strip()
    except Exception as e:
        print(f"⚠️ pdfplumber failed for {pdf_path.name}: {e}")
    
    # If both methods failed or returned minimal text
    if len(text.strip()) <= 100:
        raise Exception(f"Failed to extract meaningful text from PDF: {pdf_path.name}")
    
    return text.strip()

def extract_metadata_from_text(text, filename):
    """Extract basic metadata from paper text"""
    lines = text.split('\n')
    
    # Try to extract title (usually in first few lines)
    title = filename.replace('.pdf', '').replace('_', ' ')
    for line in lines[:10]:
        line = line.strip()
        if len(line) > 20 and len(line) < 200 and not line.isupper():
            title = line
            break
    
    # Try to extract DOI
    import re
    doi_pattern = r'10\.\d{4,}\/[^\s]+'
    doi_matches = re.findall(doi_pattern, text[:3000])  # Search first 3000 chars
    doi = doi_matches[0] if doi_matches else None
    
    return {
        'title': title,
        'doi': doi
    }
