"""
Processing interface components for real-time pipeline monitoring
"""

import streamlit as st
import time
import threading
from datetime import datetime, timedelta

from src.processors.paper_processor import PaperProcessor
from src.processors.file_manager import FileManager

class ProcessingUI:
    """Real-time processing interface"""
    
    def __init__(self):
        self.processor = PaperProcessor()
        self.file_manager = FileManager()
    
    def render_processing_interface(self):
        """Render the main processing interface"""
        st.header("▶️ Processing Pipeline")
        
        # Get current status
        files_stats = self.file_manager.get_file_stats()
        processing_status = self.processor.get_processing_status()
        
        # Status overview
        self.render_status_overview(files_stats, processing_status)
        
        st.divider()
        
        # Processing controls
        self.render_processing_controls(files_stats)
        
        st.divider()
        
        # Real-time progress
        if processing_status['is_processing']:
            self.render_progress_monitoring(processing_status)
    
    def render_status_overview(self, files_stats, processing_status):
        """Render processing status overview"""
        st.subheader("📊 Processing Overview")
        
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric(
                "📋 Ready to Process", 
                files_stats["pending"],
                help="Papers in pending folder ready for processing"
            )
        
        with col2:
            st.metric(
                "⚙️ Currently Processing", 
                files_stats["processing"],
                help="Papers currently being processed"
            )
        
        with col3:
            st.metric(
                "✅ Completed", 
                files_stats["completed"],
                help="Successfully processed papers"
            )
        
        with col4:
            st.metric(
                "❌ Failed", 
                files_stats["failed"],
                help="Papers that failed processing"
            )
        
        # Processing status indicator
        if processing_status['is_processing']:
            st.success("🔄 **Processing is currently running**")
        else:
            st.info("⏸️ **Processing is idle**")
    
    def render_processing_controls(self, files_stats):
        """Render processing control buttons"""
        st.subheader("🎮 Processing Controls")
        
        # Check if we have files to process
        can_start = files_stats["pending"] > 0 and not self.processor.is_processing
        
        if files_stats["pending"] == 0:
            st.warning("📝 No files in pending folder. Upload some PDFs first!")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            start_button = st.button(
                "🚀 Start Processing",
                type="primary",
                disabled=not can_start,
                help="Begin processing all pending papers"
            )
            
            if start_button:
                self.start_processing()
        
        with col2:
            stop_button = st.button(
                "🛑 Stop Processing",
                disabled=not self.processor.is_processing,
                help="Stop the current processing pipeline"
            )
            
            if stop_button:
                self.processor.stop_processing()
                st.warning("⏹️ Processing stop requested...")
                time.sleep(1)
                st.rerun()
        
        with col3:
            if st.button("🔄 Refresh Status", help="Update processing status"):
                st.rerun()
        
        # Processing options
        with st.expander("⚙️ Processing Options"):
            col1, col2 = st.columns(2)
            
            with col1:
                test_mode = st.checkbox(
                    "Test Mode",
                    help="Process only a few files for testing"
                )
                
                if test_mode:
                    test_count = st.number_input(
                        "Files to process:",
                        min_value=1,
                        max_value=min(10, files_stats["pending"]),
                        value=3
                    )
                    st.session_state.max_files = test_count
                else:
                    st.session_state.max_files = None
            
            with col2:
                force_reprocess = st.checkbox(
                    "Force Reprocess Failed",
                    help="Move failed files back to pending before starting"
                )
                
                if force_reprocess and files_stats["failed"] > 0:
                    if st.button("↩️ Move Failed to Pending"):
                        self.move_failed_to_pending()
                        st.rerun()
    
    def render_progress_monitoring(self, status):
        """Render real-time progress monitoring"""
        st.subheader("📈 Live Progress")
        
        # Progress metrics
        col1, col2, col3 = st.columns(3)
        
        with col1:
            progress_pct = (status['processed'] / status['total']) * 100 if status['total'] > 0 else 0
            st.metric("Progress", f"{status['processed']}/{status['total']} ({progress_pct:.1f}%)")
        
        with col2:
            st.metric("✅ Successful", status['successful'])
        
        with col3:
            st.metric("❌ Failed", status['failed'])
        
        # Progress bar
        progress_bar = st.progress(progress_pct / 100)
        
        # Current file being processed
        if status['current_file']:
            st.info(f"📄 Currently processing: **{status['current_file']}**")
        
        # Time estimates
        if status.get('elapsed_time') and status.get('avg_time_per_paper'):
            col1, col2 = st.columns(2)
            
            with col1:
                elapsed = str(timedelta(seconds=int(status['elapsed_time'])))
                st.write(f"⏱️ **Elapsed Time:** {elapsed}")
            
            with col2:
                if status.get('estimated_remaining'):
                    remaining = str(timedelta(seconds=int(status['estimated_remaining'])))
                    st.write(f"⏳ **Estimated Remaining:** {remaining}")
        
        # Auto-refresh every 2 seconds during processing
        if status['is_processing']:
            time.sleep(2)
            st.rerun()
    
    def start_processing(self):
        """Start the processing pipeline in a separate thread"""
        # Get configuration from session state
        scoring_prompt = st.session_state.get('scoring_prompt')
        max_files = st.session_state.get('max_files')
        
        # Start processing in background thread
        def run_processing():
            try:
                summary = self.processor.run_pipeline(
                    scoring_prompt=scoring_prompt,
                    max_files=max_files
                )
                
                # Store results in session state for display
                st.session_state.last_processing_summary = summary
                
            except Exception as e:
                st.session_state.processing_error = str(e)
        
        # Start the processing thread
        processing_thread = threading.Thread(target=run_processing)
        processing_thread.daemon = True
        processing_thread.start()
        
        st.success("🚀 Processing started! Monitor progress below.")
        st.rerun()
    
    def move_failed_to_pending(self):
        """Move all failed files back to pending"""
        failed_files = self.file_manager.get_files_by_status()["failed"]
        moved = 0
        
        for filename in failed_files:
            if self.file_manager.move_file(filename, "failed", "pending"):
                moved += 1
        
        if moved > 0:
            st.success(f"✅ Moved {moved} failed files back to pending")
        
        return moved
