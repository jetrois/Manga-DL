"""
Utility functions and context managers for Manga DL.
"""

import logging
import os
import tempfile
from contextlib import contextmanager
from pathlib import Path
from typing import Generator, Union
from urllib.parse import urljoin, urlparse


logger = logging.getLogger(__name__)


@contextmanager
def working_directory() -> Generator[Path, None, None]:
    """
    Create a temporary working directory for processing files.
    
    This context manager creates a temporary directory that will be
    automatically cleaned up when the context exits.
    
    Yields:
        Path: Path to the temporary working directory
    """
    with tempfile.TemporaryDirectory(prefix="manga_dl_") as temp_dir:
        work_dir = Path(temp_dir)
        logger.info(f"Created temporary working directory: {work_dir}")
        try:
            yield work_dir
        finally:
            logger.info(f"Cleaning up temporary directory: {work_dir}")


def sanitize_filename(filename: str) -> str:
    """
    Sanitize a filename by removing invalid characters.
    
    Args:
        filename: The filename to sanitize
        
    Returns:
        str: Sanitized filename safe for filesystem use
    """
    # Remove or replace invalid characters
    invalid_chars = '<>:"/\\|?*'
    sanitized = filename
    
    for char in invalid_chars:
        sanitized = sanitized.replace(char, '_')
    
    # Remove leading/trailing spaces and dots
    sanitized = sanitized.strip(' .')
    
    # Ensure filename is not empty
    if not sanitized:
        sanitized = "untitled"
    
    # Truncate if too long (max 255 chars for most filesystems)
    if len(sanitized) > 255:
        sanitized = sanitized[:255]
    
    return sanitized


def get_file_extension(url_or_path: str) -> str:
    """
    Extract file extension from URL or file path.
    
    Args:
        url_or_path: URL or file path
        
    Returns:
        str: File extension (including the dot), or empty string if none found
    """
    parsed = urlparse(url_or_path)
    path = parsed.path if parsed.scheme else url_or_path
    return Path(path).suffix.lower()


def is_image_file(url_or_path: str) -> bool:
    """
    Check if the URL or path appears to be an image file.
    
    Args:
        url_or_path: URL or file path to check
        
    Returns:
        bool: True if appears to be an image file
    """
    image_extensions = {
        '.jpg', '.jpeg', '.png', '.gif', '.webp', 
        '.bmp', '.tiff', '.tif', '.svg', '.ico'
    }
    extension = get_file_extension(url_or_path)
    return extension in image_extensions


def build_url(base_url: str, relative_path: str) -> str:
    """
    Build an absolute URL from a base URL and relative path.
    
    Args:
        base_url: Base URL
        relative_path: Relative path or absolute URL
        
    Returns:
        str: Absolute URL
    """
    return urljoin(base_url, relative_path)


def create_directory_structure(base_path: Path, relative_path: str) -> Path:
    """
    Create directory structure if it doesn't exist.
    
    Args:
        base_path: Base directory path
        relative_path: Relative path within the base directory
        
    Returns:
        Path: Full path to the created directory
    """
    full_path = base_path / relative_path
    full_path.mkdir(parents=True, exist_ok=True)
    return full_path


def setup_logging(level: str = "INFO", log_file: Union[str, Path, None] = None) -> None:
    """
    Setup logging configuration.
    
    Args:
        level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        log_file: Optional log file path
    """
    log_level = getattr(logging, level.upper(), logging.INFO)
    
    # Create formatter
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    # Setup root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(log_level)
    
    # Clear any existing handlers
    root_logger.handlers.clear()
    
    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    root_logger.addHandler(console_handler)
    
    # File handler if specified
    if log_file:
        log_path = Path(log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        
        file_handler = logging.FileHandler(log_path)
        file_handler.setFormatter(formatter)
        root_logger.addHandler(file_handler)
        
        logger.info(f"Logging to file: {log_path}")


def human_readable_size(size_bytes: int) -> str:
    """
    Convert bytes to human readable format.
    
    Args:
        size_bytes: Size in bytes
        
    Returns:
        str: Human readable size string
    """
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if size_bytes < 1024.0:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024.0
    return f"{size_bytes:.1f} PB"
