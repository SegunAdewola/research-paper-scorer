"""
AI Model Handler for Research Paper Scoring
Supports multiple AI providers with automatic fallback
"""

import json
import google.generativeai as genai
import anthropic
from groq import Groq
from tenacity import retry, stop_after_attempt, wait_exponential
from config import GEMINI_API_KEY, ANTHROPIC_API_KEY, GROQ_API_KEY

class ModelHandler:
    """Handles AI model interactions with fallback support"""
    
    def __init__(self):
        self.clients = {}
        self.setup_clients()
    
    def setup_clients(self):
        """Initialize API clients"""
        try:
            if GEMINI_API_KEY:
                genai.configure(api_key=GEMINI_API_KEY)
                self.clients['gemini'] = genai.GenerativeModel('gemini-2.5-flash')
                print("✅ Gemini client initialized")
        except Exception as e:
            print(f"⚠️ Gemini setup failed: {e}")
        
        try:
            if ANTHROPIC_API_KEY:
                self.clients['claude'] = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
                print("✅ Claude client initialized")
        except Exception as e:
            print(f"⚠️ Claude setup failed: {e}")
        
        try:
            if GROQ_API_KEY:
                self.clients['groq'] = Groq(api_key=GROQ_API_KEY)
                print("✅ Groq client initialized")
        except Exception as e:
            print(f"⚠️ Groq setup failed: {e}")
    
    def get_available_models(self):
        """Return list of available models"""
        return list(self.clients.keys())
    
    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=4, max=10))
    def score_paper(self, text, title="Unknown", scoring_prompt=""):
        """Score a paper using available models with fallback"""
        if not scoring_prompt:
            scoring_prompt = self._get_default_prompt()
            
        prompt = f"Paper Title: {title}\n\nPaper Content:\n{text}\n\n{scoring_prompt}"
        
        # Try models in order of preference
        for model_name in ['gemini', 'claude', 'groq']:
            if model_name not in self.clients:
                continue
                
            try:
                if model_name == 'gemini':
                    response = self.clients['gemini'].generate_content(prompt)
                    result = response.text
                elif model_name == 'claude':
                    message = self.clients['claude'].messages.create(
                        model="claude-3-sonnet-20240229",
                        max_tokens=2000,
                        messages=[{"role": "user", "content": prompt}]
                    )
                    result = message.content[0].text
                elif model_name == 'groq':
                    completion = self.clients['groq'].chat.completions.create(
                        messages=[{"role": "user", "content": prompt}],
                        model="llama3-8b-8192",
                        max_tokens=2000
                    )
                    result = completion.choices[0].message.content
                
                # Parse JSON response
                try:
                    # Clean the response and extract JSON
                    clean_result = result.strip()
                    if "```json" in clean_result:
                        clean_result = clean_result.split("```json")[1].split("```")[0]
                    elif "```" in clean_result:
                        clean_result = clean_result.split("```")[1].split("```")[0]
                    
                    score_data = json.loads(clean_result)
                    score_data['model_used'] = model_name
                    return score_data
                    
                except json.JSONDecodeError:
                    print(f"⚠️ JSON parsing failed for {model_name}, trying next model")
                    continue
                    
            except Exception as e:
                print(f"⚠️ {model_name} failed: {e}")
                continue
        
        raise Exception("All models failed to process the paper")
    
    def _get_default_prompt(self):
        """Default scoring prompt if none provided"""
        return """
        Score this research paper on the following dimensions (1-10 scale):

        1. Novelty: How novel is the research approach or findings?
        2. Methodology: How rigorous is the experimental design and methodology?
        3. Impact: What is the potential real-world impact or significance?
        4. Clarity: How well-written, clear, and well-structured is the paper?

        For each dimension, provide:
        - Score (1-10, where 10 is excellent)
        - Brief justification (1-2 sentences)

        Also provide:
        - Overall Summary (2-3 sentences about the paper's main contribution)
        - Key Findings (1-2 key results or conclusions)

        Format your response as JSON:
        {
          "summary": "Brief overall summary of the paper...",
          "key_findings": "Main findings and results...",
          "novelty": {"score": X, "justification": "..."},
          "methodology": {"score": X, "justification": "..."},
          "impact": {"score": X, "justification": "..."},
          "clarity": {"score": X, "justification": "..."},
          "average_score": X.X
        }
        """
