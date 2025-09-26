"""
Streamlit session state management utilities
"""

import streamlit as st
from typing import Any, Dict, List

def initialize_session_state():
    """Initialize default session state variables"""
    default_values = {
        'initialized': True,
        'max_files': None,
        'batch_size': 3,
        'max_workers': 2,
        'scoring_prompt': None,
        'output_columns': None,
        'preferred_model': 'gemini',
        'processing_active': False,
        'last_processing_summary': None,
        'processing_error': None,
        'confirm_delete': None
    }
    
    for key, value in default_values.items():
        if key not in st.session_state:
            st.session_state[key] = value

def get_session_value(key: str, default: Any = None) -> Any:
    """Get value from session state with default fallback"""
    return st.session_state.get(key, default)

def set_session_value(key: str, value: Any):
    """Set value in session state"""
    st.session_state[key] = value

def clear_session_state():
    """Clear all session state variables"""
    for key in list(st.session_state.keys()):
        del st.session_state[key]

def update_processing_config(config: Dict[str, Any]):
    """Update processing configuration in session state"""
    for key, value in config.items():
        st.session_state[key] = value

def get_processing_config() -> Dict[str, Any]:
    """Get current processing configuration"""
    return {
        'batch_size': get_session_value('batch_size', 3),
        'max_workers': get_session_value('max_workers', 2),
        'max_files': get_session_value('max_files'),
        'scoring_prompt': get_session_value('scoring_prompt'),
        'output_columns': get_session_value('output_columns'),
        'preferred_model': get_session_value('preferred_model', 'gemini')
    }

def is_processing_active() -> bool:
    """Check if processing is currently active"""
    return get_session_value('processing_active', False)

def set_processing_active(active: bool):
    """Set processing active status"""
    set_session_value('processing_active', active)
