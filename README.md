# Project Management Application

Full-stack Project Management Dashboard with dependency-aware project tracking.

## Stack

- Backend: FastAPI, Motor (MongoDB), Pydantic, JWT, bcrypt/passlib, dotenv, CORS
- Frontend: React + Vite + TypeScript + React Router + Axios + clean CSS utility-style layout

## Features

- JWT-based authentication (`/auth/register`, `/auth/login`)
- Role-based access control for `admin`, `project_manager`, and `employee`
- CRUD-ready APIs for users, projects, tasks, assignments, and budgets
- Project dependency support with `depends_on` list
- Dependency status endpoint for blocked project detection
- Project risk status support: `at_risk` and `overdue`
- Role-specific dashboard summary endpoint (`/dashboard/summary`)
- Interactive dashboard data endpoints: charts, recent activity, deadlines, workload, budget summary
- Task board-ready statuses: `todo`, `in_progress`, `review`, `completed`, `overdue`
- Task priority support: `low`, `medium`, `high`
- Demo seed endpoint for one-click sample data
- Reusable frontend components for cards, badges, nav, and dependency warnings

## Repository Layout

- `backend/app/main.py` - API startup and route registration
- `backend/app/config.py` - env settings
- `backend/app/database.py` - MongoDB connection
- `backend/app/routes/` - API routes
- `backend/app/schemas/` - request/response models
- `backend/app/services/project_service.py` - dependency status logic
- `backend/app/utils/` - auth/security/serialization helpers
- `frontend/src/pages/` - screens
- `frontend/src/components/` - reusable UI
- `frontend/src/api/axios.ts` - API client
- `frontend/src/types/` - TypeScript models

## Environment

### Backend (`backend/.env`)

```env
MONGO_URL=mongodb://localhost:27017
DB_NAME=project_management_db
SECRET_KEY=change-me
ALGORITHM=HS256
```

### Frontend (`frontend/.env`)

```env
VITE_API_URL=http://localhost:8000
```

## Run Backend

1. Create and activate a Python virtual environment.
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Start API server:
   ```bash
   cd backend
   uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
   ```

## Run Frontend

1. Install frontend dependencies:
   ```bash
   cd frontend
   npm install
   ```
2. Start frontend:
   ```bash
   npm run dev
   ```
3. Open `http://localhost:5173`.

## API Summary

### Auth
- `POST /auth/register`
- `POST /auth/login`
- `GET /auth/me`

### Users
- `POST /users`
- `GET /users`
- `GET /users/{id}`
- `PUT /users/{id}`
- `DELETE /users/{id}`

### Projects
- `POST /projects`
- `GET /projects`
- `GET /projects/{id}`
- `PUT /projects/{id}`
- `DELETE /projects/{id}`
- `GET /projects/{id}/dependencies`
- `GET /projects/{id}/dependency-status`
- `GET /projects/{id}/progress`

### Tasks
- `POST /tasks`
- `GET /tasks`
- `GET /tasks/project/{project_id}`
- `PUT /tasks/{id}`
- `DELETE /tasks/{id}`

### Assignments
- `POST /assignments`
- `GET /assignments`
- `GET /assignments/project/{project_id}`

### Budgets
- `POST /budgets`
- `GET /budgets`
- `GET /budgets/project/{project_id}`
- `PUT /budgets/{id}`

### Dashboard
- `GET /dashboard/summary`
- `GET /dashboard/charts`
- `GET /dashboard/recent-activity`
- `GET /dashboard/upcoming-deadlines`
- `GET /dashboard/at-risk`
- `GET /dashboard/workload`
- `GET /dashboard/budget-summary`

### Seed
- `POST /seed/demo` (use on empty database)

## AWS Deployment with Terraform

This project includes Terraform infrastructure-as-code for AWS deployment. Deploy the full stack (Lambda + API Gateway for backend, S3 + CloudFront for frontend) in minutes.

### Prerequisites

1. **AWS Account** - Sign up at [aws.amazon.com](https://aws.amazon.com)
2. **MongoDB Atlas** - Free database at [atlas.mongodb.com](https://www.mongodb.com/cloud/atlas)
3. **Tools**:
   - Terraform >= 1.0: [terraform.io](https://www.terraform.io/downloads)
   - AWS CLI: [aws.amazon.com/cli](https://aws.amazon.com/cli/)
   - Node.js (frontend build): [nodejs.org](https://nodejs.org)
   - Python 3.12+ (backend): [python.org](https://www.python.org)

### Step 1: Configure Credentials

#### AWS Credentials
```bash
aws configure
# Enter your AWS Access Key ID and Secret Access Key
```

#### MongoDB Atlas Connection String
1. Go to MongoDB Atlas dashboard
2. Create a cluster (free tier available)
3. Click "Connect" and copy your connection string
4. Format: `mongodb+srv://username:password@cluster.mongodb.net/`

### Step 2: Configure Terraform

```bash
# Copy example to actual config
cp terraform/terraform.tfvars.example terraform/terraform.tfvars

# Edit with your values
# nano terraform/terraform.tfvars
```

Fill in:
- `mongo_url` - Your MongoDB Atlas connection string
- `secret_key` - Generate a random string for JWT signing
- Other variables as needed

### Step 3: Deploy Backend Infrastructure

```bash
# From project root
bash deploy_backend.sh

# Review the plan, then apply
cd terraform
terraform apply tfplan
```

This creates:
- Lambda function with FastAPI backend
- API Gateway HTTP API
- S3 bucket for frontend
- CloudFront distribution
- IAM roles and policies

**Output**: API Gateway URL (e.g., `https://xxx.execute-api.us-east-1.amazonaws.com`)

### Step 4: Deploy Frontend

```bash
# From project root
bash deploy_frontend.sh
```

This:
1. Retrieves API URL from Terraform
2. Builds React app with `VITE_API_URL` env var
3. Uploads to S3
4. Invalidates CloudFront cache

**Output**: CloudFront URL (e.g., `https://d111111abcdef8.cloudfront.net`)

### Step 5: Seed Demo Data (Optional)

After deployment, populate the database:

1. Open: `https://API_URL/docs` (Swagger UI)
2. Find `POST /seed-demo` endpoint
3. Click "Try it out" → "Execute"
4. View demo users, projects, tasks, and budgets in your app

To clear demo data: `DELETE /seed-demo`

### Production Checklist

- [ ] Set strong `secret_key` in terraform.tfvars
- [ ] Use MongoDB Atlas with IP whitelist
- [ ] Configure custom domain (optional, requires ACM certificate)
- [ ] Enable CloudFront WAF (optional, for added security)
- [ ] Set up CloudWatch alarms for Lambda errors
- [ ] Enable S3 versioning and MFA delete protection
- [ ] Review Lambda timeout and memory settings

### Monitoring & Logs

**Backend Lambda Logs**:
```bash
aws logs tail /aws/lambda/project-management-api --follow
```

**CloudFront Logs** (optional):
```bash
# Enable in terraform and query with Athena
```

### Cost Estimation

- Lambda: ~$0.20-1.00/month (free tier: 1M requests)
- API Gateway: ~$3.50/million requests (free tier: 1M requests)
- S3: ~$0.023/GB (free tier: 5 GB)
- CloudFront: ~$0.085/GB (free tier: 50 GB)
- MongoDB Atlas: Free tier available

**Total**: $0-10/month for typical usage

### Teardown

To delete all AWS resources:

```bash
cd terraform
terraform destroy
# Confirm: yes
```

This removes Lambda, API Gateway, S3, CloudFront, and related resources.
**Note**: Does NOT delete MongoDB Atlas database (managed separately).

### Troubleshooting

**"terraform.tfvars not found"**:
```bash
cp terraform/terraform.tfvars.example terraform/terraform.tfvars
# Fill in your values
```

**"AWS credentials not configured"**:
```bash
aws configure
# Enter your AWS Access Key and Secret
```

**"Lambda timeout or memory errors"**:
```bash
# Increase in terraform/terraform.tfvars
lambda_memory_size = 1024  # Default: 512 MB
lambda_timeout = 60        # Default: 30 seconds
```

**"CORS errors after deployment"**:
- Make sure `FRONTEND_URL` is set correctly in Lambda env vars
- Check API Gateway CORS settings in Terraform

**"CloudFront showing 403 Forbidden"**:
```bash
# Invalidate cache
aws cloudfront create-invalidation --distribution-id DIST_ID --paths "/*"
```
