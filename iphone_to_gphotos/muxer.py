"""Motion Photo muxer - combines HEIC/JPG + MOV into Google Motion Photo format."""

import shutil
import subprocess
import tempfile
from pathlib import Path

from .models import LivePhoto

# Path to exiftool config file for GCamera namespace
EXIFTOOL_CONFIG = Path(__file__).parent / "exiftool_config.pl"


def check_exiftool() -> bool:
    """Check if exiftool is available."""
    try:
        subprocess.run(
            ["exiftool", "-ver"],
            capture_output=True,
            check=True,
        )
        return True
    except (subprocess.CalledProcessError, FileNotFoundError):
        return False


def get_video_duration_us(video_path: Path) -> int | None:
    """
    Get video duration in microseconds using exiftool.

    Returns None if duration cannot be determined.
    """
    try:
        result = subprocess.run(
            ["exiftool", "-s", "-s", "-s", "-Duration", str(video_path)],
            capture_output=True,
            text=True,
            check=True,
        )
        duration_str = result.stdout.strip()
        if not duration_str:
            return None

        # Duration format can be "X.XX s" or "X:XX:XX" or just seconds
        if ":" in duration_str:
            # Format: HH:MM:SS or MM:SS
            parts = duration_str.replace(" s", "").split(":")
            seconds = 0.0
            for i, part in enumerate(reversed(parts)):
                seconds += float(part) * (60**i)
        else:
            # Format: X.XX s
            seconds = float(duration_str.replace(" s", "").strip())

        return int(seconds * 1_000_000)
    except (subprocess.CalledProcessError, ValueError):
        return None


def get_presentation_timestamp_us(video_path: Path) -> int:
    """
    Get the presentation timestamp for the Live Photo keyframe.

    iPhone Live Photos typically use the middle of the video as the keyframe.
    Returns timestamp in microseconds.
    """
    duration_us = get_video_duration_us(video_path)
    if duration_us is None:
        # Default to 0 if we can't determine duration
        return 0

    # Use middle of video as presentation timestamp
    # This is a common approach; iPhone may store this differently
    return duration_us // 2


def create_motion_photo(
    live_photo: LivePhoto,
    output_path: Path,
) -> bool:
    """
    Create a Google Motion Photo from a Live Photo pair.

    The process:
    1. Copy the image file to output
    2. Append the video data to the image
    3. Add XMP metadata tags for Google Photos recognition

    Args:
        live_photo: The Live Photo pair (image + video)
        output_path: Where to write the output file

    Returns:
        True if successful, False otherwise
    """
    image_path = live_photo.image_path
    video_path = live_photo.video_path

    # Ensure output directory exists
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # Get video file size (needed for XMP tag)
    video_size = video_path.stat().st_size

    # Get presentation timestamp
    presentation_ts = get_presentation_timestamp_us(video_path)

    # Create a temporary file for the combined output
    with tempfile.NamedTemporaryFile(delete=False, suffix=output_path.suffix) as tmp:
        tmp_path = Path(tmp.name)

    try:
        # Step 1: Copy image to temp file
        shutil.copy2(image_path, tmp_path)

        # Step 2: Add XMP metadata using exiftool BEFORE appending video
        # This must happen first because appending video corrupts the file structure
        xmp_args = [
            "exiftool",
            "-config",
            str(EXIFTOOL_CONFIG),
            "-overwrite_original",
            "-XMP-GCamera:MotionPhoto=1",
            "-XMP-GCamera:MotionPhotoVersion=1",
            f"-XMP-GCamera:MotionPhotoPresentationTimestampUs={presentation_ts}",
            # MicroVideo tags (older format, for compatibility)
            "-XMP-GCamera:MicroVideo=1",
            "-XMP-GCamera:MicroVideoVersion=1",
            f"-XMP-GCamera:MicroVideoOffset={video_size}",
            f"-XMP-GCamera:MicroVideoPresentationTimestampUs={presentation_ts}",
            str(tmp_path),
        ]

        subprocess.run(
            xmp_args,
            capture_output=True,
            text=True,
        )

        # Step 3: Append video data to the image AFTER XMP is written
        with open(tmp_path, "ab") as out_file:
            with open(video_path, "rb") as vid_file:
                # Read and write in chunks for memory efficiency
                chunk_size = 8192
                while chunk := vid_file.read(chunk_size):
                    out_file.write(chunk)

        # Move temp file to final output
        shutil.move(tmp_path, output_path)
        return True

    except Exception:
        # Clean up temp file on error
        if tmp_path.exists():
            tmp_path.unlink()
        raise


def copy_file(source: Path, dest: Path) -> None:
    """Copy a file to destination, preserving metadata."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, dest)
