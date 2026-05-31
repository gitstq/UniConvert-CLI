"""
UniConvert-CLI - Universal File Format Converter

A powerful command-line tool for converting files between various formats.
Supports documents, images, audio, video, and archive formats.
"""

__version__ = "1.0.0"
__author__ = "UniConvert Team"
__license__ = "MIT"

from .converter import FileConverter
from .formats import FormatRegistry

__all__ = ["FileConverter", "FormatRegistry"]
