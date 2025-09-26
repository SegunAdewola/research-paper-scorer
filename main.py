"""
Command Line Interface for Research Paper Scorer
Allows running the processing pipeline from terminal
"""

import sys
import argparse
import logging
from pathlib import Path
from typing import Optional

# Add src to path
sys.path.append(str(Path(__file__).parent / "src"))

from src.processors.paper_processor import PaperProcessor
from src.processors.file_manager import FileManager
from config import setup_directories, GEMINI_API_KEY, ANTHROPIC_API_KEY, GROQ_API_KEY

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)

def main():
    """Main CLI function"""
    parser = argparse.ArgumentParser(description="Research Paper Scorer CLI")
    
    # Add arguments
    parser.add_argument(
        "--process", 
        action="store_true",
        help="Start processing papers in pending folder"
    )
    
    parser.add_argument(
        "--max-files",
        type=int,
        default=None,
        help="Maximum number of files to process (default: all)"
    )
    
    parser.add_argument(
        "--batch-size",
        type=int,
        default=3,
        help="Number of papers to process in each batch (default: 3)"
    )
    
    parser.add_argument(
        "--max-workers",
        type=int,
        default=2,
        help="Number of parallel processing threads (default: 2)"
    )
    
    parser.add_argument(
        "--status",
        action="store_true",
        help="Show current file status"
    )
    
    parser.add_argument(
        "--cleanup",
        action="store_true",
        help="Move stuck processing files back to pending"
    )
    
    parser.add_argument(
        "--setup",
        action="store_true",
        help="Setup directory structure"
    )
    
    parser.add_argument(
        "--prompt-file",
        type=str,
        help="Path to custom scoring prompt file"
    )
    
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Enable verbose logging"
    )
    
    args = parser.parse_args()
    
    # Set logging level
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    # Setup directories
    if args.setup:
        setup_directories()
        print("✅ Directory structure created successfully!")
        return
    
    # Check API keys
    if not check_api_keys():
        print("❌ No API keys configured!")
        print("Please add your API keys to the .env file:")
        print("  - Copy .env.example to .env")
        print("  - Add your API keys from the respective providers")
        return
    
    # Initialize components
    file_manager = FileManager()
    processor = PaperProcessor()
    
    try:
        # Handle different commands
        if args.status:
            show_status(file_manager)
            
        elif args.cleanup:
            cleanup_processing(file_manager)
            
        elif args.process:
            # Load custom prompt if provided
            scoring_prompt = None
            if args.prompt_file:
                scoring_prompt = load_prompt_file(args.prompt_file)
            
            # Start processing
            process_papers(
                processor, 
                scoring_prompt=scoring_prompt,
                max_files=args.max_files,
                batch_size=args.batch_size,
                max_workers=args.max_workers
            )
        else:
            # Show help if no command specified
            parser.print_help()
            
    except KeyboardInterrupt:
        print("\n🛑 Processing interrupted by user")
        processor.stop_processing()
    except Exception as e:
        logger.error(f"Error: {e}")
        sys.exit(1)

def check_api_keys() -> bool:
    """Check if at least one API key is configured"""
    return any([GEMINI_API_KEY, ANTHROPIC_API_KEY, GROQ_API_KEY])

def show_status(file_manager: FileManager):
    """Display current file status"""
    print("\n📊 Current File Status")
    print("=" * 50)
    
    stats = file_manager.get_file_stats()
    files = file_manager.get_files_by_status()
    
    print(f"📋 Pending: {stats['pending']} files")
    print(f"⚙️  Processing: {stats['processing']} files")
    print(f"✅ Completed: {stats['completed']} files")
    print(f"❌ Failed: {stats['failed']} files")
    print(f"📊 Total: {sum(stats.values())} files")
    
    # Show recent files in each category
    for status, file_list in files.items():
        if file_list:
            print(f"\n{status.title()} files:")
            for filename in file_list[:5]:  # Show first 5
                print(f"  • {filename}")
            if len(file_list) > 5:
                print(f"  ... and {len(file_list) - 5} more")

def cleanup_processing(file_manager: FileManager):
    """Move files from processing back to pending"""
    print("🔧 Cleaning up processing folder...")
    moved = file_manager.cleanup_processing_folder()
    if moved > 0:
        print(f"✅ Moved {moved} files from processing to pending")
    else:
        print("ℹ️  No files to move")

def load_prompt_file(prompt_file: str) -> str:
    """Load custom scoring prompt from file"""
    try:
        prompt_path = Path(prompt_file)
        if not prompt_path.exists():
            raise FileNotFoundError(f"Prompt file not found: {prompt_file}")
        
        prompt_content = prompt_path.read_text(encoding='utf-8')
        print(f"✅ Loaded custom prompt from: {prompt_file}")
        return prompt_content
        
    except Exception as e:
        print(f"❌ Failed to load prompt file: {e}")
        sys.exit(1)

def process_papers(processor: PaperProcessor, scoring_prompt: Optional[str] = None, 
                  max_files: Optional[int] = None, batch_size: int = 3, max_workers: int = 2):
    """Process papers using the pipeline"""
    print("🚀 Starting Research Paper Processing Pipeline")
    print("=" * 60)
    
    # Show configuration
    print(f"📋 Max files: {max_files or 'All'}")
    print(f"📦 Batch size: {batch_size}")
    print(f"👥 Max workers: {max_workers}")
    print(f"🎯 Custom prompt: {'Yes' if scoring_prompt else 'No'}")
    print()
    
    # Update global config
    import config
    config.BATCH_SIZE = batch_size
    config.MAX_WORKERS = max_workers
    
    # Start processing
    try:
        summary = processor.run_pipeline(
            scoring_prompt=scoring_prompt,
            max_files=max_files
        )
        
        # Print final results
        print("\n" + "=" * 60)
        print("🎉 Processing Complete!")
        print(f"✅ Successful: {summary['successful']}")
        print(f"❌ Failed: {summary['failed']}")
        print(f"📊 Total processed: {summary['total_processed']}")
        print(f"📁 Results saved to: data/outputs/")
        
    except Exception as e:
        print(f"❌ Processing failed: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
