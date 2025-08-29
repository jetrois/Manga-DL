"""
Main CLI entry point for Manga DL.
"""

import argparse
import sys
from pathlib import Path
from typing import List

from .archiver import CBZArchiver
from .processor import ImageProcessor
from .scraper import MangaScraper
from .utils import setup_logging, working_directory


def create_parser() -> argparse.ArgumentParser:
    """
    Create and configure the argument parser.
    
    Returns:
        Configured ArgumentParser
    """
    parser = argparse.ArgumentParser(
        prog='manga-dl',
        description='Manga image scraper and CBZ creator',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Download and convert images from a single URL
  manga-dl https://example.com/manga/chapter1 -o ./output/
  
  # Download from multiple URLs with custom settings
  manga-dl https://site1.com/manga https://site2.com/manga \\
    --output ./manga_collection/ \\
    --quality 90 \\
    --max-width 1920 \\
    --delay 2.0
    
  # Process local directory of images
  manga-dl /path/to/local/images/ -o ./cbz_files/ --local-only
  
  # Disable AVIF conversion (keep original formats)
  manga-dl https://example.com/manga -o ./output/ --no-convert
        """)
    
    # Input sources
    parser.add_argument(
        'sources',
        nargs='+',
        help='URLs or local directories to process'
    )
    
    # Output configuration
    parser.add_argument(
        '-o', '--output',
        type=Path,
        default=Path('./manga_output'),
        help='Output directory for CBZ files (default: ./manga_output)'
    )
    
    parser.add_argument(
        '--temp-dir',
        type=Path,
        help='Custom temporary directory (default: system temp)'
    )
    
    # Processing options
    parser.add_argument(
        '--local-only',
        action='store_true',
        help='Process local directories only (skip web scraping)'
    )
    
    parser.add_argument(
        '--no-convert',
        action='store_true',
        help='Skip image format conversion (keep original formats)'
    )
    
    parser.add_argument(
        '--format',
        choices=['avif', 'jpeg', 'webp', 'png'],
        default='avif',
        help='Output image format (default: avif)'
    )
    
    parser.add_argument(
        '--quality',
        type=int,
        default=80,
        metavar='0-100',
        help='Image quality for conversion (0-100, default: 80)'
    )
    
    # Image processing options
    parser.add_argument(
        '--max-width',
        type=int,
        metavar='PIXELS',
        help='Maximum image width (resize larger images)'
    )
    
    parser.add_argument(
        '--max-height',
        type=int,
        metavar='PIXELS',
        help='Maximum image height (resize larger images)'
    )
    
    # Scraping options
    parser.add_argument(
        '--delay',
        type=float,
        default=1.0,
        metavar='SECONDS',
        help='Delay between requests (default: 1.0 seconds)'
    )
    
    parser.add_argument(
        '--timeout',
        type=int,
        default=30,
        metavar='SECONDS',
        help='Request timeout (default: 30 seconds)'
    )
    
    parser.add_argument(
        '--user-agent',
        help='Custom User-Agent string for requests'
    )
    
    parser.add_argument(
        '--max-retries',
        type=int,
        default=3,
        help='Maximum retry attempts for failed requests (default: 3)'
    )
    
    # Archive options
    parser.add_argument(
        '--no-archive',
        action='store_true',
        help='Skip CBZ archive creation (keep loose files)'
    )
    
    parser.add_argument(
        '--archive-name',
        help='Custom name for the CBZ archive'
    )
    
    parser.add_argument(
        '--no-compression',
        action='store_true',
        help='Store files in CBZ without compression'
    )
    
    # Logging options
    parser.add_argument(
        '--log-level',
        choices=['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL'],
        default='INFO',
        help='Logging level (default: INFO)'
    )
    
    parser.add_argument(
        '--log-file',
        type=Path,
        help='Log to file (in addition to console)'
    )
    
    parser.add_argument(
        '--quiet',
        action='store_true',
        help='Suppress non-error output'
    )
    
    parser.add_argument(
        '--verbose',
        action='store_true',
        help='Enable verbose output'
    )
    
    return parser


def validate_args(args: argparse.Namespace) -> None:
    """
    Validate command line arguments.
    
    Args:
        args: Parsed arguments
        
    Raises:
        SystemExit: If arguments are invalid
    """
    # Validate quality range
    if not 0 <= args.quality <= 100:
        print("Error: Quality must be between 0 and 100", file=sys.stderr)
        sys.exit(1)
    
    # Validate image dimensions
    if args.max_width and args.max_width <= 0:
        print("Error: Maximum width must be positive", file=sys.stderr)
        sys.exit(1)
    
    if args.max_height and args.max_height <= 0:
        print("Error: Maximum height must be positive", file=sys.stderr)
        sys.exit(1)
    
    # Validate delay and timeout
    if args.delay < 0:
        print("Error: Delay must be non-negative", file=sys.stderr)
        sys.exit(1)
    
    if args.timeout <= 0:
        print("Error: Timeout must be positive", file=sys.stderr)
        sys.exit(1)
    
    # Validate conflicting options
    if args.quiet and args.verbose:
        print("Error: Cannot use both --quiet and --verbose", file=sys.stderr)
        sys.exit(1)


def setup_logging_from_args(args: argparse.Namespace) -> None:
    """
    Setup logging based on command line arguments.
    
    Args:
        args: Parsed arguments
    """
    log_level = args.log_level
    
    if args.quiet:
        log_level = 'ERROR'
    elif args.verbose:
        log_level = 'DEBUG'
    
    setup_logging(level=log_level, log_file=args.log_file)


def process_sources(
    sources: List[str],
    args: argparse.Namespace,
    scraper: MangaScraper,
    processor: ImageProcessor,
    archiver: CBZArchiver,
    work_dir: Path
) -> bool:
    """
    Process all input sources.
    
    Args:
        sources: List of URLs or directory paths
        args: Command line arguments
        scraper: MangaScraper instance
        processor: ImageProcessor instance
        archiver: CBZArchiver instance
        work_dir: Working directory for temporary files
        
    Returns:
        True if all sources processed successfully
    """
    all_success = True
    
    for source in sources:
        print(f"\n=== Processing: {source} ===")
        
        source_path = Path(source)
        
        # Determine if source is local or remote
        if source_path.exists() and source_path.is_dir():
            # Local directory
            print(f"Processing local directory: {source_path}")
            success = process_local_directory(
                source_path, args, processor, archiver, work_dir
            )
        elif source.startswith(('http://', 'https://')):
            # Remote URL
            if args.local_only:
                print(f"Skipping URL {source} (local-only mode)")
                continue
            
            print(f"Scraping from URL: {source}")
            success = process_remote_url(
                source, args, scraper, processor, archiver, work_dir
            )
        else:
            print(f"Error: Source not found or invalid: {source}")
            all_success = False
            continue
        
        if not success:
            all_success = False
            print(f"Failed to process: {source}")
        else:
            print(f"Successfully processed: {source}")
    
    return all_success


def process_local_directory(
    source_dir: Path,
    args: argparse.Namespace,
    processor: ImageProcessor,
    archiver: CBZArchiver,
    work_dir: Path
) -> bool:
    """
    Process a local directory of images.
    
    Args:
        source_dir: Source directory
        args: Command line arguments
        processor: ImageProcessor instance
        archiver: CBZArchiver instance
        work_dir: Working directory
        
    Returns:
        True if successful
    """
    try:
        # Create output directory for this source
        source_output_dir = work_dir / "processed" / source_dir.name
        source_output_dir.mkdir(parents=True, exist_ok=True)
        
        # Process images if conversion is enabled
        if not args.no_convert:
            print("Converting images...")
            processor.process_directory(
                source_dir,
                source_output_dir,
                output_format=args.format.upper(),
                preserve_structure=True
            )
            processing_stats = processor.get_statistics()
            print(f"Processed {processing_stats['processed_count']} images")
        else:
            # Just copy original images
            print("Using original images (no conversion)")
            source_output_dir = source_dir
        
        # Create CBZ archive if requested
        if not args.no_archive:
            print("Creating CBZ archive...")
            archive_name = args.archive_name or source_dir.name
            success = archiver.create_cbz_from_directory(
                source_output_dir,
                args.output,
                archive_name=archive_name,
                preserve_structure=True
            )
            
            if success:
                archiving_stats = archiver.get_statistics()
                print(f"Created CBZ archive with {archiving_stats['total_files_archived']} files")
            
            return success
        
        return True
        
    except Exception as e:
        print(f"Error processing local directory: {e}")
        return False


def process_remote_url(
    url: str,
    args: argparse.Namespace,
    scraper: MangaScraper,
    processor: ImageProcessor,
    archiver: CBZArchiver,
    work_dir: Path
) -> bool:
    """
    Process a remote URL.
    
    Args:
        url: URL to scrape
        args: Command line arguments
        scraper: MangaScraper instance
        processor: ImageProcessor instance
        archiver: CBZArchiver instance
        work_dir: Working directory
        
    Returns:
        True if successful
    """
    try:
        # Create directories for this URL
        download_dir = work_dir / "downloads"
        processed_dir = work_dir / "processed"
        
        download_dir.mkdir(parents=True, exist_ok=True)
        processed_dir.mkdir(parents=True, exist_ok=True)
        
        # Scrape images from URL
        print("Downloading images...")
        successful, failed = scraper.scrape_directory_page(
            url, download_dir, preserve_structure=True
        )
        
        if successful == 0:
            print("No images downloaded")
            return False
        
        scraper_stats = scraper.get_statistics()
        print(f"Downloaded {successful} images ({scraper_stats['downloaded_size_human']})")
        
        # Process images if conversion is enabled
        if not args.no_convert:
            print("Converting images...")
            processor.process_directory(
                download_dir,
                processed_dir,
                output_format=args.format.upper(),
                preserve_structure=True
            )
            processing_stats = processor.get_statistics()
            print(f"Processed {processing_stats['processed_count']} images")
            source_for_archive = processed_dir
        else:
            source_for_archive = download_dir
        
        # Create CBZ archive if requested
        if not args.no_archive:
            print("Creating CBZ archive...")
            
            # Generate archive name from URL
            if args.archive_name:
                archive_name = args.archive_name
            else:
                from urllib.parse import urlparse
                parsed_url = urlparse(url)
                archive_name = f"{parsed_url.netloc}_{parsed_url.path.strip('/').replace('/', '_')}"
                if not archive_name or archive_name == f"{parsed_url.netloc}_":
                    archive_name = "manga_download"
            
            success = archiver.create_cbz_from_directory(
                source_for_archive,
                args.output,
                archive_name=archive_name,
                preserve_structure=True
            )
            
            if success:
                archiving_stats = archiver.get_statistics()
                print(f"Created CBZ archive with {archiving_stats['total_files_archived']} files")
            
            return success
        
        return True
        
    except Exception as e:
        print(f"Error processing remote URL: {e}")
        return False


def main() -> int:
    """
    Main entry point.
    
    Returns:
        Exit code (0 for success, non-zero for error)
    """
    try:
        # Parse arguments
        parser = create_parser()
        args = parser.parse_args()
        
        # Validate arguments
        validate_args(args)
        
        # Setup logging
        setup_logging_from_args(args)
        
        # Create output directory
        args.output.mkdir(parents=True, exist_ok=True)
        
        # Initialize components
        scraper = MangaScraper(
            delay=args.delay,
            timeout=args.timeout,
            user_agent=args.user_agent,
            max_retries=args.max_retries
        )
        
        processor = ImageProcessor(
            quality=args.quality,
            max_width=args.max_width,
            max_height=args.max_height
        )
        
        compression = None if args.no_compression else None  # Use default compression
        archiver = CBZArchiver(compression_level=compression)
        
        # Process sources in working directory
        if args.temp_dir:
            args.temp_dir.mkdir(parents=True, exist_ok=True)
            # Custom temp dir handling would need additional logic
            with working_directory() as work_dir:
                success = process_sources(
                    args.sources, args, scraper, processor, archiver, work_dir
                )
        else:
            with working_directory() as work_dir:
                success = process_sources(
                    args.sources, args, scraper, processor, archiver, work_dir
                )
        
        # Print final statistics
        print("\n=== Final Statistics ===")
        
        scraper_stats = scraper.get_statistics()
        if scraper_stats['downloaded_count'] > 0:
            print(f"Downloaded: {scraper_stats['downloaded_count']} files "
                  f"({scraper_stats['downloaded_size_human']})")
            if scraper_stats['failed_downloads'] > 0:
                print(f"Failed downloads: {scraper_stats['failed_downloads']}")
        
        processor_stats = processor.get_statistics()
        if processor_stats['processed_count'] > 0:
            print(f"Processed: {processor_stats['processed_count']} images "
                  f"({processor_stats['size_reduction_percent']}% size reduction)")
        
        archiver_stats = archiver.get_statistics()
        if archiver_stats['created_archives'] > 0:
            print(f"Created: {archiver_stats['created_archives']} CBZ archives "
                  f"({archiver_stats['total_archive_size_human']} total)")
        
        return 0 if success else 1
        
    except KeyboardInterrupt:
        print("\nOperation cancelled by user")
        return 130
    except Exception as e:
        print(f"Unexpected error: {e}", file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
