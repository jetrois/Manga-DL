"""
Web scraper module for downloading manga images.
"""

import logging
import time
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from .utils import (
    build_url,
    create_directory_structure,
    get_file_extension,
    human_readable_size,
    is_image_file,
    sanitize_filename,
)

logger = logging.getLogger(__name__)


class MangaScraper:
    """
    Web scraper for downloading manga images from websites.
    """
    
    def __init__(
        self,
        delay: float = 1.0,
        timeout: int = 30,
        user_agent: Optional[str] = None,
        max_retries: int = 3
    ):
        """
        Initialize the manga scraper.
        
        Args:
            delay: Delay between requests in seconds
            timeout: Request timeout in seconds
            user_agent: Custom user agent string
            max_retries: Maximum number of retry attempts for failed requests
        """
        self.delay = delay
        self.timeout = timeout
        self.max_retries = max_retries
        self.session = requests.Session()
        
        # Set user agent
        if user_agent:
            self.session.headers['User-Agent'] = user_agent
        else:
            self.session.headers['User-Agent'] = (
                'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) '
                'AppleWebKit/537.36 (KHTML, like Gecko) '
                'Chrome/120.0.0.0 Safari/537.36'
            )
        
        # Statistics
        self.downloaded_count = 0
        self.downloaded_size = 0
        self.failed_downloads = 0
    
    def get_page_content(self, url: str) -> Optional[BeautifulSoup]:
        """
        Fetch and parse HTML content from a URL.
        
        Args:
            url: URL to fetch
            
        Returns:
            BeautifulSoup object or None if failed
        """
        for attempt in range(self.max_retries):
            try:
                logger.info(f"Fetching page: {url} (attempt {attempt + 1})")
                response = self.session.get(url, timeout=self.timeout)
                response.raise_for_status()
                
                # Parse HTML
                soup = BeautifulSoup(response.content, 'html.parser')
                logger.debug(f"Successfully parsed page: {url}")
                return soup
                
            except requests.RequestException as e:
                logger.warning(f"Failed to fetch {url} (attempt {attempt + 1}): {e}")
                if attempt == self.max_retries - 1:
                    logger.error(f"All attempts failed for {url}")
                else:
                    time.sleep(self.delay * (attempt + 1))  # Exponential backoff
        
        return None
    
    def find_images_in_page(self, soup: BeautifulSoup, base_url: str) -> List[str]:
        """
        Find all image URLs in a parsed HTML page.
        
        Args:
            soup: BeautifulSoup object of the parsed page
            base_url: Base URL for resolving relative paths
            
        Returns:
            List of absolute image URLs
        """
        image_urls = []
        
        # Find all img tags
        img_tags = soup.find_all('img')
        
        for img in img_tags:
            src = img.get('src') or img.get('data-src') or img.get('data-lazy-src')
            
            if src:
                # Convert to absolute URL
                absolute_url = build_url(base_url, src)
                
                # Check if it looks like an image
                if is_image_file(absolute_url):
                    image_urls.append(absolute_url)
                    logger.debug(f"Found image: {absolute_url}")
        
        # Also check for images in data attributes and background images
        for element in soup.find_all(attrs={'data-src': True}):
            src = element.get('data-src')
            if src and is_image_file(src):
                absolute_url = build_url(base_url, src)
                image_urls.append(absolute_url)
        
        logger.info(f"Found {len(image_urls)} images in page")
        return image_urls
    
    def download_image(self, url: str, output_path: Path) -> bool:
        """
        Download a single image from URL to the specified path.
        
        Args:
            url: Image URL to download
            output_path: Local path to save the image
            
        Returns:
            True if successful, False otherwise
        """
        for attempt in range(self.max_retries):
            try:
                logger.debug(f"Downloading image: {url} -> {output_path}")
                
                # Create directory if it doesn't exist
                output_path.parent.mkdir(parents=True, exist_ok=True)
                
                response = self.session.get(url, timeout=self.timeout, stream=True)
                response.raise_for_status()
                
                # Write file
                with open(output_path, 'wb') as f:
                    for chunk in response.iter_content(chunk_size=8192):
                        if chunk:
                            f.write(chunk)
                
                # Update statistics
                file_size = output_path.stat().st_size
                self.downloaded_count += 1
                self.downloaded_size += file_size
                
                logger.info(f"Downloaded: {output_path.name} ({human_readable_size(file_size)})")
                return True
                
            except Exception as e:
                logger.warning(f"Failed to download {url} (attempt {attempt + 1}): {e}")
                if attempt == self.max_retries - 1:
                    logger.error(f"All attempts failed for {url}")
                    self.failed_downloads += 1
                else:
                    time.sleep(self.delay * (attempt + 1))
        
        return False
    
    def scrape_directory_page(
        self,
        url: str,
        output_dir: Path,
        preserve_structure: bool = True
    ) -> Tuple[int, int]:
        """
        Scrape all images from a directory/gallery page.
        
        Args:
            url: URL of the directory/gallery page
            output_dir: Local directory to save images
            preserve_structure: Whether to preserve the original directory structure
            
        Returns:
            Tuple of (successful_downloads, failed_downloads)
        """
        logger.info(f"Scraping directory page: {url}")
        
        # Get page content
        soup = self.get_page_content(url)
        if not soup:
            return 0, 1
        
        # Find all images
        image_urls = self.find_images_in_page(soup, url)
        
        if not image_urls:
            logger.warning("No images found on page")
            return 0, 1
        
        # Download images
        successful = 0
        failed = 0
        
        for i, img_url in enumerate(image_urls, 1):
            # Generate filename
            parsed_url = urlparse(img_url)
            original_name = Path(parsed_url.path).name
            
            if not original_name:
                # Generate name from URL or index
                extension = get_file_extension(img_url) or '.jpg'
                original_name = f"image_{i:04d}{extension}"
            
            # Sanitize filename
            safe_name = sanitize_filename(original_name)
            
            if preserve_structure:
                # Try to preserve some directory structure from URL
                url_path = Path(parsed_url.path).parent
                if str(url_path) != '/' and str(url_path) != '.':
                    # Create subdirectory based on URL path
                    subdir_name = sanitize_filename(str(url_path).strip('/').replace('/', '_'))
                    if subdir_name:
                        output_path = output_dir / subdir_name / safe_name
                    else:
                        output_path = output_dir / safe_name
                else:
                    output_path = output_dir / safe_name
            else:
                output_path = output_dir / safe_name
            
            # Skip if already exists
            if output_path.exists():
                logger.info(f"Skipping existing file: {output_path}")
                continue
            
            # Download with delay
            if i > 1:  # Don't delay before first image
                time.sleep(self.delay)
            
            if self.download_image(img_url, output_path):
                successful += 1
            else:
                failed += 1
        
        return successful, failed
    
    def scrape_recursive(
        self,
        start_url: str,
        output_dir: Path,
        max_depth: int = 1,
        follow_links: bool = True
    ) -> Dict[str, Tuple[int, int]]:
        """
        Recursively scrape images from a website.
        
        Args:
            start_url: Starting URL
            output_dir: Base output directory
            max_depth: Maximum recursion depth
            follow_links: Whether to follow links to other pages
            
        Returns:
            Dictionary mapping URLs to (successful, failed) download counts
        """
        logger.info(f"Starting recursive scrape from: {start_url}")
        
        visited_urls: Set[str] = set()
        results: Dict[str, Tuple[int, int]] = {}
        
        def scrape_level(url: str, depth: int) -> None:
            if depth > max_depth or url in visited_urls:
                return
            
            visited_urls.add(url)
            
            # Create subdirectory for this URL
            parsed = urlparse(url)
            subdir_name = sanitize_filename(f"{parsed.netloc}_{parsed.path.strip('/').replace('/', '_')}")
            if not subdir_name:
                subdir_name = "root"
            
            level_output_dir = output_dir / subdir_name
            
            # Scrape current page
            successful, failed = self.scrape_directory_page(url, level_output_dir)
            results[url] = (successful, failed)
            
            # Find and follow links if requested
            if follow_links and depth < max_depth:
                soup = self.get_page_content(url)
                if soup:
                    # Find links to other pages (this is a simple implementation)
                    links = soup.find_all('a', href=True)
                    
                    for link in links:
                        href = link['href']
                        absolute_link = build_url(url, href)
                        
                        # Only follow links from the same domain
                        if urlparse(absolute_link).netloc == parsed.netloc:
                            scrape_level(absolute_link, depth + 1)
        
        scrape_level(start_url, 1)
        return results
    
    def get_statistics(self) -> Dict[str, int]:
        """
        Get download statistics.
        
        Returns:
            Dictionary with download statistics
        """
        return {
            'downloaded_count': self.downloaded_count,
            'downloaded_size_bytes': self.downloaded_size,
            'downloaded_size_human': human_readable_size(self.downloaded_size),
            'failed_downloads': self.failed_downloads,
        }
