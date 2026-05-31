"""
Tests for format registry.
"""

import pytest
from uniconvert.formats import FormatRegistry, Category


class TestFormatRegistry:
    """Test format registry functionality"""

    def test_get_format_by_name(self):
        """Test getting format by name"""
        fmt = FormatRegistry.get_format("pdf")
        assert fmt is not None
        assert fmt.name == "PDF"
        assert fmt.category == Category.DOCUMENT

    def test_get_format_by_extension(self):
        """Test getting format by extension"""
        fmt = FormatRegistry.get_format(".png")
        assert fmt is not None
        assert fmt.name == "PNG"
        assert fmt.category == Category.IMAGE

    def test_get_format_by_extension_without_dot(self):
        """Test getting format by extension without dot"""
        fmt = FormatRegistry.get_format("jpg")
        assert fmt is not None
        assert fmt.name == "JPEG"

    def test_get_format_invalid(self):
        """Test getting invalid format"""
        fmt = FormatRegistry.get_format("invalid")
        assert fmt is None

    def test_detect_format(self):
        """Test format detection from filepath"""
        fmt = FormatRegistry.detect_format("document.pdf")
        assert fmt is not None
        assert fmt.name == "PDF"

    def test_detect_format_no_extension(self):
        """Test format detection with no extension"""
        fmt = FormatRegistry.detect_format("document")
        assert fmt is None

    def test_get_by_category(self):
        """Test getting formats by category"""
        formats = FormatRegistry.get_by_category(Category.IMAGE)
        assert len(formats) > 0
        assert "png" in formats
        assert "jpg" in formats

    def test_list_formats(self):
        """Test listing all formats"""
        formats = FormatRegistry.list_formats()
        assert len(formats) > 0
        assert "pdf" in formats
        assert "png" in formats
        assert "mp3" in formats

    def test_list_extensions(self):
        """Test listing all extensions"""
        extensions = FormatRegistry.list_extensions()
        assert len(extensions) > 0
        assert ".pdf" in extensions
        assert ".png" in extensions

    def test_is_supported(self):
        """Test checking if format is supported"""
        assert FormatRegistry.is_supported("file.pdf") is True
        assert FormatRegistry.is_supported("file.xyz") is False

    def test_can_convert_same_category(self):
        """Test conversion check for same category"""
        assert FormatRegistry.can_convert("png", "jpg") is True
        assert FormatRegistry.can_convert("pdf", "docx") is True

    def test_can_convert_cross_category(self):
        """Test conversion check for cross category"""
        # PDF to image is supported
        assert FormatRegistry.can_convert("pdf", "png") is True
        # Image to PDF is supported
        assert FormatRegistry.can_convert("png", "pdf") is True

    def test_can_convert_invalid(self):
        """Test conversion check for invalid formats"""
        assert FormatRegistry.can_convert("invalid", "pdf") is False
        assert FormatRegistry.can_convert("pdf", "invalid") is False

    def test_format_info_attributes(self):
        """Test format info has all required attributes"""
        fmt = FormatRegistry.get_format("pdf")
        assert hasattr(fmt, 'name')
        assert hasattr(fmt, 'extensions')
        assert hasattr(fmt, 'category')
        assert hasattr(fmt, 'mime_type')
        assert hasattr(fmt, 'description')
        assert isinstance(fmt.extensions, list)
