# Copy this file to terraform.tfvars and fill in your actual values
# DO NOT commit terraform.tfvars to version control

aws_region  = "us-east-1"
app_name    = "project-management"
environment = "prod"

# MongoDB Atlas connection string
# Format: mongodb+srv://USERNAME:PASSWORD@CLUSTER.mongodb.net/?retryWrites=true&w=majority
mongo_url = "mongodb+srv://daoudidouaa_db_user:LIZTJAarziNWP28d@cluster0.ljjcvr8.mongodb.net/?appName=Cluster0"

# Database name
db_name = "project_management_db"

# Secret key for JWT
secret_key = "change-me"

# JWT algorithm
algorithm = "HS256"

# Access token expiration in minutes
access_token_expire_minutes = 1440

# Tags for all resources
tags = {
  Project     = "ProjectManagement"
  Environment = "Production"
  ManagedBy   = "Terraform"
}
