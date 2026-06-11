# S3 and CloudFront are defined in main.tf
# This file contains additional configuration for S3 and CloudFront

# Optional: Add a custom domain for CloudFront
# Uncomment and update for production deployments

# variable "cloudfront_custom_domain" {
#   description = "Custom domain for CloudFront"
#   type        = string
#   default     = null
# }
#
# resource "aws_acm_certificate" "cloudfront_cert" {
#   count             = var.cloudfront_custom_domain != null ? 1 : 0
#   domain_name       = var.cloudfront_custom_domain
#   validation_method = "DNS"
#
#   tags = var.tags
# }
#
# resource "aws_cloudfront_distribution" "frontend_with_custom_domain" {
#   count   = var.cloudfront_custom_domain != null ? 1 : 0
#   enabled = true
#
#   origin {
#     domain_name            = aws_s3_bucket.frontend_bucket.bucket_regional_domain_name
#     origin_id              = "S3Origin"
#     origin_access_identity = aws_cloudfront_origin_access_identity.oai.cloudfront_access_identity_path
#   }
#
#   default_cache_behavior {
#     allowed_methods  = ["GET", "HEAD"]
#     cached_methods   = ["GET", "HEAD"]
#     target_origin_id = "S3Origin"
#
#     forwarded_values {
#       query_string = false
#       cookies {
#         forward = "none"
#       }
#     }
#
#     viewer_protocol_policy = "redirect-to-https"
#     min_ttl                = 0
#     default_ttl            = 3600
#     max_ttl                = 86400
#   }
#
#   restrictions {
#     geo_restriction {
#       restriction_type = "none"
#     }
#   }
#
#   viewer_certificate {
#     acm_certificate_arn      = aws_acm_certificate.cloudfront_cert[0].arn
#     ssl_support_method       = "sni-only"
#     minimum_protocol_version = "TLSv1.2_2021"
#   }
#
#   tags = var.tags
# }
