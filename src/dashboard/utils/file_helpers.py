"""
File operation helper utilities for the dashboard
"""

import os
import shutil
import tempfile
from pathlib import Path
from typing import List, Optional, Tuple
import streamlit as st

def validate_pdf_file(uploaded_file) -> Tuple[bool, str]:
    """Validate uploaded PDF file"""
    try:
        # Check file extension
        if not uploaded_file.name.lower().endswith('.pdf'):
            return False, "File must be a PDF"
        
        # Check file size (max 50MB)
        if uploaded_file.size > 50 * 1024 * 1024:
            return False, "File size must be less than 50MB"
        
        # Check if file is not empty
        if uploaded_file.size == 0:
            return False, "File cannot be empty"
        
        return True, "Valid PDF file"
        
    except Exception as e:
        return False, f"Error validating file: {str(e)}"

def get_safe_filename(filename: str) -> str:
    """Get a safe filename by removing problematic characters"""
    # Replace problematic characters
    safe_chars = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789._-"
    safe_filename = "".join(c if c in safe_chars else "_" for c in filename)
    
    # Ensure it doesn't start with a dot
    if safe_filename.startswith('.'):
        safe_filename = 'file_' + safe_filename
    
    # Ensure it has .pdf extension
    if not safe_filename.lower().endswith('.pdf'):
        safe_filename += '.pdf'
    
    return safe_filename

def copy_files_to_directory(file_paths: List[Path], destination_dir: Path) -> Tuple[int, List[str]]:
    """Copy multiple files to destination directory"""
    copied_count = 0
    errors = []
    
    destination_dir.mkdir(parents=True, exist_ok=True)
    
    for file_path in file_paths:
        try:
            destination_path = destination_dir / file_path.name
            
            # Handle duplicate names
            counter = 1
            original_name = file_path.name
            while destination_path.exists():
                name_parts = original_name.rsplit('.', 1)
                if len(name_parts) == 2:
                    new_name = f"{name_parts[0]}_{counter}.{name_parts[1]}"
                else:
                    new_name = f"{original_name}_{counter}"
                destination_path = destination_dir / new_name
                counter += 1
            
            shutil.copy2(file_path, destination_path)
            copied_count += 1
            
        except Exception as e:
            errors.append(f"{file_path.name}: {str(e)}")
    
    return copied_count, errors

def get_file_info(file_path: Path) -> dict:
    """Get file information including size, modification date, etc."""
    try:
        if not file_path.exists():
            return {'error': 'File does not exist'}
        
        stat = file_path.stat()
        
        return {
            'name': file_path.name,
            'size_bytes': stat.st_size,
            'size_kb': round(stat.st_size / 1024, 2),
            'size_mb': round(stat.st_size / (1024 * 1024), 2),
            'modified': stat.st_mtime,
            'is_file': file_path.is_file(),
            'is_directory': file_path.is_dir(),
            'extension': file_path.suffix.lower()
        }
        
    except Exception as e:
        return {'error': str(e)}

def clean_directory(directory: Path, pattern: str = "*") -> int:
    """Clean directory by removing files matching pattern"""
    try:
        if not directory.exists():
            return 0
        
        removed_count = 0
        for file_path in directory.glob(pattern):
            if file_path.is_file():
                file_path.unlink()
                removed_count += 1
        
        return removed_count
        
    except Exception as e:
        st.error(f"Error cleaning directory {directory}: {e}")
        return 0

def create_temp_file(content: str, suffix: str = '.txt') -> str:
    """Create a temporary file with content"""
    try:
        temp_file = tempfile.NamedTemporaryFile(mode='w', suffix=suffix, delete=False)
        temp_file.write(content)
        temp_file.close()
        return temp_file.name
        
    except Exception as e:
        st.error(f"Error creating temporary file: {e}")
        return None

def format_file_size(size_bytes: int) -> str:
    """Format file size in human readable format"""
    for unit in ['B', 'KB', 'MB', 'GB']:
        if size_bytes < 1024.0:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024.0
    return f"{size_bytes:.1f} TB"

def is_valid_path(path_str: str) -> bool:
    """Check if path string is valid"""
    try:
        path = Path(path_str)
        return path.exists()
    except Exception:
        return False

def get_directory_contents(directory: Path, extensions: Optional[List[str]] = None) -> List[dict]:
    """Get directory contents with file information"""
    contents = []
    
    try:
        if not directory.exists() or not directory.is_dir():
            return contents
        
        for item in directory.iterdir():
            try:
                # Skip hidden files
                if item.name.startswith('.'):
                    continue
                
                # Filter by extension if specified
                if extensions and item.is_file():
                    if item.suffix.lower() not in extensions:
                        continue
                
                file_info = get_file_info(item)
                contents.append(file_info)
                
            except Exception as e:
                # Skip files that can't be read
                continue
        
        return sorted(contents, key=lambda x: (not x.get('is_directory', False), x.get('name', '')))
        
    except Exception as e:
        st.error(f"Error reading directory {directory}: {e}")
        return contents
