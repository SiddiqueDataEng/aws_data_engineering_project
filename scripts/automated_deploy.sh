#!/bin/bash

# AWS Data Engineering Pipeline - Automated Deployment Script
# This script automates the complete deployment of the data engineering pipeline

set -e  # Exit on any error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
PROJECT_NAME="data-engineering"
ENVIRONMENT="${ENVIRONMENT:-dev}"
AWS_REGION="${AWS_REGION:-us-east-1}"
STACK_NAME="${PROJECT_NAME}-${ENVIRONMENT}"
DEPLOYMENT_TIMEOUT=1800  # 30 minutes

# Logging function
log() {
    echo -e "${BLUE}[$(date +'%Y-%m-%d %H:%M:%S')]${NC} $1"
}

error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

# Check prerequisites
check_prerequisites() {
    log "Checking prerequisites..."
    
    # Check AWS CLI
    if ! command -v aws &> /dev/null; then
        error "AWS CLI is not installed. Please install it first."
        exit 1
    fi
    
    # Check Python
    if ! command -v python3 &> /dev/null; then
        error "Python 3 is not installed. Please install it first."
        exit 1
    fi
    
    # Check required Python packages
    python3 -c "import boto3, yaml, structlog" 2>/dev/null || {
        error "Required Python packages are missing. Please install them: pip install boto3 pyyaml structlog"
        exit 1
    }
    
    # Check AWS credentials
    if ! aws sts get-caller-identity &> /dev/null; then
        error "AWS credentials are not configured. Please run 'aws configure' first."
        exit 1
    fi
    
    success "Prerequisites check passed"
}

# Validate parameters
validate_parameters() {
    log "Validating parameters..."
    
    if [[ ! "$ENVIRONMENT" =~ ^(dev|staging|prod)$ ]]; then
        error "Invalid environment: $ENVIRONMENT. Must be dev, staging, or prod."
        exit 1
    fi
    
    if [[ ! "$AWS_REGION" =~ ^[a-z0-9-]+$ ]]; then
        error "Invalid AWS region: $AWS_REGION"
        exit 1
    fi
    
    success "Parameter validation passed"
}

# Create S3 bucket for CloudFormation artifacts
create_deployment_bucket() {
    log "Creating S3 bucket for CloudFormation artifacts..."
    
    BUCKET_NAME="${PROJECT_NAME}-deployment-${ENVIRONMENT}-$(date +%Y%m%d%H%M%S)"
    
    if aws s3api head-bucket --bucket "$BUCKET_NAME" 2>/dev/null; then
        warning "Bucket $BUCKET_NAME already exists"
    else
        aws s3api create-bucket \
            --bucket "$BUCKET_NAME" \
            --region "$AWS_REGION" \
            --create-bucket-configuration LocationConstraint="$AWS_REGION"
        
        # Enable versioning
        aws s3api put-bucket-versioning \
            --bucket "$BUCKET_NAME" \
            --versioning-configuration Status=Enabled
        
        # Enable encryption
        aws s3api put-bucket-encryption \
            --bucket "$BUCKET_NAME" \
            --server-side-encryption-configuration '{
                "Rules": [
                    {
                        "ApplyServerSideEncryptionByDefault": {
                            "SSEAlgorithm": "AES256"
                        }
                    }
                ]
            }'
        
        success "Created deployment bucket: $BUCKET_NAME"
    fi
    
    echo "$BUCKET_NAME"
}

# Package CloudFormation template
package_template() {
    local bucket_name="$1"
    log "Packaging CloudFormation template..."
    
    TEMPLATE_FILE="infrastructure/cloudformation/template.yaml"
    PACKAGED_TEMPLATE="infrastructure/cloudformation/packaged-template.yaml"
    
    aws cloudformation package \
        --template-file "$TEMPLATE_FILE" \
        --s3-bucket "$bucket_name" \
        --output-template-file "$PACKAGED_TEMPLATE" \
        --region "$AWS_REGION"
    
    success "Template packaged successfully"
}

# Deploy CloudFormation stack
deploy_stack() {
    local bucket_name="$1"
    log "Deploying CloudFormation stack: $STACK_NAME"
    
    # Check if stack exists
    if aws cloudformation describe-stacks --stack-name "$STACK_NAME" &>/dev/null; then
        log "Stack $STACK_NAME exists, updating..."
        aws cloudformation update-stack \
            --stack-name "$STACK_NAME" \
            --template-body file://infrastructure/cloudformation/packaged-template.yaml \
            --parameters \
                ParameterKey=ProjectName,ParameterValue="$PROJECT_NAME" \
                ParameterKey=Environment,ParameterValue="$ENVIRONMENT" \
                ParameterKey=DataVolume,ParameterValue="medium" \
                ParameterKey=EnableMonitoring,ParameterValue="true" \
                ParameterKey=EnableEncryption,ParameterValue="true" \
            --capabilities CAPABILITY_NAMED_IAM \
            --region "$AWS_REGION" \
            --timeout-in-minutes 30
        
        # Wait for update to complete
        aws cloudformation wait stack-update-complete \
            --stack-name "$STACK_NAME" \
            --region "$AWS_REGION"
    else
        log "Stack $STACK_NAME does not exist, creating..."
        aws cloudformation create-stack \
            --stack-name "$STACK_NAME" \
            --template-body file://infrastructure/cloudformation/packaged-template.yaml \
            --parameters \
                ParameterKey=ProjectName,ParameterValue="$PROJECT_NAME" \
                ParameterKey=Environment,ParameterValue="$ENVIRONMENT" \
                ParameterKey=DataVolume,ParameterValue="medium" \
                ParameterKey=EnableMonitoring,ParameterValue="true" \
                ParameterKey=EnableEncryption,ParameterValue="true" \
            --capabilities CAPABILITY_NAMED_IAM \
            --region "$AWS_REGION" \
            --timeout-in-minutes 30
        
        # Wait for creation to complete
        aws cloudformation wait stack-create-complete \
            --stack-name "$STACK_NAME" \
            --region "$AWS_REGION"
    fi
    
    success "CloudFormation stack deployed successfully"
}

# Get stack outputs
get_stack_outputs() {
    log "Getting stack outputs..."
    
    aws cloudformation describe-stacks \
        --stack-name "$STACK_NAME" \
        --region "$AWS_REGION" \
        --query 'Stacks[0].Outputs' \
        --output json > stack-outputs.json
    
    success "Stack outputs saved to stack-outputs.json"
}

# Deploy Lambda functions
deploy_lambda_functions() {
    log "Deploying Lambda functions..."
    
    # Get Lambda function name from stack outputs
    LAMBDA_FUNCTION_NAME=$(aws cloudformation describe-stacks \
        --stack-name "$STACK_NAME" \
        --region "$AWS_REGION" \
        --query 'Stacks[0].Outputs[?OutputKey==`LambdaFunctionName`].OutputValue' \
        --output text)
    
    if [ -z "$LAMBDA_FUNCTION_NAME" ]; then
        error "Could not get Lambda function name from stack outputs"
        return 1
    fi
    
    # Deploy each Lambda function
    for function_dir in lambda_functions/*/; do
        if [ -d "$function_dir" ]; then
            function_name=$(basename "$function_dir")
            log "Deploying Lambda function: $function_name"
            
            # Install dependencies
            if [ -f "$function_dir/requirements.txt" ]; then
                pip3 install -r "$function_dir/requirements.txt" -t "$function_dir"
            fi
            
            # Create deployment package
            cd "$function_dir"
            zip -r "${function_name}.zip" . -x "*.pyc" "__pycache__/*"
            cd - > /dev/null
            
            # Update Lambda function code
            aws lambda update-function-code \
                --function-name "$LAMBDA_FUNCTION_NAME" \
                --zip-file "fileb://$function_dir/${function_name}.zip" \
                --region "$AWS_REGION"
            
            success "Deployed Lambda function: $function_name"
        fi
    done
}

# Deploy Glue jobs
deploy_glue_jobs() {
    log "Deploying Glue jobs..."
    
    # Get S3 bucket names from stack outputs
    ANALYTICS_BUCKET=$(aws cloudformation describe-stacks \
        --stack-name "$STACK_NAME" \
        --region "$AWS_REGION" \
        --query 'Stacks[0].Outputs[?OutputKey==`AnalyticsDataBucketName`].OutputValue' \
        --output text)
    
    if [ -z "$ANALYTICS_BUCKET" ]; then
        error "Could not get analytics bucket name from stack outputs"
        return 1
    fi
    
    # Upload Glue scripts to S3
    for script_file in glue_jobs/**/*.py; do
        if [ -f "$script_file" ]; then
            script_name=$(basename "$script_file")
            s3_key="glue-scripts/$script_name"
            
            log "Uploading Glue script: $script_name"
            
            aws s3 cp "$script_file" "s3://$ANALYTICS_BUCKET/$s3_key" \
                --region "$AWS_REGION"
            
            success "Uploaded Glue script: $script_name"
        fi
    done
}

# Deploy monitoring dashboards
deploy_monitoring() {
    log "Deploying monitoring dashboards..."
    
    # Get dashboard configuration
    DASHBOARD_FILE="monitoring/cloudwatch_dashboards/pipeline_dashboard.json"
    
    if [ -f "$DASHBOARD_FILE" ]; then
        # Replace placeholders in dashboard configuration
        sed "s/data-engineering/${PROJECT_NAME}/g" "$DASHBOARD_FILE" > temp_dashboard.json
        
        # Create CloudWatch dashboard
        aws cloudwatch put-dashboard \
            --dashboard-name "${PROJECT_NAME}-pipeline-dashboard" \
            --dashboard-body file://temp_dashboard.json \
            --region "$AWS_REGION"
        
        rm temp_dashboard.json
        
        success "Deployed CloudWatch dashboard"
    fi
}

# Generate test data
generate_test_data() {
    log "Generating test data..."
    
    # Run data generation script
    python3 scripts/start_pipeline.py \
        --skip-ingestion \
        --skip-processing \
        --skip-monitoring \
        --volume small \
        --formats csv json parquet
    
    success "Test data generated successfully"
}

# Run deployment tests
run_deployment_tests() {
    log "Running deployment tests..."
    
    # Test 1: Verify S3 buckets exist
    BUCKETS=("raw-zone" "processed-zone" "analytics-zone")
    for bucket_suffix in "${BUCKETS[@]}"; do
        bucket_name="${PROJECT_NAME}-${bucket_suffix}-$(aws sts get-caller-identity --query Account --output text)"
        if aws s3api head-bucket --bucket "$bucket_name" &>/dev/null; then
            success "S3 bucket $bucket_name exists"
        else
            error "S3 bucket $bucket_name does not exist"
        fi
    done
    
    # Test 2: Verify Lambda function exists
    LAMBDA_FUNCTION_NAME=$(aws cloudformation describe-stacks \
        --stack-name "$STACK_NAME" \
        --region "$AWS_REGION" \
        --query 'Stacks[0].Outputs[?OutputKey==`LambdaFunctionName`].OutputValue' \
        --output text)
    
    if aws lambda get-function --function-name "$LAMBDA_FUNCTION_NAME" &>/dev/null; then
        success "Lambda function $LAMBDA_FUNCTION_NAME exists"
    else
        error "Lambda function $LAMBDA_FUNCTION_NAME does not exist"
    fi
    
    # Test 3: Verify Kinesis stream exists
    KINESIS_STREAM_NAME=$(aws cloudformation describe-stacks \
        --stack-name "$STACK_NAME" \
        --region "$AWS_REGION" \
        --query 'Stacks[0].Outputs[?OutputKey==`DataStreamName`].OutputValue' \
        --output text)
    
    if aws kinesis describe-stream --stream-name "$KINESIS_STREAM_NAME" &>/dev/null; then
        success "Kinesis stream $KINESIS_STREAM_NAME exists"
    else
        error "Kinesis stream $KINESIS_STREAM_NAME does not exist"
    fi
    
    # Test 4: Test Lambda function invocation
    log "Testing Lambda function invocation..."
    aws lambda invoke \
        --function-name "$LAMBDA_FUNCTION_NAME" \
        --payload '{"test": true}' \
        response.json \
        --region "$AWS_REGION"
    
    if [ $? -eq 0 ]; then
        success "Lambda function invocation test passed"
    else
        error "Lambda function invocation test failed"
    fi
    
    rm -f response.json
    
    success "Deployment tests completed"
}

# Create deployment summary
create_deployment_summary() {
    log "Creating deployment summary..."
    
    SUMMARY_FILE="deployment-summary-$(date +%Y%m%d-%H%M%S).json"
    
    cat > "$SUMMARY_FILE" << EOF
{
    "deployment_info": {
        "project_name": "$PROJECT_NAME",
        "environment": "$ENVIRONMENT",
        "aws_region": "$AWS_REGION",
        "stack_name": "$STACK_NAME",
        "deployment_time": "$(date -u +%Y-%m-%dT%H:%M:%SZ)",
        "deployment_duration": "$SECONDS seconds"
    },
    "stack_outputs": $(cat stack-outputs.json),
    "resources_created": [
        "S3 Buckets (Raw, Processed, Analytics)",
        "Lambda Functions",
        "Glue Jobs and Database",
        "Kinesis Stream",
        "DynamoDB Table",
        "CloudWatch Dashboards and Alarms",
        "SNS Topics",
        "API Gateway",
        "Step Functions State Machine"
    ],
    "next_steps": [
        "Generate test data: python3 scripts/start_pipeline.py",
        "Monitor pipeline: Check CloudWatch dashboards",
        "Run analytics: Use Athena queries in analytics/athena_queries/",
        "Scale resources: Modify CloudFormation template as needed"
    ]
}
EOF
    
    success "Deployment summary saved to $SUMMARY_FILE"
}

# Main deployment function
main() {
    log "Starting automated deployment of AWS Data Engineering Pipeline"
    log "Project: $PROJECT_NAME"
    log "Environment: $ENVIRONMENT"
    log "AWS Region: $AWS_REGION"
    log "Stack Name: $STACK_NAME"
    
    # Record start time
    START_TIME=$SECONDS
    
    # Run deployment steps
    check_prerequisites
    validate_parameters
    
    DEPLOYMENT_BUCKET=$(create_deployment_bucket)
    package_template "$DEPLOYMENT_BUCKET"
    deploy_stack "$DEPLOYMENT_BUCKET"
    get_stack_outputs
    deploy_lambda_functions
    deploy_glue_jobs
    deploy_monitoring
    generate_test_data
    run_deployment_tests
    create_deployment_summary
    
    # Calculate deployment time
    DEPLOYMENT_TIME=$((SECONDS - START_TIME))
    
    success "Deployment completed successfully in ${DEPLOYMENT_TIME} seconds!"
    log "Pipeline is ready for use."
    log "Check the deployment summary for next steps."
}

# Handle script arguments
case "${1:-deploy}" in
    "deploy")
        main
        ;;
    "destroy")
        log "Destroying CloudFormation stack: $STACK_NAME"
        aws cloudformation delete-stack --stack-name "$STACK_NAME" --region "$AWS_REGION"
        aws cloudformation wait stack-delete-complete --stack-name "$STACK_NAME" --region "$AWS_REGION"
        success "Stack destroyed successfully"
        ;;
    "status")
        log "Checking stack status: $STACK_NAME"
        aws cloudformation describe-stacks --stack-name "$STACK_NAME" --region "$AWS_REGION" \
            --query 'Stacks[0].{Status:StackStatus,LastUpdated:LastUpdatedTime,Outputs:Outputs}'
        ;;
    "test")
        run_deployment_tests
        ;;
    *)
        echo "Usage: $0 {deploy|destroy|status|test}"
        echo "  deploy  - Deploy the complete pipeline (default)"
        echo "  destroy - Destroy the CloudFormation stack"
        echo "  status  - Check the stack status"
        echo "  test    - Run deployment tests"
        exit 1
        ;;
esac 