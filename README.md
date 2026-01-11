# iphone-to-gphotos

CLI tool to prepare your iPhone DCIM folder for uploading to Google Photos. Converts Live Photos to Motion Photos, preserves metadata, and handles all media types.

## The Problem

When you copy photos from your iPhone's DCIM folder and upload them to Google Photos:
- **Live Photos** appear as two separate files (image + video) instead of a single motion photo
- **Metadata** like dates and GPS may not transfer correctly
- **File organization** becomes a mess with mixed formats

## The Solution

This tool processes your entire DCIM folder and outputs Google Photos-ready files:
- Converts Live Photos (HEIC/JPG + MOV) into Google Motion Photos format
- Copies all other media (photos, PNGs, videos) preserving metadata
- Maintains your folder structure

## Features

- Preserves original EXIF metadata (dates, GPS, camera info)
- Progress bar with ETA for batch operations
- Dry-run mode to preview changes before conversion
- Handles HEIC, JPG, PNG, WEBP, MOV, MP4

## Requirements

- Python 3.12+
- [uv](https://github.com/astral-sh/uv) (Python package manager)
- [ExifTool](https://exiftool.org/) (for metadata handling)

### Installing ExifTool

**Ubuntu/Debian:**
```bash
sudo apt install libimage-exiftool-perl
```

**macOS:**
```bash
brew install exiftool
```

**Windows:**
Download from https://exiftool.org/

## Installation

```bash
git clone https://github.com/BrendenCA/iphone-to-gphotos.git
cd iphone-to-gphotos
uv sync
```

## Usage

### Scan a directory

Analyze your DCIM folder and see statistics about file types:

```bash
uv run iphone-to-gphotos scan /path/to/DCIM
```

Example output:
```
                               DCIM Scan Results
┏━━━━━━━━━━━━━━━━┳━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
┃ Category       ┃ Count ┃ Description                                         ┃
┡━━━━━━━━━━━━━━━━╇━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┩
│ Live Photos    │   625 │ HEIC/JPG + MOV pairs (will be converted)            │
│ Regular Photos │   176 │ HEIC/JPG without video pair                         │
│ PNGs           │   247 │ PNG files (screenshots, saved images, etc.)         │
│ Videos         │    96 │ Standalone MOV/MP4 files                            │
│ AAE Sidecars   │    45 │ iOS edit instruction files (will be skipped)        │
└────────────────┴───────┴─────────────────────────────────────────────────────┘
```

### Preview conversion (dry run)

```bash
uv run iphone-to-gphotos convert /path/to/DCIM /path/to/output --dry-run
```

### Convert files

```bash
uv run iphone-to-gphotos convert /path/to/DCIM /path/to/output
```

This will:
- Convert Live Photo pairs into Motion Photos
- Copy regular photos, PNGs, and videos unchanged
- Skip AAE sidecar files (iOS edit instructions)
- Preserve the original folder structure

## How It Works

1. **Scanning**: The tool recursively scans the input directory and pairs HEIC/JPG files with MOV files that share the same basename (e.g., `IMG_1234.HEIC` + `IMG_1234.MOV`).

2. **Conversion**: For each Live Photo pair:
   - Copies the image file
   - Adds XMP metadata tags in the `GCamera` namespace that Google Photos recognizes
   - Appends the video data to the end of the image file

3. **XMP Metadata**: The following tags are written to make Google Photos recognize the file as a Motion Photo:
   ```
   GCamera:MotionPhoto = 1
   GCamera:MotionPhotoVersion = 1
   GCamera:MotionPhotoPresentationTimestampUs = <timestamp>
   GCamera:MicroVideo = 1
   GCamera:MicroVideoVersion = 1
   GCamera:MicroVideoOffset = <video_size>
   ```

## File Types Handled

| File Type | Extension | Action |
|-----------|-----------|--------|
| Live Photos | HEIC/JPG + MOV | Converted to Motion Photo |
| Regular Photos | HEIC/JPG/JPEG/WEBP | Copied unchanged |
| PNGs | PNG | Copied unchanged |
| Videos | MOV/MP4 | Copied unchanged |
| Edit Sidecars | AAE | Skipped |

## Troubleshooting

### Motion photo not playing in Google Photos

- Ensure ExifTool is installed and accessible in your PATH
- Try uploading via the Google Photos web interface rather than the mobile app
- Check that the original MOV file was a valid video

### "exiftool not found" error

Install ExifTool using the instructions above for your operating system.

## Credits

- [MotionPhotoMuxer](https://github.com/mihir-io/MotionPhotoMuxer) - Inspiration for the approach
- [MotionPhoto2](https://github.com/PetrVys/MotionPhoto2) - Reference for XMP metadata format
- [ExifTool](https://exiftool.org/) - Metadata reading/writing

## License

MIT
