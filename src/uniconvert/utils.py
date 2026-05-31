"""
Utility functions for UniConvert-CLI.
"""

import sys
import logging
from typing import Callable, Optional
from functools import wraps
import time


# Progress callback type
ProgressCallback = Callable[[float, str], None]


# Setup logging
def setup_logging(verbose: bool = False) -> logging.Logger:
    """Setup logging configuration"""
    logger = logging.getLogger("uniconvert")
    logger.setLevel(logging.DEBUG if verbose else logging.INFO)

    if not logger.handlers:
        handler = logging.StreamHandler(sys.stderr)
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%H:%M:%S'
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)

    return logger


logger = setup_logging()


def timer_decorator(func):
    """Decorator to measure function execution time"""
    @wraps(func)
    def wrapper(*args, **kwargs):
        start = time.time()
        result = func(*args, **kwargs)
        elapsed = time.time() - start
        logger.debug(f"{func.__name__} took {elapsed:.2f}s")
        return result
    return wrapper


def human_readable_size(size_bytes: int) -> str:
    """Convert bytes to human readable format"""
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if size_bytes < 1024.0:
            return f"{size_bytes:.2f} {unit}"
        size_bytes /= 1024.0
    return f"{size_bytes:.2f} PB"


def format_duration(seconds: float) -> str:
    """Format duration in seconds to human readable string"""
    if seconds < 60:
        return f"{seconds:.1f}s"
    elif seconds < 3600:
        minutes = int(seconds // 60)
        secs = int(seconds % 60)
        return f"{minutes}m {secs}s"
    else:
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        return f"{hours}h {minutes}m"


class ProgressBar:
    """Simple progress bar for terminal output"""

    def __init__(self, total: int = 100, width: int = 50, desc: str = ""):
        self.total = total
        self.width = width
        self.desc = desc
        self.current = 0
        self._printed = False

    def update(self, n: int = 1):
        """Update progress"""
        self.current = min(self.current + n, self.total)
        self._print()

    def set(self, value: int):
        """Set progress to specific value"""
        self.current = min(value, self.total)
        self._print()

    def _print(self):
        """Print progress bar"""
        percent = self.current / self.total
        filled = int(self.width * percent)
        bar = '█' * filled + '░' * (self.width - filled)
        percent_str = f"{percent * 100:.1f}%"

        line = f"\r{self.desc} |{bar}| {percent_str}"
        sys.stdout.write(line)
        sys.stdout.flush()
        self._printed = True

    def close(self):
        """Close progress bar"""
        if self._printed:
            sys.stdout.write('\n')
            sys.stdout.flush()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()


class Spinner:
    """Simple spinner for indeterminate progress"""

    def __init__(self, message: str = "Processing"):
        self.message = message
        self._running = False
        self._chars = '⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏'
        self._idx = 0

    def _spin(self):
        """Spin animation"""
        while self._running:
            char = self._chars[self._idx % len(self._chars)]
            sys.stdout.write(f"\r{char} {self.message}...")
            sys.stdout.flush()
            self._idx += 1
            time.sleep(0.1)
        sys.stdout.write(f"\r✓ {self.message} done!\n")
        sys.stdout.flush()

    def start(self):
        """Start spinner"""
        import threading
        self._running = True
        self._thread = threading.Thread(target=self._spin)
        self._thread.start()

    def stop(self):
        """Stop spinner"""
        self._running = False
        self._thread.join()

    def __enter__(self):
        self.start()
        return self

    def __exit__(self, *args):
        self.stop()


def get_file_info(filepath: str) -> dict:
    """Get file information"""
    import os
    import mimetypes

    stat = os.stat(filepath)
    mime_type, _ = mimetypes.guess_type(filepath)

    return {
        "path": filepath,
        "name": os.path.basename(filepath),
        "size": stat.st_size,
        "size_human": human_readable_size(stat.st_size),
        "modified": stat.st_mtime,
        "mime_type": mime_type or "unknown",
        "extension": os.path.splitext(filepath)[1].lower(),
    }


def check_dependencies() -> dict:
    """Check available conversion dependencies"""
    import shutil

    deps = {
        "ffmpeg": shutil.which("ffmpeg") is not None,
        "pandoc": shutil.which("pandoc") is not None,
        "libreoffice": shutil.which("libreoffice") is not None or shutil.which("soffice") is not None,
        "pillow": False,
        "pypdf": False,
        "yaml": False,
    }

    # Check Python packages
    try:
        from PIL import Image
        deps["pillow"] = True
    except ImportError:
        pass

    try:
        import pypdf
        deps["pypdf"] = True
    except ImportError:
        pass

    try:
        import yaml
        deps["yaml"] = True
    except ImportError:
        pass

    return deps
