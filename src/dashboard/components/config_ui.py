"""
Configuration interface for the research paper scorer
"""

import streamlit as st
from pathlib import Path
import json

from config import TEMPLATES_DIR, DEFAULT_OUTPUT_COLUMNS

class ConfigUI:
    """Configuration interface components"""
    
    def __init__(self):
        self.templates_dir = TEMPLATES_DIR
    
    def render_scoring_config(self):
        """Render scoring configuration interface"""
        st.subheader("🎯 Scoring Configuration")
        
        # Template selection
        template_options = self._get_template_options()
        selected_template = st.selectbox(
            "Choose a scoring template:",
            options=list(template_options.keys()),
            help="Select a pre-built template or create custom scoring criteria"
        )
        
        # Load template content
        if selected_template == "Custom":
            default_prompt = self._get_default_prompt()
        else:
            default_prompt = self._load_template(template_options[selected_template])
        
        # Editable prompt
        scoring_prompt = st.text_area(
            "Scoring Prompt:",
            value=default_prompt,
            height=400,
            help="Customize the AI prompt for scoring papers. Use JSON format for structured output."
        )
        
        # Save custom prompt
        col1, col2 = st.columns(2)
        with col1:
            if st.button("💾 Save as Template"):
                self._save_custom_template(scoring_prompt)
        
        with col2:
            if st.button("🔄 Reset to Default"):
                st.session_state.scoring_prompt = self._get_default_prompt()
                st.rerun()
        
        # Store in session state
        st.session_state.scoring_prompt = scoring_prompt
        
        return scoring_prompt
    
    def render_output_config(self):
        """Render output configuration interface"""
        st.subheader("📊 Output Configuration")
        
        # Column configuration
        st.write("**CSV Output Columns:**")
        
        # Default columns
        current_columns = st.session_state.get('output_columns', DEFAULT_OUTPUT_COLUMNS)
        
        # Editable columns
        edited_columns = []
        for i, col in enumerate(current_columns):
            new_col = st.text_input(f"Column {i+1}:", value=col, key=f"col_{i}")
            if new_col.strip():
                edited_columns.append(new_col.strip())
        
        # Add new column
        if st.button("➕ Add Column"):
            current_columns.append("New_Column")
            st.session_state.output_columns = current_columns
            st.rerun()
        
        # Remove last column
        if len(current_columns) > 5 and st.button("➖ Remove Last Column"):
            current_columns.pop()
            st.session_state.output_columns = current_columns
            st.rerun()
        
        # Store columns
        st.session_state.output_columns = edited_columns
        
        # Preview
        with st.expander("📋 Column Preview"):
            st.write("Your CSV will have these columns:")
            for i, col in enumerate(edited_columns):
                st.write(f"{i+1}. {col}")
        
        return edited_columns
    
    def render_processing_config(self):
        """Render processing configuration"""
        st.subheader("⚙️ Processing Settings")
        
        col1, col2 = st.columns(2)
        
        with col1:
            batch_size = st.slider(
                "Batch Size:",
                min_value=1,
                max_value=10,
                value=st.session_state.get('batch_size', 3),
                help="Number of papers to process simultaneously"
            )
            st.session_state.batch_size = batch_size
        
        with col2:
            max_workers = st.slider(
                "Max Workers:",
                min_value=1,
                max_value=5,
                value=st.session_state.get('max_workers', 2),
                help="Number of parallel processing threads"
            )
            st.session_state.max_workers = max_workers
        
        # Model preference
        try:
            from src.models.model_handler import ModelHandler
            model_handler = ModelHandler()
            available_models = model_handler.get_available_models()
            
            if available_models:
                preferred_model = st.selectbox(
                    "Preferred AI Model:",
                    options=available_models,
                    help="Primary model to use (with automatic fallbacks)"
                )
                st.session_state.preferred_model = preferred_model
            else:
                st.error("No AI models available! Check your API keys in .env file")
                
        except Exception as e:
            st.error(f"Error checking available models: {e}")
        
        # Processing limits - FIX THE BUG HERE
        max_files = st.number_input(
            "Max Files to Process (0 = all):",
            min_value=0,
            value=st.session_state.get('max_files') or 0,  # Handle None case
            help="Limit the number of files to process (useful for testing)"
        )
        # Fixed comparison to handle None values
        st.session_state.max_files = max_files if max_files and max_files > 0 else None
        
        return {
            'batch_size': batch_size,
            'max_workers': max_workers,
            'max_files': st.session_state.max_files
        }
    
    def _get_template_options(self):
        """Get available template options"""
        templates = {"Custom": None}
        
        prompt_dir = self.templates_dir / "scoring_prompts"
        if prompt_dir.exists():
            for template_file in prompt_dir.glob("*.txt"):
                template_name = template_file.stem.replace('_', ' ').title()
                templates[template_name] = template_file
        
        return templates
    
    def _load_template(self, template_path):
        """Load template content from file"""
        try:
            if template_path and template_path.exists():
                return template_path.read_text(encoding='utf-8')
        except Exception:
            pass
        
        return self._get_default_prompt()
    
    def _get_default_prompt(self):
        """Get default scoring prompt"""
        return """Score this research paper on the following dimensions (1-10 scale):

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
}"""
    
    def _save_custom_template(self, prompt_content):
        """Save custom template to file"""
        try:
            custom_dir = self.templates_dir / "scoring_prompts"
            custom_dir.mkdir(parents=True, exist_ok=True)
            
            template_name = st.text_input("Template name:", value="my_custom_template")
            if template_name:
                template_path = custom_dir / f"{template_name}.txt"
                template_path.write_text(prompt_content, encoding='utf-8')
                st.success(f"✅ Saved template: {template_name}")
        except Exception as e:
            st.error(f"Failed to save template: {e}")
