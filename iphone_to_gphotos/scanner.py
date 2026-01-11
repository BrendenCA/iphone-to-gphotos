"""File scanner for DCIM folders."""

from pathlib import Path

from .models import FileType, LivePhoto, MediaFile, ScanResult

# File extensions (case-insensitive matching)
IMAGE_EXTENSIONS = {".heic", ".jpg", ".jpeg", ".webp"}
VIDEO_EXTENSIONS = {".mov", ".mp4"}
SCREENSHOT_EXTENSIONS = {".png"}
AAE_EXTENSION = ".aae"


def scan_directory(dcim_path: Path) -> ScanResult:
    """
    Scan a DCIM directory and categorize all files.

    Args:
        dcim_path: Path to the DCIM directory

    Returns:
        ScanResult with categorized files
    """
    if not dcim_path.exists():
        raise ValueError(f"Directory does not exist: {dcim_path}")

    if not dcim_path.is_dir():
        raise ValueError(f"Path is not a directory: {dcim_path}")

    result = ScanResult()

    # Collect all files first
    all_files: dict[Path, set[str]] = {}  # dir -> {basename.ext, ...}
    file_paths: dict[str, Path] = {}  # "dir/basename.ext" -> full path

    for file_path in dcim_path.rglob("*"):
        if not file_path.is_file():
            continue

        rel_dir = file_path.parent.relative_to(dcim_path)
        key = f"{rel_dir}/{file_path.name.lower()}"
        file_paths[key] = file_path

        if rel_dir not in all_files:
            all_files[rel_dir] = set()
        all_files[rel_dir].add(file_path.name.lower())

    # Track which files have been paired
    paired_videos: set[Path] = set()

    # First pass: Find Live Photo pairs (image + MOV with same basename)
    for file_path in dcim_path.rglob("*"):
        if not file_path.is_file():
            continue

        ext = file_path.suffix.lower()
        if ext not in IMAGE_EXTENSIONS:
            continue

        # Check if there's a matching MOV file
        basename = file_path.stem
        rel_dir = file_path.parent.relative_to(dcim_path)

        mov_name = f"{basename}.mov".lower()
        mov_key = f"{rel_dir}/{mov_name}"

        if mov_key in file_paths:
            # Found a Live Photo pair
            mov_path = file_paths[mov_key]
            result.live_photos.append(LivePhoto(image_path=file_path, video_path=mov_path))
            paired_videos.add(mov_path)

    # Second pass: Categorize remaining files
    for file_path in dcim_path.rglob("*"):
        if not file_path.is_file():
            continue

        ext = file_path.suffix.lower()

        # Skip already paired Live Photo images
        if ext in IMAGE_EXTENSIONS:
            basename = file_path.stem
            rel_dir = file_path.parent.relative_to(dcim_path)
            mov_key = f"{rel_dir}/{basename}.mov".lower()
            if mov_key in file_paths:
                continue  # Already handled as Live Photo

            # Regular photo without video pair
            result.regular_photos.append(MediaFile(path=file_path, file_type=FileType.REGULAR_PHOTO))

        elif ext in VIDEO_EXTENSIONS:
            if file_path in paired_videos:
                continue  # Already paired with Live Photo

            # Standalone video
            result.videos.append(MediaFile(path=file_path, file_type=FileType.VIDEO))

        elif ext in SCREENSHOT_EXTENSIONS:
            result.screenshots.append(MediaFile(path=file_path, file_type=FileType.SCREENSHOT))

        elif ext == AAE_EXTENSION:
            result.aae_files.append(MediaFile(path=file_path, file_type=FileType.AAE_SIDECAR))

        else:
            result.unknown_files.append(MediaFile(path=file_path, file_type=FileType.UNKNOWN))

    return result
