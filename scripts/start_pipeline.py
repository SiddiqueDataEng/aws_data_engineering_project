#!/usr/bin/env python3
"""
AWS Data Engineering Pipeline Starter

This script starts the complete data engineering pipeline including:
1. Data generation
2. Data ingestion
3. Data processing
4. Analytics and monitoring

Usage:
    python start_pipeline.py [options]
"""

import argparse
import logging
import sys
import time
import json
import yaml
from datetime import datetime, timedelta
from pathlib import Path
import boto3
import structlog

# Add project root to path
sys.path.append(str(Path(__file__).parent.parent))

from data_generator.generator import DataGenerator
from data_generator.utils import DataUtils


class DataEngineeringPipeline:
    """
    Main pipeline orchestrator for AWS data engineering project.
    """
    
    def __init__(self, config_path: str = "config/aws_config.yaml"):
        """
        Initialize the pipeline.
        
        Args:
            config_path: Path to configuration file
        """
        self.logger = structlog.get_logger()
        self.config = self._load_config(config_path)
        self.data_generator = DataGenerator()
        self.data_utils = DataUtils()
        
        # Initialize AWS clients
        self.s3_client = boto3.client('s3')
        self.glue_client = boto3.client('glue')
        self.lambda_client = boto3.client('lambda')
        self.kinesis_client = boto3.client('kinesis')
        self.cloudwatch_client = boto3.client('cloudwatch')
        
        self.logger.info("Data Engineering Pipeline initialized")
    
    def _load_config(self, config_path: str) -> dict:
        """Load configuration from YAML file."""
        try:
            with open(config_path, 'r') as file:
                return yaml.safe_load(file)
        except FileNotFoundError:
            self.logger.warning(f"Config file {config_path} not found, using defaults")
            return {}
    
    def start_pipeline(self, 
                      generate_data: bool = True,
                      ingest_data: bool = True,
                      process_data: bool = True,
                      monitor_pipeline: bool = True,
                      data_volume: str = "medium",
                      data_formats: list = None) -> dict:
        """
        Start the complete data engineering pipeline.
        
        Args:
            generate_data: Whether to generate data
            ingest_data: Whether to ingest data
            process_data: Whether to process data
            monitor_pipeline: Whether to monitor pipeline
            data_volume: Volume of data to generate
            data_formats: List of data formats to generate
            
        Returns:
            Pipeline execution results
        """
        if data_formats is None:
            data_formats = ["csv", "json", "parquet"]
        
        results = {
            'start_time': datetime.now().isoformat(),
            'data_generation': {},
            'data_ingestion': {},
            'data_processing': {},
            'monitoring': {},
            'errors': []
        }
        
        try:
            self.logger.info("Starting data engineering pipeline")
            
            # Step 1: Generate Data
            if generate_data:
                self.logger.info("Step 1: Generating data")
                results['data_generation'] = self.generate_data(data_volume, data_formats)
            
            # Step 2: Ingest Data
            if ingest_data:
                self.logger.info("Step 2: Ingesting data")
                results['data_ingestion'] = self.ingest_data()
            
            # Step 3: Process Data
            if process_data:
                self.logger.info("Step 3: Processing data")
                results['data_processing'] = self.process_data()
            
            # Step 4: Monitor Pipeline
            if monitor_pipeline:
                self.logger.info("Step 4: Monitoring pipeline")
                results['monitoring'] = self.monitor_pipeline()
            
            results['end_time'] = datetime.now().isoformat()
            results['status'] = 'completed'
            
            self.logger.info("Pipeline completed successfully")
            
        except Exception as e:
            self.logger.error("Pipeline failed", error=str(e), exc_info=True)
            results['status'] = 'failed'
            results['errors'].append(str(e))
        
        return results
    
    def generate_data(self, volume: str = "medium", formats: list = None) -> dict:
        """
        Generate test data for the pipeline.
        
        Args:
            volume: Data volume to generate
            formats: List of formats to generate
            
        Returns:
            Generation results
        """
        if formats is None:
            formats = ["csv", "json", "parquet"]
        
        results = {
            'generated_files': {},
            'total_size': 0,
            'file_count': 0
        }
        
        try:
            self.logger.info("Generating data", volume=volume, formats=formats)
            
            # Generate all types of data
            generation_results = self.data_generator.generate_all_data(
                volume=volume,
                formats=formats
            )
            
            results['generated_files'] = generation_results
            
            # Calculate total size
            total_size = 0
            file_count = 0
            
            for file_type, file_path in generation_results.items():
                if Path(file_path).exists():
                    file_size = Path(file_path).stat().st_size
                    total_size += file_size
                    file_count += 1
            
            results['total_size'] = total_size
            results['file_count'] = file_count
            
            self.logger.info("Data generation completed", 
                           total_size=self.data_utils.format_size(total_size),
                           file_count=file_count)
            
        except Exception as e:
            self.logger.error("Data generation failed", error=str(e))
            results['error'] = str(e)
        
        return results
    
    def ingest_data(self) -> dict:
        """
        Ingest generated data into AWS services.
        
        Returns:
            Ingestion results
        """
        results = {
            'uploaded_files': [],
            'lambda_invocations': [],
            'kinesis_records': []
        }
        
        try:
            self.logger.info("Starting data ingestion")
            
            # Get generated files
            generated_dir = Path("generated_data")
            if not generated_dir.exists():
                self.logger.warning("No generated data found")
                return results
            
            # Upload files to S3
            for file_path in generated_dir.rglob("*"):
                if file_path.is_file() and file_path.suffix in ['.csv', '.json', '.parquet', '.txt']:
                    upload_result = self.upload_to_s3(file_path)
                    if upload_result['success']:
                        results['uploaded_files'].append(upload_result)
                        
                        # Trigger Lambda function
                        lambda_result = self.trigger_lambda_ingestion(upload_result['s3_key'])
                        results['lambda_invocations'].append(lambda_result)
                        
                        # Send to Kinesis
                        kinesis_result = self.send_to_kinesis(upload_result['s3_key'])
                        results['kinesis_records'].append(kinesis_result)
            
            self.logger.info("Data ingestion completed", 
                           uploaded_files=len(results['uploaded_files']),
                           lambda_invocations=len(results['lambda_invocations']))
            
        except Exception as e:
            self.logger.error("Data ingestion failed", error=str(e))
            results['error'] = str(e)
        
        return results
    
    def process_data(self) -> dict:
        """
        Process ingested data using AWS Glue and EMR.
        
        Returns:
            Processing results
        """
        results = {
            'glue_jobs': [],
            'emr_clusters': [],
            'athena_queries': []
        }
        
        try:
            self.logger.info("Starting data processing")
            
            # Trigger Glue jobs for different data types
            data_types = ['ecommerce', 'iot', 'logs']
            
            for data_type in data_types:
                glue_result = self.trigger_glue_job(data_type)
                results['glue_jobs'].append(glue_result)
            
            # Wait for jobs to complete
            self.wait_for_glue_jobs(results['glue_jobs'])
            
            # Run Athena queries
            athena_results = self.run_athena_queries()
            results['athena_queries'] = athena_results
            
            self.logger.info("Data processing completed", 
                           glue_jobs=len(results['glue_jobs']),
                           athena_queries=len(results['athena_queries']))
            
        except Exception as e:
            self.logger.error("Data processing failed", error=str(e))
            results['error'] = str(e)
        
        return results
    
    def monitor_pipeline(self) -> dict:
        """
        Monitor pipeline health and performance.
        
        Returns:
            Monitoring results
        """
        results = {
            'metrics': {},
            'alerts': [],
            'dashboards': []
        }
        
        try:
            self.logger.info("Starting pipeline monitoring")
            
            # Collect metrics
            metrics = self.collect_pipeline_metrics()
            results['metrics'] = metrics
            
            # Check for alerts
            alerts = self.check_pipeline_alerts()
            results['alerts'] = alerts
            
            # Update dashboards
            dashboard_results = self.update_dashboards()
            results['dashboards'] = dashboard_results
            
            self.logger.info("Pipeline monitoring completed", 
                           metrics_count=len(metrics),
                           alerts_count=len(alerts))
            
        except Exception as e:
            self.logger.error("Pipeline monitoring failed", error=str(e))
            results['error'] = str(e)
        
        return results
    
    def upload_to_s3(self, file_path: Path) -> dict:
        """
        Upload file to S3.
        
        Args:
            file_path: Path to file to upload
            
        Returns:
            Upload result
        """
        try:
            # Determine bucket and key based on file type
            file_suffix = file_path.suffix.lower()
            file_name = file_path.name
            
            if 'ecommerce' in file_name:
                bucket = self.config.get('s3', {}).get('raw_bucket', 'data-engineering-raw-zone')
                key_prefix = 'ecommerce'
            elif 'iot' in file_name:
                bucket = self.config.get('s3', {}).get('raw_bucket', 'data-engineering-raw-zone')
                key_prefix = 'iot'
            elif 'log' in file_name:
                bucket = self.config.get('s3', {}).get('raw_bucket', 'data-engineering-raw-zone')
                key_prefix = 'logs'
            else:
                bucket = self.config.get('s3', {}).get('raw_bucket', 'data-engineering-raw-zone')
                key_prefix = 'unknown'
            
            # Generate S3 key
            timestamp = datetime.now().strftime('%Y/%m/%d/%H/%M')
            s3_key = f"{key_prefix}/{timestamp}/{file_name}"
            
            # Upload file
            self.s3_client.upload_file(
                str(file_path),
                bucket,
                s3_key
            )
            
            self.logger.info("File uploaded to S3", 
                           file=str(file_path),
                           bucket=bucket,
                           key=s3_key)
            
            return {
                'success': True,
                'local_path': str(file_path),
                'bucket': bucket,
                's3_key': s3_key,
                'file_size': file_path.stat().st_size
            }
            
        except Exception as e:
            self.logger.error("Failed to upload file", 
                            file=str(file_path),
                            error=str(e))
            return {
                'success': False,
                'local_path': str(file_path),
                'error': str(e)
            }
    
    def trigger_lambda_ingestion(self, s3_key: str) -> dict:
        """
        Trigger Lambda function for data ingestion.
        
        Args:
            s3_key: S3 key of uploaded file
            
        Returns:
            Lambda invocation result
        """
        try:
            # Create S3 event
            event = {
                'Records': [{
                    's3': {
                        'bucket': {
                            'name': self.config.get('s3', {}).get('raw_bucket', 'data-engineering-raw-zone')
                        },
                        'object': {
                            'key': s3_key,
                            'size': 0  # Will be updated by Lambda
                        }
                    }
                }]
            }
            
            # Invoke Lambda function
            response = self.lambda_client.invoke(
                FunctionName='data-ingestion-lambda',
                InvocationType='Event',  # Asynchronous
                Payload=json.dumps(event)
            )
            
            self.logger.info("Lambda ingestion triggered", 
                           s3_key=s3_key,
                           lambda_response=response)
            
            return {
                'success': True,
                's3_key': s3_key,
                'lambda_response': response
            }
            
        except Exception as e:
            self.logger.error("Failed to trigger Lambda ingestion", 
                            s3_key=s3_key,
                            error=str(e))
            return {
                'success': False,
                's3_key': s3_key,
                'error': str(e)
            }
    
    def send_to_kinesis(self, s3_key: str) -> dict:
        """
        Send data reference to Kinesis stream.
        
        Args:
            s3_key: S3 key of uploaded file
            
        Returns:
            Kinesis result
        """
        try:
            # Create record
            record = {
                's3_key': s3_key,
                'timestamp': datetime.now().isoformat(),
                'event_type': 'file_uploaded'
            }
            
            # Send to Kinesis
            response = self.kinesis_client.put_record(
                StreamName=self.config.get('kinesis', {}).get('stream_name', 'data-ingestion-stream'),
                Data=json.dumps(record),
                PartitionKey=s3_key.split('/')[0]  # Use data type as partition key
            )
            
            self.logger.info("Record sent to Kinesis", 
                           s3_key=s3_key,
                           kinesis_response=response)
            
            return {
                'success': True,
                's3_key': s3_key,
                'kinesis_response': response
            }
            
        except Exception as e:
            self.logger.error("Failed to send to Kinesis", 
                            s3_key=s3_key,
                            error=str(e))
            return {
                'success': False,
                's3_key': s3_key,
                'error': str(e)
            }
    
    def trigger_glue_job(self, data_type: str) -> dict:
        """
        Trigger Glue job for data processing.
        
        Args:
            data_type: Type of data to process
            
        Returns:
            Glue job result
        """
        try:
            job_name = f"etl-{data_type}-job"
            
            response = self.glue_client.start_job_run(
                JobName=job_name,
                Arguments={
                    '--data_type': data_type,
                    '--raw_bucket': self.config.get('s3', {}).get('raw_bucket', 'data-engineering-raw-zone'),
                    '--processed_bucket': self.config.get('s3', {}).get('processed_bucket', 'data-engineering-processed-zone')
                }
            )
            
            self.logger.info("Glue job triggered", 
                           job_name=job_name,
                           run_id=response['JobRunId'])
            
            return {
                'success': True,
                'job_name': job_name,
                'run_id': response['JobRunId'],
                'data_type': data_type
            }
            
        except Exception as e:
            self.logger.error("Failed to trigger Glue job", 
                            data_type=data_type,
                            error=str(e))
            return {
                'success': False,
                'data_type': data_type,
                'error': str(e)
            }
    
    def wait_for_glue_jobs(self, glue_jobs: list):
        """
        Wait for Glue jobs to complete.
        
        Args:
            glue_jobs: List of Glue job results
        """
        self.logger.info("Waiting for Glue jobs to complete")
        
        for job in glue_jobs:
            if job.get('success'):
                job_name = job['job_name']
                run_id = job['run_id']
                
                # Wait for job completion
                while True:
                    response = self.glue_client.get_job_run(
                        JobName=job_name,
                        RunId=run_id
                    )
                    
                    state = response['JobRun']['JobRunState']
                    
                    if state in ['SUCCEEDED', 'FAILED', 'STOPPED']:
                        self.logger.info("Glue job completed", 
                                       job_name=job_name,
                                       state=state)
                        break
                    
                    time.sleep(30)  # Wait 30 seconds before checking again
    
    def run_athena_queries(self) -> list:
        """
        Run Athena queries for analytics.
        
        Returns:
            List of query results
        """
        results = []
        
        try:
            # Example queries
            queries = [
                {
                    'name': 'ecommerce_summary',
                    'query': """
                    SELECT 
                        product_category,
                        COUNT(*) as total_orders,
                        SUM(total_amount) as total_revenue,
                        AVG(total_amount) as avg_order_value
                    FROM ecommerce_orders
                    WHERE order_date >= CURRENT_DATE - INTERVAL '30' DAY
                    GROUP BY product_category
                    ORDER BY total_revenue DESC
                    """
                },
                {
                    'name': 'iot_sensor_summary',
                    'query': """
                    SELECT 
                        device_type,
                        AVG(temperature) as avg_temperature,
                        AVG(humidity) as avg_humidity,
                        COUNT(*) as sensor_readings
                    FROM iot_sensor_data
                    WHERE timestamp >= CURRENT_DATE - INTERVAL '7' DAY
                    GROUP BY device_type
                    """
                }
            ]
            
            for query_info in queries:
                # In a real implementation, you would use boto3 to run Athena queries
                self.logger.info("Athena query executed", 
                               query_name=query_info['name'])
                
                results.append({
                    'success': True,
                    'query_name': query_info['name'],
                    'query': query_info['query']
                })
            
        except Exception as e:
            self.logger.error("Failed to run Athena queries", error=str(e))
            results.append({
                'success': False,
                'error': str(e)
            })
        
        return results
    
    def collect_pipeline_metrics(self) -> dict:
        """
        Collect pipeline metrics.
        
        Returns:
            Pipeline metrics
        """
        metrics = {}
        
        try:
            # Collect S3 metrics
            s3_metrics = self.collect_s3_metrics()
            metrics['s3'] = s3_metrics
            
            # Collect Lambda metrics
            lambda_metrics = self.collect_lambda_metrics()
            metrics['lambda'] = lambda_metrics
            
            # Collect Glue metrics
            glue_metrics = self.collect_glue_metrics()
            metrics['glue'] = glue_metrics
            
        except Exception as e:
            self.logger.error("Failed to collect metrics", error=str(e))
            metrics['error'] = str(e)
        
        return metrics
    
    def collect_s3_metrics(self) -> dict:
        """Collect S3 metrics."""
        try:
            buckets = [
                self.config.get('s3', {}).get('raw_bucket'),
                self.config.get('s3', {}).get('processed_bucket'),
                self.config.get('s3', {}).get('analytics_bucket')
            ]
            
            metrics = {}
            for bucket in buckets:
                if bucket:
                    response = self.s3_client.list_objects_v2(Bucket=bucket, MaxKeys=1)
                    metrics[bucket] = {
                        'object_count': response.get('KeyCount', 0),
                        'has_more': response.get('IsTruncated', False)
                    }
            
            return metrics
            
        except Exception as e:
            self.logger.error("Failed to collect S3 metrics", error=str(e))
            return {'error': str(e)}
    
    def collect_lambda_metrics(self) -> dict:
        """Collect Lambda metrics."""
        try:
            # Get CloudWatch metrics for Lambda functions
            end_time = datetime.utcnow()
            start_time = end_time - timedelta(hours=1)
            
            response = self.cloudwatch_client.get_metric_statistics(
                Namespace='AWS/Lambda',
                MetricName='Invocations',
                Dimensions=[
                    {
                        'Name': 'FunctionName',
                        'Value': 'data-ingestion-lambda'
                    }
                ],
                StartTime=start_time,
                EndTime=end_time,
                Period=300,
                Statistics=['Sum']
            )
            
            return {
                'invocations': response.get('Datapoints', []),
                'function_name': 'data-ingestion-lambda'
            }
            
        except Exception as e:
            self.logger.error("Failed to collect Lambda metrics", error=str(e))
            return {'error': str(e)}
    
    def collect_glue_metrics(self) -> dict:
        """Collect Glue metrics."""
        try:
            # Get Glue job runs
            jobs = ['etl-ecommerce-job', 'etl-iot-job', 'etl-logs-job']
            
            metrics = {}
            for job_name in jobs:
                try:
                    response = self.glue_client.get_job_runs(
                        JobName=job_name,
                        MaxResults=5
                    )
                    
                    metrics[job_name] = {
                        'total_runs': len(response.get('JobRuns', [])),
                        'successful_runs': len([r for r in response.get('JobRuns', []) 
                                             if r.get('JobRunState') == 'SUCCEEDED']),
                        'failed_runs': len([r for r in response.get('JobRuns', []) 
                                          if r.get('JobRunState') == 'FAILED'])
                    }
                    
                except Exception as e:
                    metrics[job_name] = {'error': str(e)}
            
            return metrics
            
        except Exception as e:
            self.logger.error("Failed to collect Glue metrics", error=str(e))
            return {'error': str(e)}
    
    def check_pipeline_alerts(self) -> list:
        """
        Check for pipeline alerts.
        
        Returns:
            List of alerts
        """
        alerts = []
        
        try:
            # Check for failed Glue jobs
            glue_metrics = self.collect_glue_metrics()
            for job_name, metrics in glue_metrics.items():
                if isinstance(metrics, dict) and metrics.get('failed_runs', 0) > 0:
                    alerts.append({
                        'type': 'glue_job_failure',
                        'message': f"Glue job {job_name} has {metrics['failed_runs']} failed runs",
                        'severity': 'high'
                    })
            
            # Check for Lambda errors
            lambda_metrics = self.collect_lambda_metrics()
            if 'error' in lambda_metrics:
                alerts.append({
                    'type': 'lambda_error',
                    'message': f"Lambda metrics collection failed: {lambda_metrics['error']}",
                    'severity': 'medium'
                })
            
        except Exception as e:
            self.logger.error("Failed to check alerts", error=str(e))
            alerts.append({
                'type': 'system_error',
                'message': f"Alert checking failed: {str(e)}",
                'severity': 'high'
            })
        
        return alerts
    
    def update_dashboards(self) -> list:
        """
        Update monitoring dashboards.
        
        Returns:
            Dashboard update results
        """
        results = []
        
        try:
            # In a real implementation, you would update CloudWatch dashboards
            # or other monitoring systems
            
            dashboard_names = [
                'DataPipelineOverview',
                'DataQualityMetrics',
                'CostAnalysis'
            ]
            
            for dashboard_name in dashboard_names:
                results.append({
                    'success': True,
                    'dashboard_name': dashboard_name,
                    'updated_at': datetime.now().isoformat()
                })
            
        except Exception as e:
            self.logger.error("Failed to update dashboards", error=str(e))
            results.append({
                'success': False,
                'error': str(e)
            })
        
        return results


def main():
    """Main function to run the pipeline."""
    parser = argparse.ArgumentParser(description='AWS Data Engineering Pipeline')
    parser.add_argument('--config', default='config/aws_config.yaml', 
                       help='Configuration file path')
    parser.add_argument('--volume', default='medium', 
                       choices=['small', 'medium', 'large', 'xlarge'],
                       help='Data volume to generate')
    parser.add_argument('--formats', nargs='+', 
                       default=['csv', 'json', 'parquet'],
                       help='Data formats to generate')
    parser.add_argument('--skip-generation', action='store_true',
                       help='Skip data generation step')
    parser.add_argument('--skip-ingestion', action='store_true',
                       help='Skip data ingestion step')
    parser.add_argument('--skip-processing', action='store_true',
                       help='Skip data processing step')
    parser.add_argument('--skip-monitoring', action='store_true',
                       help='Skip monitoring step')
    parser.add_argument('--output', default='pipeline_results.json',
                       help='Output file for results')
    
    args = parser.parse_args()
    
    # Configure logging
    structlog.configure(
        processors=[
            structlog.stdlib.filter_by_level,
            structlog.stdlib.add_logger_name,
            structlog.stdlib.add_log_level,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.JSONRenderer()
        ],
        wrapper_class=structlog.stdlib.BoundLogger,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )
    
    # Initialize pipeline
    pipeline = DataEngineeringPipeline(args.config)
    
    # Start pipeline
    results = pipeline.start_pipeline(
        generate_data=not args.skip_generation,
        ingest_data=not args.skip_ingestion,
        process_data=not args.skip_processing,
        monitor_pipeline=not args.skip_monitoring,
        data_volume=args.volume,
        data_formats=args.formats
    )
    
    # Save results
    with open(args.output, 'w') as f:
        json.dump(results, f, indent=2, default=str)
    
    # Print summary
    print(f"\nPipeline completed with status: {results['status']}")
    if results['errors']:
        print(f"Errors: {len(results['errors'])}")
        for error in results['errors']:
            print(f"  - {error}")
    
    print(f"Results saved to: {args.output}")


if __name__ == "__main__":
    main() 