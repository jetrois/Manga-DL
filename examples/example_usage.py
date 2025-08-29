#!/usr/bin/env python3
"""
Example usage of Manga DL programmatically.
"""

from pathlib import Path

from mangadl.archiver import CBZArchiver
from mangadl.processor import ImageProcessor
from mangadl.scraper import MangaScraper
from mangadl.utils import setup_logging, working_directory


def example_local_processing():
    """Example: Process local directory of images."""
    print("=== Processing Local Directory ===")
    
    # Setup logging
    setup_logging(level="INFO")
    
    # Configuration
    input_dir = Path("./sample_images")  # Replace with your directory
    output_dir = Path("./output")
    
    if not input_dir.exists():
        print(f"Input directory not found: {input_dir}")
        return
    
    # Initialize components
    processor = ImageProcessor(
        quality=85,
        max_width=1920,  # Resize large images
        max_height=2560
    )
    
    archiver = CBZArchiver()
    
    # Process with temporary working directory
    with working_directory() as work_dir:
        # Convert images to AVIF
        processed_dir = work_dir / "processed"
        processor.process_directory(
            input_dir, 
            processed_dir, 
            output_format="AVIF"
        )
        
        # Create CBZ archive
        output_dir.mkdir(parents=True, exist_ok=True)
        archiver.create_cbz_from_directory(
            processed_dir,
            output_dir,
            archive_name="my_manga_chapter"
        )
        
        # Print statistics
        proc_stats = processor.get_statistics()
        arch_stats = archiver.get_statistics()
        
        print(f"Processed {proc_stats['processed_count']} images")
        print(f"Size reduction: {proc_stats['size_reduction_percent']}%")
        print(f"Created {arch_stats['created_archives']} CBZ archives")


def example_web_scraping():
    """Example: Scrape images from a website."""
    print("=== Web Scraping Example ===")
    
    # Setup logging
    setup_logging(level="INFO")
    
    # Configuration
    url = "https://example.com/manga/chapter1"  # Replace with actual URL
    output_dir = Path("./scraped_output")
    
    # Initialize components
    scraper = MangaScraper(
        delay=2.0,  # Be respectful to servers
        timeout=30,
        max_retries=3
    )
    
    processor = ImageProcessor(quality=80)
    archiver = CBZArchiver()
    
    # Process with temporary working directory
    with working_directory() as work_dir:
        # Download images
        download_dir = work_dir / "downloads"
        successful, failed = scraper.scrape_directory_page(
            url, download_dir, preserve_structure=True
        )
        
        if successful == 0:
            print("No images downloaded")
            return
        
        # Convert to AVIF
        processed_dir = work_dir / "processed"
        processor.process_directory(
            download_dir, 
            processed_dir, 
            output_format="AVIF"
        )
        
        # Create CBZ
        output_dir.mkdir(parents=True, exist_ok=True)
        archiver.create_cbz_from_directory(
            processed_dir,
            output_dir,
            archive_name="scraped_manga"
        )
        
        # Print statistics
        scraper_stats = scraper.get_statistics()
        proc_stats = processor.get_statistics()
        arch_stats = archiver.get_statistics()
        
        print(f"Downloaded {scraper_stats['downloaded_count']} images")
        print(f"Processed {proc_stats['processed_count']} images")
        print(f"Created {arch_stats['created_archives']} CBZ archives")


def example_batch_processing():
    """Example: Process multiple directories."""
    print("=== Batch Processing Example ===")
    
    # Setup logging
    setup_logging(level="INFO")
    
    # Configuration
    input_dirs = [
        Path("./chapter1"),
        Path("./chapter2"),
        Path("./chapter3")
    ]
    output_dir = Path("./batch_output")
    
    # Initialize components
    processor = ImageProcessor(quality=75)
    archiver = CBZArchiver()
    
    for i, input_dir in enumerate(input_dirs, 1):
        if not input_dir.exists():
            print(f"Skipping non-existent directory: {input_dir}")
            continue
        
        print(f"Processing chapter {i}: {input_dir}")
        
        with working_directory() as work_dir:
            # Convert images
            processed_dir = work_dir / "processed"
            processor.process_directory(
                input_dir,
                processed_dir,
                output_format="AVIF"
            )
            
            # Create CBZ with chapter-specific name
            output_dir.mkdir(parents=True, exist_ok=True)
            archiver.create_cbz_from_directory(
                processed_dir,
                output_dir,
                archive_name=f"manga_chapter_{i:02d}"
            )
    
    # Print final statistics
    arch_stats = archiver.get_statistics()
    print(f"Created {arch_stats['created_archives']} CBZ archives total")


def example_custom_processing():
    """Example: Custom processing with specific settings."""
    print("=== Custom Processing Example ===")
    
    # Setup logging with file output
    log_file = Path("./manga_dl.log")
    setup_logging(level="DEBUG", log_file=log_file)
    
    # Configuration for high-quality processing
    input_dir = Path("./high_res_images")
    output_dir = Path("./high_quality_output")
    
    if not input_dir.exists():
        print(f"Input directory not found: {input_dir}")
        return
    
    # Initialize with custom settings
    processor = ImageProcessor(
        quality=95,  # High quality
        max_width=None,  # Don't resize
        max_height=None,
        # Use system FFmpeg
        ffmpeg_path="ffmpeg"
    )
    
    # No compression for maximum quality
    archiver = CBZArchiver(compression_level=0)
    
    with working_directory() as work_dir:
        # Process images
        processed_dir = work_dir / "processed"
        
        # First try AVIF, fallback to JPEG if needed
        try:
            processor.process_directory(
                input_dir,
                processed_dir,
                output_format="AVIF"
            )
        except Exception as e:
            print(f"AVIF processing failed: {e}")
            print("Falling back to JPEG...")
            processor.process_directory(
                input_dir,
                processed_dir,
                output_format="JPEG"
            )
        
        # Create uncompressed CBZ
        output_dir.mkdir(parents=True, exist_ok=True)
        archiver.create_cbz_from_directory(
            processed_dir,
            output_dir,
            archive_name="high_quality_manga"
        )
        
        # Verify the created archive
        cbz_file = output_dir / "high_quality_manga.cbz"
        if cbz_file.exists():
            verification = archiver.verify_cbz_archive(cbz_file)
            print(f"Archive verification: {verification}")


if __name__ == "__main__":
    # Run examples (uncomment the ones you want to try)
    
    print("Manga DL - Programmatic Usage Examples")
    print("=" * 50)
    
    # example_local_processing()
    # example_web_scraping()  # Be careful with this one!
    # example_batch_processing()
    # example_custom_processing()
    
    print("\nTo run examples, uncomment the function calls in __main__")
    print("Make sure to update paths and URLs as needed for your use case.")
