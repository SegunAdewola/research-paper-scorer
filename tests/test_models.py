"""
Unit tests for model handler
"""

import pytest
import json
import sys
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock

# Add src to path
sys.path.append(str(Path(__file__).parent.parent / "src"))

from src.models.model_handler import ModelHandler

class TestModelHandler:
    """Test AI model handler functionality"""
    
    @patch('src.models.model_handler.GEMINI_API_KEY', 'test_key')
    @patch('src.models.model_handler.genai')
    def test_setup_gemini_client(self, mock_genai):
        """Test Gemini client setup"""
        mock_model = Mock()
        mock_genai.GenerativeModel.return_value = mock_model
        
        handler = ModelHandler()
        
        mock_genai.configure.assert_called_once_with(api_key='test_key')
        assert 'gemini' in handler.clients
    
    @patch('src.models.model_handler.ANTHROPIC_API_KEY', 'test_key')
    @patch('src.models.model_handler.anthropic')
    def test_setup_anthropic_client(self, mock_anthropic):
        """Test Anthropic client setup"""
        mock_client = Mock()
        mock_anthropic.Anthropic.return_value = mock_client
        
        handler = ModelHandler()
        
        mock_anthropic.Anthropic.assert_called_once_with(api_key='test_key')
        assert 'claude' in handler.clients
    
    @patch('src.models.model_handler.GROQ_API_KEY', 'test_key')
    @patch('src.models.model_handler.Groq')
    def test_setup_groq_client(self, mock_groq):
        """Test Groq client setup"""
        mock_client = Mock()
        mock_groq.return_value = mock_client
        
        handler = ModelHandler()
        
        mock_groq.assert_called_once_with(api_key='test_key')
        assert 'groq' in handler.clients
    
    def test_no_api_keys_raises_error(self):
        """Test that missing API keys raises error"""
        with patch.multiple('src.models.model_handler', 
                          GEMINI_API_KEY='', 
                          ANTHROPIC_API_KEY='', 
                          GROQ_API_KEY=''):
            with pytest.raises(ValueError, match="No API keys configured"):
                ModelHandler()
    
    @patch('src.models.model_handler.GEMINI_API_KEY', 'test_key')
    @patch('src.models.model_handler.genai')
    def test_score_paper_gemini_success(self, mock_genai):
        """Test successful paper scoring with Gemini"""
        # Setup mocks
        mock_model = Mock()
        mock_response = Mock()
        mock_response.text = '''
        {
          "summary": "Test paper summary",
          "key_findings": "Key findings here",
          "novelty": {"score": 8, "justification": "Novel approach"},
          "methodology": {"score": 7, "justification": "Good methodology"},
          "impact": {"score": 6, "justification": "Moderate impact"},
          "clarity": {"score": 9, "justification": "Very clear"},
          "average_score": 7.5
        }
        '''
        mock_model.generate_content.return_value = mock_response
        mock_genai.GenerativeModel.return_value = mock_model
        
        handler = ModelHandler()
        result = handler.score_paper("Test paper text", "Test Title")
        
        assert result['summary'] == "Test paper summary"
        assert result['novelty']['score'] == 8
        assert result['average_score'] == 7.5
        assert result['model_used'] == 'gemini'
    
    @patch('src.models.model_handler.GEMINI_API_KEY', 'test_key')
    @patch('src.models.model_handler.genai')
    def test_score_paper_json_parsing(self, mock_genai):
        """Test JSON parsing with markdown code blocks"""
        # Setup mocks
        mock_model = Mock()
        mock_response = Mock()
        mock_response.text = '''
        ```json
        {
          "summary": "Test summary",
          "novelty": {"score": 5, "justification": "Average"},
          "methodology": {"score": 5, "justification": "Average"},
          "impact": {"score": 5, "justification": "Average"},
          "clarity": {"score": 5, "justification": "Average"}
        }
        ```
        '''
        mock_model.generate_content.return_value = mock_response
        mock_genai.GenerativeModel.return_value = mock_model
        
        handler = ModelHandler()
        result = handler.score_paper("Test paper text", "Test Title")
        
        assert result['summary'] == "Test summary"
        assert 'average_score' in result  # Should be calculated automatically
    
    def test_get_available_models(self):
        """Test getting available models"""
        with patch.multiple('src.models.model_handler', 
                          GEMINI_API_KEY='key1', 
                          ANTHROPIC_API_KEY='', 
                          GROQ_API_KEY='key3'):
            with patch('src.models.model_handler.genai'), \
                 patch('src.models.model_handler.Groq'):
                handler = ModelHandler()
                models = handler.get_available_models()
                
                assert isinstance(models, list)
                assert len(models) >= 1  # At least Gemini should be available
    
    def test_get_default_prompt(self):
        """Test default prompt generation"""
        with patch('src.models.model_handler.GEMINI_API_KEY', 'test_key'), \
             patch('src.models.model_handler.genai'):
            handler = ModelHandler()
            prompt = handler._get_default_prompt()
            
            assert isinstance(prompt, str)
            assert "novelty" in prompt.lower()
            assert "methodology" in prompt.lower()
            assert "json" in prompt.lower()

if __name__ == "__main__":
    pytest.main([__file__])
