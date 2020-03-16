# AWS Data Engineering Infrastructure
# Main Terraform configuration

terraform {
  required_version = ">= 1.0"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
  
  backend "s3" {
    bucket = "data-engineering-terraform-state"
    key    = "data-engineering/terraform.tfstate"
    region = "us-east-1"
  }
}

provider "aws" {
  region = var.aws_region
  
  default_tags {
    tags = {
      Project     = "Data Engineering"
      Environment = var.environment
      ManagedBy   = "Terraform"
    }
  }
}

# Data Sources
data "aws_caller_identity" "current" {}
data "aws_region" "current" {}

# S3 Buckets
resource "aws_s3_bucket" "raw_zone" {
  bucket = "${var.project_name}-raw-zone-${random_string.bucket_suffix.result}"
  
  tags = {
    Name        = "Raw Data Zone"
    DataZone    = "raw"
    Environment = var.environment
  }
}

resource "aws_s3_bucket" "processed_zone" {
  bucket = "${var.project_name}-processed-zone-${random_string.bucket_suffix.result}"
  
  tags = {
    Name        = "Processed Data Zone"
    DataZone    = "processed"
    Environment = var.environment
  }
}

resource "aws_s3_bucket" "analytics_zone" {
  bucket = "${var.project_name}-analytics-zone-${random_string.bucket_suffix.result}"
  
  tags = {
    Name        = "Analytics Data Zone"
    DataZone    = "analytics"
    Environment = var.environment
  }
}

resource "aws_s3_bucket" "archive_zone" {
  bucket = "${var.project_name}-archive-zone-${random_string.bucket_suffix.result}"
  
  tags = {
    Name        = "Archive Data Zone"
    DataZone    = "archive"
    Environment = var.environment
  }
}

# S3 Bucket Versioning
resource "aws_s3_bucket_versioning" "raw_zone" {
  bucket = aws_s3_bucket.raw_zone.id
  versioning_configuration {
    status = "Enabled"
  }
}

resource "aws_s3_bucket_versioning" "processed_zone" {
  bucket = aws_s3_bucket.processed_zone.id
  versioning_configuration {
    status = "Enabled"
  }
}

resource "aws_s3_bucket_versioning" "analytics_zone" {
  bucket = aws_s3_bucket.analytics_zone.id
  versioning_configuration {
    status = "Enabled"
  }
}

# S3 Bucket Lifecycle Rules
resource "aws_s3_bucket_lifecycle_configuration" "raw_zone" {
  bucket = aws_s3_bucket.raw_zone.id
  
  rule {
    id     = "raw_data_lifecycle"
    status = "Enabled"
    
    transition {
      days          = 30
      storage_class = "STANDARD_IA"
    }
    
    transition {
      days          = 90
      storage_class = "GLACIER"
    }
    
    expiration {
      days = 2555  # 7 years
    }
  }
}

resource "aws_s3_bucket_lifecycle_configuration" "processed_zone" {
  bucket = aws_s3_bucket.processed_zone.id
  
  rule {
    id     = "processed_data_lifecycle"
    status = "Enabled"
    
    transition {
      days          = 90
      storage_class = "STANDARD_IA"
    }
    
    transition {
      days          = 365
      storage_class = "GLACIER"
    }
    
    expiration {
      days = 2555  # 7 years
    }
  }
}

# S3 Bucket Encryption
resource "aws_s3_bucket_server_side_encryption_configuration" "raw_zone" {
  bucket = aws_s3_bucket.raw_zone.id
  
  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

resource "aws_s3_bucket_server_side_encryption_configuration" "processed_zone" {
  bucket = aws_s3_bucket.processed_zone.id
  
  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

resource "aws_s3_bucket_server_side_encryption_configuration" "analytics_zone" {
  bucket = aws_s3_bucket.analytics_zone.id
  
  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

# S3 Bucket Public Access Block
resource "aws_s3_bucket_public_access_block" "raw_zone" {
  bucket = aws_s3_bucket.raw_zone.id
  
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_public_access_block" "processed_zone" {
  bucket = aws_s3_bucket.processed_zone.id
  
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_public_access_block" "analytics_zone" {
  bucket = aws_s3_bucket.analytics_zone.id
  
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

# IAM Roles
resource "aws_iam_role" "glue_service_role" {
  name = "${var.project_name}-glue-service-role"
  
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Action = "sts:AssumeRole"
        Effect = "Allow"
        Principal = {
          Service = "glue.amazonaws.com"
        }
      }
    ]
  })
  
  tags = {
    Name = "Glue Service Role"
  }
}

resource "aws_iam_role" "lambda_execution_role" {
  name = "${var.project_name}-lambda-execution-role"
  
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Action = "sts:AssumeRole"
        Effect = "Allow"
        Principal = {
          Service = "lambda.amazonaws.com"
        }
      }
    ]
  })
  
  tags = {
    Name = "Lambda Execution Role"
  }
}

resource "aws_iam_role" "emr_service_role" {
  name = "${var.project_name}-emr-service-role"
  
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Action = "sts:AssumeRole"
        Effect = "Allow"
        Principal = {
          Service = "elasticmapreduce.amazonaws.com"
        }
      }
    ]
  })
  
  tags = {
    Name = "EMR Service Role"
  }
}

# IAM Policies
resource "aws_iam_policy" "glue_service_policy" {
  name = "${var.project_name}-glue-service-policy"
  
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "s3:GetObject",
          "s3:PutObject",
          "s3:DeleteObject",
          "s3:ListBucket"
        ]
        Resource = [
          aws_s3_bucket.raw_zone.arn,
          "${aws_s3_bucket.raw_zone.arn}/*",
          aws_s3_bucket.processed_zone.arn,
          "${aws_s3_bucket.processed_zone.arn}/*",
          aws_s3_bucket.analytics_zone.arn,
          "${aws_s3_bucket.analytics_zone.arn}/*"
        ]
      },
      {
        Effect = "Allow"
        Action = [
          "glue:*",
          "s3:GetBucketLocation",
          "s3:ListBucket",
          "s3:ListAllMyBuckets",
          "s3:GetBucketVersioning"
        ]
        Resource = "*"
      },
      {
        Effect = "Allow"
        Action = [
          "logs:CreateLogGroup",
          "logs:CreateLogStream",
          "logs:PutLogEvents"
        ]
        Resource = "arn:aws:logs:*:*:*"
      }
    ]
  })
}

resource "aws_iam_policy" "lambda_execution_policy" {
  name = "${var.project_name}-lambda-execution-policy"
  
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "s3:GetObject",
          "s3:PutObject",
          "s3:DeleteObject",
          "s3:ListBucket"
        ]
        Resource = [
          aws_s3_bucket.raw_zone.arn,
          "${aws_s3_bucket.raw_zone.arn}/*",
          aws_s3_bucket.processed_zone.arn,
          "${aws_s3_bucket.processed_zone.arn}/*"
        ]
      },
      {
        Effect = "Allow"
        Action = [
          "kinesis:PutRecord",
          "kinesis:PutRecords"
        ]
        Resource = aws_kinesis_stream.data_stream.arn
      },
      {
        Effect = "Allow"
        Action = [
          "dynamodb:PutItem",
          "dynamodb:GetItem",
          "dynamodb:UpdateItem",
          "dynamodb:DeleteItem",
          "dynamodb:Query",
          "dynamodb:Scan"
        ]
        Resource = aws_dynamodb_table.ingestion_metrics.arn
      },
      {
        Effect = "Allow"
        Action = [
          "logs:CreateLogGroup",
          "logs:CreateLogStream",
          "logs:PutLogEvents"
        ]
        Resource = "arn:aws:logs:*:*:*"
      }
    ]
  })
}

# Attach policies to roles
resource "aws_iam_role_policy_attachment" "glue_service_policy_attachment" {
  role       = aws_iam_role.glue_service_role.name
  policy_arn = aws_iam_policy.glue_service_policy.arn
}

resource "aws_iam_role_policy_attachment" "lambda_execution_policy_attachment" {
  role       = aws_iam_role.lambda_execution_role.name
  policy_arn = aws_iam_policy.lambda_execution_policy.arn
}

# Glue Database
resource "aws_glue_catalog_database" "data_engineering_db" {
  name        = "${var.project_name}_database"
  description = "Data Engineering Database"
  
  catalog_id = data.aws_caller_identity.current.account_id
  
  tags = {
    Name = "Data Engineering Database"
  }
}

# Glue Jobs
resource "aws_glue_job" "etl_ecommerce_job" {
  name     = "${var.project_name}-etl-ecommerce-job"
  role_arn = aws_iam_role.glue_service_role.arn
  
  command {
    script_location = "s3://${aws_s3_bucket.analytics_zone.bucket}/glue-scripts/etl_ecommerce_job.py"
    python_version  = "3"
  }
  
  default_arguments = {
    "--job-language"        = "python"
    "--job-bookmark-option" = "job-bookmark-enable"
    "--enable-continuous-cloudwatch-log" = "true"
    "--enable-spark-ui"     = "true"
    "--spark-event-logs-path" = "s3://${aws_s3_bucket.analytics_zone.bucket}/spark-logs/"
    "--TempDir"             = "s3://${aws_s3_bucket.analytics_zone.bucket}/temp/"
    "--enable-metrics"      = "true"
  }
  
  execution_property {
    max_concurrent_runs = 1
  }
  
  max_retries = 3
  timeout     = 2880  # 48 minutes
  
  worker_type = "G.1X"
  number_of_workers = 10
  
  tags = {
    Name = "ETL E-commerce Job"
  }
}

resource "aws_glue_job" "etl_iot_job" {
  name     = "${var.project_name}-etl-iot-job"
  role_arn = aws_iam_role.glue_service_role.arn
  
  command {
    script_location = "s3://${aws_s3_bucket.analytics_zone.bucket}/glue-scripts/etl_iot_job.py"
    python_version  = "3"
  }
  
  default_arguments = {
    "--job-language"        = "python"
    "--job-bookmark-option" = "job-bookmark-enable"
    "--enable-continuous-cloudwatch-log" = "true"
    "--enable-spark-ui"     = "true"
    "--spark-event-logs-path" = "s3://${aws_s3_bucket.analytics_zone.bucket}/spark-logs/"
    "--TempDir"             = "s3://${aws_s3_bucket.analytics_zone.bucket}/temp/"
    "--enable-metrics"      = "true"
  }
  
  execution_property {
    max_concurrent_runs = 1
  }
  
  max_retries = 3
  timeout     = 2880  # 48 minutes
  
  worker_type = "G.1X"
  number_of_workers = 10
  
  tags = {
    Name = "ETL IoT Job"
  }
}

resource "aws_glue_job" "etl_logs_job" {
  name     = "${var.project_name}-etl-logs-job"
  role_arn = aws_iam_role.glue_service_role.arn
  
  command {
    script_location = "s3://${aws_s3_bucket.analytics_zone.bucket}/glue-scripts/etl_logs_job.py"
    python_version  = "3"
  }
  
  default_arguments = {
    "--job-language"        = "python"
    "--job-bookmark-option" = "job-bookmark-enable"
    "--enable-continuous-cloudwatch-log" = "true"
    "--enable-spark-ui"     = "true"
    "--spark-event-logs-path" = "s3://${aws_s3_bucket.analytics_zone.bucket}/spark-logs/"
    "--TempDir"             = "s3://${aws_s3_bucket.analytics_zone.bucket}/temp/"
    "--enable-metrics"      = "true"
  }
  
  execution_property {
    max_concurrent_runs = 1
  }
  
  max_retries = 3
  timeout     = 2880  # 48 minutes
  
  worker_type = "G.1X"
  number_of_workers = 10
  
  tags = {
    Name = "ETL Logs Job"
  }
}

# Lambda Functions
resource "aws_lambda_function" "data_ingestion" {
  filename         = "lambda_functions/data_ingestion.zip"
  function_name    = "${var.project_name}-data-ingestion"
  role            = aws_iam_role.lambda_execution_role.arn
  handler         = "ingestion_handler.lambda_handler"
  runtime         = "python3.9"
  timeout         = 900  # 15 minutes
  memory_size     = 1024
  
  environment {
    variables = {
      RAW_BUCKET     = aws_s3_bucket.raw_zone.bucket
      PROCESSED_BUCKET = aws_s3_bucket.processed_zone.bucket
      ANALYTICS_BUCKET = aws_s3_bucket.analytics_zone.bucket
      KINESIS_STREAM = aws_kinesis_stream.data_stream.name
      DYNAMODB_TABLE = aws_dynamodb_table.ingestion_metrics.name
    }
  }
  
  tags = {
    Name = "Data Ingestion Lambda"
  }
}

# Kinesis Stream
resource "aws_kinesis_stream" "data_stream" {
  name             = "${var.project_name}-data-stream"
  shard_count      = 4
  retention_period = 24
  
  tags = {
    Name = "Data Ingestion Stream"
  }
}

# Kinesis Firehose
resource "aws_kinesis_firehose_delivery_stream" "data_firehose" {
  name        = "${var.project_name}-data-firehose"
  destination = "s3"
  
  s3_configuration {
    role_arn   = aws_iam_role.firehose_role.arn
    bucket_arn = aws_s3_bucket.raw_zone.arn
    prefix     = "firehose/"
  }
  
  tags = {
    Name = "Data Firehose"
  }
}

# IAM Role for Firehose
resource "aws_iam_role" "firehose_role" {
  name = "${var.project_name}-firehose-role"
  
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Action = "sts:AssumeRole"
        Effect = "Allow"
        Principal = {
          Service = "firehose.amazonaws.com"
        }
      }
    ]
  })
}

resource "aws_iam_role_policy" "firehose_policy" {
  name = "${var.project_name}-firehose-policy"
  role = aws_iam_role.firehose_role.id
  
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "s3:AbortMultipartUpload",
          "s3:GetBucketLocation",
          "s3:GetObject",
          "s3:ListBucket",
          "s3:ListBucketMultipartUploads",
          "s3:PutObject"
        ]
        Resource = [
          aws_s3_bucket.raw_zone.arn,
          "${aws_s3_bucket.raw_zone.arn}/*"
        ]
      }
    ]
  })
}

# DynamoDB Tables
resource "aws_dynamodb_table" "ingestion_metrics" {
  name           = "${var.project_name}-ingestion-metrics"
  billing_mode   = "PAY_PER_REQUEST"
  hash_key       = "source"
  range_key      = "timestamp"
  
  attribute {
    name = "source"
    type = "S"
  }
  
  attribute {
    name = "timestamp"
    type = "S"
  }
  
  tags = {
    Name = "Ingestion Metrics"
  }
}

# CloudWatch Log Groups
resource "aws_cloudwatch_log_group" "lambda_logs" {
  name              = "/aws/lambda/${aws_lambda_function.data_ingestion.function_name}"
  retention_in_days = 30
  
  tags = {
    Name = "Lambda Logs"
  }
}

resource "aws_cloudwatch_log_group" "glue_logs" {
  name              = "/aws-glue/jobs/${var.project_name}"
  retention_in_days = 30
  
  tags = {
    Name = "Glue Logs"
  }
}

# CloudWatch Dashboards
resource "aws_cloudwatch_dashboard" "data_pipeline_dashboard" {
  dashboard_name = "${var.project_name}-pipeline-dashboard"
  
  dashboard_body = jsonencode({
    widgets = [
      {
        type   = "metric"
        x      = 0
        y      = 0
        width  = 12
        height = 6
        properties = {
          metrics = [
            ["AWS/Lambda", "Invocations", "FunctionName", aws_lambda_function.data_ingestion.function_name],
            [".", "Errors", ".", "."],
            [".", "Duration", ".", "."]
          ]
          period = 300
          stat   = "Sum"
          region = var.aws_region
          title  = "Lambda Metrics"
        }
      },
      {
        type   = "metric"
        x      = 12
        y      = 0
        width  = 12
        height = 6
        properties = {
          metrics = [
            ["AWS/Glue", "glue.driver.aggregate.bytesRead", "JobName", aws_glue_job.etl_ecommerce_job.name],
            [".", "glue.driver.aggregate.bytesWritten", ".", "."],
            [".", "glue.driver.aggregate.elapsedTime", ".", "."]
          ]
          period = 300
          stat   = "Sum"
          region = var.aws_region
          title  = "Glue Job Metrics"
        }
      }
    ]
  })
}

# SNS Topics
resource "aws_sns_topic" "pipeline_alerts" {
  name = "${var.project_name}-pipeline-alerts"
  
  tags = {
    Name = "Pipeline Alerts"
  }
}

resource "aws_sns_topic" "data_quality_alerts" {
  name = "${var.project_name}-data-quality-alerts"
  
  tags = {
    Name = "Data Quality Alerts"
  }
}

# CloudWatch Alarms
resource "aws_cloudwatch_metric_alarm" "lambda_errors" {
  alarm_name          = "${var.project_name}-lambda-errors"
  comparison_operator = "GreaterThanThreshold"
  evaluation_periods  = "2"
  metric_name         = "Errors"
  namespace           = "AWS/Lambda"
  period              = "300"
  statistic           = "Sum"
  threshold           = "5"
  alarm_description   = "Lambda function errors"
  alarm_actions       = [aws_sns_topic.pipeline_alerts.arn]
  
  dimensions = {
    FunctionName = aws_lambda_function.data_ingestion.function_name
  }
}

resource "aws_cloudwatch_metric_alarm" "glue_job_failures" {
  alarm_name          = "${var.project_name}-glue-job-failures"
  comparison_operator = "GreaterThanThreshold"
  evaluation_periods  = "1"
  metric_name         = "glue.driver.aggregate.elapsedTime"
  namespace           = "AWS/Glue"
  period              = "300"
  statistic           = "Sum"
  threshold           = "3600"  # 1 hour
  alarm_description   = "Glue job taking too long"
  alarm_actions       = [aws_sns_topic.pipeline_alerts.arn]
  
  dimensions = {
    JobName = aws_glue_job.etl_ecommerce_job.name
  }
}

# Random string for bucket names
resource "random_string" "bucket_suffix" {
  length  = 8
  special = false
  upper   = false
}

# Outputs
output "raw_bucket_name" {
  description = "Name of the raw data bucket"
  value       = aws_s3_bucket.raw_zone.bucket
}

output "processed_bucket_name" {
  description = "Name of the processed data bucket"
  value       = aws_s3_bucket.processed_zone.bucket
}

output "analytics_bucket_name" {
  description = "Name of the analytics data bucket"
  value       = aws_s3_bucket.analytics_zone.bucket
}

output "glue_database_name" {
  description = "Name of the Glue database"
  value       = aws_glue_catalog_database.data_engineering_db.name
}

output "lambda_function_name" {
  description = "Name of the Lambda function"
  value       = aws_lambda_function.data_ingestion.function_name
}

output "kinesis_stream_name" {
  description = "Name of the Kinesis stream"
  value       = aws_kinesis_stream.data_stream.name
}

output "dynamodb_table_name" {
  description = "Name of the DynamoDB table"
  value       = aws_dynamodb_table.ingestion_metrics.name
} 