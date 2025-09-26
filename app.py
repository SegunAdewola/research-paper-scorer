"""
Research Paper Scorer - Streamlit Dashboard
Main entry point for the web application
"""

import streamlit as st
import sys
from pathlib import Path
import logging

# Add src to path
sys.path.append(str(Path(__file__).parent / "src"))

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

from src.dashboard.components.file_manager_ui import FileManagerUI
from src.dashboard.components.config_ui import ConfigUI
from src.dashboard.components.processing_ui import ProcessingUI
from src.dashboard.components.results_ui import ResultsUI
from config import setup_directories, GEMINI_API_KEY, ANTHROPIC_API_KEY, GROQ_API_KEY

# Page configuration
st.set_page_config(
    page_title="Research Paper Scorer",
    page_icon="📚",
    layout="wide",
    initial_sidebar_state="expanded"
)

def main():
    """Main Streamlit application"""
    
    # Setup directories
    setup_directories()
    
    # Initialize session state
    if 'initialized' not in st.session_state:
        st.session_state.initialized = True
        st.session_state.max_files = None
        st.session_state.batch_size = 3
        st.session_state.max_workers = 2
    
    # Initialize components
    file_manager_ui = FileManagerUI()
    config_ui = ConfigUI()
    processing_ui = ProcessingUI()
    results_ui = ResultsUI()
    
    # Page header
    st.title("📚 Research Paper Scorer")
    st.markdown("*AI-powered research paper analysis and scoring platform*")
    st.markdown("---")
    
    # Check API keys status
    api_status = check_api_keys()
    if not any(api_status.values()):
        st.error("⚠️ No API keys configured! Please add them to your .env file before using the application.")
        st.info("Copy `.env.example` to `.env` and add your API keys from:")
        st.markdown("""
        - **Gemini**: https://aistudio.google.com/app/apikey
        - **Anthropic**: https://console.anthropic.com/
        - **Groq**: https://console.groq.com/
        """)
        return
    
    # Sidebar
    file_manager_ui.render_sidebar()
    
    # Main content area
    tab1, tab2, tab3, tab4 = st.tabs(["📁 File Manager", "⚙️ Configuration", "▶️ Processing", "📊 Results"])
    
    with tab1:
        file_manager_ui.render_main_file_browser()
    
    with tab2:
        st.header("⚙️ Configuration")
        
        # API Keys status
        render_api_status(api_status)
        
        st.divider()
        
        # Scoring configuration
        config_ui.render_scoring_config()
        
        st.divider()
        
        # Output configuration
        config_ui.render_output_config()
        
        st.divider()
        
        # Processing settings
        config_ui.render_processing_config()
    
    with tab3:
        processing_ui.render_processing_interface()
    
    with tab4:
        results_ui.render_results_dashboard()
    
    # Footer
    st.markdown("---")
    st.markdown(
        """
        <div style='text-align: center; color: #666666; font-size: 0.8em;'>
        Research Paper Scorer v1.0 | Built with Streamlit | 
        <a href='https://github.com/your-repo/research-paper-scorer' target='_blank'>GitHub</a>
        </div>
        """, 
        unsafe_allow_html=True
    )

def check_api_keys():
    """Check which API keys are configured"""
    return {
        'gemini': bool(GEMINI_API_KEY),
        'anthropic': bool(ANTHROPIC_API_KEY),
        'groq': bool(GROQ_API_KEY)
    }

def render_api_status(api_status):
    """Render API keys status"""
    st.subheader("🔑 API Keys Status")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        status = "✅ Configured" if api_status['gemini'] else "❌ Not Set"
        color = "normal" if api_status['gemini'] else "inverse"
        st.metric("Gemini API", status)
    
    with col2:
        status = "✅ Configured" if api_status['anthropic'] else "❌ Not Set"
        st.metric("Anthropic API", status)
    
    with col3:
        status = "✅ Configured" if api_status['groq'] else "❌ Not Set"
        st.metric("Groq API", status)
    
    configured_count = sum(api_status.values())
    if configured_count > 0:
        st.success(f"🎉 {configured_count}/3 API providers configured and ready!")
    else:
        st.error("⚠️ No API keys configured. Please add them to your .env file.")

if __name__ == "__main__":
    main()
