# This file contains API Gateway specific configurations
# Main API Gateway resource is defined in main.tf

# Optional: API Gateway domain name (if using custom domain)
# Uncomment and update if you want to use a custom domain

# resource "aws_apigatewayv2_domain_name" "api_domain" {
#   domain_name = "api.example.com"
#
#   domain_name_configuration {
#     certificate_arn = aws_acm_certificate.api_cert.arn
#     endpoint_type   = "REGIONAL"
#     security_policy = "TLS_1_2"
#   }
# }
#
# resource "aws_apigatewayv2_api_mapping" "api_mapping" {
#   api_id      = aws_apigatewayv2_api.api.id
#   domain_name = aws_apigatewayv2_domain_name.api_domain.id
#   stage       = aws_apigatewayv2_stage.api_stage.name
# }
