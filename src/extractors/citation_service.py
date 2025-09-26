"""
Citation lookup service using Semantic Scholar and OpenAlex APIs
"""

import requests
import time
import logging
from tenacity import retry, stop_after_attempt, wait_exponential
from typing import Dict, Optional
import re

logger = logging.getLogger(__name__)

class CitationService:
    """Service for looking up paper citations and metadata"""
    
    SEMANTIC_SCHOLAR_BASE = "https://api.semanticscholar.org/graph/v1"
    OPENALEX_BASE = "https://api.openalex.org"
    
    @staticmethod
    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=8))
    def get_paper_metadata(doi: Optional[str] = None, title: Optional[str] = None) -> Dict:
        """Get citation count and metadata from external APIs"""
        
        # Try Semantic Scholar first
        try:
            result = CitationService._query_semantic_scholar(doi, title)
            if result:
                logger.info(f"Found metadata via Semantic Scholar for {doi or title}")
                return result
        except Exception as e:
            logger.warning(f"Semantic Scholar query failed: {e}")
        
        # Fallback to OpenAlex
        try:
            if doi:  # OpenAlex works better with DOI
                result = CitationService._query_openalex(doi)
                if result:
                    logger.info(f"Found metadata via OpenAlex for {doi}")
                    return result
        except Exception as e:
            logger.warning(f"OpenAlex query failed: {e}")
        
        logger.warning(f"No metadata found for DOI: {doi}, Title: {title}")
        return {}
    
    @staticmethod
    def _query_semantic_scholar(doi: Optional[str], title: Optional[str]) -> Dict:
        """Query Semantic Scholar API"""
        if doi:
            # Query by DOI
            url = f"{CitationService.SEMANTIC_SCHOLAR_BASE}/paper/DOI:{doi}"
            params = {
                "fields": "paperId,title,authors,year,journal,citationCount,url,abstract"
            }
            
            response = requests.get(url, params=params, timeout=10)
            if response.status_code == 200:
                return CitationService._format_semantic_scholar_response(response.json())
                
        elif title:
            # Search by title
            search_url = f"{CitationService.SEMANTIC_SCHOLAR_BASE}/paper/search"
            params = {
                "query": title,
                "fields": "paperId,title,authors,year,journal,citationCount,url,abstract",
                "limit": 1
            }
            
            response = requests.get(search_url, params=params, timeout=10)
            if response.status_code == 200:
                data = response.json()
                if data.get('data') and len(data['data']) > 0:
                    return CitationService._format_semantic_scholar_response(data['data'][0])
        
        return {}
    
    @staticmethod
    def _query_openalex(doi: str) -> Dict:
        """Query OpenAlex API"""
        url = f"{CitationService.OPENALEX_BASE}/works/doi:{doi}"
        
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            data = response.json()
            return CitationService._format_openalex_response(data)
        
        return {}
    
    @staticmethod
    def _format_semantic_scholar_response(data: Dict) -> Dict:
        """Format Semantic Scholar response"""
        authors = []
        if data.get('authors'):
            authors = [author.get('name', '') for author in data['authors'][:5]]
        
        journal_name = ""
        if data.get('journal'):
            journal_name = data['journal'].get('name', '')
        
        return {
            'title': data.get('title', ''),
            'authors': authors,
            'year': data.get('year'),
            'journal': journal_name,
            'citation_count': data.get('citationCount', 0),
            'abstract': data.get('abstract', ''),
            'url': data.get('url', ''),
            'source': 'Semantic Scholar'
        }
    
    @staticmethod
    def _format_openalex_response(data: Dict) -> Dict:
        """Format OpenAlex response"""
        authors = []
        if data.get('authorships'):
            authors = [
                authorship.get('author', {}).get('display_name', '') 
                for authorship in data['authorships'][:5]
            ]
        
        journal_name = ""
        if data.get('primary_location', {}).get('source'):
            journal_name = data['primary_location']['source'].get('display_name', '')
        
        return {
            'title': data.get('title', ''),
            'authors': authors,
            'year': data.get('publication_year'),
            'journal': journal_name,
            'citation_count': data.get('cited_by_count', 0),
            'abstract': '',  # OpenAlex doesn't provide abstracts
            'url': data.get('doi', ''),
            'source': 'OpenAlex'
        }
    
    @staticmethod
    def extract_doi_from_text(text: str) -> Optional[str]:
        """Extract DOI from paper text using regex"""
        # Common DOI patterns
        patterns = [
            r'10\.\d{4,}\/[^\s\]]+',  # Standard DOI format
            r'doi:\s*10\.\d{4,}\/[^\s\]]+',  # With 'doi:' prefix
            r'DOI:\s*10\.\d{4,}\/[^\s\]]+',  # With 'DOI:' prefix
        ]
        
        # Look in first 3000 characters (usually in header/footer)
        search_text = text[:3000].lower()
        
        for pattern in patterns:
            matches = re.findall(pattern, search_text, re.IGNORECASE)
            if matches:
                doi = matches[0]
                # Clean up the DOI
                doi = doi.replace('doi:', '').replace('DOI:', '').strip()
                logger.info(f"Extracted DOI: {doi}")
                return doi
        
        logger.info("No DOI found in text")
        return None
