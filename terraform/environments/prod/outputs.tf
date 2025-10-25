output "grafana_url" {
  description = "URL to access Grafana dashboard"
  value       = var.domain_name != null && var.domain_name != "" ? "https://${var.domain_name}" : "http://${module.alb.alb_dns_name}"
}

output "alb_dns_name" {
  description = "ALB DNS name"
  value       = module.alb.alb_dns_name
}

output "db_endpoint" {
  description = "RDS endpoint"
  value       = module.database.db_endpoint
  sensitive   = true
}

output "db_password_ssm_parameter" {
  description = "SSM parameter name containing DB password"
  value       = "/oura-dashboard/${var.environment}/db/password"
}

output "vpc_id" {
  description = "VPC ID"
  value       = module.networking.vpc_id
}

output "waf_ip_set_id" {
  description = "WAF IP Set ID for manual updates if needed"
  value       = module.waf.ip_set_id
}

output "oura_token_ssm_path" {
  description = "SSM parameter path for Oura token (you need to set this manually)"
  value       = var.oura_token_ssm_path
}

output "lambda_ingest_function_name" {
  description = "Name of the data ingestion Lambda function"
  value       = module.lambda_ingest.function_name
}

output "lambda_ip_updater_function_name" {
  description = "Name of the IP updater Lambda function"
  value       = module.lambda_ip_updater.function_name
}

output "ecr_repository_url" {
  description = "ECR repository URL for Lambda container images"
  value       = module.lambda_ingest.ecr_repository_url
}

output "next_steps" {
  description = "Next steps after deployment"
  value       = <<-EOT

  =============================================================================
  Oura Dashboard Deployment Complete!
  =============================================================================

  1. Access Grafana:
     URL: ${var.domain_name != null && var.domain_name != "" ? "https://${var.domain_name}" : "http://${module.alb.alb_dns_name}"}
     Username: ${var.grafana_admin_user}
     Password: (the one you set in terraform.tfvars)

  2. Set your Oura API token in SSM Parameter Store:
     aws ssm put-parameter \
       --name "${var.oura_token_ssm_path}" \
       --value "YOUR_OURA_TOKEN" \
       --type "SecureString" \
       --overwrite

  3. Trigger the first ingestion manually:
     aws lambda invoke \
       --function-name ${module.lambda_ingest.function_name} \
       --region ${var.aws_region} \
       response.json

  4. Monitor the ingestion:
     aws logs tail /aws/lambda/${module.lambda_ingest.function_name} --follow

  5. Your IP is automatically managed by the IP updater Lambda.
     Current allowlist: ${jsonencode(var.home_ip_cidrs)}

  6. Database connection details (stored in SSM):
     Host: ${module.database.db_endpoint}
     Database: ${var.db_name}
     Username: ${var.db_username}
     Password: Stored in SSM at ${"/oura-dashboard/${var.environment}/db/password"}

  =============================================================================
  EOT
}
