# UniConvert-CLI Docker Image
# Multi-stage build for minimal image size

# Build stage
FROM python:3.11-slim as builder

WORKDIR /build

# Install build dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Copy source code
COPY . .

# Build package
RUN pip install --no-cache-dir build && \
    python -m build

# Runtime stage
FROM python:3.11-slim

LABEL maintainer="UniConvert Team"
LABEL description="Universal File Format Converter CLI"

# Install runtime dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    # Image processing
    libjpeg62-turbo \
    libpng16-16 \
    libtiff6 \
    libwebp7 \
    # Document conversion (optional)
    pandoc \
    libreoffice-writer \
    # Audio/Video conversion (optional)
    ffmpeg \
    # Archive tools
    p7zip-full \
    unzip \
    zip \
    # Utilities
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Copy built package from builder
COPY --from=builder /build/dist/*.whl ./

# Install package
RUN pip install --no-cache-dir *.whl && \
    rm *.whl

# Create working directory
WORKDIR /workspace

# Set entrypoint
ENTRYPOINT ["uniconvert"]
CMD ["--help"]
