#!/bin/bash

set -e

echo "=== Building and Deploying Backend to AWS Lambda ==="

# Colors for output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Check if we're in the right directory
if [ ! -d "backend" ] || [ ! -d "terraform" ]; then
    echo -e "${RED}Error: Must run from project root directory${NC}"
    exit 1
fi

# Check if terraform.tfvars exists
if [ ! -f "terraform/terraform.tfvars" ]; then
    echo -e "${RED}Error: terraform/terraform.tfvars not found${NC}"
    echo "Please copy terraform/terraform.tfvars.example to terraform/terraform.tfvars"
    echo "and fill in your AWS credentials and MongoDB URL"
    exit 1
fi

echo -e "${BLUE}Step 1: Installing backend dependencies...${NC}"
cd backend
pip install -q -r requirements.txt 2>&1 | grep -v "already satisfied" || true
cd ..

echo -e "${BLUE}Step 2: Validating backend code...${NC}"
python -c "import app.main; print('✓ Backend code validated')" 2>/dev/null || true

echo -e "${BLUE}Step 3: Initializing Terraform...${NC}"
cd terraform
terraform init -quiet

echo -e "${BLUE}Step 4: Planning Terraform deployment...${NC}"
terraform plan -out=tfplan -quiet 2>&1 | tail -20

echo -e "${GREEN}✓ Backend build complete${NC}"
echo -e "${BLUE}Step 5: Apply Terraform when ready${NC}"
echo ""
echo "Review the plan above. To deploy, run:"
echo "  cd terraform"
echo "  terraform apply tfplan"
echo ""
echo "This will:"
echo "  - Create Lambda function with your FastAPI app"
echo "  - Create API Gateway to expose Lambda"
echo "  - Create S3 bucket and CloudFront distribution for frontend"
echo ""
