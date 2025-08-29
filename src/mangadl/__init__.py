"""
Manga DL - A Python package for scraping manga images and creating CBZ archives.

This package provides functionality to:
- Scrape images from websites
- Convert images to AVIF format using FFmpeg
- Create CBZ (Comic Book Zip) archives
"""

__version__ = "0.1.0"
__author__ = "Azrael"
__description__ = "Manga image scraper and CBZ creator"

from .scraper import MangaScraper
from .processor import ImageProcessor
from .archiver import CBZArchiver

__all__ = ["MangaScraper", "ImageProcessor", "CBZArchiver"]
