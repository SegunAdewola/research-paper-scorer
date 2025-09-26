"""
Streamlit UI components for file management
"""

import streamlit as st
import pandas as pd
from pathlib import Path
import shutil

from src.processors.file_manager import FileManager

class FileManagerUI:
    """Streamlit UI components for file management"""
    
    def __init__(self):
        self.file_manager = FileManager()
    
    def render_sidebar(self):
        """Render file management sidebar"""
        with st.sidebar:
            st.header("📁 File Management")
            
            # File upload section
            self.render_file_upload()
            
            st.divider()
            
            # Folder browser section
            self.render_folder_browser()
            
            st.divider()
            
            # Quick stats
            self.render_quick_stats()
    
    def render_file_upload(self):
        """Render file upload interface"""
        st.subheader("📤 Upload PDFs")
        
        uploaded_files = st.file_uploader(
            "Select PDF files to process",
            type=['pdf'],
            accept_multiple_files=True,
            help="You can select multiple PDF files at once"
        )
        
        if uploaded_files:
            st.info(f"Selected {len(uploaded_files)} files")
            
            # Show file names
            for file in uploaded_files:
                st.write(f"• {file.name} ({round(file.size/1024, 1)} KB)")
            
            if st.button("💾 Save Files to Pending", type="primary"):
                with st.spinner("Saving files..."):
                    saved_files = self.file_manager.save_uploaded_files(uploaded_files)
                
                if saved_files:
                    st.success(f"✅ Saved {len(saved_files)} files to pending folder")
                    for filename in saved_files:
                        st.write(f"• {filename}")
                    st.rerun()
                else:
                    st.error("❌ Failed to save files")
    
    def render_folder_browser(self):
        """Render folder browsing interface"""
        st.subheader("📂 Browse Local Folders")
        
        custom_path = st.text_input(
            "Enter PDF folder path:",
            placeholder="e.g., /path/to/your/pdfs",
            help="Enter the full path to a folder containing PDF files"
        )
        
        if custom_path and st.button("📁 Load from Folder"):
            try:
                folder_path = Path(custom_path)
                if folder_path.exists() and folder_path.is_dir():
                    pdf_files = list(folder_path.glob("*.pdf"))
                    if pdf_files:
                        st.success(f"Found {len(pdf_files)} PDF files")
                        
                        # Show files with selection
                        with st.expander("Select files to copy"):
                            selected_files = []
                            select_all = st.checkbox("Select All")
                            
                            for pdf_file in pdf_files[:20]:  # Show first 20
                                selected = st.checkbox(
                                    f"{pdf_file.name} ({round(pdf_file.stat().st_size/1024, 1)} KB)", 
                                    value=select_all,
                                    key=f"select_{pdf_file.name}"
                                )
                                if selected:
                                    selected_files.append(pdf_file)
                            
                            if len(pdf_files) > 20:
                                st.info(f"Showing first 20 of {len(pdf_files)} files")
                            
                            if selected_files and st.button("📥 Copy Selected to Pending"):
                                with st.spinner(f"Copying {len(selected_files)} files..."):
                                    copied = 0
                                    for pdf_file in selected_files:
                                        try:
                                            dest_path = self.file_manager.PENDING_DIR / pdf_file.name
                                            shutil.copy2(pdf_file, dest_path)
                                            copied += 1
                                        except Exception as e:
                                            st.error(f"Failed to copy {pdf_file.name}: {e}")
                                
                                if copied > 0:
                                    st.success(f"✅ Copied {copied} files to pending folder")
                                    st.rerun()
                    else:
                        st.warning("No PDF files found in this folder")
                else:
                    st.error("Folder does not exist or is not accessible")
            except Exception as e:
                st.error(f"Error accessing folder: {e}")
    
    def render_quick_stats(self):
        """Render quick file statistics"""
        st.subheader("📊 File Statistics")
        
        stats = self.file_manager.get_file_stats()
        
        col1, col2 = st.columns(2)
        with col1:
            st.metric("📋 Pending", stats["pending"], help="Files waiting to be processed")
            st.metric("❌ Failed", stats["failed"], help="Files that failed processing")
        
        with col2:
            st.metric("⚙️ Processing", stats["processing"], help="Files currently being processed")
            st.metric("✅ Completed", stats["completed"], help="Successfully processed files")
    
    def render_main_file_browser(self):
        """Render main file browser in the main area"""
        st.header("📋 File Status Browser")
        
        # Controls
        col1, col2, col3 = st.columns([1, 1, 2])
        with col1:
            if st.button("🔄 Refresh", help="Reload file status"):
                st.rerun()
        
        with col2:
            # Filter by status
            status_filter = st.selectbox(
                "Filter by status:",
                options=["All", "Pending", "Processing", "Completed", "Failed"],
                index=0
            )
        
        # Get and display file status
        df = self.file_manager.get_processing_status_df()
        
        if not df.empty:
            # Apply filter
            if status_filter != "All":
                df = df[df["Status"] == status_filter]
            
            # Display dataframe
            if not df.empty:
                st.dataframe(
                    df,
                    use_container_width=True,
                    hide_index=True
                )
                
                # File operations for certain statuses
                if status_filter in ["Failed", "Completed"]:
                    st.subheader("🔧 File Operations")
                    
                    selected_file = st.selectbox(
                        "Select file for operations:",
                        options=df["Filename"].tolist(),
                        help="Choose a file to perform operations on"
                    )
                    
                    if selected_file:
                        col1, col2, col3 = st.columns(3)
                        
                        with col1:
                            if st.button("↩️ Move to Pending", help="Reprocess this file"):
                                if self.file_manager.move_file(selected_file, status_filter.lower(), "pending"):
                                    st.success(f"✅ Moved {selected_file} to pending")
                                    st.rerun()
                                else:
                                    st.error("❌ Failed to move file")
                        
                        with col2:
                            if st.button("🗑️ Delete File", help="Permanently delete this file"):
                                if st.session_state.get('confirm_delete') != selected_file:
                                    st.session_state.confirm_delete = selected_file
                                    st.warning("Click again to confirm deletion")
                                else:
                                    if self.file_manager.delete_file(selected_file, status_filter.lower()):
                                        st.success(f"✅ Deleted {selected_file}")
                                        del st.session_state.confirm_delete
                                        st.rerun()
                                    else:
                                        st.error("❌ Failed to delete file")
                        
                        with col3:
                            # Download file
                            try:
                                status_dir = getattr(self.file_manager, f"{status_filter.upper()}_DIR")
                                file_path = status_dir / selected_file
                                if file_path.exists():
                                    with open(file_path, "rb") as f:
                                        st.download_button(
                                            "⬇️ Download File",
                                            data=f.read(),
                                            file_name=selected_file,
                                            mime="application/pdf"
                                        )
                            except Exception as e:
                                st.error(f"Failed to prepare download: {e}")
            else:
                st.info(f"No files with status: {status_filter}")
        else:
            st.info("No files found. Upload some PDFs to get started!")
