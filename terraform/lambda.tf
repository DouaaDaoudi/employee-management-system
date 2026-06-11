data "archive_file" "lambda_zip" {
  type        = "zip"
  source_dir  = "${path.root}/../backend"
  output_path = "${path.root}/lambda_package.zip"
  excludes    = ["${path.root}/../backend/.env", "${path.root}/../backend/.venv", "${path.root}/../backend/__pycache__"]
}

resource "aws_lambda_function" "backend" {
  filename         = data.archive_file.lambda_zip.output_path
  function_name    = var.lambda_function_name
  role             = aws_iam_role.lambda_role.arn
  handler          = "app.main.handler"
  source_code_hash = data.archive_file.lambda_zip.output_base64sha256
  runtime          = "python3.12"
  memory_size      = var.lambda_memory_size
  timeout          = var.lambda_timeout
  architectures    = ["x86_64"]

  environment {
    variables = {
      MONGO_URL                   = var.mongo_url
      DB_NAME                     = var.db_name
      SECRET_KEY                  = var.secret_key
      ALGORITHM                   = var.algorithm
      ACCESS_TOKEN_EXPIRE_MINUTES = var.access_token_expire_minutes
      FRONTEND_URL                = "https://${aws_cloudfront_distribution.frontend_distribution.domain_name}"
    }
  }

  depends_on = [
    aws_iam_role_policy_attachment.lambda_basic_execution
  ]

  tags = var.tags
}

# Optional: CloudWatch Log Group for Lambda
resource "aws_cloudwatch_log_group" "lambda_logs" {
  name              = "/aws/lambda/${aws_lambda_function.backend.function_name}"
  retention_in_days = 14

  tags = var.tags
}
