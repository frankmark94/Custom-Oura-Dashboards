variable "aws_region" {
  description = "AWS region for deployment"
  type        = string
  default     = "us-east-1"
}

variable "aws_account_id" {
  description = "AWS account ID"
  type        = string
}

variable "project_name" {
  description = "Project name for resource naming"
  type        = string
  default     = "oura-dashboard"
}

variable "environment" {
  description = "Environment name (e.g., prod, dev)"
  type        = string
  default     = "prod"
}

variable "home_ip_cidrs" {
  description = "List of home IP addresses in CIDR notation for WAF allowlist"
  type        = list(string)
}

variable "vpc_cidr" {
  description = "CIDR block for VPC"
  type        = string
  default     = "10.42.0.0/16"
}

variable "db_instance_class" {
  description = "RDS instance class"
  type        = string
  default     = "db.t4g.micro"
}

variable "db_allocated_storage" {
  description = "Allocated storage for RDS in GB"
  type        = number
  default     = 20
}

variable "db_name" {
  description = "Database name"
  type        = string
  default     = "oura"
}

variable "db_username" {
  description = "Database master username"
  type        = string
  default     = "grafana"
}

variable "db_multi_az" {
  description = "Enable multi-AZ deployment for RDS"
  type        = bool
  default     = false
}

variable "db_backup_retention" {
  description = "Backup retention period in days"
  type        = number
  default     = 7
}

variable "db_deletion_protection" {
  description = "Enable deletion protection for RDS"
  type        = bool
  default     = false
}

variable "ecs_task_cpu" {
  description = "ECS task CPU units"
  type        = string
  default     = "256"
}

variable "ecs_task_memory" {
  description = "ECS task memory in MB"
  type        = string
  default     = "512"
}

variable "grafana_version" {
  description = "Grafana Docker image version"
  type        = string
  default     = "latest"
}

variable "grafana_admin_user" {
  description = "Grafana admin username"
  type        = string
  default     = "admin"
}

variable "grafana_admin_password" {
  description = "Grafana admin password"
  type        = string
  sensitive   = true
}

variable "oura_token_ssm_path" {
  description = "SSM Parameter Store path for Oura API token"
  type        = string
  default     = "/oura/token"
}

variable "lambda_schedule_cron" {
  description = "Cron expression for Lambda ingestion schedule"
  type        = string
  default     = "cron(0 * * * ? *)"
}

variable "ip_updater_schedule" {
  description = "Schedule expression for IP updater Lambda"
  type        = string
  default     = "rate(10 minutes)"
}

variable "lambda_backfill_days" {
  description = "Number of days to backfill on first run"
  type        = number
  default     = 35
}

variable "oura_ingest_image_uri" {
  description = "Docker image URI for Oura ingestion Lambda"
  type        = string
}

variable "domain_name" {
  description = "Custom domain name for Grafana (optional)"
  type        = string
  default     = null
}

variable "route53_zone_id" {
  description = "Route53 hosted zone ID for custom domain (optional)"
  type        = string
  default     = null
}

variable "enable_detailed_monitoring" {
  description = "Enable detailed CloudWatch monitoring"
  type        = bool
  default     = true
}

variable "data_freshness_threshold_hours" {
  description = "Threshold in hours for data freshness alerts"
  type        = number
  default     = 48
}

variable "alert_email" {
  description = "Email address for CloudWatch alarms (optional)"
  type        = string
  default     = null
}

variable "tags" {
  description = "Common tags for all resources"
  type        = map(string)
  default     = {}
}
