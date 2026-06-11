# AWS Deployment Quick Start

## 5-Step Deployment Process

### 1. Setup AWS & MongoDB Atlas Credentials

```bash
# Configure AWS credentials
aws configure
# Enter your Access Key ID and Secret Access Key when prompted

# Get MongoDB Atlas connection string
# Go to: https://cloud.mongodb.com
# Create a cluster → Connect → Copy connection string
# Format: mongodb+srv://user:password@cluster.mongodb.net/
```

### 2. Configure Terraform

```bash
# Copy template to actual configuration
cp terraform/terraform.tfvars.example terraform/terraform.tfvars

# Edit terraform/terraform.tfvars and set:
# - mongo_url (MongoDB Atlas connection string)
# - secret_key (generate a random string for JWT)
# - aws_region (if not us-east-1)
```

### 3. Deploy Backend Infrastructure

```bash
# From project root directory
bash deploy_backend.sh

# Review the Terraform plan output
# Then apply the changes:
cd terraform
terraform apply tfplan

# Wait 2-3 minutes for Lambda function to be created
# Save the API_URL from the outputs
```

**Output**: API Gateway URL (e.g., `https://abc123.execute-api.us-east-1.amazonaws.com`)

### 4. Deploy Frontend

```bash
# From project root directory
bash deploy_frontend.sh

# The script will:
# 1. Build React app with Vite
# 2. Upload dist/ to S3
# 3. Invalidate CloudFront cache
# 4. Display your frontend URL
```

**Output**: CloudFront URL (e.g., `https://d123abc.cloudfront.net`)

### 5. Seed Demo Data (Optional)

```bash
# Open Swagger UI in browser
# https://API_URL/docs

# Find POST /seed-demo endpoint
# Click "Try it out" → "Execute"

# Your database is now populated with demo data!
```

## Environment Variables

### Lambda (Auto-configured by Terraform)
```
MONGO_URL          # MongoDB Atlas connection string
DB_NAME            # Database name (default: project_management_db)
SECRET_KEY         # JWT signing key (set in terraform.tfvars)
ALGORITHM          # JWT algorithm (default: HS256)
FRONTEND_URL       # CloudFront domain (auto-set by Terraform)
```

### Frontend Build (Auto-configured by deploy_frontend.sh)
```
VITE_API_URL       # API Gateway URL (from Terraform outputs)
```

## File Structure

```
.
├── backend/
│   ├── app/
│   │   ├── main.py         # FastAPI + Mangum handler
│   │   ├── config.py       # Settings with FRONTEND_URL
│   │   └── ...
│   ├── requirements.txt     # Dependencies (includes mangum)
│   └── .env.example
├── frontend/
│   ├── src/
│   ├── package.json
│   └── .env.production.example
├── terraform/
│   ├── main.tf             # AWS resources
│   ├── variables.tf        # Variable definitions
│   ├── outputs.tf          # Output values
│   ├── lambda.tf           # Lambda configuration
│   ├── api_gateway.tf      # API Gateway configuration
│   ├── s3_cloudfront.tf    # S3 + CloudFront configuration
│   ├── iam.tf              # IAM roles and policies
│   ├── terraform.tfvars.example
│   └── terraform.tfvars    # Your actual config (DO NOT COMMIT)
├── deploy_backend.sh       # Backend deployment script
├── deploy_frontend.sh      # Frontend deployment script
├── .gitignore              # Updated for Terraform & AWS
└── README.md               # Updated with deployment section
```

## Verification

### Check Backend Deployment
```bash
# Test API health
curl https://API_URL/

# Check logs
aws logs tail /aws/lambda/project-management-api --follow

# View Lambda metrics
aws lambda get-function --function-name project-management-api
```

### Check Frontend Deployment
```bash
# Test CloudFront distribution
curl -I https://CLOUDFRONT_URL/

# Check S3 bucket
aws s3 ls s3://project-management-frontend-ACCOUNT_ID/

# Verify CloudFront cache
aws cloudfront list-invalidations --distribution-id DIST_ID
```

## Cost Breakdown (Typical Usage)

| Service | Monthly Cost | Notes |
|---------|-------------|-------|
| Lambda | $0-5 | Free tier: 1M invocations |
| API Gateway | $0-5 | Free tier: 1M requests |
| S3 | $0-1 | Free tier: 5 GB storage |
| CloudFront | $0-10 | Free tier: 50 GB bandwidth |
| MongoDB Atlas | FREE | With free tier cluster |
| **TOTAL** | **$0-15** | Typically $0-5/month |

## Common Issues & Solutions

### Issue: "terraform.tfvars not found"
**Solution**:
```bash
cp terraform/terraform.tfvars.example terraform/terraform.tfvars
# Edit and fill in your values
```

### Issue: "AWS credentials not configured"
**Solution**:
```bash
aws configure
# Then enter your Access Key ID and Secret Access Key
```

### Issue: "Lambda function not found after deployment"
**Solution**:
```bash
# Wait a few minutes for Lambda to fully deploy
# Check logs for errors:
aws logs tail /aws/lambda/project-management-api --follow
```

### Issue: "Frontend showing 404 after deployment"
**Solution**:
```bash
# Invalidate CloudFront cache
aws cloudfront create-invalidation \
  --distribution-id DISTRIBUTION_ID \
  --paths "/*"
```

### Issue: "CORS errors when calling backend"
**Solution**:
- Verify FRONTEND_URL is correctly set in Lambda environment variables
- Verify API Gateway CORS is configured in main.tf
- Terraform automatically adds your CloudFront URL to CORS_ORIGINS

### Issue: "Database connection timeout"
**Solution**:
1. Verify MongoDB Atlas IP whitelist includes AWS Lambda (0.0.0.0/0 for simplicity, or specific AWS IP ranges)
2. Check MONGO_URL format: `mongodb+srv://user:password@cluster.mongodb.net/`
3. Test connection locally: `mongo "YOUR_MONGO_URL"`

## Cleanup & Deletion

To remove all AWS resources:

```bash
# Delete all resources
cd terraform
terraform destroy

# Confirm when prompted: yes

# This removes:
# - Lambda function
# - API Gateway
# - S3 bucket
# - CloudFront distribution
# - IAM roles and policies
```

**Note**: Does NOT delete MongoDB Atlas database (managed separately).

## Security Considerations

1. **Never commit these files to version control**:
   - `.env` files
   - `terraform/terraform.tfvars`
   - AWS credentials
   - MongoDB Atlas connection strings

2. **Use strong secrets**:
   - Generate random `secret_key` for JWT (min 32 chars)
   - Use complex MongoDB Atlas passwords
   - Enable MFA on AWS account

3. **Production Hardening**:
   - Enable CloudFront WAF
   - Use custom domain with ACM certificate
   - Enable S3 bucket encryption and versioning
   - Set Lambda memory to appropriate level
   - Monitor CloudWatch logs and set alarms

4. **Database Security**:
   - Restrict MongoDB Atlas IP whitelist to AWS Lambda IPs (or use VPC peering)
   - Enable MongoDB Atlas project IP access list
   - Use strong database passwords

## Getting Help

- **Terraform Errors**: Check `.terraform` directory and terraform.log
- **Lambda Errors**: View CloudWatch logs via AWS console or CLI
- **AWS CLI Issues**: Run `aws configure` again and verify credentials
- **MongoDB Connection**: Test connection string in MongoDB Compass

## Next Steps

1. ✅ Deploy infrastructure (backend + frontend)
2. ✅ Seed demo data via `/seed-demo` endpoint
3. Test application at `https://CLOUDFRONT_URL`
4. Monitor performance via CloudWatch
5. Configure custom domain (optional)
6. Set up CI/CD pipeline for automated deployments
