"""
Archive creation module for creating CBZ (Comic Book Zip) files.
"""

import logging
import zipfile
from pathlib import Path
from typing import Dict, List, Optional

from .utils import human_readable_size, sanitize_filename

logger = logging.getLogger(__name__)


class CBZArchiver:
    """
    Archive creator for making CBZ (Comic Book Zip) files from images.
    """
    
    def __init__(self, compression_level: int = zipfile.ZIP_DEFLATED):
        """
        Initialize the CBZ archiver.
        
        Args:
            compression_level: ZIP compression level (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED, etc.)
        """
        self.compression_level = compression_level
        
        # Statistics
        self.created_archives = 0
        self.total_files_archived = 0
        self.total_archive_size = 0
        self.failed_archives = 0
    
    def get_supported_image_extensions(self) -> set:
        """
        Get list of supported image extensions for CBZ files.
        
        Returns:
            Set of supported file extensions
        """
        return {
            '.jpg', '.jpeg', '.png', '.gif', '.webp', 
            '.bmp', '.tiff', '.tif', '.avif'
        }
    
    def is_image_file(self, file_path: Path) -> bool:
        """
        Check if a file is a supported image file.
        
        Args:
            file_path: Path to the file
            
        Returns:
            True if the file is a supported image
        """
        return file_path.suffix.lower() in self.get_supported_image_extensions()
    
    def collect_images_from_directory(
        self,
        source_dir: Path,
        recursive: bool = True
    ) -> List[Path]:
        """
        Collect all image files from a directory.
        
        Args:
            source_dir: Source directory to scan
            recursive: Whether to scan subdirectories
            
        Returns:
            List of image file paths sorted by name
        """
        image_files = []
        
        if recursive:
            pattern = "**/*"
        else:
            pattern = "*"
        
        for file_path in source_dir.glob(pattern):
            if file_path.is_file() and self.is_image_file(file_path):
                image_files.append(file_path)
        
        # Sort files naturally (important for comic book page order)
        image_files.sort(key=lambda x: (str(x.parent), x.name.lower()))
        
        logger.info(f"Found {len(image_files)} image files in {source_dir}")
        return image_files
    
    def create_cbz_from_directory(
        self,
        source_dir: Path,
        output_path: Path,
        archive_name: Optional[str] = None,
        preserve_structure: bool = True
    ) -> bool:
        """
        Create a CBZ archive from a directory of images.
        
        Args:
            source_dir: Source directory containing images
            output_path: Output path for the CBZ file (can be directory or full path)
            archive_name: Name for the archive (if output_path is directory)
            preserve_structure: Whether to preserve directory structure in archive
            
        Returns:
            True if successful, False otherwise
        """
        try:
            # Determine output file path
            if output_path.is_dir():
                if not archive_name:
                    archive_name = source_dir.name
                
                # Sanitize archive name and ensure .cbz extension
                safe_name = sanitize_filename(archive_name)
                if not safe_name.endswith('.cbz'):
                    safe_name += '.cbz'
                
                cbz_path = output_path / safe_name
            else:
                cbz_path = output_path
                if not cbz_path.suffix:
                    cbz_path = cbz_path.with_suffix('.cbz')
                elif cbz_path.suffix.lower() != '.cbz':
                    cbz_path = cbz_path.with_suffix('.cbz')
            
            # Ensure output directory exists
            cbz_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Collect all image files
            image_files = self.collect_images_from_directory(source_dir, recursive=True)
            
            if not image_files:
                logger.warning(f"No image files found in {source_dir}")
                return False
            
            logger.info(f"Creating CBZ archive: {cbz_path}")
            logger.info(f"Adding {len(image_files)} images to archive")
            
            # Create the CBZ (ZIP) archive
            with zipfile.ZipFile(cbz_path, 'w', compression=self.compression_level) as cbz:
                for image_path in image_files:
                    # Determine archive path
                    if preserve_structure:
                        # Preserve directory structure relative to source
                        try:
                            archive_path = image_path.relative_to(source_dir)
                        except ValueError:
                            # File is not under source_dir, use just the filename
                            archive_path = image_path.name
                    else:
                        # Flatten structure - just use filename
                        archive_path = image_path.name
                    
                    # Add file to archive
                    cbz.write(image_path, arcname=str(archive_path))
                    logger.debug(f"Added to archive: {archive_path}")
                
                # Add metadata file (optional but helpful for some readers)
                self._add_metadata_to_archive(cbz, len(image_files), source_dir.name)
            
            # Update statistics
            archive_size = cbz_path.stat().st_size
            self.created_archives += 1
            self.total_files_archived += len(image_files)
            self.total_archive_size += archive_size
            
            logger.info(
                f"CBZ archive created successfully: {cbz_path} "
                f"({human_readable_size(archive_size)}, {len(image_files)} images)"
            )
            return True
            
        except Exception as e:
            logger.error(f"Failed to create CBZ archive {cbz_path}: {e}")
            self.failed_archives += 1
            return False
    
    def create_cbz_from_file_list(
        self,
        image_files: List[Path],
        output_path: Path,
        archive_name: str,
        base_dir: Optional[Path] = None
    ) -> bool:
        """
        Create a CBZ archive from a list of image files.
        
        Args:
            image_files: List of image file paths
            output_path: Output directory for the CBZ file
            archive_name: Name for the archive
            base_dir: Base directory for relative paths (if None, uses absolute paths)
            
        Returns:
            True if successful, False otherwise
        """
        try:
            # Sanitize archive name and ensure .cbz extension
            safe_name = sanitize_filename(archive_name)
            if not safe_name.endswith('.cbz'):
                safe_name += '.cbz'
            
            cbz_path = output_path / safe_name
            
            # Ensure output directory exists
            cbz_path.parent.mkdir(parents=True, exist_ok=True)
            
            if not image_files:
                logger.warning("No image files provided")
                return False
            
            logger.info(f"Creating CBZ archive: {cbz_path}")
            logger.info(f"Adding {len(image_files)} images to archive")
            
            # Create the CBZ archive
            with zipfile.ZipFile(cbz_path, 'w', compression=self.compression_level) as cbz:
                for image_path in image_files:
                    if not image_path.exists():
                        logger.warning(f"Image file not found: {image_path}")
                        continue
                    
                    # Determine archive path
                    if base_dir:
                        try:
                            archive_path = image_path.relative_to(base_dir)
                        except ValueError:
                            archive_path = image_path.name
                    else:
                        archive_path = image_path.name
                    
                    # Add file to archive
                    cbz.write(image_path, arcname=str(archive_path))
                    logger.debug(f"Added to archive: {archive_path}")
                
                # Add metadata
                self._add_metadata_to_archive(cbz, len(image_files), archive_name)
            
            # Update statistics
            archive_size = cbz_path.stat().st_size
            self.created_archives += 1
            self.total_files_archived += len(image_files)
            self.total_archive_size += archive_size
            
            logger.info(
                f"CBZ archive created successfully: {cbz_path} "
                f"({human_readable_size(archive_size)}, {len(image_files)} images)"
            )
            return True
            
        except Exception as e:
            logger.error(f"Failed to create CBZ archive: {e}")
            self.failed_archives += 1
            return False
    
    def create_multiple_cbz_archives(
        self,
        source_dir: Path,
        output_dir: Path,
        group_by: str = "subdirectory",
        max_files_per_archive: Optional[int] = None
    ) -> Dict[str, bool]:
        """
        Create multiple CBZ archives from a directory structure.
        
        Args:
            source_dir: Source directory containing images
            output_dir: Output directory for CBZ files
            group_by: How to group files ("subdirectory" or "file_count")
            max_files_per_archive: Maximum files per archive (for file_count grouping)
            
        Returns:
            Dictionary mapping archive names to success status
        """
        results = {}
        
        try:
            if group_by == "subdirectory":
                # Create one archive per subdirectory
                for subdir in source_dir.iterdir():
                    if subdir.is_dir():
                        image_files = self.collect_images_from_directory(subdir, recursive=False)
                        if image_files:
                            success = self.create_cbz_from_directory(
                                subdir, output_dir, archive_name=subdir.name
                            )
                            results[subdir.name] = success
                        else:
                            logger.info(f"No images found in {subdir}")
            
            elif group_by == "file_count":
                if not max_files_per_archive:
                    max_files_per_archive = 100  # Default
                
                # Collect all images and split into groups
                all_images = self.collect_images_from_directory(source_dir, recursive=True)
                
                if not all_images:
                    logger.warning(f"No images found in {source_dir}")
                    return results
                
                # Group images into archives
                for i in range(0, len(all_images), max_files_per_archive):
                    group_images = all_images[i:i + max_files_per_archive]
                    archive_name = f"{source_dir.name}_part_{i // max_files_per_archive + 1:03d}"
                    
                    success = self.create_cbz_from_file_list(
                        group_images, output_dir, archive_name, source_dir
                    )
                    results[archive_name] = success
            
            else:
                raise ValueError(f"Unknown grouping method: {group_by}")
            
        except Exception as e:
            logger.error(f"Failed to create multiple archives: {e}")
        
        return results
    
    def _add_metadata_to_archive(
        self,
        cbz: zipfile.ZipFile,
        image_count: int,
        title: str
    ) -> None:
        """
        Add metadata file to the CBZ archive.
        
        Args:
            cbz: Open ZipFile object
            image_count: Number of images in the archive
            title: Title of the comic/manga
        """
        try:
            # Create ComicInfo.xml (ComicRack format)
            comic_info = f"""<?xml version="1.0" encoding="utf-8"?>
<ComicInfo xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" 
           xmlns:xsd="http://www.w3.org/2001/XMLSchema">
    <Title>{title}</Title>
    <PageCount>{image_count}</PageCount>
    <Format>Digital</Format>
    <BlackAndWhite>Unknown</BlackAndWhite>
    <Manga>Unknown</Manga>
</ComicInfo>"""
            
            # Add metadata to archive
            cbz.writestr("ComicInfo.xml", comic_info.encode('utf-8'))
            logger.debug("Added ComicInfo.xml metadata to archive")
            
        except Exception as e:
            logger.debug(f"Failed to add metadata to archive: {e}")
    
    def verify_cbz_archive(self, cbz_path: Path) -> Dict[str, any]:
        """
        Verify a CBZ archive and return information about it.
        
        Args:
            cbz_path: Path to the CBZ archive
            
        Returns:
            Dictionary with archive information
        """
        try:
            with zipfile.ZipFile(cbz_path, 'r') as cbz:
                file_list = cbz.namelist()
                
                # Count image files
                image_files = [f for f in file_list if Path(f).suffix.lower() in self.get_supported_image_extensions()]
                
                # Test archive integrity
                test_result = cbz.testzip()
                
                return {
                    'is_valid': test_result is None,
                    'corrupt_file': test_result,
                    'total_files': len(file_list),
                    'image_files': len(image_files),
                    'file_size': cbz_path.stat().st_size,
                    'file_size_human': human_readable_size(cbz_path.stat().st_size),
                    'has_metadata': 'ComicInfo.xml' in file_list,
                }
                
        except Exception as e:
            return {
                'is_valid': False,
                'error': str(e),
                'file_size': cbz_path.stat().st_size if cbz_path.exists() else 0,
            }
    
    def get_statistics(self) -> Dict[str, any]:
        """
        Get archiving statistics.
        
        Returns:
            Dictionary with archiving statistics
        """
        return {
            'created_archives': self.created_archives,
            'failed_archives': self.failed_archives,
            'total_files_archived': self.total_files_archived,
            'total_archive_size_bytes': self.total_archive_size,
            'total_archive_size_human': human_readable_size(self.total_archive_size),
            'average_archive_size_bytes': (
                self.total_archive_size // self.created_archives 
                if self.created_archives > 0 else 0
            ),
        }
