"""
CSV output handling for research paper scoring results
"""

import csv
import os
import logging
from pathlib import Path
from datetime import datetime
from typing import List
import pandas as pd

from config import DEFAULT_OUTPUT_COLUMNS, OUTPUTS_DIR

logger = logging.getLogger(__name__)

class CSVHandler:
    """Handles CSV output operations"""
    
    def __init__(self, output_columns: List[str] = None):
        self.output_columns = output_columns or DEFAULT_OUTPUT_COLUMNS
        self.csv_path = OUTPUTS_DIR / f"scores_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        self.setup_csv()
    
    def setup_csv(self):
        """Initialize CSV file with headers"""
        try:
            OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)
            
            # Check if file exists, if not create with headers
            if not self.csv_path.exists():
                with open(self.csv_path, 'w', newline='', encoding='utf-8') as f:
                    writer = csv.writer(f)
                    writer.writerow(self.output_columns)
                logger.info(f"✅ CSV file initialized: {self.csv_path}")
            
        except Exception as e:
            logger.error(f"❌ Failed to setup CSV: {e}")
            raise
    
    def write_result(self, result_row: List) -> bool:
        """Write a single result row to CSV"""
        try:
            with open(self.csv_path, 'a', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(result_row)
            return True
            
        except Exception as e:
            logger.error(f"❌ Failed to write to CSV: {e}")
            return False
    
    def write_batch_results(self, result_rows: List[List]) -> int:
        """Write multiple result rows to CSV"""
        written = 0
        try:
            with open(self.csv_path, 'a', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                for row in result_rows:
                    writer.writerow(row)
                    written += 1
            
            logger.info(f"✅ Wrote {written} rows to CSV")
            return written
            
        except Exception as e:
            logger.error(f"❌ Failed to write batch to CSV: {e}")
            return written
    
    def read_results(self) -> pd.DataFrame:
        """Read results from CSV file"""
        try:
            if self.csv_path.exists():
                df = pd.read_csv(self.csv_path)
                logger.info(f"📊 Read {len(df)} rows from CSV")
                return df
            else:
                logger.warning("CSV file does not exist")
                return pd.DataFrame(columns=self.output_columns)
                
        except Exception as e:
            logger.error(f"❌ Failed to read CSV: {e}")
            return pd.DataFrame(columns=self.output_columns)
    
    def get_csv_path(self) -> Path:
        """Get the current CSV file path"""
        return self.csv_path
    
    def get_latest_csv(self) -> Path:
        """Get the most recent CSV file in outputs directory"""
        try:
            csv_files = list(OUTPUTS_DIR.glob("scores_*.csv"))
            if csv_files:
                # Sort by modification time, return most recent
                latest = max(csv_files, key=lambda f: f.stat().st_mtime)
                return latest
            else:
                return self.csv_path
                
        except Exception as e:
            logger.error(f"❌ Failed to find latest CSV: {e}")
            return self.csv_path
    
    def export_summary(self) -> dict:
        """Export summary statistics from results"""
        try:
            df = self.read_results()
            if df.empty:
                return {}
            
            # Calculate summary statistics
            summary = {
                'total_papers': len(df),
                'avg_novelty_score': df['Novelty_Score'].mean() if 'Novelty_Score' in df.columns else 0,
                'avg_methodology_score': df['Methodology_Score'].mean() if 'Methodology_Score' in df.columns else 0,
                'avg_impact_score': df['Impact_Score'].mean() if 'Impact_Score' in df.columns else 0,
                'avg_clarity_score': df['Clarity_Score'].mean() if 'Clarity_Score' in df.columns else 0,
                'avg_overall_score': df['Average_Score'].mean() if 'Average_Score' in df.columns else 0,
                'models_used': df['Model_Used'].value_counts().to_dict() if 'Model_Used' in df.columns else {},
                'papers_with_citations': len(df[df['Citations'] > 0]) if 'Citations' in df.columns else 0,
                'avg_citations': df['Citations'].mean() if 'Citations' in df.columns else 0
            }
            
            return summary
            
        except Exception as e:
            logger.error(f"❌ Failed to generate summary: {e}")
            return {}
