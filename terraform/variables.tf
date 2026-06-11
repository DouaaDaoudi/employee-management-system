variable "aws_region" {
  description = "AWS region for deployment"
  type        = string
  default     = "us-east-1"
}

variable "app_name" {
  description = "Application name"
  type        = string
  default     = "project-management"
}

variable "environment" {
  description = "Environment name (dev, staging, prod)"
  type        = string
  default     = "prod"
}

variable "lambda_function_name" {
  description = "Lambda function name"
  type        = string
  default     = "project-management-api"
}

variable "lambda_memory_size" {
  description = "Lambda memory size in MB"
  type        = number
  default     = 512
}

variable "lambda_timeout" {
  description = "Lambda function timeout in seconds"
  type        = number
  default     = 30
}

variable "mongo_url" {
  description = "MongoDB Atlas connection URL"
  type        = string
  sensitive   = true
}

variable "db_name" {
  description = "Database name"
  type        = string
  default     = "project_management_db"
}

variable "secret_key" {
  description = "Secret key for JWT signing"
  type        = string
  sensitive   = true
}

variable "algorithm" {
  description = "Algorithm for JWT signing"
  type        = string
  default     = "HS256"
}

variable "access_token_expire_minutes" {
  description = "Access token expiration time in minutes"
  type        = number
  default     = 1440
}

variable "tags" {
  description = "Common tags for all resources"
  type        = map(string)
  default = {
    Project     = "ProjectManagement"
    Environment = "Production"
    ManagedBy   = "Terraform"
  }
}
