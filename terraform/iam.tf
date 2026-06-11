# IAM Roles and Policies
# Lambda role is defined in main.tf

# Optional: S3 access policy for Lambda (if Lambda needs to access other S3 buckets)
# resource "aws_iam_role_policy" "lambda_s3_access" {
#   name = "${var.app_name}-lambda-s3-access"
#   role = aws_iam_role.lambda_role.id
#
#   policy = jsonencode({
#     Version = "2012-10-17"
#     Statement = [
#       {
#         Action = [
#           "s3:GetObject",
#           "s3:PutObject",
#           "s3:DeleteObject"
#         ]
#         Effect = "Allow"
#         Resource = "${aws_s3_bucket.frontend_bucket.arn}/*"
#       }
#     ]
#   })
# }

# Optional: VPC execution policy for Lambda (if Lambda needs to access resources in VPC)
# resource "aws_iam_role_policy_attachment" "lambda_vpc_execution" {
#   role       = aws_iam_role.lambda_role.name
#   policy_arn = "arn:aws:iam::aws:policy/service-role/AWSLambdaVPCAccessExecutionRole"
# }

# Optional: Environment variable access policy
# resource "aws_iam_role_policy" "lambda_env_access" {
#   name = "${var.app_name}-lambda-env-access"
#   role = aws_iam_role.lambda_role.id
#
#   policy = jsonencode({
#     Version = "2012-10-17"
#     Statement = [
#       {
#         Action = [
#           "ssm:GetParameter",
#           "ssm:GetParameters",
#           "ssm:GetParametersByPath"
#         ]
#         Effect = "Allow"
#         Resource = "arn:aws:ssm:${var.aws_region}:*:parameter/${var.app_name}/*"
#       },
#       {
#         Action = [
#           "secretsmanager:GetSecretValue"
#         ]
#         Effect = "Allow"
#         Resource = "arn:aws:secretsmanager:${var.aws_region}:*:secret:${var.app_name}/*"
#       }
#     ]
#   })
# }
