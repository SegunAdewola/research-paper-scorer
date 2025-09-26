"""
Main paper processing pipeline
"""

import logging
import time
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional
from concurrent.futures import ThreadPoolExecutor, as_completed

from src.extractors.pdf_extractor import extract_text_from_pdf, extract_metadata_from_text
from src.extractors.citation_service import CitationService
from src.models.model_handler import ModelHandler
from src.processors.file_manager import FileManager
from src.outputs.csv_handler import CSVHandler
from config import *

logger = logging.getLogger(__name__)

class PaperProcessor:
    """Main pipeline for processing research papers"""
    
    def __init__(self):
        self.citation_service = CitationService()
        self.model_handler = ModelHandler()
        self.file_manager = FileManager()
        self.csv_handler = CSVHandler()
        
        # Processing state
        self.is_processing = False
        self.should_stop = False
        self.current_progress = {
            'current_file': '',
            'processed': 0,
            'total': 0,
            'successful': 0,
            'failed': 0,
            'start_time': None
        }
    
    def process_single_paper(self, filename: str, scoring_prompt: str = None) -> bool:
        """Process a single paper through the complete pipeline"""
        logger.info(f"📄 Processing: {filename}")
        self.current_progress['current_file'] = filename
        
        try:
            # Move to processing folder
            if not self.file_manager.move_file(filename, "pending", "processing"):
                raise Exception("Failed to move file to processing folder")
            
            # Extract text from PDF
            pdf_path = PROCESSING_DIR / filename
            text = extract_text_from_pdf(pdf_path)
            logger.info(f"✅ Text extracted ({len(text)} chars)")
            
            # Extract metadata and DOI
            metadata = extract_metadata_from_text(text, filename)
            doi = self.citation_service.extract_doi_from_text(text)
            title = metadata.get('title', filename.replace('.pdf', ''))
            
            # Get citation data
            citation_data = self.citation_service.get_paper_metadata(doi=doi, title=title)
            logger.info(f"📊 Citation data retrieved from {citation_data.get('source', 'unknown')}")
            
            # Score the paper
            scores = self.model_handler.score_paper(text, title, scoring_prompt)
            logger.info(f"✅ Paper scored using {scores.get('model_used', 'unknown')}")
            
            # Format result row
            result_row = self._format_result_row(filename, doi, title, citation_data, scores)
            
            # Write to CSV
            self.csv_handler.write_result(result_row)
            logger.info("💾 Results saved to CSV")
            
            # Move to completed
            self.file_manager.move_file(filename, "processing", "completed")
            logger.info(f"✅ {filename} completed successfully")
            
            return True
            
        except Exception as e:
            error_msg = str(e)
            logger.error(f"❌ Failed to process {filename}: {error_msg}")
            
            # Log error
            self.file_manager.log_error(filename, error_msg)
            
            # Move to failed folder
            try:
                self.file_manager.move_file(filename, "processing", "failed")
            except:
                pass  # File might not be in processing folder anymore
            
            return False
    
    def run_pipeline(self, scoring_prompt: str = None, max_files: Optional[int] = None) -> Dict:
        """Run the complete processing pipeline"""
        logger.info("🚀 Starting Research Paper Scoring Pipeline")
        
        # Initialize processing state
        self.is_processing = True
        self.should_stop = False
        
        # Cleanup any files stuck in processing
        self.file_manager.cleanup_processing_folder()
        
        # Get pending files
        pending_files = self.file_manager.get_files_by_status()["pending"]
        if not pending_files:
            logger.warning("No PDF files found in pending folder!")
            return self._get_processing_summary()
        
        # Limit files if specified
        if max_files:
            pending_files = pending_files[:max_files]
        
        total_files = len(pending_files)
        logger.info(f"📚 Found {total_files} papers to process")
        
        # Initialize progress tracking
        self.current_progress.update({
            'total': total_files,
            'processed': 0,
            'successful': 0,
            'failed': 0,
            'start_time': datetime.now()
        })
        
        # Process in batches
        successful = 0
        failed = 0
        
        try:
            for i in range(0, total_files, BATCH_SIZE):
                if self.should_stop:
                    logger.info("🛑 Processing stopped by user")
                    break
                
                batch = pending_files[i:i + BATCH_SIZE]
                logger.info(f"📦 Processing batch {i//BATCH_SIZE + 1}: {len(batch)} papers")
                
                # Process batch with threading
                with ThreadPoolExecutor(max_workers=min(MAX_WORKERS, len(batch))) as executor:
                    futures = [
                        executor.submit(self.process_single_paper, filename, scoring_prompt) 
                        for filename in batch
                    ]
                    
                    for future in as_completed(futures):
                        if self.should_stop:
                            break
                            
                        result = future.result()
                        self.current_progress['processed'] += 1
                        
                        if result:
                            successful += 1
                            self.current_progress['successful'] += 1
                        else:
                            failed += 1
                            self.current_progress['failed'] += 1
                
                # Rate limiting pause between batches
                if i + BATCH_SIZE < total_files and not self.should_stop:
                    logger.info("⏳ Pausing between batches...")
                    time.sleep(10)
        
        finally:
            self.is_processing = False
        
        # Final summary
        summary = self._get_processing_summary()
        logger.info(f"🎉 Pipeline completed!")
        logger.info(f"✅ Successful: {summary['successful']}")
        logger.info(f"❌ Failed: {summary['failed']}")
        
        return summary
    
    def stop_processing(self):
        """Stop the processing pipeline"""
        self.should_stop = True
        logger.info("🛑 Stop signal sent to pipeline")
    
    def get_processing_status(self) -> Dict:
        """Get current processing status"""
        status = self.current_progress.copy()
        status['is_processing'] = self.is_processing
        
        if status['start_time'] and status['processed'] > 0:
            elapsed = (datetime.now() - status['start_time']).total_seconds()
            status['elapsed_time'] = elapsed
            status['avg_time_per_paper'] = elapsed / status['processed']
            
            if status['total'] > status['processed']:
                remaining = status['total'] - status['processed']
                status['estimated_remaining'] = remaining * status['avg_time_per_paper']
        
        return status
    
    def _format_result_row(self, filename: str, doi: Optional[str], title: str, 
                          citation_data: Dict, scores: Dict) -> List:
        """Format data into result row for CSV output"""
        
        # Extract authors
        authors = ""
        if citation_data.get('authors'):
            authors = ", ".join(citation_data['authors'][:5])  # First 5 authors
        
        # Create DOI link
        doi_link = f"https://doi.org/{doi}" if doi else ""
        
        # Use citation data title if available and better than extracted
        final_title = citation_data.get('title', title)
        if not final_title or len(final_title) < 10:
            final_title = title
        
        return [
            filename,
            doi or "N/A",
            final_title,
            authors or "N/A", 
            citation_data.get('year', "N/A"),
            citation_data.get('journal', "N/A"),
            citation_data.get('citation_count', 0),
            scores.get('summary', 'N/A'),
            scores.get('key_findings', 'N/A'),
            doi_link,
            scores.get('novelty', {}).get('score', 0),
            scores.get('novelty', {}).get('justification', 'N/A'),
            scores.get('methodology', {}).get('score', 0),
            scores.get('methodology', {}).get('justification', 'N/A'),
            scores.get('impact', {}).get('score', 0),
            scores.get('impact', {}).get('justification', 'N/A'),
            scores.get('clarity', {}).get('score', 0),
            scores.get('clarity', {}).get('justification', 'N/A'),
            scores.get('average_score', 0),
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            scores.get('model_used', 'unknown')
        ]
    
    def _get_processing_summary(self) -> Dict:
        """Get processing summary"""
        return {
            'successful': self.current_progress['successful'],
            'failed': self.current_progress['failed'],
            'total_processed': self.current_progress['processed'],
            'total_files': self.current_progress['total'],
            'is_processing': self.is_processing
        }
