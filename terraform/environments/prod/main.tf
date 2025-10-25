terraform {
  required_version = ">= 1.5"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
    random = {
      source  = "hashicorp/random"
      version = "~> 3.5"
    }
  }

  # Uncomment for remote state (recommended for production)
  # backend "s3" {
  #   bucket         = "your-terraform-state-bucket"
  #   key            = "oura-dashboard/prod/terraform.tfstate"
  #   region         = "us-east-1"
  #   encrypt        = true
  #   dynamodb_table = "terraform-state-lock"
  # }
}

provider "aws" {
  region = var.aws_region

  default_tags {
    tags = var.tags
  }
}

# =============================================================================
# Random password for RDS if not provided
# =============================================================================

resource "random_password" "db_password" {
  length  = 32
  special = true
}

# =============================================================================
# Networking Module
# =============================================================================

module "networking" {
  source = "../../modules/networking"

  project_name = var.project_name
  environment  = var.environment
  vpc_cidr     = var.vpc_cidr
}

# =============================================================================
# Database Module
# =============================================================================

module "database" {
  source = "../../modules/database"

  project_name           = var.project_name
  environment            = var.environment
  vpc_id                 = module.networking.vpc_id
  private_subnet_ids     = module.networking.private_subnet_ids
  db_instance_class      = var.db_instance_class
  db_allocated_storage   = var.db_allocated_storage
  db_name                = var.db_name
  db_username            = var.db_username
  db_password            = random_password.db_password.result
  db_multi_az            = var.db_multi_az
  db_backup_retention    = var.db_backup_retention
  db_deletion_protection = var.db_deletion_protection
  allowed_security_group_ids = [module.ecs.ecs_tasks_security_group_id, module.lambda_ingest.lambda_security_group_id]
}

# =============================================================================
# WAF Module
# =============================================================================

module "waf" {
  source = "../../modules/waf"

  project_name  = var.project_name
  environment   = var.environment
  home_ip_cidrs = var.home_ip_cidrs
}

# =============================================================================
# ALB Module
# =============================================================================

module "alb" {
  source = "../../modules/alb"

  project_name       = var.project_name
  environment        = var.environment
  vpc_id             = module.networking.vpc_id
  public_subnet_ids  = module.networking.public_subnet_ids
  web_acl_arn        = module.waf.web_acl_arn
  enable_https       = var.domain_name != null && var.domain_name != ""
  domain_name        = var.domain_name
  route53_zone_id    = var.route53_zone_id
}

# =============================================================================
# ECS / Grafana Module
# =============================================================================

module "ecs" {
  source = "../../modules/ecs"

  project_name            = var.project_name
  environment             = var.environment
  vpc_id                  = module.networking.vpc_id
  private_subnet_ids      = module.networking.private_subnet_ids
  alb_target_group_arn    = module.alb.target_group_arn
  alb_security_group_id   = module.alb.alb_security_group_id
  ecs_task_cpu            = var.ecs_task_cpu
  ecs_task_memory         = var.ecs_task_memory
  grafana_version         = var.grafana_version
  grafana_admin_user      = var.grafana_admin_user
  grafana_admin_password  = var.grafana_admin_password
  db_host                 = module.database.db_endpoint
  db_name                 = var.db_name
  db_username             = var.db_username
  db_password             = random_password.db_password.result
  domain_name             = var.domain_name != null && var.domain_name != "" ? var.domain_name : module.alb.alb_dns_name
}

# =============================================================================
# Lambda Ingestion Module
# =============================================================================

module "lambda_ingest" {
  source = "../../modules/lambda-ingest"

  project_name          = var.project_name
  environment           = var.environment
  vpc_id                = module.networking.vpc_id
  private_subnet_ids    = module.networking.private_subnet_ids
  db_security_group_id  = module.database.db_security_group_id
  oura_token_ssm_path   = var.oura_token_ssm_path
  db_host               = module.database.db_endpoint
  db_name               = var.db_name
  db_username           = var.db_username
  db_password           = random_password.db_password.result
  backfill_days         = var.lambda_backfill_days
  schedule_expression   = var.lambda_schedule_cron
  lambda_image_uri      = var.oura_ingest_image_uri
}

# =============================================================================
# Lambda IP Updater Module
# =============================================================================

module "lambda_ip_updater" {
  source = "../../modules/lambda-ip-updater"

  project_name        = var.project_name
  environment         = var.environment
  ip_set_name         = module.waf.ip_set_name
  ip_set_id           = module.waf.ip_set_id
  schedule_expression = var.ip_updater_schedule
}

# =============================================================================
# Monitoring Module
# =============================================================================

module "monitoring" {
  source = "../../modules/monitoring"

  project_name                    = var.project_name
  environment                     = var.environment
  enable_detailed_monitoring      = var.enable_detailed_monitoring
  data_freshness_threshold_hours  = var.data_freshness_threshold_hours
  alert_email                     = var.alert_email
  lambda_ingest_function_name     = module.lambda_ingest.function_name
  lambda_ip_updater_function_name = module.lambda_ip_updater.function_name
  db_instance_id                  = module.database.db_instance_id
  ecs_cluster_name                = module.ecs.ecs_cluster_name
  ecs_service_name                = module.ecs.ecs_service_name
  alb_arn_suffix                  = module.alb.alb_arn_suffix
  target_group_arn_suffix         = module.alb.target_group_arn_suffix
}
