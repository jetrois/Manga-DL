"""
Unit tests for utility functions.
"""

import tempfile
from pathlib import Path

import pytest

from mangadl.utils import (
    build_url,
    get_file_extension,
    human_readable_size,
    is_image_file,
    sanitize_filename,
    working_directory,
)


class TestUtilityFunctions:
    """Test utility functions."""
    
    def test_sanitize_filename(self):
        """Test filename sanitization."""
        # Test invalid characters
        assert sanitize_filename('hello<>world') == 'hello__world'
        assert sanitize_filename('file:name') == 'file_name'
        assert sanitize_filename('path/to\\file') == 'path_to_file'
        
        # Test empty and whitespace
        assert sanitize_filename('') == 'untitled'
        assert sanitize_filename('   ') == 'untitled'
        assert sanitize_filename('...') == 'untitled'
        
        # Test valid filename
        assert sanitize_filename('valid_filename.jpg') == 'valid_filename.jpg'
    
    def test_get_file_extension(self):
        """Test file extension extraction."""
        assert get_file_extension('image.jpg') == '.jpg'
        assert get_file_extension('IMAGE.JPG') == '.jpg'
        assert get_file_extension('https://example.com/path/image.png') == '.png'
        assert get_file_extension('file_without_extension') == ''
        assert get_file_extension('/path/to/file.jpeg') == '.jpeg'
    
    def test_is_image_file(self):
        """Test image file detection."""
        # Positive cases
        assert is_image_file('image.jpg') is True
        assert is_image_file('IMAGE.PNG') is True
        assert is_image_file('https://example.com/image.webp') is True
        assert is_image_file('/path/to/image.avif') is True
        
        # Negative cases
        assert is_image_file('document.txt') is False
        assert is_image_file('video.mp4') is False
        assert is_image_file('file_without_extension') is False
        assert is_image_file('image.pdf') is False
    
    def test_build_url(self):
        """Test URL building."""
        base = 'https://example.com/path/'
        
        assert build_url(base, 'image.jpg') == 'https://example.com/path/image.jpg'
        assert build_url(base, '/absolute/path.jpg') == 'https://example.com/absolute/path.jpg'
        assert build_url(base, 'https://other.com/image.jpg') == 'https://other.com/image.jpg'
        
        # Test with base without trailing slash
        base_no_slash = 'https://example.com/path'
        assert build_url(base_no_slash, 'image.jpg') == 'https://example.com/image.jpg'
    
    def test_human_readable_size(self):
        """Test human readable size formatting."""
        assert human_readable_size(0) == '0.0 B'
        assert human_readable_size(512) == '512.0 B'
        assert human_readable_size(1024) == '1.0 KB'
        assert human_readable_size(1024 * 1024) == '1.0 MB'
        assert human_readable_size(1024 * 1024 * 1024) == '1.0 GB'
        assert human_readable_size(1536) == '1.5 KB'  # 1.5 KB
    
    def test_working_directory_context_manager(self):
        """Test working directory context manager."""
        with working_directory() as work_dir:
            assert work_dir.exists()
            assert work_dir.is_dir()
            
            # Test that we can create files in it
            test_file = work_dir / 'test.txt'
            test_file.write_text('test content')
            assert test_file.exists()
        
        # After context exits, directory should be cleaned up
        assert not work_dir.exists()


@pytest.fixture
def temp_image_dir():
    """Create a temporary directory with sample image files for testing."""
    with tempfile.TemporaryDirectory() as temp_dir:
        temp_path = Path(temp_dir)
        
        # Create sample files
        (temp_path / 'image1.jpg').touch()
        (temp_path / 'image2.png').touch()
        (temp_path / 'not_image.txt').touch()
        
        # Create subdirectory
        subdir = temp_path / 'subdir'
        subdir.mkdir()
        (subdir / 'image3.webp').touch()
        
        yield temp_path


class TestDirectoryOperations:
    """Test directory-related utility functions."""
    
    def test_create_directory_structure(self, temp_image_dir):
        """Test directory structure creation."""
        from mangadl.utils import create_directory_structure
        
        # Test creating nested directory
        new_dir = create_directory_structure(temp_image_dir, 'new/nested/path')
        assert new_dir.exists()
        assert new_dir.is_dir()
        assert new_dir == temp_image_dir / 'new/nested/path'
        
        # Test creating existing directory (should not fail)
        existing_dir = create_directory_structure(temp_image_dir, 'subdir')
        assert existing_dir.exists()
        assert existing_dir == temp_image_dir / 'subdir'
