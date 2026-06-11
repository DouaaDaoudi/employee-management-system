output "api_gateway_url" {
  description = "API Gateway endpoint URL"
  value       = aws_apigatewayv2_stage.api_stage.invoke_url
}

output "api_gateway_invoke_url" {
  description = "Full API Gateway invoke URL"
  value       = aws_apigatewayv2_api.api.api_endpoint
}

output "cloudfront_domain_name" {
  description = "CloudFront distribution domain name"
  value       = aws_cloudfront_distribution.frontend_distribution.domain_name
}

output "cloudfront_url" {
  description = "CloudFront distribution URL"
  value       = "https://${aws_cloudfront_distribution.frontend_distribution.domain_name}"
}

output "s3_bucket_name" {
  description = "S3 bucket name for frontend"
  value       = aws_s3_bucket.frontend_bucket.id
}

output "lambda_function_name" {
  description = "Lambda function name"
  value       = aws_lambda_function.backend.function_name
}

output "lambda_function_arn" {
  description = "Lambda function ARN"
  value       = aws_lambda_function.backend.arn
}

output "deployment_instructions" {
  description = "Deployment instructions"
  value       = <<-EOT
    Backend API URL: ${aws_apigatewayv2_stage.api_stage.invoke_url}
    Frontend URL: https://${aws_cloudfront_distribution.frontend_distribution.domain_name}
    
    To seed demo data:
    1. Open: ${aws_apigatewayv2_stage.api_stage.invoke_url}/docs
    2. Click "Try it out" on POST /seed-demo
    3. Click "Execute"
    
    Frontend deployment:
    1. Update VITE_API_URL in frontend/.env.production
    2. Run: npm run build
    3. Upload dist/ to S3: aws s3 sync dist/ s3://${aws_s3_bucket.frontend_bucket.id} --delete
    4. CloudFront cache invalidation: aws cloudfront create-invalidation --distribution-id ${aws_cloudfront_distribution.frontend_distribution.id} --paths "/*"
    5. Access frontend at: https://${aws_cloudfront_distribution.frontend_distribution.domain_name}
  EOT
}
