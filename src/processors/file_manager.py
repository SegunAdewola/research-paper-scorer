"""
File management operations for the research paper scorer
"""

import os
import shutil
import json
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Optional
import pandas as pd
import logging

from config import *

logger = logging.getLogger(__name__)

class FileManager:
    """Handles file operations and management"""
    
    def __init__(self):
        setup_directories()
        self.PENDING_DIR = PENDING_DIR
        self.PROCESSING_DIR = PROCESSING_DIR
        self.COMPLETED_DIR = COMPLETED_DIR
        self.FAILED_DIR = FAILED_DIR
        self.OUTPUTS_DIR = OUTPUTS_DIR
    
    def get_files_by_status(self) -> Dict[str, List[str]]:
        """Get files organized by processing status"""
        return {
            "pending": [f.name for f in PENDING_DIR.glob("*.pdf")],
            "processing": [f.name for f in PROCESSING_DIR.glob("*.pdf")],
            "completed": [f.name for f in COMPLETED_DIR.glob("*.pdf")],
            "failed": [f.name for f in FAILED_DIR.glob("*.pdf")]
        }
    
    def get_file_stats(self) -> Dict[str, int]:
        """Get file count statistics"""
        files = self.get_files_by_status()
        return {status: len(file_list) for status, file_list in files.items()}
    
    def move_file(self, filename: str, from_status: str, to_status: str) -> bool:
        """Move file between status folders"""
        try:
            status_dirs = {
                "pending": PENDING_DIR,
                "processing": PROCESSING_DIR,
                "completed": COMPLETED_DIR,
                "failed": FAILED_DIR
            }
            
            src_path = status_dirs[from_status] / filename
            dst_path = status_dirs[to_status] / filename
            
            if src_path.exists():
                shutil.move(str(src_path), str(dst_path))
                logger.info(f"Moved {filename} from {from_status} to {to_status}")
                return True
            else:
                logger.warning(f"File not found: {src_path}")
                return False
                
        except Exception as e:
            logger.error(f"Failed to move {filename} from {from_status} to {to_status}: {e}")
            self.log_error(filename, f"Failed to move from {from_status} to {to_status}: {e}")
            return False
    
    def save_uploaded_files(self, uploaded_files) -> List[str]:
        """Save uploaded files to pending directory"""
        saved_files = []
        for uploaded_file in uploaded_files:
            try:
                file_path = PENDING_DIR / uploaded_file.name
                
                # Avoid overwriting existing files
                counter = 1
                original_name = uploaded_file.name
                while file_path.exists():
                    name_parts = original_name.rsplit('.', 1)
                    if len(name_parts) == 2:
                        file_path = PENDING_DIR / f"{name_parts[0]}_{counter}.{name_parts[1]}"
                    else:
                        file_path = PENDING_DIR / f"{original_name}_{counter}"
                    counter += 1
                
                with open(file_path, "wb") as f:
                    f.write(uploaded_file.getbuffer())
                
                saved_files.append(file_path.name)
                logger.info(f"Saved uploaded file: {file_path.name}")
                
            except Exception as e:
                logger.error(f"Failed to save uploaded file {uploaded_file.name}: {e}")
                self.log_error(uploaded_file.name, f"Failed to save uploaded file: {e}")
        
        return saved_files
    
    def delete_file(self, filename: str, status: str) -> bool:
        """Delete a file from specified status folder"""
        try:
            status_dirs = {
                "pending": PENDING_DIR,
                "processing": PROCESSING_DIR,
                "completed": COMPLETED_DIR,
                "failed": FAILED_DIR
            }
            
            file_path = status_dirs[status] / filename
            if file_path.exists():
                file_path.unlink()
                logger.info(f"Deleted file: {filename} from {status}")
                return True
            else:
                logger.warning(f"File not found for deletion: {file_path}")
                return False
                
        except Exception as e:
            logger.error(f"Failed to delete {filename} from {status}: {e}")
            self.log_error(filename, f"Failed to delete from {status}: {e}")
            return False
    
    def log_error(self, filename: str, error: str):
        """Log error to file"""
        try:
            log_file = LOGS_DIR / "error.log"
            with open(log_file, "a", encoding="utf-8") as f:
                timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                f.write(f"[{timestamp}] {filename}: {error}\n")
        except Exception as e:
            logger.error(f"Failed to write to error log: {e}")
    
    def get_processing_status_df(self) -> pd.DataFrame:
        """Get DataFrame with all files and their status"""
        files_data = []
        
        for status, files in self.get_files_by_status().items():
            status_dir = getattr(self, f"{status.upper()}_DIR")
            for filename in files:
                file_path = status_dir / filename
                try:
                    file_size = file_path.stat().st_size if file_path.exists() else 0
                    file_modified = datetime.fromtimestamp(file_path.stat().st_mtime) if file_path.exists() else None
                    
                    files_data.append({
                        "Filename": filename,
                        "Status": status.title(),
                        "Size (KB)": round(file_size / 1024, 2),
                        "Modified": file_modified.strftime("%Y-%m-%d %H:%M") if file_modified else "Unknown"
                    })
                except Exception as e:
                    logger.warning(f"Failed to get file stats for {filename}: {e}")
        
        return pd.DataFrame(files_data)
    
    def cleanup_processing_folder(self):
        """Move any files stuck in processing back to pending"""
        processing_files = [f.name for f in PROCESSING_DIR.glob("*.pdf")]
        moved = 0
        
        for filename in processing_files:
            if self.move_file(filename, "processing", "pending"):
                moved += 1
        
        if moved > 0:
            logger.info(f"Moved {moved} files from processing back to pending during cleanup")
        
        return moved
