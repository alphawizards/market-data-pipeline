#!/bin/bash
# Build Lambda deployment package using Docker for Linux-compatible wheels
# This ensures pydantic_core, numpy, and other native modules work on AWS Lambda

set -e

echo "========================================"
echo "Building Lambda Package with Docker"
echo "========================================"

# Check if Docker is available
if ! command -v docker &> /dev/null; then
    echo "ERROR: Docker is not installed or not in PATH"
    echo "Please install Docker and try again"
    exit 1
fi

# Check if Docker is running
if ! docker info &> /dev/null; then
    echo "ERROR: Docker daemon is not running"
    echo "Please start Docker and try again"
    exit 1
fi

echo "✓ Docker is available"
echo ""
echo "Building Lambda package in Linux environment..."
echo "This may take 2-3 minutes on first run..."
echo ""

# Build the package using AWS SAM build image
docker run --rm \
    -v "${PWD}:/workspace" \
    -w /workspace \
    public.ecr.aws/sam/build-python3.11 \
    bash -c "
        set -e
        echo '==> Installing Python dependencies from requirements-lambda.txt...'
        pip install -r lambda/requirements-lambda.txt \
            -t lambda_build/ \
            --platform manylinux2014_x86_64 \
            --implementation cp \
            --python-version 3.11 \
            --only-binary=:all: \
            --upgrade \
            --quiet

        echo '==> Copying source code...'
        cp lambda/handler.py lambda_build/
        cp -r src lambda_build/src

        echo '==> Removing unnecessary files to reduce package size...'
        find lambda_build -type d -name '__pycache__' -exec rm -rf {} + 2>/dev/null || true
        find lambda_build -type d -name 'tests' -exec rm -rf {} + 2>/dev/null || true
        find lambda_build -type d -name '*.dist-info' -exec rm -rf {} + 2>/dev/null || true
        find lambda_build -name '*.pyc' -delete 2>/dev/null || true
        find lambda_build -name '*.pyd' -delete 2>/dev/null || true  # Remove Windows-only files
        rm -rf lambda_build/boto3 lambda_build/botocore 2>/dev/null || true  # Already in Lambda runtime

        echo '==> Creating zip package...'
        cd lambda_build
        zip -r ../lambda/function.zip . -q
        cd ..

        echo '==> Cleaning up build directory...'
        rm -rf lambda_build

        echo '==> Build complete!'
    "

if [ $? -eq 0 ]; then
    echo ""
    echo "✓ Lambda package built successfully!"

    # Show package size
    zip_size=$(du -h lambda/function.zip | cut -f1)
    echo "Package size: $zip_size"

    # Check if size exceeds Lambda limit
    zip_bytes=$(stat -f%z "lambda/function.zip" 2>/dev/null || stat -c%s "lambda/function.zip" 2>/dev/null)
    if [ "$zip_bytes" -gt 262144000 ]; then  # 250MB (Lambda unzipped limit)
        echo ""
        echo "WARNING: Package may exceed Lambda's 250MB unzipped limit"
        echo "Consider using Lambda Layers for heavy dependencies"
    fi

    echo ""
    echo "========================================"
    echo "Next Step: Deploy to AWS"
    echo "========================================"
    echo ""
    echo "Run the following commands to deploy:"
    echo "  cd terraform"
    echo "  terraform apply -auto-approve"
    echo ""
else
    echo ""
    echo "ERROR: Build failed"
    echo "Check the error messages above"
    exit 1
fi
