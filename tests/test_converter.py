"""
Tests for converter functionality.
"""

import os
import tempfile
import pytest
from PIL import Image

from uniconvert.converter import FileConverter, ConversionError
from uniconvert.formats import FormatRegistry


class TestFileConverter:
    """Test file converter functionality"""

    @pytest.fixture
    def converter(self):
        """Create a file converter instance"""
        return FileConverter()

    @pytest.fixture
    def temp_dir(self):
        """Create a temporary directory"""
        with tempfile.TemporaryDirectory() as tmpdir:
            yield tmpdir

    @pytest.fixture
    def sample_image(self, temp_dir):
        """Create a sample image file"""
        img_path = os.path.join(temp_dir, "test.png")
        img = Image.new('RGB', (100, 100), color='red')
        img.save(img_path)
        return img_path

    @pytest.fixture
    def sample_text(self, temp_dir):
        """Create a sample text file"""
        txt_path = os.path.join(temp_dir, "test.txt")
        with open(txt_path, 'w') as f:
            f.write("Hello, World!")
        return txt_path

    def test_converter_initialization(self, converter):
        """Test converter initialization"""
        assert converter is not None
        assert converter.max_workers == 4

    def test_converter_custom_workers(self):
        """Test converter with custom worker count"""
        converter = FileConverter(max_workers=8)
        assert converter.max_workers == 8

    def test_convert_image_to_image(self, converter, sample_image, temp_dir):
        """Test image to image conversion"""
        output_path = os.path.join(temp_dir, "output.jpg")
        result = converter.convert(sample_image, output_path)
        assert os.path.exists(result)
        assert result.endswith('.jpg')

    def test_convert_with_options(self, converter, sample_image, temp_dir):
        """Test conversion with quality options"""
        output_path = os.path.join(temp_dir, "output.jpg")
        result = converter.convert(
            sample_image,
            output_path,
            options={"quality": 80}
        )
        assert os.path.exists(result)

    def test_convert_to_directory(self, converter, sample_image, temp_dir):
        """Test conversion to directory"""
        result = converter.convert(sample_image, temp_dir, target_format="jpg")
        assert os.path.exists(result)
        assert result.endswith('.jpg')

    def test_convert_nonexistent_file(self, converter, temp_dir):
        """Test conversion of nonexistent file"""
        with pytest.raises(ConversionError):
            converter.convert("/nonexistent/file.png", temp_dir)

    def test_convert_unsupported_format(self, converter, temp_dir):
        """Test conversion of unsupported format"""
        unsupported = os.path.join(temp_dir, "test.xyz")
        with open(unsupported, 'w') as f:
            f.write("test")

        with pytest.raises(ConversionError):
            converter.convert(unsupported, temp_dir)

    def test_convert_invalid_target_format(self, converter, sample_image, temp_dir):
        """Test conversion to invalid target format"""
        with pytest.raises(ConversionError):
            converter.convert(sample_image, temp_dir, target_format="invalid")

    def test_batch_convert(self, converter, temp_dir):
        """Test batch conversion"""
        # Create sample images
        images = []
        for i in range(3):
            img_path = os.path.join(temp_dir, f"test{i}.png")
            img = Image.new('RGB', (100, 100), color='red')
            img.save(img_path)
            images.append(img_path)

        results = converter.convert_batch(images, temp_dir, "jpg")
        assert len(results) == 3
        for result in results:
            assert os.path.exists(result)
            assert result.endswith('.jpg')

    def test_batch_convert_with_callback(self, converter, temp_dir):
        """Test batch conversion with progress callback"""
        # Create sample images
        images = []
        for i in range(2):
            img_path = os.path.join(temp_dir, f"test{i}.png")
            img = Image.new('RGB', (100, 100), color='red')
            img.save(img_path)
            images.append(img_path)

        progress_calls = []

        def callback(progress, message):
            progress_calls.append((progress, message))

        results = converter.convert_batch(images, temp_dir, "jpg", progress_callback=callback)
        assert len(results) == 2
        assert len(progress_calls) > 0

    def test_convert_text_to_text(self, converter, sample_text, temp_dir):
        """Test text file conversion"""
        output_path = os.path.join(temp_dir, "output.md")
        result = converter.convert(sample_text, output_path)
        assert os.path.exists(result)

        # Verify content
        with open(result, 'r') as f:
            content = f.read()
        assert "Hello, World!" in content

    def test_command_exists(self, converter):
        """Test command existence check"""
        # These should exist on most systems
        assert converter._command_exists("python") is True or converter._command_exists("python3") is True

    def test_human_readable_size(self):
        """Test human readable size formatting"""
        from uniconvert.utils import human_readable_size
        assert human_readable_size(100) == "100.00 B"
        assert human_readable_size(1024) == "1.00 KB"
        assert human_readable_size(1024 * 1024) == "1.00 MB"
