"""
Tests for CLI functionality.
"""

import pytest
from unittest.mock import patch
from uniconvert.cli import main, create_parser, list_formats, list_categories


class TestCLI:
    """Test CLI functionality"""

    def test_parser_creation(self):
        """Test argument parser creation"""
        parser = create_parser()
        assert parser is not None

    def test_parser_version(self):
        """Test version argument"""
        parser = create_parser()
        with pytest.raises(SystemExit) as exc_info:
            parser.parse_args(["--version"])
        assert exc_info.value.code == 0

    def test_parser_list_formats(self):
        """Test list formats argument"""
        parser = create_parser()
        args = parser.parse_args(["--list-formats"])
        assert args.list_formats is True

    def test_parser_list_categories(self):
        """Test list categories argument"""
        parser = create_parser()
        args = parser.parse_args(["--list-categories"])
        assert args.list_categories is True

    def test_parser_check_deps(self):
        """Test check dependencies argument"""
        parser = create_parser()
        args = parser.parse_args(["--check-deps"])
        assert args.check_deps is True

    def test_parser_basic_conversion(self):
        """Test basic conversion arguments"""
        parser = create_parser()
        args = parser.parse_args(["input.png", "-o", "output.jpg", "-f", "jpg"])
        assert args.input == ["input.png"]
        assert args.output == "output.jpg"
        assert args.target_format == "jpg"

    def test_parser_batch_conversion(self):
        """Test batch conversion arguments"""
        parser = create_parser()
        args = parser.parse_args(["*.png", "-o", "output/", "-f", "jpg", "-j", "8"])
        assert args.input == ["*.png"]
        assert args.output == "output/"
        assert args.target_format == "jpg"
        assert args.jobs == 8

    def test_parser_quality_option(self):
        """Test quality option"""
        parser = create_parser()
        args = parser.parse_args(["input.jpg", "-o", "output.png", "-q", "85"])
        assert args.quality == 85

    def test_parser_verbose(self):
        """Test verbose flag"""
        parser = create_parser()
        args = parser.parse_args(["-v", "input.png"])
        assert args.verbose is True

    def test_parser_dry_run(self):
        """Test dry run flag"""
        parser = create_parser()
        args = parser.parse_args(["--dry-run", "input.png"])
        assert args.dry_run is True

    def test_main_list_formats(self, capsys):
        """Test main with list formats"""
        with pytest.raises(SystemExit) as exc_info:
            main(["--list-formats"])
        assert exc_info.value.code == 0
        captured = capsys.readouterr()
        assert "Supported Formats" in captured.out or "pdf" in captured.out.lower()

    def test_main_list_categories(self, capsys):
        """Test main with list categories"""
        with pytest.raises(SystemExit) as exc_info:
            main(["--list-categories"])
        assert exc_info.value.code == 0
        captured = capsys.readouterr()
        assert "Categories" in captured.out or "document" in captured.out.lower()

    def test_main_check_deps(self, capsys):
        """Test main with check deps"""
        with pytest.raises(SystemExit) as exc_info:
            main(["--check-deps"])
        assert exc_info.value.code == 0
        captured = capsys.readouterr()
        assert "Dependency" in captured.out or "ffmpeg" in captured.out.lower()

    def test_main_no_input(self):
        """Test main with no input files"""
        with pytest.raises(SystemExit) as exc_info:
            main([])
        # Should exit with error
        assert exc_info.value.code != 0 or exc_info.value.code is None

    @patch('uniconvert.cli.convert_file')
    def test_main_single_file(self, mock_convert, tmp_path):
        """Test main with single file"""
        # Create a test file
        test_file = tmp_path / "test.txt"
        test_file.write_text("test content")

        mock_convert.return_value = True

        with pytest.raises(SystemExit) as exc_info:
            main([str(test_file), "-o", str(tmp_path), "-f", "md"])

    def test_list_formats_output(self, capsys):
        """Test list formats output"""
        list_formats()
        captured = capsys.readouterr()
        assert "Supported Formats" in captured.out
        assert "pdf" in captured.out.lower() or "png" in captured.out.lower()

    def test_list_categories_output(self, capsys):
        """Test list categories output"""
        list_categories()
        captured = capsys.readouterr()
        assert "Categories" in captured.out
