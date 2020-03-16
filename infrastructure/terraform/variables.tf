# AWS Data Engineering Infrastructure Variables

variable "aws_region" {
  description = "AWS region for resources"
  type        = string
  default     = "us-east-1"
}

variable "project_name" {
  description = "Name of the project"
  type        = string
  default     = "data-engineering"
}

variable "environment" {
  description = "Environment (dev, staging, prod)"
  type        = string
  default     = "dev"
  
  validation {
    condition     = contains(["dev", "staging", "prod"], var.environment)
    error_message = "Environment must be one of: dev, staging, prod."
  }
}

variable "vpc_cidr" {
  description = "CIDR block for VPC"
  type        = string
  default     = "10.0.0.0/16"
}

variable "availability_zones" {
  description = "Availability zones"
  type        = list(string)
  default     = ["us-east-1a", "us-east-1b"]
}

variable "private_subnet_cidrs" {
  description = "CIDR blocks for private subnets"
  type        = list(string)
  default     = ["10.0.1.0/24", "10.0.2.0/24"]
}

variable "public_subnet_cidrs" {
  description = "CIDR blocks for public subnets"
  type        = list(string)
  default     = ["10.0.101.0/24", "10.0.102.0/24"]
}

variable "glue_job_worker_type" {
  description = "Worker type for Glue jobs"
  type        = string
  default     = "G.1X"
  
  validation {
    condition     = contains(["G.1X", "G.2X", "G.4X", "G.8X", "Z.2X"], var.glue_job_worker_type)
    error_message = "Worker type must be one of: G.1X, G.2X, G.4X, G.8X, Z.2X."
  }
}

variable "glue_job_number_of_workers" {
  description = "Number of workers for Glue jobs"
  type        = number
  default     = 10
  
  validation {
    condition     = var.glue_job_number_of_workers > 0 && var.glue_job_number_of_workers <= 100
    error_message = "Number of workers must be between 1 and 100."
  }
}

variable "glue_job_timeout" {
  description = "Timeout for Glue jobs in minutes"
  type        = number
  default     = 2880  # 48 hours
  
  validation {
    condition     = var.glue_job_timeout >= 1 && var.glue_job_timeout <= 2880
    error_message = "Job timeout must be between 1 and 2880 minutes."
  }
}

variable "lambda_timeout" {
  description = "Timeout for Lambda functions in seconds"
  type        = number
  default     = 900  # 15 minutes
  
  validation {
    condition     = var.lambda_timeout >= 3 && var.lambda_timeout <= 900
    error_message = "Lambda timeout must be between 3 and 900 seconds."
  }
}

variable "lambda_memory_size" {
  description = "Memory size for Lambda functions in MB"
  type        = number
  default     = 1024
  
  validation {
    condition     = var.lambda_memory_size >= 128 && var.lambda_memory_size <= 10240
    error_message = "Lambda memory size must be between 128 and 10240 MB."
  }
}

variable "kinesis_shard_count" {
  description = "Number of shards for Kinesis stream"
  type        = number
  default     = 4
  
  validation {
    condition     = var.kinesis_shard_count >= 1 && var.kinesis_shard_count <= 500
    error_message = "Kinesis shard count must be between 1 and 500."
  }
}

variable "kinesis_retention_period" {
  description = "Retention period for Kinesis stream in hours"
  type        = number
  default     = 24
  
  validation {
    condition     = var.kinesis_retention_period >= 24 && var.kinesis_retention_period <= 8760
    error_message = "Kinesis retention period must be between 24 and 8760 hours."
  }
}

variable "dynamodb_billing_mode" {
  description = "Billing mode for DynamoDB tables"
  type        = string
  default     = "PAY_PER_REQUEST"
  
  validation {
    condition     = contains(["PROVISIONED", "PAY_PER_REQUEST"], var.dynamodb_billing_mode)
    error_message = "DynamoDB billing mode must be either PROVISIONED or PAY_PER_REQUEST."
  }
}

variable "cloudwatch_log_retention_days" {
  description = "Retention period for CloudWatch logs in days"
  type        = number
  default     = 30
  
  validation {
    condition     = contains([1, 3, 5, 7, 14, 30, 60, 90, 120, 150, 180, 365, 400, 545, 731, 1827, 3653], var.cloudwatch_log_retention_days)
    error_message = "CloudWatch log retention must be one of the allowed values."
  }
}

variable "s3_lifecycle_raw_retention_days" {
  description = "Retention period for raw data in days"
  type        = number
  default     = 90
  
  validation {
    condition     = var.s3_lifecycle_raw_retention_days >= 1
    error_message = "Raw data retention must be at least 1 day."
  }
}

variable "s3_lifecycle_processed_retention_days" {
  description = "Retention period for processed data in days"
  type        = number
  default     = 365
  
  validation {
    condition     = var.s3_lifecycle_processed_retention_days >= 1
    error_message = "Processed data retention must be at least 1 day."
  }
}

variable "s3_lifecycle_analytics_retention_days" {
  description = "Retention period for analytics data in days"
  type        = number
  default     = 2555  # 7 years
  
  validation {
    condition     = var.s3_lifecycle_analytics_retention_days >= 1
    error_message = "Analytics data retention must be at least 1 day."
  }
}

variable "enable_vpc" {
  description = "Enable VPC for resources"
  type        = bool
  default     = false
}

variable "enable_encryption" {
  description = "Enable encryption for resources"
  type        = bool
  default     = true
}

variable "enable_monitoring" {
  description = "Enable monitoring and alerting"
  type        = bool
  default     = true
}

variable "enable_backup" {
  description = "Enable backup for resources"
  type        = bool
  default     = false
}

variable "tags" {
  description = "Additional tags for resources"
  type        = map(string)
  default     = {}
}

variable "data_types" {
  description = "List of data types to process"
  type        = list(string)
  default     = ["ecommerce", "iot", "logs"]
  
  validation {
    condition = alltrue([
      for data_type in var.data_types : contains(["ecommerce", "iot", "logs", "healthcare", "finance"], data_type)
    ])
    error_message = "Data types must be one of: ecommerce, iot, logs, healthcare, finance."
  }
}

variable "supported_formats" {
  description = "List of supported data formats"
  type        = list(string)
  default     = ["csv", "json", "parquet", "txt", "xml"]
  
  validation {
    condition = alltrue([
      for format in var.supported_formats : contains(["csv", "json", "parquet", "txt", "xml"], format)
    ])
    error_message = "Supported formats must be one of: csv, json, parquet, txt, xml."
  }
}

variable "max_file_size_mb" {
  description = "Maximum file size in MB"
  type        = number
  default     = 100
  
  validation {
    condition     = var.max_file_size_mb >= 1 && var.max_file_size_mb <= 1000
    error_message = "Maximum file size must be between 1 and 1000 MB."
  }
}

variable "data_quality_threshold" {
  description = "Data quality threshold (0.0 to 1.0)"
  type        = number
  default     = 0.8
  
  validation {
    condition     = var.data_quality_threshold >= 0.0 && var.data_quality_threshold <= 1.0
    error_message = "Data quality threshold must be between 0.0 and 1.0."
  }
}

variable "cost_alert_threshold_usd" {
  description = "Cost alert threshold in USD"
  type        = number
  default     = 100
  
  validation {
    condition     = var.cost_alert_threshold_usd >= 1
    error_message = "Cost alert threshold must be at least 1 USD."
  }
}

variable "performance_alert_threshold_seconds" {
  description = "Performance alert threshold in seconds"
  type        = number
  default     = 300  # 5 minutes
  
  validation {
    condition     = var.performance_alert_threshold_seconds >= 1
    error_message = "Performance alert threshold must be at least 1 second."
  }
}

variable "notification_email" {
  description = "Email address for notifications"
  type        = string
  default     = ""
  
  validation {
    condition     = var.notification_email == "" || can(regex("^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\\.[a-zA-Z]{2,}$", var.notification_email))
    error_message = "Notification email must be a valid email address."
  }
}

variable "enable_auto_scaling" {
  description = "Enable auto scaling for resources"
  type        = bool
  default     = true
}

variable "enable_cost_optimization" {
  description = "Enable cost optimization features"
  type        = bool
  default     = true
}

variable "enable_security_features" {
  description = "Enable additional security features"
  type        = bool
  default     = true
}

variable "enable_compliance_features" {
  description = "Enable compliance features (GDPR, HIPAA, etc.)"
  type        = bool
  default     = false
}

variable "enable_ml_features" {
  description = "Enable machine learning features"
  type        = bool
  default     = false
}

variable "enable_streaming_analytics" {
  description = "Enable streaming analytics features"
  type        = bool
  default     = true
}

variable "enable_batch_processing" {
  description = "Enable batch processing features"
  type        = bool
  default     = true
}

variable "enable_real_time_processing" {
  description = "Enable real-time processing features"
  type        = bool
  default     = true
}

variable "enable_data_catalog" {
  description = "Enable data catalog features"
  type        = bool
  default     = true
}

variable "enable_data_governance" {
  description = "Enable data governance features"
  type        = bool
  default     = false
}

variable "enable_data_lineage" {
  description = "Enable data lineage tracking"
  type        = bool
  default     = true
}

variable "enable_data_quality_monitoring" {
  description = "Enable data quality monitoring"
  type        = bool
  default     = true
}

variable "enable_performance_monitoring" {
  description = "Enable performance monitoring"
  type        = bool
  default     = true
}

variable "enable_cost_monitoring" {
  description = "Enable cost monitoring"
  type        = bool
  default     = true
}

variable "enable_security_monitoring" {
  description = "Enable security monitoring"
  type        = bool
  default     = true
}

variable "enable_compliance_monitoring" {
  description = "Enable compliance monitoring"
  type        = bool
  default     = false
}

variable "enable_audit_logging" {
  description = "Enable audit logging"
  type        = bool
  default     = true
}

variable "enable_backup_monitoring" {
  description = "Enable backup monitoring"
  type        = bool
  default     = false
}

variable "enable_disaster_recovery" {
  description = "Enable disaster recovery features"
  type        = bool
  default     = false
}

variable "enable_multi_region" {
  description = "Enable multi-region deployment"
  type        = bool
  default     = false
}

variable "enable_cross_account" {
  description = "Enable cross-account features"
  type        = bool
  default     = false
}

variable "enable_private_endpoints" {
  description = "Enable private endpoints for AWS services"
  type        = bool
  default     = false
}

variable "enable_vpc_endpoints" {
  description = "Enable VPC endpoints"
  type        = bool
  default     = false
}

variable "enable_nat_gateway" {
  description = "Enable NAT Gateway for private subnets"
  type        = bool
  default     = false
}

variable "enable_vpn" {
  description = "Enable VPN connection"
  type        = bool
  default     = false
}

variable "enable_direct_connect" {
  description = "Enable Direct Connect"
  type        = bool
  default     = false
}

variable "enable_transit_gateway" {
  description = "Enable Transit Gateway"
  type        = bool
  default     = false
}

variable "enable_route53" {
  description = "Enable Route 53 for DNS"
  type        = bool
  default     = false
}

variable "enable_certificate_manager" {
  description = "Enable Certificate Manager"
  type        = bool
  default     = false
}

variable "enable_waf" {
  description = "Enable Web Application Firewall"
  type        = bool
  default     = false
}

variable "enable_shield" {
  description = "Enable Shield for DDoS protection"
  type        = bool
  default     = false
}

variable "enable_guardduty" {
  description = "Enable GuardDuty for threat detection"
  type        = bool
  default     = false
}

variable "enable_macie" {
  description = "Enable Macie for data discovery"
  type        = bool
  default     = false
}

variable "enable_config" {
  description = "Enable Config for compliance monitoring"
  type        = bool
  default     = false
}

variable "enable_cloudtrail" {
  description = "Enable CloudTrail for API logging"
  type        = bool
  default     = true
}

variable "enable_organizations" {
  description = "Enable AWS Organizations features"
  type        = bool
  default     = false
}

variable "enable_control_tower" {
  description = "Enable Control Tower"
  type        = bool
  default     = false
}

variable "enable_landing_zone" {
  description = "Enable Landing Zone"
  type        = bool
  default     = false
}

variable "enable_service_catalog" {
  description = "Enable Service Catalog"
  type        = bool
  default     = false
}

variable "enable_ram" {
  description = "Enable Resource Access Manager"
  type        = bool
  default     = false
}

variable "enable_sso" {
  description = "Enable Single Sign-On"
  type        = bool
  default     = false
}

variable "enable_directory_service" {
  description = "Enable Directory Service"
  type        = bool
  default     = false
}

variable "enable_workspaces" {
  description = "Enable WorkSpaces"
  type        = bool
  default     = false
}

variable "enable_appstream" {
  description = "Enable AppStream"
  type        = bool
  default     = false
}

variable "enable_quicksight" {
  description = "Enable QuickSight for analytics"
  type        = bool
  default     = true
}

variable "enable_sagemaker" {
  description = "Enable SageMaker for ML"
  type        = bool
  default     = false
}

variable "enable_comprehend" {
  description = "Enable Comprehend for NLP"
  type        = bool
  default     = false
}

variable "enable_translate" {
  description = "Enable Translate service"
  type        = bool
  default     = false
}

variable "enable_rekognition" {
  description = "Enable Rekognition for image analysis"
  type        = bool
  default     = false
}

variable "enable_textract" {
  description = "Enable Textract for document analysis"
  type        = bool
  default     = false
}

variable "enable_forecast" {
  description = "Enable Forecast for time series"
  type        = bool
  default     = false
}

variable "enable_personalize" {
  description = "Enable Personalize for recommendations"
  type        = bool
  default     = false
}

variable "enable_fraud_detector" {
  description = "Enable Fraud Detector"
  type        = bool
  default     = false
}

variable "enable_lookout_metrics" {
  description = "Enable Lookout for Metrics"
  type        = bool
  default     = false
}

variable "enable_lookout_vision" {
  description = "Enable Lookout for Vision"
  type        = bool
  default     = false
}

variable "enable_lookout_equipment" {
  description = "Enable Lookout for Equipment"
  type        = bool
  default     = false
}

variable "enable_monitron" {
  description = "Enable Monitron"
  type        = bool
  default     = false
}

variable "enable_panorama" {
  description = "Enable Panorama"
  type        = bool
  default     = false
}

variable "enable_robomaker" {
  description = "Enable RoboMaker"
  type        = bool
  default     = false
}

variable "enable_ground_truth" {
  description = "Enable Ground Truth"
  type        = bool
  default     = false
}

variable "enable_augmented_ai" {
  description = "Enable Augmented AI"
  type        = bool
  default     = false
}

variable "enable_deepracer" {
  description = "Enable DeepRacer"
  type        = bool
  default     = false
}

variable "enable_deepcomposer" {
  description = "Enable DeepComposer"
  type        = bool
  default     = false
}

variable "enable_deeplens" {
  description = "Enable DeepLens"
  type        = bool
  default     = false
}

variable "enable_iot_core" {
  description = "Enable IoT Core"
  type        = bool
  default     = true
}

variable "enable_iot_analytics" {
  description = "Enable IoT Analytics"
  type        = bool
  default     = false
}

variable "enable_iot_events" {
  description = "Enable IoT Events"
  type        = bool
  default     = false
}

variable "enable_iot_sitewise" {
  description = "Enable IoT SiteWise"
  type        = bool
  default     = false
}

variable "enable_iot_twinmaker" {
  description = "Enable IoT TwinMaker"
  type        = bool
  default     = false
}

variable "enable_iot_1click" {
  description = "Enable IoT 1-Click"
  type        = bool
  default     = false
}

variable "enable_iot_device_defender" {
  description = "Enable IoT Device Defender"
  type        = bool
  default     = false
}

variable "enable_iot_device_management" {
  description = "Enable IoT Device Management"
  type        = bool
  default     = false
}

variable "enable_iot_secure_tunneling" {
  description = "Enable IoT Secure Tunneling"
  type        = bool
  default     = false
}

variable "enable_iot_thing_registry" {
  description = "Enable IoT Thing Registry"
  type        = bool
  default     = false
}

variable "enable_iot_thing_shadow" {
  description = "Enable IoT Thing Shadow"
  type        = bool
  default     = false
}

variable "enable_iot_thing_type" {
  description = "Enable IoT Thing Type"
  type        = bool
  default     = false
}

variable "enable_iot_topic_rule" {
  description = "Enable IoT Topic Rule"
  type        = bool
  default     = false
}

variable "enable_iot_authorizer" {
  description = "Enable IoT Authorizer"
  type        = bool
  default     = false
}

variable "enable_iot_certificate_provider" {
  description = "Enable IoT Certificate Provider"
  type        = bool
  default     = false
}

variable "enable_iot_custom_authorizer" {
  description = "Enable IoT Custom Authorizer"
  type        = bool
  default     = false
}

variable "enable_iot_job" {
  description = "Enable IoT Job"
  type        = bool
  default     = false
}

variable "enable_iot_policy" {
  description = "Enable IoT Policy"
  type        = bool
  default     = false
}

variable "enable_iot_role_alias" {
  description = "Enable IoT Role Alias"
  type        = bool
  default     = false
}

variable "enable_iot_scheduled_audit" {
  description = "Enable IoT Scheduled Audit"
  type        = bool
  default     = false
}

variable "enable_iot_security_profile" {
  description = "Enable IoT Security Profile"
  type        = bool
  default     = false
}

variable "enable_iot_stream" {
  description = "Enable IoT Stream"
  type        = bool
  default     = false
}

variable "enable_iot_thing_group" {
  description = "Enable IoT Thing Group"
  type        = bool
  default     = false
}

variable "enable_iot_thing_type" {
  description = "Enable IoT Thing Type"
  type        = bool
  default     = false
}

variable "enable_iot_topic_rule" {
  description = "Enable IoT Topic Rule"
  type        = bool
  default     = false
}

variable "enable_iot_authorizer" {
  description = "Enable IoT Authorizer"
  type        = bool
  default     = false
}

variable "enable_iot_certificate_provider" {
  description = "Enable IoT Certificate Provider"
  type        = bool
  default     = false
}

variable "enable_iot_custom_authorizer" {
  description = "Enable IoT Custom Authorizer"
  type        = bool
  default     = false
}

variable "enable_iot_job" {
  description = "Enable IoT Job"
  type        = bool
  default     = false
}

variable "enable_iot_policy" {
  description = "Enable IoT Policy"
  type        = bool
  default     = false
}

variable "enable_iot_role_alias" {
  description = "Enable IoT Role Alias"
  type        = bool
  default     = false
}

variable "enable_iot_scheduled_audit" {
  description = "Enable IoT Scheduled Audit"
  type        = bool
  default     = false
}

variable "enable_iot_security_profile" {
  description = "Enable IoT Security Profile"
  type        = bool
  default     = false
}

variable "enable_iot_stream" {
  description = "Enable IoT Stream"
  type        = bool
  default     = false
}

variable "enable_iot_thing_group" {
  description = "Enable IoT Thing Group"
  type        = bool
  default     = false
} 