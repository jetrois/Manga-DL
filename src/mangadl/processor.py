"""
Image processor module for converting images to AVIF format using FFmpeg.
"""

import logging
import subprocess
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import ffmpeg
from PIL import Image

from .utils import human_readable_size, is_image_file

logger = logging.getLogger(__name__)


class ImageProcessor:
    """
    Image processor for converting images to AVIF format using FFmpeg.
    """
    
    def __init__(
        self,
        ffmpeg_path: str = "ffmpeg",
        quality: int = 80,
        cpu_used: int = 4,
        max_width: Optional[int] = None,
        max_height: Optional[int] = None
    ):
        """
        Initialize the image processor.
        
        Args:
            ffmpeg_path: Path to ffmpeg executable
            quality: AVIF quality (0-100, higher is better)
            cpu_used: CPU usage level for encoding (0-8, higher is faster but larger files)
            max_width: Maximum width for resizing (None to keep original)
            max_height: Maximum height for resizing (None to keep original)
        """
        self.ffmpeg_path = ffmpeg_path
        self.quality = quality
        self.cpu_used = cpu_used
        self.max_width = max_width
        self.max_height = max_height
        
        # Statistics
        self.processed_count = 0
        self.failed_count = 0
        self.original_size = 0
        self.processed_size = 0
        
        # Verify FFmpeg is available
        self._verify_ffmpeg()
    
    def _verify_ffmpeg(self) -> None:
        """
        Verify that FFmpeg is available and supports AVIF encoding.
        """
        try:
            # Check if ffmpeg is available
            result = subprocess.run(
                [self.ffmpeg_path, "-version"],
                capture_output=True,
                text=True,
                timeout=10
            )
            
            if result.returncode != 0:
                raise RuntimeError(f"FFmpeg not found at {self.ffmpeg_path}")
            
            logger.info(f"FFmpeg version: {result.stdout.split()[2]}")
            
            # Check for AVIF encoder availability
            encoders_result = subprocess.run(
                [self.ffmpeg_path, "-encoders"],
                capture_output=True,
                text=True,
                timeout=10
            )
            
            if "libaom-av1" not in encoders_result.stdout and "libsvtav1" not in encoders_result.stdout:
                logger.warning("AVIF encoder (libaom-av1 or libsvtav1) not found in FFmpeg. "
                             "Images will not be converted to AVIF format.")
                # You might want to fall back to another format or raise an error
            
        except (subprocess.TimeoutExpired, subprocess.SubprocessError, FileNotFoundError) as e:
            raise RuntimeError(f"Failed to verify FFmpeg: {e}")
    
    def get_image_info(self, image_path: Path) -> Dict[str, any]:
        """
        Get information about an image file.
        
        Args:
            image_path: Path to the image file
            
        Returns:
            Dictionary with image information
        """
        try:
            with Image.open(image_path) as img:
                return {
                    'width': img.width,
                    'height': img.height,
                    'format': img.format,
                    'mode': img.mode,
                    'size_bytes': image_path.stat().st_size,
                }
        except Exception as e:
            logger.warning(f"Failed to get image info for {image_path}: {e}")
            return {
                'size_bytes': image_path.stat().st_size if image_path.exists() else 0,
            }
    
    def should_resize_image(self, width: int, height: int) -> Tuple[bool, int, int]:
        """
        Determine if an image should be resized and calculate new dimensions.
        
        Args:
            width: Original image width
            height: Original image height
            
        Returns:
            Tuple of (should_resize, new_width, new_height)
        """
        if not self.max_width and not self.max_height:
            return False, width, height
        
        new_width = width
        new_height = height
        should_resize = False
        
        # Check if resizing is needed
        if self.max_width and width > self.max_width:
            ratio = self.max_width / width
            new_width = self.max_width
            new_height = int(height * ratio)
            should_resize = True
        
        if self.max_height and new_height > self.max_height:
            ratio = self.max_height / new_height
            new_height = self.max_height
            new_width = int(new_width * ratio)
            should_resize = True
        
        return should_resize, new_width, new_height
    
    def convert_image_to_avif(
        self,
        input_path: Path,
        output_path: Path,
        preserve_metadata: bool = False
    ) -> bool:
        """
        Convert a single image to AVIF format using FFmpeg.
        
        Args:
            input_path: Path to input image
            output_path: Path to output AVIF image
            preserve_metadata: Whether to preserve image metadata
            
        Returns:
            True if successful, False otherwise
        """
        try:
            logger.debug(f"Converting {input_path} to AVIF: {output_path}")
            
            # Ensure output directory exists
            output_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Get input image info
            image_info = self.get_image_info(input_path)
            original_size = image_info.get('size_bytes', 0)
            width = image_info.get('width', 0)
            height = image_info.get('height', 0)
            
            # Determine if resizing is needed
            should_resize, new_width, new_height = self.should_resize_image(width, height)
            
            # Build FFmpeg command using ffmpeg-python
            input_stream = ffmpeg.input(str(input_path))
            
            # Apply filters if needed
            if should_resize:
                logger.info(f"Resizing {input_path.name}: {width}x{height} -> {new_width}x{new_height}")
                input_stream = ffmpeg.filter(input_stream, 'scale', new_width, new_height)
            
            # Set AVIF encoding options
            output_args = {
                'c:v': 'libaom-av1',  # Try libaom-av1 first
                'crf': str(100 - self.quality),  # Convert quality to CRF (lower is better for AV1)
                'cpu-used': str(self.cpu_used),
                'row-mt': '1',  # Enable row-based multithreading
                'tiles': '2x2',  # Use tile encoding for better performance
            }
            
            # Add metadata preservation if requested
            if preserve_metadata:
                output_args['map_metadata'] = '0'
            
            # Build and run the command
            try:
                (
                    ffmpeg
                    .output(input_stream, str(output_path), **output_args)
                    .overwrite_output()
                    .run(capture_stdout=True, capture_stderr=True, quiet=True)
                )
            except ffmpeg.Error as e:
                # Try with libsvtav1 encoder as fallback
                logger.debug("libaom-av1 failed, trying libsvtav1")
                output_args['c:v'] = 'libsvtav1'
                output_args['preset'] = '8'  # libsvtav1 uses preset instead of cpu-used
                del output_args['cpu-used']  # Remove cpu-used for libsvtav1
                
                (
                    ffmpeg
                    .output(input_stream, str(output_path), **output_args)
                    .overwrite_output()
                    .run(capture_stdout=True, capture_stderr=True, quiet=True)
                )
            
            # Update statistics
            if output_path.exists():
                new_size = output_path.stat().st_size
                self.processed_count += 1
                self.original_size += original_size
                self.processed_size += new_size
                
                size_reduction = ((original_size - new_size) / original_size * 100) if original_size > 0 else 0
                
                logger.info(
                    f"Converted {input_path.name}: "
                    f"{human_readable_size(original_size)} -> {human_readable_size(new_size)} "
                    f"({size_reduction:.1f}% reduction)"
                )
                return True
            else:
                logger.error(f"Output file not created: {output_path}")
                self.failed_count += 1
                return False
                
        except Exception as e:
            logger.error(f"Failed to convert {input_path} to AVIF: {e}")
            self.failed_count += 1
            return False
    
    def convert_image_fallback(
        self,
        input_path: Path,
        output_path: Path,
        output_format: str = "JPEG"
    ) -> bool:
        """
        Convert image using PIL as fallback when FFmpeg fails.
        
        Args:
            input_path: Path to input image
            output_path: Path to output image
            output_format: Output format (JPEG, PNG, WEBP)
            
        Returns:
            True if successful, False otherwise
        """
        try:
            logger.debug(f"Converting {input_path} using PIL fallback to {output_format}")
            
            with Image.open(input_path) as img:
                # Convert RGBA to RGB if saving as JPEG
                if output_format.upper() == "JPEG" and img.mode in ('RGBA', 'P'):
                    img = img.convert('RGB')
                
                # Resize if needed
                if self.max_width or self.max_height:
                    should_resize, new_width, new_height = self.should_resize_image(img.width, img.height)
                    if should_resize:
                        img = img.resize((new_width, new_height), Image.Resampling.LANCZOS)
                
                # Save with quality settings
                save_kwargs = {}
                if output_format.upper() == "JPEG":
                    save_kwargs['quality'] = self.quality
                    save_kwargs['optimize'] = True
                elif output_format.upper() == "WEBP":
                    save_kwargs['quality'] = self.quality
                    save_kwargs['method'] = 6
                
                img.save(output_path, format=output_format, **save_kwargs)
                
                return True
                
        except Exception as e:
            logger.error(f"PIL fallback conversion failed for {input_path}: {e}")
            return False
    
    def process_directory(
        self,
        input_dir: Path,
        output_dir: Path,
        output_format: str = "AVIF",
        preserve_structure: bool = True
    ) -> Dict[str, int]:
        """
        Process all images in a directory.
        
        Args:
            input_dir: Input directory containing images
            output_dir: Output directory for processed images
            output_format: Output format (AVIF, JPEG, PNG, WEBP)
            preserve_structure: Whether to preserve directory structure
            
        Returns:
            Dictionary with processing statistics
        """
        logger.info(f"Processing images in directory: {input_dir}")
        
        # Find all image files
        image_files = []
        for file_path in input_dir.rglob("*"):
            if file_path.is_file() and is_image_file(str(file_path)):
                image_files.append(file_path)
        
        if not image_files:
            logger.warning(f"No image files found in {input_dir}")
            return {'processed': 0, 'failed': 0, 'skipped': 0}
        
        logger.info(f"Found {len(image_files)} image files to process")
        
        processed = 0
        failed = 0
        skipped = 0
        
        for image_path in image_files:
            try:
                # Determine output path
                if preserve_structure:
                    relative_path = image_path.relative_to(input_dir)
                    output_relative_path = relative_path.with_suffix(f".{output_format.lower()}")
                    output_path = output_dir / output_relative_path
                else:
                    output_filename = image_path.stem + f".{output_format.lower()}"
                    output_path = output_dir / output_filename
                
                # Skip if already exists
                if output_path.exists():
                    logger.debug(f"Skipping existing file: {output_path}")
                    skipped += 1
                    continue
                
                # Process the image
                if output_format.upper() == "AVIF":
                    success = self.convert_image_to_avif(image_path, output_path)
                else:
                    success = self.convert_image_fallback(image_path, output_path, output_format)
                
                if success:
                    processed += 1
                else:
                    failed += 1
                    
            except Exception as e:
                logger.error(f"Error processing {image_path}: {e}")
                failed += 1
        
        return {'processed': processed, 'failed': failed, 'skipped': skipped}
    
    def get_statistics(self) -> Dict[str, any]:
        """
        Get processing statistics.
        
        Returns:
            Dictionary with processing statistics
        """
        total_reduction = 0
        if self.original_size > 0:
            total_reduction = ((self.original_size - self.processed_size) / self.original_size) * 100
        
        return {
            'processed_count': self.processed_count,
            'failed_count': self.failed_count,
            'original_size_bytes': self.original_size,
            'processed_size_bytes': self.processed_size,
            'original_size_human': human_readable_size(self.original_size),
            'processed_size_human': human_readable_size(self.processed_size),
            'size_reduction_percent': round(total_reduction, 2),
            'compression_ratio': round(self.processed_size / self.original_size, 2) if self.original_size > 0 else 0,
        }
