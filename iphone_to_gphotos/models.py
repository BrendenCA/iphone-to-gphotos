"""Data models for file categorization."""

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path


class FileType(Enum):
    LIVE_PHOTO = "live_photo"
    REGULAR_PHOTO = "regular_photo"
    SCREENSHOT = "screenshot"
    VIDEO = "video"
    AAE_SIDECAR = "aae_sidecar"
    UNKNOWN = "unknown"


@dataclass
class LivePhoto:
    """Represents a Live Photo pair (image + video)."""

    image_path: Path
    video_path: Path

    @property
    def basename(self) -> str:
        return self.image_path.stem

    @property
    def relative_dir(self) -> Path:
        """Get the relative directory from the base DCIM path."""
        return self.image_path.parent


@dataclass
class MediaFile:
    """Represents a single media file."""

    path: Path
    file_type: FileType

    @property
    def basename(self) -> str:
        return self.path.stem

    @property
    def relative_dir(self) -> Path:
        return self.path.parent


@dataclass
class ScanResult:
    """Results from scanning a DCIM folder."""

    live_photos: list[LivePhoto] = field(default_factory=list)
    regular_photos: list[MediaFile] = field(default_factory=list)
    screenshots: list[MediaFile] = field(default_factory=list)
    videos: list[MediaFile] = field(default_factory=list)
    aae_files: list[MediaFile] = field(default_factory=list)
    unknown_files: list[MediaFile] = field(default_factory=list)

    @property
    def total_files(self) -> int:
        return (
            len(self.live_photos) * 2  # Each live photo has 2 files
            + len(self.regular_photos)
            + len(self.screenshots)
            + len(self.videos)
            + len(self.aae_files)
            + len(self.unknown_files)
        )

    @property
    def total_live_photo_pairs(self) -> int:
        return len(self.live_photos)
