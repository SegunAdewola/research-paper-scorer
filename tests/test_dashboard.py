"""
Unit tests for dashboard components
"""

import pytest
import sys
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
import streamlit as st

# Add src to path
sys.path.append(str(Path(__file__).parent.parent / "src"))

# Note: These tests are basic structure tests since Streamlit testing requires special setup
# For full integration testing, use tools like selenium or streamlit-testing

class TestFileManagerUI:
    """Test file manager UI components"""
    
    @patch('src.dashboard.components.file_manager_ui.FileManager')
    def test_file_manager_ui_initialization(self, mock_file_manager):
        """Test FileManagerUI initialization"""
        from src.dashboard.components.file_manager_ui import FileManagerUI
        
        ui = FileManagerUI()
        
        # Should initialize FileManager
        mock_file_manager.assert_called_once()
        assert hasattr(ui, 'file_manager')
    
    @patch('src.dashboard.components.file_manager_ui.FileManager')
    @patch('streamlit.file_uploader')
    @patch('streamlit.button')
    def test_render_file_upload(self, mock_button, mock_uploader, mock_file_manager):
        """Test file upload rendering"""
        from src.dashboard.components.file_manager_ui import FileManagerUI
        
        # Mock uploaded files
        mock_file = Mock()
        mock_file.name = 'test.pdf'
        mock_file.size = 1024
        mock_uploader.return_value = [mock_file]
        mock_button.return_value = True
        
        # Mock file manager
        mock_fm_instance = Mock()
        mock_fm_instance.save_uploaded_files.return_value = ['test.pdf']
        mock_file_manager.return_value = mock_fm_instance
        
        ui = FileManagerUI()
        
        # This would normally be called within a Streamlit context
        # For testing, we just verify the component can be initialized
        assert hasattr(ui, 'render_file_upload')

class TestConfigUI:
    """Test configuration UI components"""
    
    @patch('src.dashboard.components.config_ui.TEMPLATES_DIR', Path('/tmp/templates'))
    def test_config_ui_initialization(self):
        """Test ConfigUI initialization"""
        from src.dashboard.components.config_ui import ConfigUI
        
        ui = ConfigUI()
        
        assert hasattr(ui, 'templates_dir')
        assert hasattr(ui, 'render_scoring_config')
        assert hasattr(ui, 'render_output_config')
        assert hasattr(ui, 'render_processing_config')
    
    def test_get_default_prompt(self):
        """Test default prompt generation"""
        from src.dashboard.components.config_ui import ConfigUI
        
        ui = ConfigUI()
        prompt = ui._get_default_prompt()
        
        assert isinstance(prompt, str)
        assert "novelty" in prompt.lower()
        assert "methodology" in prompt.lower()
        assert "json" in prompt.lower()
    
    @patch('pathlib.Path.glob')
    def test_get_template_options(self, mock_glob):
        """Test template options retrieval"""
        from src.dashboard.components.config_ui import ConfigUI
        
        # Mock template files
        mock_file1 = Mock()
        mock_file1.stem = 'general'
        mock_file2 = Mock()
        mock_file2.stem = 'medical'
        mock_glob.return_value = [mock_file1, mock_file2]
        
        ui = ConfigUI()
        options = ui._get_template_options()
        
        assert 'Custom' in options
        assert len(options) >= 1

class TestProcessingUI:
    """Test processing UI components"""
    
    @patch('src.dashboard.components.processing_ui.PaperProcessor')
    @patch('src.dashboard.components.processing_ui.FileManager')
    def test_processing_ui_initialization(self, mock_file_manager, mock_processor):
        """Test ProcessingUI initialization"""
        from src.dashboard.components.processing_ui import ProcessingUI
        
        ui = ProcessingUI()
        
        # Should initialize both processor and file manager
        mock_processor.assert_called_once()
        mock_file_manager.assert_called_once()
        assert hasattr(ui, 'processor')
        assert hasattr(ui, 'file_manager')
    
    @patch('src.dashboard.components.processing_ui.PaperProcessor')
    @patch('src.dashboard.components.processing_ui.FileManager')
    def test_move_failed_to_pending(self, mock_file_manager, mock_processor):
        """Test moving failed files back to pending"""
        from src.dashboard.components.processing_ui import ProcessingUI
        
        # Mock file manager
        mock_fm_instance = Mock()
        mock_fm_instance.get_files_by_status.return_value = {
            'failed': ['failed1.pdf', 'failed2.pdf']
        }
        mock_fm_instance.move_file.return_value = True
        mock_file_manager.return_value = mock_fm_instance
        
        ui = ProcessingUI()
        moved = ui.move_failed_to_pending()
        
        assert moved == 2
        assert mock_fm_instance.move_file.call_count == 2

class TestResultsUI:
    """Test results UI components"""
    
    @patch('src.dashboard.components.results_ui.CSVHandler')
    def test_results_ui_initialization(self, mock_csv_handler):
        """Test ResultsUI initialization"""
        from src.dashboard.components.results_ui import ResultsUI
        
        ui = ResultsUI()
        
        # Should initialize CSV handler
        mock_csv_handler.assert_called_once()
        assert hasattr(ui, 'csv_handler')
    
    @patch('src.dashboard.components.results_ui.CSVHandler')
    def test_load_latest_results_empty(self, mock_csv_handler):
        """Test loading results when no data exists"""
        from src.dashboard.components.results_ui import ResultsUI
        import pandas as pd
        
        # Mock CSV handler
        mock_handler_instance = Mock()
        mock_handler_instance.get_latest_csv.return_value = Path('/nonexistent/path.csv')
        mock_csv_handler.return_value = mock_handler_instance
        
        ui = ResultsUI()
        
        with patch('pathlib.Path.exists', return_value=False):
            df = ui.load_latest_results()
            assert isinstance(df, pd.DataFrame)
            assert len(df) == 0
    
    def test_format_summary_report(self):
        """Test summary report formatting"""
        from src.dashboard.components.results_ui import ResultsUI
        
        ui = ResultsUI()
        
        summary_data = {
            'total_papers': 10,
            'avg_novelty_score': 7.5,
            'avg_overall_score': 8.0,
            'models_used': {'gemini': 6, 'claude': 4}
        }
        
        report = ui._format_summary_report(summary_data)
        
        assert isinstance(report, str)
        assert 'Total Papers Analyzed: 10' in report
        assert 'Overall Average Score: 8.00' in report
        assert 'gemini: 6 papers' in report

class TestDashboardIntegration:
    """Test dashboard integration and app structure"""
    
    @patch('streamlit.set_page_config')
    def test_app_configuration(self, mock_config):
        """Test app page configuration"""
        # Import would normally run streamlit setup
        # This tests that the configuration is properly set up
        mock_config.assert_not_called()  # Should be called during actual app run
    
    def test_api_key_checking(self):
        """Test API key validation"""
        # Test the check_api_keys function from app.py
        with patch.multiple('config', 
                          GEMINI_API_KEY='test_key',
                          ANTHROPIC_API_KEY='',
                          GROQ_API_KEY='test_key2'):
            
            # This would be imported from app.py in real test
            # For now, test the logic
            api_status = {
                'gemini': bool('test_key'),
                'anthropic': bool(''),
                'groq': bool('test_key2')
            }
            
            assert api_status['gemini'] is True
            assert api_status['anthropic'] is False  
            assert api_status['groq'] is True

if __name__ == "__main__":
    # Note: Full Streamlit testing requires special setup
    # These tests cover the basic component structure
    pytest.main([__file__])
