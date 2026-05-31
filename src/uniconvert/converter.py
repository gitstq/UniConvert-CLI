"""
Core Converter - Handles file format conversions.
"""

import os
import sys
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Optional, Callable, Dict, List, Any
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading

from .formats import FormatRegistry, Category
from .utils import logger, ProgressCallback


class ConversionError(Exception):
    """Raised when conversion fails"""
    pass


class FileConverter:
    """Universal file format converter"""

    def __init__(self, max_workers: int = 4):
        self.max_workers = max_workers
        self._lock = threading.Lock()
        self._setup_converters()

    def _setup_converters(self):
        """Setup format-specific converters"""
        self.converters = {
            # Image converters
            Category.IMAGE: self._convert_image,
            # Document converters
            Category.DOCUMENT: self._convert_document,
            # Audio converters
            Category.AUDIO: self._convert_audio,
            # Video converters
            Category.VIDEO: self._convert_video,
            # Archive converters
            Category.ARCHIVE: self._convert_archive,
            # Data/Code converters
            Category.DATA: self._convert_data,
        }

    def convert(
        self,
        input_path: str,
        output_path: str,
        target_format: Optional[str] = None,
        options: Optional[Dict[str, Any]] = None,
        progress_callback: Optional[ProgressCallback] = None
    ) -> str:
        """
        Convert a file from one format to another.

        Args:
            input_path: Path to input file
            output_path: Path to output file (or directory)
            target_format: Target format (if None, inferred from output_path)
            options: Conversion options
            progress_callback: Progress callback function

        Returns:
            Path to converted file
        """
        input_path = os.path.abspath(input_path)

        if not os.path.exists(input_path):
            raise ConversionError(f"Input file not found: {input_path}")

        # Detect input format
        source_fmt = FormatRegistry.detect_format(input_path)
        if not source_fmt:
            raise ConversionError(f"Unsupported input format: {input_path}")

        # Determine output path
        if os.path.isdir(output_path):
            basename = os.path.splitext(os.path.basename(input_path))[0]
            if target_format:
                fmt_info = FormatRegistry.get_format(target_format)
                if fmt_info:
                    ext = fmt_info.extensions[0]
                else:
                    ext = f".{target_format}"
            else:
                ext = os.path.splitext(input_path)[1]
            output_path = os.path.join(output_path, f"{basename}_converted{ext}")
        else:
            output_path = os.path.abspath(output_path)

        # Ensure output directory exists
        os.makedirs(os.path.dirname(output_path), exist_ok=True)

        # Detect target format
        if target_format:
            target_fmt = FormatRegistry.get_format(target_format)
        else:
            target_fmt = FormatRegistry.detect_format(output_path)

        if not target_fmt:
            raise ConversionError(f"Could not determine target format")

        # Check if conversion is supported
        if not FormatRegistry.can_convert(source_fmt.name, target_fmt.name):
            raise ConversionError(
                f"Conversion from {source_fmt.name} to {target_fmt.name} is not supported"
            )

        # Report progress
        if progress_callback:
            progress_callback(0.1, f"Converting {source_fmt.name} to {target_fmt.name}...")

        # Perform conversion
        try:
            converter = self.converters.get(source_fmt.category)
            if not converter:
                raise ConversionError(f"No converter available for {source_fmt.category.value}")

            result = converter(input_path, output_path, source_fmt, target_fmt, options or {})

            if progress_callback:
                progress_callback(1.0, "Conversion complete!")

            return result

        except Exception as e:
            raise ConversionError(f"Conversion failed: {str(e)}")

    def convert_batch(
        self,
        input_paths: List[str],
        output_dir: str,
        target_format: str,
        options: Optional[Dict[str, Any]] = None,
        progress_callback: Optional[ProgressCallback] = None
    ) -> List[str]:
        """
        Convert multiple files in batch.

        Args:
            input_paths: List of input file paths
            output_dir: Output directory
            target_format: Target format for all files
            options: Conversion options
            progress_callback: Progress callback function

        Returns:
            List of converted file paths
        """
        output_dir = os.path.abspath(output_dir)
        os.makedirs(output_dir, exist_ok=True)

        results = []
        total = len(input_paths)

        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            futures = {}
            for i, input_path in enumerate(input_paths):
                basename = os.path.splitext(os.path.basename(input_path))[0]
                fmt_info = FormatRegistry.get_format(target_format)
                ext = fmt_info.extensions[0] if fmt_info else f".{target_format}"
                output_path = os.path.join(output_dir, f"{basename}{ext}")

                future = executor.submit(
                    self.convert,
                    input_path,
                    output_path,
                    target_format,
                    options,
                    None
                )
                futures[future] = (input_path, i)

            for future in as_completed(futures):
                input_path, index = futures[future]
                try:
                    result = future.result()
                    results.append(result)
                    if progress_callback:
                        progress = (len(results) / total) * 100
                        progress_callback(progress, f"Converted: {os.path.basename(input_path)}")
                except Exception as e:
                    logger.error(f"Failed to convert {input_path}: {e}")
                    if progress_callback:
                        progress_callback(
                            (len(results) / total) * 100,
                            f"Failed: {os.path.basename(input_path)}"
                        )

        return results

    def _convert_image(
        self,
        input_path: str,
        output_path: str,
        source_fmt,
        target_fmt,
        options: Dict[str, Any]
    ) -> str:
        """Convert image files"""
        try:
            from PIL import Image

            with Image.open(input_path) as img:
                # Handle transparency for formats that don't support it
                if target_fmt.name in ["jpg", "jpeg"] and img.mode in ("RGBA", "LA", "P"):
                    background = Image.new("RGB", img.size, (255, 255, 255))
                    if img.mode == "P":
                        img = img.convert("RGBA")
                    background.paste(img, mask=img.split()[-1] if img.mode == "RGBA" else None)
                    img = background

                # Apply quality settings
                save_kwargs = {}
                if "quality" in options:
                    save_kwargs["quality"] = options["quality"]
                elif target_fmt.name in ["jpg", "jpeg", "webp"]:
                    save_kwargs["quality"] = options.get("image_quality", 95)

                if target_fmt.name == "png":
                    save_kwargs["optimize"] = options.get("optimize", True)

                img.save(output_path, **save_kwargs)

            return output_path

        except ImportError:
            # Fallback to external tools
            return self._convert_with_ffmpeg(input_path, output_path, options)

    def _convert_document(
        self,
        input_path: str,
        output_path: str,
        source_fmt,
        target_fmt,
        options: Dict[str, Any]
    ) -> str:
        """Convert document files"""
        # Try pandoc first
        if self._command_exists("pandoc"):
            return self._convert_with_pandoc(input_path, output_path, target_fmt.name, options)

        # Try libreoffice
        if self._command_exists("libreoffice") or self._command_exists("soffice"):
            return self._convert_with_libreoffice(input_path, output_path, options)

        # Fallback for simple text conversions
        if source_fmt.category == Category.DOCUMENT and target_fmt.category == Category.DOCUMENT:
            return self._convert_text_document(input_path, output_path, source_fmt, target_fmt)

        raise ConversionError("No document converter available. Install pandoc or libreoffice.")

    def _convert_audio(
        self,
        input_path: str,
        output_path: str,
        source_fmt,
        target_fmt,
        options: Dict[str, Any]
    ) -> str:
        """Convert audio files"""
        return self._convert_with_ffmpeg(input_path, output_path, options)

    def _convert_video(
        self,
        input_path: str,
        output_path: str,
        source_fmt,
        target_fmt,
        options: Dict[str, Any]
    ) -> str:
        """Convert video files"""
        return self._convert_with_ffmpeg(input_path, output_path, options)

    def _convert_archive(
        self,
        input_path: str,
        output_path: str,
        source_fmt,
        target_fmt,
        options: Dict[str, Any]
    ) -> str:
        """Convert archive formats"""
        import zipfile
        import tarfile
        import gzip
        import bz2
        import lzma

        temp_dir = tempfile.mkdtemp()

        try:
            # Extract source archive
            source_ext = os.path.splitext(input_path)[1].lower()

            if source_ext == ".zip":
                with zipfile.ZipFile(input_path, 'r') as zf:
                    zf.extractall(temp_dir)
            elif source_ext in [".tar", ".gz", ".bz2", ".xz"]:
                mode = 'r'
                if source_ext == ".gz":
                    mode = 'r:gz'
                elif source_ext == ".bz2":
                    mode = 'r:bz2'
                elif source_ext == ".xz":
                    mode = 'r:xz'
                with tarfile.open(input_path, mode) as tf:
                    tf.extractall(temp_dir)
            else:
                raise ConversionError(f"Unsupported archive format: {source_ext}")

            # Create target archive
            target_ext = os.path.splitext(output_path)[1].lower()

            if target_ext == ".zip":
                with zipfile.ZipFile(output_path, 'w', zipfile.ZIP_DEFLATED) as zf:
                    for root, dirs, files in os.walk(temp_dir):
                        for file in files:
                            file_path = os.path.join(root, file)
                            arcname = os.path.relpath(file_path, temp_dir)
                            zf.write(file_path, arcname)
            elif target_ext in [".tar", ".gz", ".bz2", ".xz"]:
                mode = 'w'
                if target_ext == ".gz":
                    mode = 'w:gz'
                elif target_ext == ".bz2":
                    mode = 'w:bz2'
                elif target_ext == ".xz":
                    mode = 'w:xz'
                with tarfile.open(output_path, mode) as tf:
                    tf.add(temp_dir, arcname='.')
            else:
                raise ConversionError(f"Unsupported target archive format: {target_ext}")

            return output_path

        finally:
            shutil.rmtree(temp_dir, ignore_errors=True)

    def _convert_data(
        self,
        input_path: str,
        output_path: str,
        source_fmt,
        target_fmt,
        options: Dict[str, Any]
    ) -> str:
        """Convert data/code format files"""
        import json
        import csv

        source_ext = os.path.splitext(input_path)[1].lower()
        target_ext = os.path.splitext(output_path)[1].lower()

        # Read input
        if source_ext in ['.json']:
            with open(input_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
        elif source_ext in ['.csv']:
            with open(input_path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                data = list(reader)
        elif source_ext in ['.yaml', '.yml']:
            try:
                import yaml
                with open(input_path, 'r', encoding='utf-8') as f:
                    data = yaml.safe_load(f)
            except ImportError:
                raise ConversionError("PyYAML required for YAML conversion")
        else:
            with open(input_path, 'r', encoding='utf-8') as f:
                data = f.read()

        # Write output
        if target_ext in ['.json']:
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
        elif target_ext in ['.csv']:
            if isinstance(data, list) and len(data) > 0:
                with open(output_path, 'w', encoding='utf-8', newline='') as f:
                    writer = csv.DictWriter(f, fieldnames=data[0].keys())
                    writer.writeheader()
                    writer.writerows(data)
            else:
                raise ConversionError("Cannot convert to CSV: data must be a list of objects")
        elif target_ext in ['.yaml', '.yml']:
            try:
                import yaml
                with open(output_path, 'w', encoding='utf-8') as f:
                    yaml.dump(data, f, allow_unicode=True, default_flow_style=False)
            except ImportError:
                raise ConversionError("PyYAML required for YAML conversion")
        else:
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(str(data))

        return output_path

    def _convert_with_ffmpeg(
        self,
        input_path: str,
        output_path: str,
        options: Dict[str, Any]
    ) -> str:
        """Convert using ffmpeg"""
        if not self._command_exists("ffmpeg"):
            raise ConversionError("ffmpeg not found. Please install ffmpeg.")

        cmd = ["ffmpeg", "-y", "-i", input_path]

        # Add quality options
        if "bitrate" in options:
            cmd.extend(["-b:v", options["bitrate"]])
        if "fps" in options:
            cmd.extend(["-r", str(options["fps"])])
        if "resolution" in options:
            cmd.extend(["-s", options["resolution"]])
        if "audio_bitrate" in options:
            cmd.extend(["-b:a", options["audio_bitrate"]])

        cmd.append(output_path)

        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            raise ConversionError(f"ffmpeg failed: {result.stderr}")

        return output_path

    def _convert_with_pandoc(
        self,
        input_path: str,
        output_path: str,
        target_format: str,
        options: Dict[str, Any]
    ) -> str:
        """Convert using pandoc"""
        cmd = ["pandoc", input_path, "-o", output_path]

        # Add format-specific options
        if target_format == "pdf":
            cmd.append("--pdf-engine=xelatex")

        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            raise ConversionError(f"pandoc failed: {result.stderr}")

        return output_path

    def _convert_with_libreoffice(
        self,
        input_path: str,
        output_path: str,
        options: Dict[str, Any]
    ) -> str:
        """Convert using libreoffice"""
        cmd_name = "soffice" if self._command_exists("soffice") else "libreoffice"
        output_dir = os.path.dirname(output_path)

        cmd = [
            cmd_name,
            "--headless",
            "--convert-to",
            os.path.splitext(output_path)[1].lstrip('.'),
            "--outdir",
            output_dir,
            input_path
        ]

        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            raise ConversionError(f"libreoffice failed: {result.stderr}")

        # LibreOffice may change the output filename
        expected_name = os.path.splitext(os.path.basename(input_path))[0] + \
                        os.path.splitext(output_path)[1]
        expected_path = os.path.join(output_dir, expected_name)

        if os.path.exists(expected_path) and expected_path != output_path:
            shutil.move(expected_path, output_path)

        return output_path

    def _convert_text_document(
        self,
        input_path: str,
        output_path: str,
        source_fmt,
        target_fmt
    ) -> str:
        """Simple text document conversion"""
        with open(input_path, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()

        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(content)

        return output_path

    @staticmethod
    def _command_exists(cmd: str) -> bool:
        """Check if a command exists in PATH"""
        return shutil.which(cmd) is not None
