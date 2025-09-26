"""
Unit tests for processor modules
"""

import pytest
import sys
import tempfile
import shutil
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
import pandas as pd

# Add src to path
sys.path.append(str(Path(__file__).parent.parent / "src"))

from src.processors.file_manager import FileManager
from src.processors.paper_processor import PaperProcessor
from src.outputs.csv_handler import CSVHandler

class TestFileManager:
    """Test file management functionality"""
    
    def setup_method(self):
        """Setup test environment"""
        self.temp_dir = Path(tempfile.mkdtemp())
        
        # Create test directory structure
        for folder in ['pending', 'processing', 'completed', 'failed', 'outputs']:
            (self.temp_dir / folder).mkdir()
        
        # Mock the config paths
        self.patches = [
            patch('src.processors.file_manager.PENDING_DIR', self.temp_dir / 'pending'),
            patch('src.processors.file_manager.PROCESSING_DIR', self.temp_dir / 'processing'),
            patch('src.processors.file_manager.COMPLETED_DIR', self.temp_dir / 'completed'),
            patch('src.processors.file_manager.FAILED_DIR', self.temp_dir / 'failed'),
            patch('src.processors.file_manager.OUTPUTS_DIR', self.temp_dir / 'outputs'),
            patch('src.processors.file_manager.LOGS_DIR', self.temp_dir / 'logs')
        ]
        
        for p in self.patches:
            p.start()
    
    def teardown_method(self):
        """Cleanup test environment"""
        for p in self.patches:
            p.stop()
        shutil.rmtree(self.temp_dir)
    
    def test_get_files_by_status(self):
        """Test getting files organized by status"""
        # Create test files
        (self.temp_dir / 'pending' / 'test1.pdf').touch()
        (self.temp_dir / 'pending' / 'test2.pdf').touch()
        (self.temp_dir / 'completed' / 'test3.pdf').touch()
        
        file_manager = FileManager()
        files = file_manager.get_files_by_status()
        
        assert len(files['pending']) == 2
        assert len(files['completed']) == 1
        assert len(files['processing']) == 0
        assert len(files['failed']) == 0
        assert 'test1.pdf' in files['pending']
        assert 'test3.pdf' in files['completed']
    
    def test_get_file_stats(self):
        """Test getting file count statistics"""
        # Create test files
        (self.temp_dir / 'pending' / 'test1.pdf').touch()
        (self.temp_dir / 'failed' / 'test2.pdf').touch()
        
        file_manager = FileManager()
        stats = file_manager.get_file_stats()
        
        assert stats['pending'] == 1
        assert stats['failed'] == 1
        assert stats['processing'] == 0
        assert stats['completed'] == 0
    
    def test_move_file_success(self):
        """Test successful file movement"""
        # Create test file
        test_file = self.temp_dir / 'pending' / 'test.pdf'
        test_file.touch()
        
        file_manager = FileManager()
        result = file_manager.move_file('test.pdf', 'pending', 'processing')
        
        assert result is True
        assert not (self.temp_dir / 'pending' / 'test.pdf').exists()
        assert (self.temp_dir / 'processing' / 'test.pdf').exists()
    
    def test_move_file_not_found(self):
        """Test file movement when file doesn't exist"""
        file_manager = FileManager()
        result = file_manager.move_file('nonexistent.pdf', 'pending', 'processing')
        
        assert result is False
    
    def test_delete_file_success(self):
        """Test successful file deletion"""
        # Create test file
        test_file = self.temp_dir / 'failed' / 'test.pdf'
        test_file.touch()
        
        file_manager = FileManager()
        result = file_manager.delete_file('test.pdf', 'failed')
        
        assert result is True
        assert not test_file.exists()
    
    def test_cleanup_processing_folder(self):
        """Test cleanup of processing folder"""
        # Create files in processing folder
        (self.temp_dir / 'processing' / 'stuck1.pdf').touch()
        (self.temp_dir / 'processing' / 'stuck2.pdf').touch()
        
        file_manager = FileManager()
        moved = file_manager.cleanup_processing_folder()
        
        assert moved == 2
        assert len(list((self.temp_dir / 'processing').glob('*.pdf'))) == 0
        assert len(list((self.temp_dir / 'pending').glob('*.pdf'))) == 2

class TestCSVHandler:
    """Test CSV handling functionality"""
    
    def setup_method(self):
        """Setup test environment"""
        self.temp_dir = Path(tempfile.mkdtemp())
        
        # Mock the outputs directory
        self.patch = patch('src.outputs.csv_handler.OUTPUTS_DIR', self.temp_dir)
        self.patch.start()
    
    def teardown_method(self):
        """Cleanup test environment"""
        self.patch.stop()
        shutil.rmtree(self.temp_dir)
    
    def test_csv_handler_initialization(self):
        """Test CSV handler initialization"""
        csv_handler = CSVHandler()
        
        assert csv_handler.csv_path.exists()
        assert csv_handler.csv_path.suffix == '.csv'
        
        # Check headers were written
        with open(csv_handler.csv_path, 'r') as f:
            first_line = f.readline().strip()
            assert 'Paper_Name' in first_line
            assert 'DOI' in first_line
    
    def test_write_result(self):
        """Test writing a single result"""
        csv_handler = CSVHandler()
        
        test_row = [
            'test_paper.pdf', '10.1234/test', 'Test Paper Title', 
            'John Doe', '2024', 'Test Journal', '5',
            'Paper summary', 'Key findings', 'https://doi.org/10.1234/test',
            '8', 'Novel approach', '7', 'Good methodology', 
            '6', 'Moderate impact', '9', 'Very clear', '7.5',
            '2024-01-01 12:00:00', 'gemini'
        ]
        
        result = csv_handler.write_result(test_row)
        assert result is True
        
        # Verify content was written
        df = pd.read_csv(csv_handler.csv_path)
        assert len(df) == 1
        assert df.iloc[0]['Paper_Name'] == 'test_paper.pdf'
        assert df.iloc[0]['Average_Score'] == 7.5
    
    def test_read_results(self):
        """Test reading results from CSV"""
        csv_handler = CSVHandler()
        
        # Write test data
        test_row = ['test.pdf', '10.1234/test', 'Test Paper', 'Author', '2024', 'Journal', '0', '', '', '', '5', '', '5', '', '5', '', '5', '', '5.0', '2024-01-01', 'test_model']
        csv_handler.write_result(test_row)
        
        # Read back
        df = csv_handler.read_results()
        
        assert len(df) == 1
        assert df.iloc[0]['Paper_Name'] == 'test.pdf'
    
    def test_export_summary(self):
        """Test summary statistics export"""
        csv_handler = CSVHandler()
        
        # Write test data with different scores
        test_rows = [
            ['paper1.pdf', '', 'Paper 1', '', '2024', '', '10', '', '', '', '8', '', '7', '', '6', '', '9', '', '7.5', '2024-01-01', 'gemini'],
            ['paper2.pdf', '', 'Paper 2', '', '2024', '', '5', '', '', '', '6', '', '8', '', '7', '', '8', '', '7.25', '2024-01-01', 'claude']
        ]
        
        for row in test_rows:
            csv_handler.write_result(row)
        
        summary = csv_handler.export_summary()
        
        assert summary['total_papers'] == 2
        assert 'avg_novelty_score' in summary
        assert 'avg_overall_score' in summary
        assert summary['papers_with_citations'] == 1  # One paper has 10 citations

class TestPaperProcessor:
    """Test paper processing pipeline"""
    
    def setup_method(self):
        """Setup test environment"""
        self.temp_dir = Path(tempfile.mkdtemp())
        
        # Mock all the dependencies
        self.patches = [
            patch('src.processors.paper_processor.PROCESSING_DIR', self.temp_dir / 'processing'),
            patch('src.processors.paper_processor.COMPLETED_DIR', self.temp_dir / 'completed'),
        ]
        
        for p in self.patches:
            p.start()
    
    def teardown_method(self):
        """Cleanup test environment"""
        for p in self.patches:
            p.stop()
        shutil.rmtree(self.temp_dir)
    
    @patch('src.processors.paper_processor.CitationService')
    @patch('src.processors.paper_processor.ModelHandler')
    @patch('src.processors.paper_processor.FileManager')
    @patch('src.processors.paper_processor.CSVHandler')
    def test_paper_processor_initialization(self, mock_csv, mock_fm, mock_mh, mock_cs):
        """Test paper processor initialization"""
        processor = PaperProcessor()
        
        assert processor.is_processing is False
        assert processor.should_stop is False
        assert processor.current_progress['processed'] == 0
    
    def test_get_processing_status(self):
        """Test getting processing status"""
        with patch('src.processors.paper_processor.CitationService'), \
             patch('src.processors.paper_processor.ModelHandler'), \
             patch('src.processors.paper_processor.FileManager'), \
             patch('src.processors.paper_processor.CSVHandler'):
            
            processor = PaperProcessor()
            status = processor.get_processing_status()
            
            assert isinstance(status, dict)
            assert 'is_processing' in status
            assert 'processed' in status
            assert 'total' in status
    
    def test_stop_processing(self):
        """Test stopping processing"""
        with patch('src.processors.paper_processor.CitationService'), \
             patch('src.processors.paper_processor.ModelHandler'), \
             patch('src.processors.paper_processor.FileManager'), \
             patch('src.processors.paper_processor.CSVHandler'):
            
            processor = PaperProcessor()
            processor.stop_processing()
            
            assert processor.should_stop is True

if __name__ == "__main__":
    pytest.main([__file__])
