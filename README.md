# Manga DL

A Python tool for downloading manga images from websites and converting them into CBZ (Comic Book Zip) archives with AVIF compression.

## Features

- **Web Scraping**: Download images from manga websites with configurable delays and retry logic
- **Image Processing**: Convert images to modern AVIF format using FFmpeg for superior compression
- **CBZ Creation**: Package images into CBZ archives compatible with comic book readers
- **Directory Structure Preservation**: Maintain original folder organization in archives
- **Local Processing**: Process existing local image directories
- **Batch Processing**: Handle multiple URLs or directories in one run
- **Comprehensive Logging**: Detailed logging with configurable levels

## Requirements

- Python 3.9 or higher
- FFmpeg with AVIF support (libaom-av1 or libsvtav1 encoder)

## Installation

### From Source

1. Clone the repository:
```bash
git clone <repository-url>
cd "Manga DL"
```

2. Create and activate a virtual environment:
```bash
python3 -m venv venv

# On macOS/Linux with fish shell:
source venv/bin/activate.fish

# On macOS/Linux with bash/zsh:
source venv/bin/activate

# On Windows:
venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Install the package in development mode:
```bash
pip install -e .
```

### FFmpeg Installation

#### macOS (using Homebrew):
```bash
brew install ffmpeg
```

#### Ubuntu/Debian:
```bash
sudo apt update
sudo apt install ffmpeg
```

#### Windows:
Download FFmpeg from [https://ffmpeg.org/download.html](https://ffmpeg.org/download.html) and add to PATH.

## Usage

### Basic Usage

Download manga from a URL and create CBZ archive:
```bash
manga-dl https://example.com/manga/chapter1 -o ./output/
```

Process local directory of images:
```bash
manga-dl /path/to/images/ -o ./output/ --local-only
```

### Advanced Usage

Download with custom settings:
```bash
manga-dl https://site1.com/manga https://site2.com/manga \
    --output ./manga_collection/ \
    --quality 90 \
    --max-width 1920 \
    --delay 2.0 \
    --format avif
```

Process without conversion (keep original formats):
```bash
manga-dl https://example.com/manga -o ./output/ --no-convert
```

Create archives without compression:
```bash
manga-dl /path/to/images/ -o ./output/ --no-compression
```

### Command Line Options

#### Input/Output
- `sources`: URLs or local directories to process (required)
- `-o, --output PATH`: Output directory for CBZ files (default: ./manga_output)
- `--temp-dir PATH`: Custom temporary directory

#### Processing Options
- `--local-only`: Process local directories only (skip web scraping)
- `--no-convert`: Skip image format conversion (keep original formats)
- `--format {avif,jpeg,webp,png}`: Output image format (default: avif)
- `--quality 0-100`: Image quality for conversion (default: 80)

#### Image Processing
- `--max-width PIXELS`: Maximum image width (resize larger images)
- `--max-height PIXELS`: Maximum image height (resize larger images)

#### Web Scraping
- `--delay SECONDS`: Delay between requests (default: 1.0)
- `--timeout SECONDS`: Request timeout (default: 30)
- `--user-agent STRING`: Custom User-Agent string
- `--max-retries N`: Maximum retry attempts (default: 3)

#### Archive Options
- `--no-archive`: Skip CBZ archive creation (keep loose files)
- `--archive-name NAME`: Custom name for the CBZ archive
- `--no-compression`: Store files without compression

#### Logging
- `--log-level {DEBUG,INFO,WARNING,ERROR,CRITICAL}`: Logging level (default: INFO)
- `--log-file PATH`: Log to file (in addition to console)
- `--quiet`: Suppress non-error output
- `--verbose`: Enable verbose output

## Examples

### Download Multiple Chapters
```bash
manga-dl \
    https://site.com/manga/chapter1 \
    https://site.com/manga/chapter2 \
    https://site.com/manga/chapter3 \
    -o ./my_manga/ \
    --quality 85 \
    --delay 1.5
```

### Process Local Images with Resizing
```bash
manga-dl /Users/me/manga_images/ \
    -o ./processed/ \
    --max-width 1600 \
    --max-height 2400 \
    --quality 75 \
    --local-only
```

### High Quality JPEG Conversion
```bash
manga-dl https://example.com/manga \
    --format jpeg \
    --quality 95 \
    --no-compression \
    -o ./high_quality/
```

### Batch Processing with Custom Names
```bash
manga-dl \
    /path/to/chapter1/ \
    /path/to/chapter2/ \
    /path/to/chapter3/ \
    -o ./cbz_files/ \
    --archive-name "My_Manga_Vol_1" \
    --local-only
```

## CBZ Format

CBZ (Comic Book Zip) files are ZIP archives containing images and optional metadata. They're supported by most comic book readers including:

- **Desktop**: CDisplayEx, ComicRack, YACReader, MComix
- **Mobile**: ComiXology, Perfect Viewer, Tachiyomi
- **Web**: ComicStreamer, Ubooquity

### Metadata

The tool automatically adds ComicInfo.xml metadata to each CBZ archive containing:
- Title (derived from source)
- Page count
- Format information

## Image Formats

### AVIF (Default)
- Superior compression compared to JPEG/PNG
- Excellent quality retention
- Modern format with growing support

### Fallback Formats
If AVIF encoding fails, the tool falls back to:
- **JPEG**: Good compression, universal compatibility
- **WebP**: Better than JPEG, good modern support
- **PNG**: Lossless, larger file sizes

## Directory Structure

The tool preserves directory structures in CBZ archives:

```
Input:
manga_folder/
├── page_001.jpg
├── page_002.jpg
├── subfolder/
│   ├── page_003.jpg
│   └── page_004.jpg

Output CBZ contains:
├── page_001.avif
├── page_002.avif
├── subfolder/
│   ├── page_003.avif
│   └── page_004.avif
└── ComicInfo.xml
```

## Development

### Project Structure
```
src/mangadl/
├── __init__.py          # Package initialization
├── __main__.py          # CLI entry point
├── archiver.py          # CBZ archive creation
├── processor.py         # Image processing and conversion
├── scraper.py           # Web scraping functionality
└── utils.py             # Utilities and helpers

tests/                   # Unit tests
docs/                    # Documentation
examples/                # Usage examples
```

### Running Tests
```bash
pytest tests/
```

### Code Formatting
```bash
black src/ tests/
flake8 src/ tests/
```

## Troubleshooting

### FFmpeg Issues
- Ensure FFmpeg is installed and in PATH: `which ffmpeg`
- Verify AVIF encoder availability: `ffmpeg -encoders | grep av1`
- If AVIF encoding fails, the tool will fall back to other formats

### Memory Usage
- Large images may require significant memory for processing
- Use `--max-width` and `--max-height` to reduce memory usage
- Process directories in smaller batches if needed

### Network Issues
- Increase `--delay` for rate-limited sites
- Adjust `--timeout` for slow connections
- Use `--max-retries` for unreliable connections

### Permission Errors
- Ensure write permissions to output directory
- Check disk space availability
- Use `--temp-dir` to specify alternative temporary location

## Legal Notice

This tool is intended for personal use only. Users are responsible for:
- Respecting website terms of service
- Complying with copyright laws
- Not overloading servers with requests
- Following fair use guidelines

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Run the test suite
6. Submit a pull request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Changelog

### Version 0.1.0
- Initial release
- Web scraping functionality
- AVIF image conversion
- CBZ archive creation
- CLI interface
- Comprehensive logging
