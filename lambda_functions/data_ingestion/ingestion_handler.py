"""
AWS Lambda Function for Data Ingestion

This Lambda function handles data ingestion from various sources including:
- S3 events (file uploads)
- API Gateway requests
- Direct invocations
- Scheduled events

The function processes data and stores it in the appropriate S3 buckets
based on data type and format.
"""

import json
import boto3
import logging
import structlog
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
import os
import base64
import hashlib
import uuid

# Configure logging
structlog.configure(
    processors=[
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.UnicodeDecoder(),
        structlog.processors.JSONRenderer()
    ],
    context_class=dict,
    logger_factory=structlog.stdlib.LoggerFactory(),
    wrapper_class=structlog.stdlib.BoundLogger,
    cache_logger_on_first_use=True,
)

logger = structlog.get_logger()

# Initialize AWS clients
s3_client = boto3.client('s3')
glue_client = boto3.client('glue')
kinesis_client = boto3.client('kinesis')
dynamodb_client = boto3.client('dynamodb')

# Configuration
CONFIG = {
    'raw_bucket': os.environ.get('RAW_BUCKET', 'data-engineering-raw-zone'),
    'processed_bucket': os.environ.get('PROCESSED_BUCKET', 'data-engineering-processed-zone'),
    'analytics_bucket': os.environ.get('ANALYTICS_BUCKET', 'data-engineering-analytics-zone'),
    'glue_database': os.environ.get('GLUE_DATABASE', 'data_engineering_db'),
    'kinesis_stream': os.environ.get('KINESIS_STREAM', 'data-ingestion-stream'),
    'dynamodb_table': os.environ.get('DYNAMODB_TABLE', 'data-ingestion-metrics'),
    'max_file_size': int(os.environ.get('MAX_FILE_SIZE', '100MB')),
    'supported_formats': ['csv', 'json', 'parquet', 'txt', 'xml'],
    'data_types': ['ecommerce', 'iot', 'logs', 'healthcare', 'finance']
}


def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Main Lambda handler function.
    
    Args:
        event: Lambda event object
        context: Lambda context object
        
    Returns:
        Response dictionary
    """
    try:
        logger.info("Data ingestion Lambda started", event_type=type(event).__name__)
        
        # Determine event type and route to appropriate handler
        if 'Records' in event and event['Records']:
            # S3 event
            return handle_s3_event(event, context)
        elif 'httpMethod' in event:
            # API Gateway event
            return handle_api_gateway_event(event, context)
        elif 'source' in event and event['source'] == 'aws.events':
            # CloudWatch scheduled event
            return handle_scheduled_event(event, context)
        else:
            # Direct invocation
            return handle_direct_invocation(event, context)
            
    except Exception as e:
        logger.error("Lambda handler failed", error=str(e), exc_info=True)
        return {
            'statusCode': 500,
            'body': json.dumps({
                'error': 'Internal server error',
                'message': str(e)
            })
        }


def handle_s3_event(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Handle S3 events (file uploads).
    
    Args:
        event: S3 event
        context: Lambda context
        
    Returns:
        Processing result
    """
    logger.info("Processing S3 event", records_count=len(event['Records']))
    
    results = []
    
    for record in event['Records']:
        try:
            # Extract S3 information
            s3_info = record['s3']
            bucket_name = s3_info['bucket']['name']
            object_key = s3_info['object']['key']
            object_size = s3_info['object']['size']
            
            logger.info("Processing S3 object", 
                       bucket=bucket_name, 
                       key=object_key, 
                       size=object_size)
            
            # Validate file
            validation_result = validate_s3_object(bucket_name, object_key, object_size)
            if not validation_result['valid']:
                logger.warning("S3 object validation failed", 
                             bucket=bucket_name, 
                             key=object_key, 
                             errors=validation_result['errors'])
                results.append({
                    'bucket': bucket_name,
                    'key': object_key,
                    'status': 'failed',
                    'error': validation_result['errors']
                })
                continue
            
            # Process the file
            processing_result = process_s3_file(bucket_name, object_key)
            
            # Update metrics
            update_ingestion_metrics(bucket_name, object_key, processing_result)
            
            results.append({
                'bucket': bucket_name,
                'key': object_key,
                'status': 'success',
                'processing_result': processing_result
            })
            
        except Exception as e:
            logger.error("Failed to process S3 record", 
                        record=record, 
                        error=str(e), 
                        exc_info=True)
            results.append({
                'bucket': bucket_name if 'bucket_name' in locals() else 'unknown',
                'key': object_key if 'object_key' in locals() else 'unknown',
                'status': 'failed',
                'error': str(e)
            })
    
    return {
        'statusCode': 200,
        'body': json.dumps({
            'message': 'S3 event processing completed',
            'results': results
        })
    }


def handle_api_gateway_event(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Handle API Gateway events (HTTP requests).
    
    Args:
        event: API Gateway event
        context: Lambda context
        
    Returns:
        HTTP response
    """
    logger.info("Processing API Gateway event", 
                http_method=event.get('httpMethod'),
                path=event.get('path'))
    
    try:
        # Parse request body
        body = json.loads(event.get('body', '{}'))
        
        # Determine data type and format
        data_type = body.get('data_type', 'unknown')
        data_format = body.get('format', 'json')
        data_content = body.get('data', [])
        
        # Validate data
        validation_result = validate_data_content(data_content, data_type, data_format)
        if not validation_result['valid']:
            return {
                'statusCode': 400,
                'body': json.dumps({
                    'error': 'Data validation failed',
                    'errors': validation_result['errors']
                })
            }
        
        # Store data
        storage_result = store_data_via_api(data_content, data_type, data_format)
        
        # Update metrics
        update_ingestion_metrics('api-gateway', f"{data_type}/{data_format}", {
            'records_processed': len(data_content),
            'storage_location': storage_result['location']
        })
        
        return {
            'statusCode': 200,
            'body': json.dumps({
                'message': 'Data ingested successfully',
                'storage_location': storage_result['location'],
                'records_processed': len(data_content)
            })
        }
        
    except Exception as e:
        logger.error("API Gateway processing failed", error=str(e), exc_info=True)
        return {
            'statusCode': 500,
            'body': json.dumps({
                'error': 'Internal server error',
                'message': str(e)
            })
        }


def handle_scheduled_event(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Handle CloudWatch scheduled events.
    
    Args:
        event: Scheduled event
        context: Lambda context
        
    Returns:
        Processing result
    """
    logger.info("Processing scheduled event")
    
    try:
        # Perform scheduled ingestion tasks
        results = perform_scheduled_ingestion()
        
        return {
            'statusCode': 200,
            'body': json.dumps({
                'message': 'Scheduled ingestion completed',
                'results': results
            })
        }
        
    except Exception as e:
        logger.error("Scheduled event processing failed", error=str(e), exc_info=True)
        return {
            'statusCode': 500,
            'body': json.dumps({
                'error': 'Scheduled ingestion failed',
                'message': str(e)
            })
        }


def handle_direct_invocation(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Handle direct Lambda invocations.
    
    Args:
        event: Direct invocation event
        context: Lambda context
        
    Returns:
        Processing result
    """
    logger.info("Processing direct invocation")
    
    try:
        # Extract parameters
        data_type = event.get('data_type', 'unknown')
        data_format = event.get('format', 'json')
        source_location = event.get('source_location')
        
        if source_location:
            # Process from source location
            result = process_from_source(source_location, data_type, data_format)
        else:
            # Process embedded data
            data_content = event.get('data', [])
            result = process_embedded_data(data_content, data_type, data_format)
        
        return {
            'statusCode': 200,
            'body': json.dumps({
                'message': 'Direct invocation completed',
                'result': result
            })
        }
        
    except Exception as e:
        logger.error("Direct invocation failed", error=str(e), exc_info=True)
        return {
            'statusCode': 500,
            'body': json.dumps({
                'error': 'Direct invocation failed',
                'message': str(e)
            })
        }


def validate_s3_object(bucket_name: str, object_key: str, object_size: int) -> Dict[str, Any]:
    """
    Validate S3 object for ingestion.
    
    Args:
        bucket_name: S3 bucket name
        object_key: S3 object key
        object_size: Object size in bytes
        
    Returns:
        Validation result
    """
    errors = []
    
    # Check file size
    max_size = CONFIG['max_file_size']
    if object_size > max_size:
        errors.append(f"File size {object_size} exceeds maximum {max_size}")
    
    # Check file format
    file_extension = object_key.split('.')[-1].lower()
    if file_extension not in CONFIG['supported_formats']:
        errors.append(f"Unsupported file format: {file_extension}")
    
    # Check data type from path
    path_parts = object_key.split('/')
    if len(path_parts) > 0:
        data_type = path_parts[0]
        if data_type not in CONFIG['data_types']:
            errors.append(f"Unknown data type: {data_type}")
    
    return {
        'valid': len(errors) == 0,
        'errors': errors
    }


def process_s3_file(bucket_name: str, object_key: str) -> Dict[str, Any]:
    """
    Process S3 file for ingestion.
    
    Args:
        bucket_name: S3 bucket name
        object_key: S3 object key
        
    Returns:
        Processing result
    """
    logger.info("Processing S3 file", bucket=bucket_name, key=object_key)
    
    # Determine target location based on data type
    path_parts = object_key.split('/')
    data_type = path_parts[0] if path_parts else 'unknown'
    
    # Create target key
    timestamp = datetime.now().strftime('%Y/%m/%d/%H')
    target_key = f"{data_type}/{timestamp}/{object_key.split('/')[-1]}"
    
    # Copy to raw bucket if not already there
    if bucket_name != CONFIG['raw_bucket']:
        copy_s3_object(bucket_name, object_key, CONFIG['raw_bucket'], target_key)
    
    # Trigger Glue job for processing
    trigger_glue_job(data_type, target_key)
    
    # Send to Kinesis for real-time processing
    send_to_kinesis(data_type, target_key)
    
    return {
        'source_bucket': bucket_name,
        'source_key': object_key,
        'target_bucket': CONFIG['raw_bucket'],
        'target_key': target_key,
        'data_type': data_type,
        'processing_triggered': True
    }


def validate_data_content(data_content: List[Dict[str, Any]], data_type: str, data_format: str) -> Dict[str, Any]:
    """
    Validate data content.
    
    Args:
        data_content: Data to validate
        data_type: Type of data
        data_format: Format of data
        
    Returns:
        Validation result
    """
    errors = []
    
    if not isinstance(data_content, list):
        errors.append("Data content must be a list")
        return {'valid': False, 'errors': errors}
    
    if len(data_content) == 0:
        errors.append("Data content is empty")
        return {'valid': False, 'errors': errors}
    
    # Validate each record
    for i, record in enumerate(data_content):
        if not isinstance(record, dict):
            errors.append(f"Record {i} is not a dictionary")
            continue
        
        # Add more validation based on data type and format
        if data_type == 'ecommerce':
            required_fields = ['order_id', 'customer_id', 'product_id', 'price']
            for field in required_fields:
                if field not in record:
                    errors.append(f"Record {i} missing required field: {field}")
    
    return {
        'valid': len(errors) == 0,
        'errors': errors
    }


def store_data_via_api(data_content: List[Dict[str, Any]], data_type: str, data_format: str) -> Dict[str, Any]:
    """
    Store data received via API.
    
    Args:
        data_content: Data to store
        data_type: Type of data
        data_format: Format of data
        
    Returns:
        Storage result
    """
    # Generate unique key
    timestamp = datetime.now().strftime('%Y/%m/%d/%H/%M/%S')
    file_id = str(uuid.uuid4())
    key = f"{data_type}/{timestamp}/{file_id}.{data_format}"
    
    # Store in S3
    if data_format == 'json':
        content = json.dumps(data_content, default=str)
    else:
        # For other formats, convert as needed
        content = json.dumps(data_content, default=str)
    
    s3_client.put_object(
        Bucket=CONFIG['raw_bucket'],
        Key=key,
        Body=content.encode('utf-8'),
        ContentType='application/json' if data_format == 'json' else 'text/plain'
    )
    
    return {
        'location': f"s3://{CONFIG['raw_bucket']}/{key}",
        'records_count': len(data_content),
        'file_size': len(content)
    }


def perform_scheduled_ingestion() -> Dict[str, Any]:
    """
    Perform scheduled ingestion tasks.
    
    Returns:
        Processing results
    """
    logger.info("Performing scheduled ingestion")
    
    results = {
        'tasks_completed': [],
        'errors': []
    }
    
    try:
        # Check for new files in source buckets
        source_buckets = ['external-data-source', 'partner-data-bucket']
        
        for bucket in source_buckets:
            try:
                # List objects in bucket
                response = s3_client.list_objects_v2(Bucket=bucket, MaxKeys=100)
                
                if 'Contents' in response:
                    for obj in response['Contents']:
                        # Process if file is recent (last hour)
                        if obj['LastModified'] > datetime.now(obj['LastModified'].tzinfo) - timedelta(hours=1):
                            process_result = process_s3_file(bucket, obj['Key'])
                            results['tasks_completed'].append(process_result)
                
            except Exception as e:
                logger.error(f"Failed to process bucket {bucket}", error=str(e))
                results['errors'].append(f"Bucket {bucket}: {str(e)}")
        
        # Trigger data quality checks
        trigger_data_quality_jobs()
        
        # Clean up old files
        cleanup_old_files()
        
    except Exception as e:
        logger.error("Scheduled ingestion failed", error=str(e))
        results['errors'].append(str(e))
    
    return results


def copy_s3_object(source_bucket: str, source_key: str, target_bucket: str, target_key: str) -> None:
    """
    Copy S3 object from source to target.
    
    Args:
        source_bucket: Source bucket
        source_key: Source key
        target_bucket: Target bucket
        target_key: Target key
    """
    logger.info("Copying S3 object", 
                source=f"s3://{source_bucket}/{source_key}",
                target=f"s3://{target_bucket}/{target_key}")
    
    copy_source = {'Bucket': source_bucket, 'Key': source_key}
    s3_client.copy_object(
        CopySource=copy_source,
        Bucket=target_bucket,
        Key=target_key
    )


def trigger_glue_job(data_type: str, s3_key: str) -> None:
    """
    Trigger Glue job for data processing.
    
    Args:
        data_type: Type of data
        s3_key: S3 key of the data
    """
    job_name = f"etl-{data_type}-job"
    
    try:
        response = glue_client.start_job_run(
            JobName=job_name,
            Arguments={
                '--s3_key': s3_key,
                '--data_type': data_type,
                '--raw_bucket': CONFIG['raw_bucket'],
                '--processed_bucket': CONFIG['processed_bucket']
            }
        )
        
        logger.info("Glue job triggered", 
                    job_name=job_name, 
                    run_id=response['JobRunId'])
        
    except Exception as e:
        logger.error("Failed to trigger Glue job", 
                    job_name=job_name, 
                    error=str(e))


def send_to_kinesis(data_type: str, s3_key: str) -> None:
    """
    Send data reference to Kinesis for real-time processing.
    
    Args:
        data_type: Type of data
        s3_key: S3 key of the data
    """
    try:
        record = {
            'data_type': data_type,
            's3_location': f"s3://{CONFIG['raw_bucket']}/{s3_key}",
            'timestamp': datetime.now().isoformat(),
            'event_type': 'data_ingestion'
        }
        
        kinesis_client.put_record(
            StreamName=CONFIG['kinesis_stream'],
            Data=json.dumps(record),
            PartitionKey=data_type
        )
        
        logger.info("Record sent to Kinesis", 
                    stream=CONFIG['kinesis_stream'],
                    data_type=data_type)
        
    except Exception as e:
        logger.error("Failed to send to Kinesis", 
                    stream=CONFIG['kinesis_stream'],
                    error=str(e))


def update_ingestion_metrics(source: str, key: str, result: Dict[str, Any]) -> None:
    """
    Update ingestion metrics in DynamoDB.
    
    Args:
        source: Data source
        key: Data key
        result: Processing result
    """
    try:
        timestamp = datetime.now().isoformat()
        
        item = {
            'source': source,
            'key': key,
            'timestamp': timestamp,
            'status': result.get('status', 'success'),
            'records_processed': result.get('records_processed', 0),
            'file_size': result.get('file_size', 0),
            'processing_time': result.get('processing_time', 0)
        }
        
        dynamodb_client.put_item(
            TableName=CONFIG['dynamodb_table'],
            Item={k: {'S': str(v)} for k, v in item.items()}
        )
        
        logger.info("Metrics updated", source=source, key=key)
        
    except Exception as e:
        logger.error("Failed to update metrics", 
                    source=source, 
                    key=key, 
                    error=str(e))


def trigger_data_quality_jobs() -> None:
    """Trigger data quality validation jobs."""
    try:
        # Trigger data quality job for each data type
        for data_type in CONFIG['data_types']:
            job_name = f"data-quality-{data_type}-job"
            
            glue_client.start_job_run(
                JobName=job_name,
                Arguments={
                    '--data_type': data_type,
                    '--raw_bucket': CONFIG['raw_bucket']
                }
            )
            
            logger.info("Data quality job triggered", job_name=job_name)
            
    except Exception as e:
        logger.error("Failed to trigger data quality jobs", error=str(e))


def cleanup_old_files() -> None:
    """Clean up old files based on retention policies."""
    try:
        # Define retention periods (in days)
        retention_policies = {
            'raw': 90,
            'processed': 365,
            'analytics': 2555  # 7 years
        }
        
        for bucket_type, retention_days in retention_policies.items():
            bucket_name = CONFIG.get(f'{bucket_type}_bucket')
            if bucket_name:
                cleanup_bucket_old_files(bucket_name, retention_days)
                
    except Exception as e:
        logger.error("Failed to cleanup old files", error=str(e))


def cleanup_bucket_old_files(bucket_name: str, retention_days: int) -> None:
    """
    Clean up old files in a bucket.
    
    Args:
        bucket_name: Bucket name
        retention_days: Retention period in days
    """
    cutoff_date = datetime.now() - timedelta(days=retention_days)
    
    try:
        response = s3_client.list_objects_v2(Bucket=bucket_name)
        
        if 'Contents' in response:
            for obj in response['Contents']:
                if obj['LastModified'].replace(tzinfo=None) < cutoff_date:
                    s3_client.delete_object(Bucket=bucket_name, Key=obj['Key'])
                    logger.info("Deleted old file", 
                               bucket=bucket_name, 
                               key=obj['Key'])
                               
    except Exception as e:
        logger.error("Failed to cleanup bucket", 
                    bucket=bucket_name, 
                    error=str(e))


def process_from_source(source_location: str, data_type: str, data_format: str) -> Dict[str, Any]:
    """
    Process data from source location.
    
    Args:
        source_location: Source location (S3 URI, HTTP URL, etc.)
        data_type: Type of data
        data_format: Format of data
        
    Returns:
        Processing result
    """
    # Implementation for processing from various sources
    # This would handle S3, HTTP, FTP, etc.
    return {
        'source': source_location,
        'data_type': data_type,
        'format': data_format,
        'status': 'processed'
    }


def process_embedded_data(data_content: List[Dict[str, Any]], data_type: str, data_format: str) -> Dict[str, Any]:
    """
    Process embedded data.
    
    Args:
        data_content: Embedded data content
        data_type: Type of data
        data_format: Format of data
        
    Returns:
        Processing result
    """
    # Store embedded data
    storage_result = store_data_via_api(data_content, data_type, data_format)
    
    return {
        'data_type': data_type,
        'format': data_format,
        'records_processed': len(data_content),
        'storage_location': storage_result['location']
    } 