"""CLI interface for iphone-to-gphotos."""

from pathlib import Path

import click
from rich.console import Console
from rich.progress import (
    BarColumn,
    Progress,
    SpinnerColumn,
    TaskProgressColumn,
    TextColumn,
    TimeRemainingColumn,
)
from rich.table import Table

from .models import ScanResult
from .muxer import check_exiftool, copy_file, create_motion_photo
from .scanner import scan_directory

console = Console()


def print_scan_results(result: ScanResult) -> None:
    """Print scan results in a formatted table."""
    table = Table(title="DCIM Scan Results")
    table.add_column("Category", style="cyan")
    table.add_column("Count", justify="right", style="green")
    table.add_column("Description", style="dim")

    table.add_row(
        "Live Photos",
        str(len(result.live_photos)),
        "HEIC/JPG + MOV pairs (will be converted to Motion Photos)",
    )
    table.add_row(
        "Regular Photos",
        str(len(result.regular_photos)),
        "HEIC/JPG without video pair",
    )
    table.add_row(
        "PNGs",
        str(len(result.screenshots)),
        "PNG files (screenshots, saved images, etc.)",
    )
    table.add_row(
        "Videos",
        str(len(result.videos)),
        "Standalone MOV/MP4 files",
    )
    table.add_row(
        "AAE Sidecars",
        str(len(result.aae_files)),
        "iOS edit instruction files (will be skipped)",
    )
    if result.unknown_files:
        table.add_row(
            "Unknown",
            str(len(result.unknown_files)),
            "Unrecognized file types",
        )

    console.print()
    console.print(table)
    console.print()
    console.print(f"[bold]Total files:[/bold] {result.total_files}")


@click.group()
@click.version_option()
def cli():
    """Convert iPhone Live Photos to Google Motion Photos."""
    pass


@cli.command()
@click.argument("dcim_path", type=click.Path(exists=True, file_okay=False, path_type=Path))
def scan(dcim_path: Path):
    """Scan a DCIM directory and show statistics."""
    console.print(f"[bold]Scanning:[/bold] {dcim_path}")

    with console.status("Scanning files..."):
        result = scan_directory(dcim_path)

    print_scan_results(result)


@cli.command()
@click.argument("dcim_path", type=click.Path(exists=True, file_okay=False, path_type=Path))
@click.argument("output_path", type=click.Path(path_type=Path))
@click.option("--dry-run", is_flag=True, help="Preview changes without writing files")
def convert(dcim_path: Path, output_path: Path, dry_run: bool):
    """Convert Live Photos and copy files to output directory."""
    # Check for exiftool
    if not check_exiftool():
        console.print(
            "[red]Error:[/red] exiftool is not installed. "
            "Please install it first:\n"
            "  Ubuntu/Debian: sudo apt install libimage-exiftool-perl\n"
            "  macOS: brew install exiftool\n"
            "  Windows: https://exiftool.org/"
        )
        raise SystemExit(1)

    console.print(f"[bold]Source:[/bold] {dcim_path}")
    console.print(f"[bold]Output:[/bold] {output_path}")

    if dry_run:
        console.print("[yellow]DRY RUN - No files will be written[/yellow]")

    # Scan directory
    with console.status("Scanning files..."):
        result = scan_directory(dcim_path)

    print_scan_results(result)

    if dry_run:
        console.print("\n[yellow]DRY RUN complete. No files were written.[/yellow]")
        return

    # Confirm before proceeding
    if not click.confirm("\nProceed with conversion?"):
        console.print("[yellow]Cancelled[/yellow]")
        return

    # Create output directory
    output_path.mkdir(parents=True, exist_ok=True)

    # Calculate total operations
    total_ops = (
        len(result.live_photos)
        + len(result.regular_photos)
        + len(result.screenshots)
        + len(result.videos)
    )

    errors: list[tuple[str, str]] = []

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TaskProgressColumn(),
        TimeRemainingColumn(),
        console=console,
    ) as progress:
        task = progress.add_task("Converting...", total=total_ops)

        # Convert Live Photos
        for live_photo in result.live_photos:
            rel_path = live_photo.image_path.relative_to(dcim_path)
            out_file = output_path / rel_path
            progress.update(task, description=f"Converting {live_photo.basename}...")

            try:
                create_motion_photo(live_photo, out_file)
            except Exception as e:
                errors.append((str(live_photo.image_path), str(e)))

            progress.advance(task)

        # Copy regular photos
        for photo in result.regular_photos:
            rel_path = photo.path.relative_to(dcim_path)
            out_file = output_path / rel_path
            progress.update(task, description=f"Copying {photo.basename}...")

            try:
                copy_file(photo.path, out_file)
            except Exception as e:
                errors.append((str(photo.path), str(e)))

            progress.advance(task)

        # Copy screenshots
        for screenshot in result.screenshots:
            rel_path = screenshot.path.relative_to(dcim_path)
            out_file = output_path / rel_path
            progress.update(task, description=f"Copying {screenshot.basename}...")

            try:
                copy_file(screenshot.path, out_file)
            except Exception as e:
                errors.append((str(screenshot.path), str(e)))

            progress.advance(task)

        # Copy videos
        for video in result.videos:
            rel_path = video.path.relative_to(dcim_path)
            out_file = output_path / rel_path
            progress.update(task, description=f"Copying {video.basename}...")

            try:
                copy_file(video.path, out_file)
            except Exception as e:
                errors.append((str(video.path), str(e)))

            progress.advance(task)

    # Print summary
    console.print()
    console.print("[bold green]Conversion complete![/bold green]")
    console.print(f"  Live Photos converted: {len(result.live_photos)}")
    console.print(f"  Regular photos copied: {len(result.regular_photos)}")
    console.print(f"  Screenshots copied: {len(result.screenshots)}")
    console.print(f"  Videos copied: {len(result.videos)}")
    console.print(f"  AAE files skipped: {len(result.aae_files)}")

    if errors:
        console.print()
        console.print(f"[red]Errors encountered: {len(errors)}[/red]")
        for path, error in errors[:10]:  # Show first 10 errors
            console.print(f"  [red]•[/red] {path}: {error}")
        if len(errors) > 10:
            console.print(f"  ... and {len(errors) - 10} more errors")

    console.print()
    console.print(f"[dim]Output directory: {output_path}[/dim]")


if __name__ == "__main__":
    cli()
