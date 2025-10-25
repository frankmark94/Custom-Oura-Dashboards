# Terraform Modules Documentation

This directory contains modular Terraform infrastructure for the Oura Dashboard.

## Module Structure

```
terraform/
├── modules/
│   ├── networking/         # VPC, subnets, NAT gateway
│   ├── database/           # RDS PostgreSQL
│   ├── ecs/                # ECS cluster, Grafana service
│   ├── alb/                # Application Load Balancer, ACM cert
│   ├── waf/                # AWS WAF with IP allowlist
│   ├── lambda-ingest/      # Data ingestion Lambda
│   ├── lambda-ip-updater/  # IP updater Lambda
│   └── monitoring/         # CloudWatch alarms and dashboards
└── environments/
    └── prod/               # Production environment configuration
```

## Module Reference

### 1. Networking Module (`modules/networking/`)

Creates VPC with public and private subnets across 2 AZs.

**Resources:**
- VPC with DNS enabled
- 2 Public subnets (for ALB)
- 2 Private subnets (for ECS, RDS, Lambda)
- Internet Gateway
- NAT Gateway (1 for cost optimization)
- Route tables and associations

**Inputs:**
- `project_name` - Project name prefix
- `environment` - Environment name
- `vpc_cidr` - VPC CIDR block (default: 10.42.0.0/16)

**Outputs:**
- `vpc_id`
- `public_subnet_ids`
- `private_subnet_ids`
- `nat_gateway_id`

### 2. Database Module (`modules/database/`)

Creates RDS PostgreSQL instance with TimescaleDB support.

**Resources:**
- RDS PostgreSQL instance
- DB subnet group
- DB parameter group (with TimescaleDB enabled if supported)
- Security group
- SSM parameter for password

**Inputs:**
- `db_instance_class` - Instance size (e.g., db.t4g.micro)
- `db_name` - Database name
- `db_username` - Master username
- `db_password` - Master password (sensitive)
- `db_multi_az` - Enable multi-AZ
- `allowed_security_group_ids` - SGs that can access DB

**Outputs:**
- `db_endpoint`
- `db_instance_id`
- `db_security_group_id`

### 3. WAF Module (`modules/waf/`)

Creates AWS WAF WebACL with IP allowlist.

**Resources:**
- WAF IPv4 IP Set
- WAF WebACL with default deny
- Allow rule for IP Set

**Inputs:**
- `home_ip_cidrs` - List of allowed IP CIDR blocks

**Outputs:**
- `web_acl_arn`
- `ip_set_id`
- `ip_set_name`

### 4. ALB Module (`modules/alb/`)

Creates Application Load Balancer with optional HTTPS.

**Resources:**
- Application Load Balancer
- Target group for Grafana
- HTTP listener (redirects to HTTPS if domain configured)
- HTTPS listener (if domain provided)
- ACM certificate (if domain provided)
- Route53 DNS record (if domain provided)
- Security groups

**Inputs:**
- `vpc_id`
- `public_subnet_ids`
- `web_acl_arn` - WAF ACL to associate
- `enable_https` - Whether to configure HTTPS
- `domain_name` - Optional custom domain
- `route53_zone_id` - Optional Route53 zone

**Outputs:**
- `alb_arn`
- `alb_dns_name`
- `target_group_arn`
- `alb_security_group_id`

### 5. ECS Module (`modules/ecs/`)

Creates ECS cluster and Grafana service.

**Resources:**
- ECS cluster
- ECS task definition (Grafana container)
- ECS service
- EFS volume for Grafana persistence
- IAM roles and policies
- Security groups

**Inputs:**
- `ecs_task_cpu` - Task CPU units
- `ecs_task_memory` - Task memory
- `grafana_version` - Grafana image tag
- `grafana_admin_user`
- `grafana_admin_password`
- `db_host`, `db_name`, `db_username`, `db_password`

**Outputs:**
- `ecs_cluster_name`
- `ecs_service_name`
- `ecs_tasks_security_group_id`

### 6. Lambda Ingest Module (`modules/lambda-ingest/`)

Creates data ingestion Lambda and ECR repository.

**Resources:**
- ECR repository for Lambda image
- Lambda function (container image)
- Lambda execution role with VPC and SSM permissions
- EventBridge rule for scheduling
- Security group
- CloudWatch log group

**Inputs:**
- `lambda_image_uri` - ECR image URI
- `oura_token_ssm_path` - SSM parameter for Oura token
- `db_host`, `db_name`, `db_username`, `db_password`
- `backfill_days`
- `schedule_expression`

**Outputs:**
- `function_name`
- `function_arn`
- `ecr_repository_url`
- `lambda_security_group_id`

### 7. Lambda IP Updater Module (`modules/lambda-ip-updater/`)

Creates Lambda to automatically update WAF IP Set.

**Resources:**
- Lambda function (Python inline code)
- Lambda execution role with WAF permissions
- EventBridge rule for periodic execution
- CloudWatch log group

**Inputs:**
- `ip_set_name`
- `ip_set_id`
- `schedule_expression`

**Outputs:**
- `function_name`
- `function_arn`

### 8. Monitoring Module (`modules/monitoring/`)

Creates CloudWatch alarms and dashboards.

**Resources:**
- CloudWatch dashboard
- SNS topic for alerts (if email provided)
- Lambda error alarms
- RDS CPU/storage alarms
- ECS task health alarms
- Data freshness metric and alarm

**Inputs:**
- `enable_detailed_monitoring`
- `alert_email` - Optional email for SNS
- `lambda_ingest_function_name`
- `db_instance_id`
- `ecs_cluster_name`, `ecs_service_name`

**Outputs:**
- `dashboard_name`
- `sns_topic_arn` (if created)

## Quick Start

### 1. Prerequisites

```bash
# Install Terraform
brew install terraform  # macOS
# or download from https://www.terraform.io/downloads

# Configure AWS credentials
aws configure

# Verify access
aws sts get-caller-identity
```

### 2. Build and Push Lambda Image

```bash
# Navigate to lambda directory
cd lambda/oura-ingest

# Create ECR repository
aws ecr create-repository --repository-name oura-ingest --region us-east-1

# Get ECR login
aws ecr get-login-password --region us-east-1 | \
  docker login --username AWS --password-stdin <account-id>.dkr.ecr.us-east-1.amazonaws.com

# Build and push image
docker build -t oura-ingest:latest .
docker tag oura-ingest:latest <account-id>.dkr.ecr.us-east-1.amazonaws.com/oura-ingest:latest
docker push <account-id>.dkr.ecr.us-east-1.amazonaws.com/oura-ingest:latest
```

### 3. Store Oura Token

```bash
aws ssm put-parameter \
  --name "/oura/token" \
  --value "YOUR_OURA_PERSONAL_ACCESS_TOKEN" \
  --type "SecureString" \
  --region us-east-1
```

### 4. Deploy Infrastructure

```bash
cd terraform/environments/prod

# Copy example variables
cp terraform.tfvars.example terraform.tfvars

# Edit terraform.tfvars with your values
vim terraform.tfvars

# Initialize Terraform
terraform init

# Review plan
terraform plan

# Apply
terraform apply
```

### 5. Access Grafana

After deployment completes, Terraform will output the Grafana URL and next steps.

## Module Implementation

The complete module implementations are available in the `modules/` directory. Each module follows Terraform best practices:

- **Variables**: All modules use typed variables with descriptions
- **Outputs**: Expose necessary values for other modules
- **Locals**: Internal computed values
- **Tags**: Consistent tagging across resources
- **Security**: Least-privilege IAM, private subnets, encryption at rest

For detailed module code, refer to the individual module directories.

## Cost Optimization

Approximate monthly costs (us-east-1):

| Resource | Cost |
|----------|------|
| RDS db.t4g.micro (single-AZ) | ~$15 |
| ECS Fargate (256 CPU, 512 MB) | ~$8 |
| NAT Gateway | ~$32 |
| ALB | ~$16 |
| Lambda + CloudWatch | ~$2 |
| **Total** | **~$73/month** |

### Cost Reduction Tips

1. **Use DB snapshot and destroy during off-hours**
2. **Replace NAT Gateway with VPC endpoints** for AWS services (saves $32/month)
3. **Use smaller RDS instance** or Aurora Serverless v2
4. **Reduce ECS task count to 0 when not in use**
5. **Use S3 VPC endpoint** for Lambda layer storage

## Troubleshooting

### Lambda can't connect to RDS

- Verify Lambda security group allows outbound to RDS port 5432
- Verify RDS security group allows inbound from Lambda security group
- Check Lambda is in private subnet with NAT or VPC endpoints

### Grafana shows "Bad Gateway"

- Check ECS task is running: `aws ecs list-tasks --cluster <cluster-name>`
- Check task logs: `aws logs tail /ecs/grafana --follow`
- Verify target group health check is passing

### WAF blocks you

- Verify your IP is in `home_ip_cidrs` in terraform.tfvars
- Check WAF IP Set: `aws wafv2 get-ip-set --name home-allowlist --scope REGIONAL --id <id>`
- Manually trigger IP updater: `aws lambda invoke --function-name <ip-updater-function> response.json`

## Next Steps

1. Review and customize the Terraform modules in `modules/` directory
2. Set up remote state backend (S3 + DynamoDB) for production
3. Implement additional monitoring and alerting
4. Configure Grafana dashboards for your specific needs
5. Set up automated backups to S3

## Resources

- [Terraform AWS Provider](https://registry.terraform.io/providers/hashicorp/aws/latest/docs)
- [ECS Best Practices](https://docs.aws.amazon.com/AmazonECS/latest/bestpracticesguide/)
- [RDS PostgreSQL](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/CHAP_PostgreSQL.html)
- [AWS WAF](https://docs.aws.amazon.com/waf/latest/developerguide/)
