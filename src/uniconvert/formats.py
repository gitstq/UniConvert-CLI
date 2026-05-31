"""
Format Registry - Manages supported file formats and their converters.
"""

from enum import Enum
from typing import Dict, List, Optional, Callable
from dataclasses import dataclass
import os


class Category(Enum):
    """File categories"""
    DOCUMENT = "document"
    IMAGE = "image"
    AUDIO = "audio"
    VIDEO = "video"
    ARCHIVE = "archive"
    CODE = "code"
    DATA = "data"


@dataclass
class FormatInfo:
    """Information about a file format"""
    name: str
    extensions: List[str]
    category: Category
    mime_type: str
    description: str


class FormatRegistry:
    """Registry of supported file formats"""

    # Document formats
    DOCUMENTS = {
        "pdf": FormatInfo("PDF", [".pdf"], Category.DOCUMENT, "application/pdf", "Portable Document Format"),
        "docx": FormatInfo("Word", [".docx", ".doc"], Category.DOCUMENT, "application/vnd.openxmlformats-officedocument.wordprocessingml.document", "Microsoft Word"),
        "txt": FormatInfo("Text", [".txt"], Category.DOCUMENT, "text/plain", "Plain Text"),
        "md": FormatInfo("Markdown", [".md", ".markdown"], Category.DOCUMENT, "text/markdown", "Markdown"),
        "html": FormatInfo("HTML", [".html", ".htm"], Category.DOCUMENT, "text/html", "HTML Document"),
        "epub": FormatInfo("EPUB", [".epub"], Category.DOCUMENT, "application/epub+zip", "Electronic Publication"),
        "rtf": FormatInfo("RTF", [".rtf"], Category.DOCUMENT, "application/rtf", "Rich Text Format"),
        "odt": FormatInfo("ODT", [".odt"], Category.DOCUMENT, "application/vnd.oasis.opendocument.text", "OpenDocument Text"),
    }

    # Image formats
    IMAGES = {
        "png": FormatInfo("PNG", [".png"], Category.IMAGE, "image/png", "Portable Network Graphics"),
        "jpg": FormatInfo("JPEG", [".jpg", ".jpeg"], Category.IMAGE, "image/jpeg", "JPEG Image"),
        "gif": FormatInfo("GIF", [".gif"], Category.IMAGE, "image/gif", "Graphics Interchange Format"),
        "bmp": FormatInfo("BMP", [".bmp"], Category.IMAGE, "image/bmp", "Bitmap Image"),
        "webp": FormatInfo("WebP", [".webp"], Category.IMAGE, "image/webp", "WebP Image"),
        "tiff": FormatInfo("TIFF", [".tiff", ".tif"], Category.IMAGE, "image/tiff", "Tagged Image File Format"),
        "svg": FormatInfo("SVG", [".svg"], Category.IMAGE, "image/svg+xml", "Scalable Vector Graphics"),
        "ico": FormatInfo("ICO", [".ico"], Category.IMAGE, "image/x-icon", "Icon"),
    }

    # Audio formats
    AUDIO = {
        "mp3": FormatInfo("MP3", [".mp3"], Category.AUDIO, "audio/mpeg", "MP3 Audio"),
        "wav": FormatInfo("WAV", [".wav"], Category.AUDIO, "audio/wav", "Wave Audio"),
        "flac": FormatInfo("FLAC", [".flac"], Category.AUDIO, "audio/flac", "Free Lossless Audio Codec"),
        "aac": FormatInfo("AAC", [".aac"], Category.AUDIO, "audio/aac", "Advanced Audio Coding"),
        "ogg": FormatInfo("OGG", [".ogg"], Category.AUDIO, "audio/ogg", "Ogg Audio"),
        "m4a": FormatInfo("M4A", [".m4a"], Category.AUDIO, "audio/mp4", "MPEG-4 Audio"),
        "wma": FormatInfo("WMA", [".wma"], Category.AUDIO, "audio/x-ms-wma", "Windows Media Audio"),
    }

    # Video formats
    VIDEO = {
        "mp4": FormatInfo("MP4", [".mp4"], Category.VIDEO, "video/mp4", "MPEG-4 Video"),
        "avi": FormatInfo("AVI", [".avi"], Category.VIDEO, "video/x-msvideo", "Audio Video Interleave"),
        "mkv": FormatInfo("MKV", [".mkv"], Category.VIDEO, "video/x-matroska", "Matroska Video"),
        "mov": FormatInfo("MOV", [".mov"], Category.VIDEO, "video/quicktime", "QuickTime Movie"),
        "wmv": FormatInfo("WMV", [".wmv"], Category.VIDEO, "video/x-ms-wmv", "Windows Media Video"),
        "flv": FormatInfo("FLV", [".flv"], Category.VIDEO, "video/x-flv", "Flash Video"),
        "webm": FormatInfo("WebM", [".webm"], Category.VIDEO, "video/webm", "WebM Video"),
        "gifv": FormatInfo("GIFV", [".gifv"], Category.VIDEO, "video/gif", "Video GIF"),
    }

    # Archive formats
    ARCHIVES = {
        "zip": FormatInfo("ZIP", [".zip"], Category.ARCHIVE, "application/zip", "ZIP Archive"),
        "tar": FormatInfo("TAR", [".tar"], Category.ARCHIVE, "application/x-tar", "TAR Archive"),
        "gz": FormatInfo("GZIP", [".gz", ".gzip"], Category.ARCHIVE, "application/gzip", "GZIP Compressed"),
        "bz2": FormatInfo("BZIP2", [".bz2"], Category.ARCHIVE, "application/x-bzip2", "BZIP2 Compressed"),
        "xz": FormatInfo("XZ", [".xz"], Category.ARCHIVE, "application/x-xz", "XZ Compressed"),
        "7z": FormatInfo("7Z", [".7z"], Category.ARCHIVE, "application/x-7z-compressed", "7-Zip Archive"),
        "rar": FormatInfo("RAR", [".rar"], Category.ARCHIVE, "application/x-rar-compressed", "RAR Archive"),
    }

    # Code/Data formats
    CODE_DATA = {
        "json": FormatInfo("JSON", [".json"], Category.DATA, "application/json", "JSON Data"),
        "yaml": FormatInfo("YAML", [".yaml", ".yml"], Category.DATA, "application/x-yaml", "YAML Data"),
        "xml": FormatInfo("XML", [".xml"], Category.DATA, "application/xml", "XML Data"),
        "csv": FormatInfo("CSV", [".csv"], Category.DATA, "text/csv", "CSV Data"),
        "toml": FormatInfo("TOML", [".toml"], Category.DATA, "application/toml", "TOML Config"),
        "ini": FormatInfo("INI", [".ini"], Category.DATA, "text/plain", "INI Config"),
    }

    ALL_FORMATS = {**DOCUMENTS, **IMAGES, **AUDIO, **VIDEO, **ARCHIVES, **CODE_DATA}

    @classmethod
    def get_format(cls, name_or_ext: str) -> Optional[FormatInfo]:
        """Get format info by name or extension"""
        name_or_ext = name_or_ext.lower()
        # Try direct name lookup
        if name_or_ext in cls.ALL_FORMATS:
            return cls.ALL_FORMATS[name_or_ext]
        # Try extension lookup
        for fmt in cls.ALL_FORMATS.values():
            if name_or_ext in fmt.extensions or f".{name_or_ext.lstrip('.')}" in fmt.extensions:
                return fmt
        return None

    @classmethod
    def get_by_category(cls, category: Category) -> Dict[str, FormatInfo]:
        """Get all formats in a category"""
        return {k: v for k, v in cls.ALL_FORMATS.items() if v.category == category}

    @classmethod
    def detect_format(cls, filepath: str) -> Optional[FormatInfo]:
        """Detect format from file extension"""
        ext = os.path.splitext(filepath)[1].lower()
        for fmt in cls.ALL_FORMATS.values():
            if ext in fmt.extensions:
                return fmt
        return None

    @classmethod
    def list_formats(cls) -> List[str]:
        """List all supported format names"""
        return list(cls.ALL_FORMATS.keys())

    @classmethod
    def list_extensions(cls) -> List[str]:
        """List all supported extensions"""
        extensions = []
        for fmt in cls.ALL_FORMATS.values():
            extensions.extend(fmt.extensions)
        return extensions

    @classmethod
    def is_supported(cls, filepath: str) -> bool:
        """Check if file format is supported"""
        return cls.detect_format(filepath) is not None

    @classmethod
    def can_convert(cls, source: str, target: str) -> bool:
        """Check if conversion is supported between formats"""
        source_fmt = cls.get_format(source)
        target_fmt = cls.get_format(target)
        if not source_fmt or not target_fmt:
            return False
        # Same category conversions are generally supported
        if source_fmt.category == target_fmt.category:
            return True
        # Cross-category conversions (limited support)
        cross_supported = [
            (Category.DOCUMENT, Category.IMAGE),  # PDF to image
            (Category.IMAGE, Category.DOCUMENT),  # Image to PDF
            (Category.DATA, Category.DOCUMENT),   # Data to document
        ]
        return (source_fmt.category, target_fmt.category) in cross_supported
