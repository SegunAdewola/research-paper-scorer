"""
Unit tests for extractor modules
"""

import pytest
import sys
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock

# Add src to path
sys.path.append(str(Path(__file__).parent.parent / "src"))

from src.extractors.pdf_extractor import extract_text_from_pdf, extract_metadata_from_text
from src.extractors.citation_service import CitationService

class TestPDFExtractor:
    """Test PDF text extraction functionality"""
    
    def test_extract_metadata_from_text(self):
        """Test metadata extraction from text"""
        sample_text = """
        Machine Learning in Healthcare: A Comprehensive Review
        
        Authors: John Smith, Jane Doe, Bob Johnson
        
        DOI: 10.1234/example.2024.001
        
        Abstract: This paper presents a comprehensive review...
        """
        
        filename = "test_paper.pdf"
        metadata = extract_metadata_from_text(sample_text, filename)
        
        assert isinstance(metadata, dict)
        assert 'title' in metadata
        assert 'doi' in metadata
        assert len(metadata['title']) > 0
    
    def test_extract_metadata_fallback_filename(self):
        """Test metadata extraction falls back to filename"""
        sample_text = "Short text without clear title"
        filename = "machine_learning_paper.pdf"
        
        metadata = extract_metadata_from_text(sample_text, filename)
        
        assert metadata['title'] == "machine learning paper"
    
    @patch('src.extractors.pdf_extractor.PyPDF2.PdfReader')
    @patch('builtins.open')
    def test_pdf_extraction_pypdf2_success(self, mock_open, mock_pdf_reader):
        """Test successful PDF extraction with PyPDF2"""
        # Mock PDF reader
        mock_page = Mock()
        mock_page.extract_text.return_value = "This is extracted text from the PDF."
        
        mock_reader_instance = Mock()
        mock_reader_instance.pages = [mock_page]
        mock_pdf_reader.return_value = mock_reader_instance
        
        # Mock file path
        test_path = Path("test.pdf")
        with patch.object(test_path, 'exists', return_value=True):
            result = extract_text_from_pdf(test_path)
        
        assert "This is extracted text from the PDF." in result
        assert len(result.strip()) > 0

class TestCitationService:
    """Test citation lookup functionality"""
    
    def test_extract_doi_from_text(self):
        """Test DOI extraction from text"""
        sample_text = """
        This is a research paper.
        DOI: 10.1038/nature12373
        Published in Nature journal.
        """
        
        doi = CitationService.extract_doi_from_text(sample_text)
        assert doi == "10.1038/nature12373"
    
    def test_extract_doi_with_prefix(self):
        """Test DOI extraction with doi: prefix"""
        sample_text = "The paper DOI is doi:10.1234/example.2024.001"
        
        doi = CitationService.extract_doi_from_text(sample_text)
        assert doi == "10.1234/example.2024.001"
    
    def test_extract_doi_not_found(self):
        """Test when no DOI is found"""
        sample_text = "This text has no DOI information"
        
        doi = CitationService.extract_doi_from_text(sample_text)
        assert doi is None
    
    @patch('src.extractors.citation_service.requests.get')
    def test_semantic_scholar_query_success(self, mock_get):
        """Test successful Semantic Scholar API query"""
        # Mock successful API response
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            'title': 'Test Paper',
            'authors': [{'name': 'John Doe'}],
            'year': 2024,
            'journal': {'name': 'Test Journal'},
            'citationCount': 42,
            'abstract': 'Test abstract'
        }
        mock_get.return_value = mock_response
        
        result = CitationService.get_paper_metadata(doi="10.1234/test")
        
        assert result['title'] == 'Test Paper'
        assert result['citation_count'] == 42
        assert result['source'] == 'Semantic Scholar'
    
    @patch('src.extractors.citation_service.requests.get')
    def test_api_failure_fallback(self, mock_get):
        """Test API failure handling"""
        # Mock API failure
        mock_get.side_effect = Exception("API Error")
        
        result = CitationService.get_paper_metadata(doi="10.1234/test")
        
        # Should return empty dict on failure
        assert isinstance(result, dict)

if __name__ == "__main__":
    pytest.main([__file__])
