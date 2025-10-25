#!/usr/bin/env bash
#
# Oura Dashboard Deployment Script
# ==================================
# Automated deployment to AWS
#

set -euo pipefail

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Configuration
AWS_REGION="${AWS_REGION:-us-east-1}"
ECR_REPO_NAME="oura-ingest"
TERRAFORM_DIR="./terraform/environments/prod"

# Functions
log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

check_prerequisites() {
    log_info "Checking prerequisites..."

    # Check AWS CLI
    if ! command -v aws &> /dev/null; then
        log_error "AWS CLI not found. Install from: https://aws.amazon.com/cli/"
        exit 1
    fi

    # Check Docker
    if ! command -v docker &> /dev/null; then
        log_error "Docker not found. Install from: https://www.docker.com/get-started"
        exit 1
    fi

    # Check Terraform
    if ! command -v terraform &> /dev/null; then
        log_error "Terraform not found. Install from: https://www.terraform.io/downloads"
        exit 1
    fi

    # Check AWS credentials
    if ! aws sts get-caller-identity &> /dev/null; then
        log_error "AWS credentials not configured. Run 'aws configure'"
        exit 1
    fi

    log_info "All prerequisites met ✓"
}

get_aws_account_id() {
    aws sts get-caller-identity --query Account --output text
}

create_ecr_repository() {
    local account_id=$1
    local repo_url="${account_id}.dkr.ecr.${AWS_REGION}.amazonaws.com/${ECR_REPO_NAME}"

    log_info "Checking ECR repository..."

    if aws ecr describe-repositories --repository-names "${ECR_REPO_NAME}" --region "${AWS_REGION}" &> /dev/null; then
        log_info "ECR repository already exists"
    else
        log_info "Creating ECR repository: ${ECR_REPO_NAME}"
        aws ecr create-repository \
            --repository-name "${ECR_REPO_NAME}" \
            --region "${AWS_REGION}" \
            --image-scanning-configuration scanOnPush=true \
            --encryption-configuration encryptionType=AES256 > /dev/null
        log_info "ECR repository created"
    fi

    echo "${repo_url}"
}

build_and_push_lambda_image() {
    local repo_url=$1
    local lambda_dir="./lambda/oura-ingest"

    log_info "Building Lambda Docker image..."

    cd "${lambda_dir}"

    # Build image
    docker build -t "${ECR_REPO_NAME}:latest" -f Dockerfile .

    # Tag for ECR
    docker tag "${ECR_REPO_NAME}:latest" "${repo_url}:latest"

    log_info "Logging into ECR..."
    aws ecr get-login-password --region "${AWS_REGION}" | \
        docker login --username AWS --password-stdin "$(echo ${repo_url} | cut -d'/' -f1)"

    log_info "Pushing image to ECR..."
    docker push "${repo_url}:latest"

    cd - > /dev/null
    log_info "Lambda image pushed successfully ✓"
}

setup_ssm_parameter() {
    local param_name="/oura/token"

    log_info "Checking Oura token in SSM Parameter Store..."

    if aws ssm get-parameter --name "${param_name}" --region "${AWS_REGION}" &> /dev/null; then
        log_info "Oura token already exists in SSM"
    else
        log_warn "Oura token not found in SSM"
        read -p "Enter your Oura Personal Access Token: " -s oura_token
        echo

        if [ -z "${oura_token}" ]; then
            log_error "Token cannot be empty"
            exit 1
        fi

        log_info "Storing token in SSM Parameter Store..."
        aws ssm put-parameter \
            --name "${param_name}" \
            --value "${oura_token}" \
            --type "SecureString" \
            --region "${AWS_REGION}" \
            --overwrite > /dev/null

        log_info "Token stored successfully ✓"
    fi
}

setup_terraform_vars() {
    local account_id=$1
    local repo_url=$2

    log_info "Setting up Terraform variables..."

    cd "${TERRAFORM_DIR}"

    if [ ! -f "terraform.tfvars" ]; then
        if [ -f "terraform.tfvars.example" ]; then
            cp terraform.tfvars.example terraform.tfvars
            log_info "Created terraform.tfvars from example"
        else
            log_error "terraform.tfvars.example not found"
            exit 1
        fi
    fi

    # Update account ID and image URI
    if [[ "$OSTYPE" == "darwin"* ]]; then
        # macOS
        sed -i '' "s/aws_account_id = \".*\"/aws_account_id = \"${account_id}\"/" terraform.tfvars
        sed -i '' "s|oura_ingest_image_uri = \".*\"|oura_ingest_image_uri = \"${repo_url}:latest\"|" terraform.tfvars
    else
        # Linux
        sed -i "s/aws_account_id = \".*\"/aws_account_id = \"${account_id}\"/" terraform.tfvars
        sed -i "s|oura_ingest_image_uri = \".*\"|oura_ingest_image_uri = \"${repo_url}:latest\"|" terraform.tfvars
    fi

    # Get current IP and update home_ip_cidrs
    local current_ip
    current_ip=$(curl -s https://checkip.amazonaws.com)
    log_info "Your current public IP: ${current_ip}"

    if [[ "$OSTYPE" == "darwin"* ]]; then
        sed -i '' "s|home_ip_cidrs = \[\".*\"\]|home_ip_cidrs = [\"${current_ip}/32\"]|" terraform.tfvars
    else
        sed -i "s|home_ip_cidrs = \[\".*\"\]|home_ip_cidrs = [\"${current_ip}/32\"]|" terraform.tfvars
    fi

    log_info "Terraform variables configured ✓"
    log_warn "Please review and update terraform.tfvars with your specific settings"
    log_warn "Especially: grafana_admin_password, aws_region, etc."

    read -p "Press Enter to continue or Ctrl+C to exit and edit terraform.tfvars..."

    cd - > /dev/null
}

deploy_infrastructure() {
    log_info "Deploying infrastructure with Terraform..."

    cd "${TERRAFORM_DIR}"

    # Initialize Terraform
    log_info "Running terraform init..."
    terraform init

    # Plan
    log_info "Running terraform plan..."
    terraform plan -out=plan.out

    read -p "Review the plan above. Proceed with deployment? (yes/no): " confirm
    if [ "${confirm}" != "yes" ]; then
        log_warn "Deployment cancelled"
        exit 0
    fi

    # Apply
    log_info "Running terraform apply..."
    terraform apply plan.out

    # Clean up plan file
    rm -f plan.out

    log_info "Infrastructure deployed successfully ✓"

    cd - > /dev/null
}

show_outputs() {
    log_info "Deployment complete! Here are your next steps:"
    echo ""

    cd "${TERRAFORM_DIR}"
    terraform output next_steps
    cd - > /dev/null
}

# Main execution
main() {
    echo "========================================"
    echo "  Oura Dashboard AWS Deployment"
    echo "========================================"
    echo ""

    check_prerequisites

    local account_id
    account_id=$(get_aws_account_id)
    log_info "AWS Account ID: ${account_id}"
    log_info "AWS Region: ${AWS_REGION}"
    echo ""

    # Step 1: Create ECR repository
    local repo_url
    repo_url=$(create_ecr_repository "${account_id}")
    log_info "ECR Repository URL: ${repo_url}"
    echo ""

    # Step 2: Build and push Lambda image
    build_and_push_lambda_image "${repo_url}"
    echo ""

    # Step 3: Setup Oura token in SSM
    setup_ssm_parameter
    echo ""

    # Step 4: Configure Terraform variables
    setup_terraform_vars "${account_id}" "${repo_url}"
    echo ""

    # Step 5: Deploy infrastructure
    deploy_infrastructure
    echo ""

    # Step 6: Show outputs and next steps
    show_outputs
}

# Run main function
main "$@"
