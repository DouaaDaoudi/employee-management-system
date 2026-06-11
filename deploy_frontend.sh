#!/bin/bash

set -e

echo "=== Deploying Frontend to AWS S3 + CloudFront ==="

# Colors for output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Check if we're in the right directory
if [ ! -d "frontend" ] || [ ! -d "terraform" ]; then
    echo -e "${RED}Error: Must run from project root directory${NC}"
    exit 1
fi

# Get API URL from Terraform outputs
echo -e "${BLUE}Getting deployment outputs from Terraform...${NC}"
cd terraform

API_URL=$(terraform output -raw api_gateway_url 2>/dev/null || echo "")
S3_BUCKET=$(terraform output -raw s3_bucket_name 2>/dev/null || echo "")
CLOUDFRONT_DIST=$(terraform output -raw cloudfront_domain_name 2>/dev/null || echo "")
CLOUDFRONT_DIST_ID=$(terraform output -raw cloudfront_domain_name 2>/dev/null | sed 's/\.cloudfront\.net//' || echo "")

cd ..

if [ -z "$API_URL" ]; then
    echo -e "${RED}Error: Could not retrieve API URL from Terraform${NC}"
    echo "Make sure Terraform has been applied: cd terraform && terraform apply"
    exit 1
fi

echo -e "${GREEN}✓ Retrieved deployment URLs:${NC}"
echo "  API URL: $API_URL"
echo "  S3 Bucket: $S3_BUCKET"
echo "  CloudFront Domain: $CLOUDFRONT_DIST"

# Create .env.production if it doesn't exist
if [ ! -f "frontend/.env.production" ]; then
    echo -e "${BLUE}Creating frontend/.env.production...${NC}"
    cat > frontend/.env.production << EOF
VITE_API_URL=$API_URL
EOF
    echo -e "${GREEN}✓ Created frontend/.env.production${NC}"
fi

echo -e "${BLUE}Building frontend...${NC}"
cd frontend
npm run build

echo -e "${GREEN}✓ Frontend build complete${NC}"

# Check if AWS CLI is available
if ! command -v aws &> /dev/null; then
    echo -e "${RED}Error: AWS CLI not found${NC}"
    echo "Please install AWS CLI: https://aws.amazon.com/cli/"
    exit 1
fi

# Check if AWS credentials are configured
if ! aws sts get-caller-identity &> /dev/null; then
    echo -e "${RED}Error: AWS credentials not configured${NC}"
    exit 1
fi

echo -e "${BLUE}Uploading frontend to S3...${NC}"
aws s3 sync dist/ "s3://$S3_BUCKET" --delete --quiet

echo -e "${GREEN}✓ Frontend uploaded to S3${NC}"

echo -e "${BLUE}Invalidating CloudFront cache...${NC}"
DISTRIBUTION_ID=$(aws cloudfront list-distributions --query "DistributionList.Items[?DomainName=='$CLOUDFRONT_DIST'].Id" --output text 2>/dev/null)

if [ -n "$DISTRIBUTION_ID" ]; then
    aws cloudfront create-invalidation --distribution-id "$DISTRIBUTION_ID" --paths "/*" --query 'Invalidation.Id' --output text
    echo -e "${GREEN}✓ CloudFront cache invalidated${NC}"
fi

cd ..

echo ""
echo -e "${GREEN}=== Deployment Complete ===${NC}"
echo ""
echo "Your application is now live at:"
echo -e "${YELLOW}https://$CLOUDFRONT_DIST${NC}"
echo ""
echo "Backend API available at:"
echo -e "${YELLOW}$API_URL${NC}"
echo ""
echo "To seed demo data:"
echo "1. Open: $API_URL/docs"
echo "2. Find POST /seed-demo"
echo "3. Click 'Try it out' and 'Execute'"
echo ""
