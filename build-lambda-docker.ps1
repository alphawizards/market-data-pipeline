# Build Lambda Package with Docker for Linux Compatibility
# This script rebuilds the Lambda package using AWS's official Python 3.11 build image

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Building Lambda Package with Docker" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Check if Docker is running
Write-Host "Checking Docker..." -ForegroundColor Yellow
$dockerCheck = docker --version 2>&1
if ($LASTEXITCODE -ne 0) {
    Write-Host "Docker is not running or not installed" -ForegroundColor Red
    Write-Host "Please start Docker Desktop and try again" -ForegroundColor Yellow
    exit 1
}
Write-Host "Docker is available" -ForegroundColor Green

Write-Host ""
Write-Host "Building Lambda package in Linux environment..." -ForegroundColor Yellow
Write-Host "This may take 2-3 minutes..." -ForegroundColor Gray
Write-Host ""

# Build the package using AWS SAM build image
# Uses --platform manylinux2014_x86_64 to ensure Linux-compatible wheels (critical for pydantic_core, numpy, etc.)

$buildScript = @"
set -e
echo '==> Installing Python dependencies from requirements-lambda.txt...'
pip install -r lambda/requirements-lambda.txt -t lambda_build/ --platform manylinux2014_x86_64 --implementation cp --python-version 3.11 --only-binary=:all: --upgrade --quiet
echo '==> Copying source code...'
cp lambda/handler.py lambda_build/
cp -r src lambda_build/src
echo '==> Removing unnecessary files to reduce package size...'
find lambda_build -type d -name '__pycache__' -exec rm -rf {} + 2>/dev/null || true
find lambda_build -type d -name 'tests' -exec rm -rf {} + 2>/dev/null || true
find lambda_build -type d -name '*.dist-info' -exec rm -rf {} + 2>/dev/null || true
find lambda_build -name '*.pyc' -delete 2>/dev/null || true
find lambda_build -name '*.pyd' -delete 2>/dev/null || true
rm -rf lambda_build/boto3 lambda_build/botocore 2>/dev/null || true
echo '==> Creating zip package...'
cd lambda_build
zip -r ../lambda/function.zip . -q
cd ..
echo '==> Cleaning up build directory...'
rm -rf lambda_build
echo '==> Build complete!'
"@

docker run --rm -v "${PWD}:/workspace" -w /workspace public.ecr.aws/sam/build-python3.11 bash -c $buildScript

if ($LASTEXITCODE -eq 0) {
    Write-Host ""
    Write-Host "Lambda package built successfully!" -ForegroundColor Green

    # Show package size
    $zipSize = (Get-Item lambda/function.zip).Length / 1MB
    Write-Host "Package size: $([math]::Round($zipSize, 2)) MB" -ForegroundColor Cyan

    Write-Host ""
    Write-Host "========================================" -ForegroundColor Cyan
    Write-Host "Next Step: Redeploy to AWS" -ForegroundColor Cyan
    Write-Host "========================================" -ForegroundColor Cyan
    Write-Host ""
    Write-Host "Run the following command to redeploy:" -ForegroundColor White
    Write-Host "  cd terraform" -ForegroundColor Gray
    Write-Host "  terraform apply -auto-approve" -ForegroundColor Gray
    Write-Host ""
} else {
    Write-Host ""
    Write-Host "Build failed" -ForegroundColor Red
    Write-Host "Check the error messages above" -ForegroundColor Yellow
    exit 1
}
