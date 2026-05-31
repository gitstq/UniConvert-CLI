"""
Command Line Interface for UniConvert-CLI.
"""

import os
import sys
import argparse
from typing import List, Optional
from pathlib import Path

from . import __version__
from .converter import FileConverter, ConversionError
from .formats import FormatRegistry, Category
from .utils import (
    setup_logging, logger, ProgressBar, Spinner,
    human_readable_size, format_duration, get_file_info, check_dependencies
)


def create_parser() -> argparse.ArgumentParser:
    """Create argument parser"""
    parser = argparse.ArgumentParser(
        prog="uniconvert",
        description="🔄 UniConvert-CLI - Universal File Format Converter",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Convert a single file
  uniconvert input.jpg output.png

  # Convert to specific format
  uniconvert document.docx -f pdf

  # Batch convert
  uniconvert *.jpg -o output_dir/ -f png

  # Convert with options
  uniconvert video.mp4 output.webm --quality 80 --fps 30

  # List supported formats
  uniconvert --list-formats

For more information, visit: https://github.com/yourusername/uniconvert-cli
        """
    )

    parser.add_argument(
        "input",
        nargs="*",
        help="Input file(s) to convert"
    )

    parser.add_argument(
        "-o", "--output",
        help="Output file or directory"
    )

    parser.add_argument(
        "-f", "--format",
        dest="target_format",
        help="Target format (e.g., pdf, png, mp3)"
    )

    parser.add_argument(
        "--list-formats",
        action="store_true",
        help="List all supported formats"
    )

    parser.add_argument(
        "--list-categories",
        action="store_true",
        help="List format categories"
    )

    parser.add_argument(
        "-q", "--quality",
        type=int,
        default=None,
        help="Quality setting (1-100, default: auto)"
    )

    parser.add_argument(
        "--fps",
        type=int,
        help="Video frame rate"
    )

    parser.add_argument(
        "--bitrate",
        help="Audio/video bitrate (e.g., 128k, 1M)"
    )

    parser.add_argument(
        "--resolution",
        help="Video resolution (e.g., 1920x1080)"
    )

    parser.add_argument(
        "-j", "--jobs",
        type=int,
        default=4,
        help="Number of parallel jobs for batch conversion (default: 4)"
    )

    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Enable verbose output"
    )

    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}"
    )

    parser.add_argument(
        "--check-deps",
        action="store_true",
        help="Check available dependencies"
    )

    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show what would be done without converting"
    )

    return parser


def list_formats():
    """List all supported formats"""
    print("\n📋 Supported Formats\n")

    categories = {
        Category.DOCUMENT: ("📄 Documents", FormatRegistry.DOCUMENTS),
        Category.IMAGE: ("🖼️ Images", FormatRegistry.IMAGES),
        Category.AUDIO: ("🎵 Audio", FormatRegistry.AUDIO),
        Category.VIDEO: ("🎬 Video", FormatRegistry.VIDEO),
        Category.ARCHIVE: ("📦 Archives", FormatRegistry.ARCHIVES),
        Category.DATA: ("📊 Data/Code", FormatRegistry.CODE_DATA),
    }

    for cat, (title, formats) in categories.items():
        print(f"{title}")
        print("-" * 40)
        for name, info in formats.items():
            exts = ", ".join(info.extensions)
            print(f"  {name:10} - {info.description} ({exts})")
        print()


def list_categories():
    """List format categories"""
    print("\n📂 Format Categories\n")
    for cat in Category:
        formats = FormatRegistry.get_by_category(cat)
        print(f"  {cat.value.capitalize():12} - {len(formats)} formats")
    print()


def check_dependencies_cmd():
    """Check and display dependencies"""
    print("\n🔧 Dependency Check\n")
    deps = check_dependencies()

    for name, available in deps.items():
        status = "✅" if available else "❌"
        print(f"  {status} {name}")

    print("\nNote: Some converters require external tools:")
    print("  • ffmpeg - Audio/Video conversion")
    print("  • pandoc - Document conversion")
    print("  • libreoffice - Office document conversion")
    print()


def progress_callback(progress: float, message: str):
    """Display progress"""
    bar_width = 30
    filled = int(bar_width * progress)
    bar = '█' * filled + '░' * (bar_width - filled)
    percent = progress * 100
    sys.stdout.write(f"\r  |{bar}| {percent:5.1f}% {message}")
    sys.stdout.flush()
    if progress >= 1.0:
        sys.stdout.write('\n')


def convert_file(converter: FileConverter, input_path: str, output_path: str,
                 target_format: Optional[str], options: dict, dry_run: bool = False) -> bool:
    """Convert a single file"""
    try:
        file_info = get_file_info(input_path)
        source_fmt = FormatRegistry.detect_format(input_path)

        if not source_fmt:
            print(f"  ❌ Unsupported format: {input_path}")
            return False

        # Determine output path
        if os.path.isdir(output_path):
            basename = os.path.splitext(os.path.basename(input_path))[0]
            if target_format:
                fmt_info = FormatRegistry.get_format(target_format)
                ext = fmt_info.extensions[0] if fmt_info else f".{target_format}"
            else:
                ext = os.path.splitext(input_path)[1]
            final_output = os.path.join(output_path, f"{basename}{ext}")
        else:
            final_output = output_path

        if dry_run:
            print(f"  Would convert: {input_path} -> {final_output}")
            return True

        print(f"  📄 {os.path.basename(input_path)} ({file_info['size_human']})")
        print(f"     {source_fmt.name} -> {target_format or 'auto'}")

        result = converter.convert(
            input_path,
            final_output,
            target_format,
            options,
            progress_callback
        )

        output_info = get_file_info(result)
        print(f"  ✅ Saved: {result} ({output_info['size_human']})")
        return True

    except ConversionError as e:
        print(f"  ❌ Error: {e}")
        return False
    except Exception as e:
        print(f"  ❌ Unexpected error: {e}")
        return False


def main(args: Optional[List[str]] = None) -> int:
    """Main entry point"""
    parser = create_parser()
    parsed = parser.parse_args(args)

    # Setup logging
    setup_logging(parsed.verbose)

    # Handle info commands
    if parsed.list_formats:
        list_formats()
        return 0

    if parsed.list_categories:
        list_categories()
        return 0

    if parsed.check_deps:
        check_dependencies_cmd()
        return 0

    # Validate input
    if not parsed.input:
        parser.error("No input files specified")
        return 1

    # Expand wildcards and validate files
    input_files = []
    for pattern in parsed.input:
        if '*' in pattern or '?' in pattern:
            import glob
            input_files.extend(glob.glob(pattern))
        elif os.path.exists(pattern):
            input_files.append(pattern)
        else:
            print(f"⚠️  File not found: {pattern}")

    if not input_files:
        print("❌ No valid input files found")
        return 1

    # Determine output
    if parsed.output:
        output = parsed.output
    else:
        # Default to same directory with new extension
        output = os.path.dirname(input_files[0]) or "."

    # Build options
    options = {}
    if parsed.quality:
        options["quality"] = parsed.quality
    if parsed.fps:
        options["fps"] = parsed.fps
    if parsed.bitrate:
        options["bitrate"] = parsed.bitrate
    if parsed.resolution:
        options["resolution"] = parsed.resolution

    # Create converter
    converter = FileConverter(max_workers=parsed.jobs)

    # Perform conversion
    print(f"\n🔄 UniConvert-CLI v{__version__}\n")

    if len(input_files) == 1:
        # Single file conversion
        success = convert_file(
            converter,
            input_files[0],
            output,
            parsed.target_format,
            options,
            parsed.dry_run
        )
    else:
        # Batch conversion
        print(f"Converting {len(input_files)} files...\n")

        if parsed.dry_run:
            for input_path in input_files:
                convert_file(converter, input_path, output, parsed.target_format,
                           options, dry_run=True)
            return 0

        # Use batch conversion with progress
        results = converter.convert_batch(
            input_files,
            output if os.path.isdir(output) else os.path.dirname(output) or ".",
            parsed.target_format or "",
            options,
            lambda p, m: print(f"  Progress: {p:.1f}% - {m}")
        )

        success = len(results) == len(input_files)
        print(f"\n✅ Converted {len(results)}/{len(input_files)} files")

    print()
    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(main())
