#!/usr/bin/env python3
"""
AWS Data Engineering Pipeline Deployment Script

This script deploys the complete data engineering pipeline including:
1. Infrastructure (Terraform)
2. Lambda functions
3. Glue jobs
4. Monitoring and alerting
5. Data generation and testing

Usage:
    python deploy_pipeline.py [options]
"""

import argparse
import subprocess
import sys
import os
import json
import yaml
import time
import boto3
import logging
from pathlib import Path
from typing import Dict, List, Any, Optional
import structlog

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

logger = structlog.get_logger()


class PipelineDeployer:
    """
    Main deployment orchestrator for the AWS data engineering pipeline.
    """
    
    def __init__(self, config_path: str = "config/aws_config.yaml"):
        """
        Initialize the pipeline deployer.
        
        Args:
            config_path: Path to configuration file
        """
        self.config_path = config_path
        self.config = self._load_config()
        self.project_root = Path(__file__).parent.parent
        
        # Initialize AWS clients
        self.s3_client = boto3.client('s3')
        self.lambda_client = boto3.client('lambda')
        self.glue_client = boto3.client('glue')
        self.cloudwatch_client = boto3.client('cloudwatch')
        self.iam_client = boto3.client('iam')
        
        logger.info("Pipeline deployer initialized", config_path=config_path)
    
    def _load_config(self) -> Dict[str, Any]:
        """Load configuration from YAML file."""
        try:
            with open(self.config_path, 'r') as file:
                return yaml.safe_load(file)
        except FileNotFoundError:
            logger.warning(f"Config file {self.config_path} not found, using defaults")
            return {}
    
    def deploy_pipeline(self, 
                       deploy_infrastructure: bool = True,
                       deploy_lambda: bool = True,
                       deploy_glue: bool = True,
                       deploy_monitoring: bool = True,
                       generate_test_data: bool = True,
                       run_tests: bool = True) -> Dict[str, Any]:
        """
        Deploy the complete data engineering pipeline.
        
        Args:
            deploy_infrastructure: Deploy infrastructure with Terraform
            deploy_lambda: Deploy Lambda functions
            deploy_glue: Deploy Glue jobs
            deploy_monitoring: Deploy monitoring and alerting
            generate_test_data: Generate test data
            run_tests: Run deployment tests
            
        Returns:
            Deployment results
        """
        results = {
            'start_time': time.time(),
            'infrastructure': {},
            'lambda_functions': {},
            'glue_jobs': {},
            'monitoring': {},
            'test_data': {},
            'tests': {},
            'errors': []
        }
        
        try:
            logger.info("Starting pipeline deployment")
            
            # Step 1: Deploy Infrastructure
            if deploy_infrastructure:
                logger.info("Step 1: Deploying infrastructure")
                results['infrastructure'] = self.deploy_infrastructure()
            
            # Step 2: Deploy Lambda Functions
            if deploy_lambda:
                logger.info("Step 2: Deploying Lambda functions")
                results['lambda_functions'] = self.deploy_lambda_functions()
            
            # Step 3: Deploy Glue Jobs
            if deploy_glue:
                logger.info("Step 3: Deploying Glue jobs")
                results['glue_jobs'] = self.deploy_glue_jobs()
            
            # Step 4: Deploy Monitoring
            if deploy_monitoring:
                logger.info("Step 4: Deploying monitoring and alerting")
                results['monitoring'] = self.deploy_monitoring()
            
            # Step 5: Generate Test Data
            if generate_test_data:
                logger.info("Step 5: Generating test data")
                results['test_data'] = self.generate_test_data()
            
            # Step 6: Run Tests
            if run_tests:
                logger.info("Step 6: Running deployment tests")
                results['tests'] = self.run_deployment_tests()
            
            results['end_time'] = time.time()
            results['duration'] = results['end_time'] - results['start_time']
            results['status'] = 'completed'
            
            logger.info("Pipeline deployment completed successfully")
            
        except Exception as e:
            logger.error("Pipeline deployment failed", error=str(e), exc_info=True)
            results['status'] = 'failed'
            results['errors'].append(str(e))
        
        return results
    
    def deploy_infrastructure(self) -> Dict[str, Any]:
        """
        Deploy infrastructure using Terraform.
        
        Returns:
            Infrastructure deployment results
        """
        results = {
            'terraform_output': {},
            'resources_created': [],
            'errors': []
        }
        
        try:
            # Change to infrastructure directory
            infra_dir = self.project_root / "infrastructure" / "terraform"
            
            if not infra_dir.exists():
                raise FileNotFoundError(f"Infrastructure directory not found: {infra_dir}")
            
            # Initialize Terraform
            logger.info("Initializing Terraform")
            subprocess.run(
                ["terraform", "init"],
                cwd=infra_dir,
                check=True,
                capture_output=True,
                text=True
            )
            
            # Plan Terraform deployment
            logger.info("Planning Terraform deployment")
            plan_result = subprocess.run(
                ["terraform", "plan", "-out=tfplan"],
                cwd=infra_dir,
                check=True,
                capture_output=True,
                text=True
            )
            
            results['terraform_output']['plan'] = plan_result.stdout
            
            # Apply Terraform deployment
            logger.info("Applying Terraform deployment")
            apply_result = subprocess.run(
                ["terraform", "apply", "tfplan"],
                cwd=infra_dir,
                check=True,
                capture_output=True,
                text=True
            )
            
            results['terraform_output']['apply'] = apply_result.stdout
            
            # Get Terraform outputs
            output_result = subprocess.run(
                ["terraform", "output", "-json"],
                cwd=infra_dir,
                check=True,
                capture_output=True,
                text=True
            )
            
            outputs = json.loads(output_result.stdout)
            results['terraform_output']['outputs'] = outputs
            
            # Extract resource information
            for output_name, output_value in outputs.items():
                if isinstance(output_value, dict) and 'value' in output_value:
                    results['resources_created'].append({
                        'name': output_name,
                        'value': output_value['value']
                    })
            
            logger.info("Infrastructure deployment completed")
            
        except subprocess.CalledProcessError as e:
            logger.error("Terraform deployment failed", error=e.stderr)
            results['errors'].append(f"Terraform error: {e.stderr}")
        except Exception as e:
            logger.error("Infrastructure deployment failed", error=str(e))
            results['errors'].append(str(e))
        
        return results
    
    def deploy_lambda_functions(self) -> Dict[str, Any]:
        """
        Deploy Lambda functions.
        
        Returns:
            Lambda deployment results
        """
        results = {
            'functions_deployed': [],
            'errors': []
        }
        
        try:
            lambda_dir = self.project_root / "lambda_functions"
            
            if not lambda_dir.exists():
                raise FileNotFoundError(f"Lambda functions directory not found: {lambda_dir}")
            
            # Deploy each Lambda function
            for function_dir in lambda_dir.iterdir():
                if function_dir.is_dir() and (function_dir / "requirements.txt").exists():
                    function_name = function_dir.name
                    logger.info(f"Deploying Lambda function: {function_name}")
                    
                    try:
                        # Install dependencies
                        subprocess.run(
                            ["pip", "install", "-r", "requirements.txt", "-t", "."],
                            cwd=function_dir,
                            check=True,
                            capture_output=True
                        )
                        
                        # Create deployment package
                        zip_file = function_dir / f"{function_name}.zip"
                        subprocess.run(
                            ["zip", "-r", str(zip_file), "."],
                            cwd=function_dir,
                            check=True,
                            capture_output=True
                        )
                        
                        # Update Lambda function
                        with open(zip_file, 'rb') as f:
                            self.lambda_client.update_function_code(
                                FunctionName=f"data-engineering-{function_name}",
                                ZipFile=f.read()
                            )
                        
                        results['functions_deployed'].append({
                            'name': function_name,
                            'zip_file': str(zip_file),
                            'status': 'deployed'
                        })
                        
                        logger.info(f"Lambda function {function_name} deployed successfully")
                        
                    except Exception as e:
                        logger.error(f"Failed to deploy Lambda function {function_name}", error=str(e))
                        results['errors'].append(f"{function_name}: {str(e)}")
            
            logger.info("Lambda functions deployment completed")
            
        except Exception as e:
            logger.error("Lambda functions deployment failed", error=str(e))
            results['errors'].append(str(e))
        
        return results
    
    def deploy_glue_jobs(self) -> Dict[str, Any]:
        """
        Deploy Glue jobs.
        
        Returns:
            Glue deployment results
        """
        results = {
            'jobs_deployed': [],
            'errors': []
        }
        
        try:
            glue_dir = self.project_root / "glue_jobs"
            
            if not glue_dir.exists():
                raise FileNotFoundError(f"Glue jobs directory not found: {glue_dir}")
            
            # Upload Glue scripts to S3
            s3_bucket = self.config.get('s3', {}).get('analytics_bucket', 'data-engineering-analytics-zone')
            
            for job_dir in glue_dir.rglob("*.py"):
                if job_dir.is_file():
                    job_name = job_dir.stem
                    s3_key = f"glue-scripts/{job_name}.py"
                    
                    logger.info(f"Uploading Glue script: {job_name}")
                    
                    try:
                        # Upload script to S3
                        with open(job_dir, 'rb') as f:
                            self.s3_client.put_object(
                                Bucket=s3_bucket,
                                Key=s3_key,
                                Body=f.read()
                            )
                        
                        # Update Glue job
                        self.glue_client.update_job(
                            JobName=f"data-engineering-{job_name}",
                            JobUpdate={
                                'Command': {
                                    'ScriptLocation': f"s3://{s3_bucket}/{s3_key}"
                                }
                            }
                        )
                        
                        results['jobs_deployed'].append({
                            'name': job_name,
                            's3_location': f"s3://{s3_bucket}/{s3_key}",
                            'status': 'deployed'
                        })
                        
                        logger.info(f"Glue job {job_name} deployed successfully")
                        
                    except Exception as e:
                        logger.error(f"Failed to deploy Glue job {job_name}", error=str(e))
                        results['errors'].append(f"{job_name}: {str(e)}")
            
            logger.info("Glue jobs deployment completed")
            
        except Exception as e:
            logger.error("Glue jobs deployment failed", error=str(e))
            results['errors'].append(str(e))
        
        return results
    
    def deploy_monitoring(self) -> Dict[str, Any]:
        """
        Deploy monitoring and alerting.
        
        Returns:
            Monitoring deployment results
        """
        results = {
            'dashboards_created': [],
            'alarms_created': [],
            'errors': []
        }
        
        try:
            monitoring_dir = self.project_root / "monitoring"
            
            if not monitoring_dir.exists():
                raise FileNotFoundError(f"Monitoring directory not found: {monitoring_dir}")
            
            # Deploy CloudWatch dashboards
            dashboard_dir = monitoring_dir / "cloudwatch_dashboards"
            
            if dashboard_dir.exists():
                for dashboard_file in dashboard_dir.glob("*.json"):
                    dashboard_name = dashboard_file.stem
                    
                    logger.info(f"Creating CloudWatch dashboard: {dashboard_name}")
                    
                    try:
                        with open(dashboard_file, 'r') as f:
                            dashboard_body = f.read()
                        
                        self.cloudwatch_client.put_dashboard(
                            DashboardName=f"data-engineering-{dashboard_name}",
                            DashboardBody=dashboard_body
                        )
                        
                        results['dashboards_created'].append({
                            'name': dashboard_name,
                            'status': 'created'
                        })
                        
                        logger.info(f"Dashboard {dashboard_name} created successfully")
                        
                    except Exception as e:
                        logger.error(f"Failed to create dashboard {dashboard_name}", error=str(e))
                        results['errors'].append(f"{dashboard_name}: {str(e)}")
            
            # Create CloudWatch alarms
            alarms = self._create_cloudwatch_alarms()
            results['alarms_created'] = alarms
            
            logger.info("Monitoring deployment completed")
            
        except Exception as e:
            logger.error("Monitoring deployment failed", error=str(e))
            results['errors'].append(str(e))
        
        return results
    
    def _create_cloudwatch_alarms(self) -> List[Dict[str, Any]]:
        """
        Create CloudWatch alarms for monitoring.
        
        Returns:
            List of created alarms
        """
        alarms = []
        
        try:
            # Lambda error alarm
            self.cloudwatch_client.put_metric_alarm(
                AlarmName="data-engineering-lambda-errors",
                ComparisonOperator="GreaterThanThreshold",
                EvaluationPeriods=2,
                MetricName="Errors",
                Namespace="AWS/Lambda",
                Period=300,
                Statistic="Sum",
                Threshold=5,
                AlarmDescription="Lambda function errors",
                Dimensions=[
                    {
                        'Name': 'FunctionName',
                        'Value': 'data-engineering-data-ingestion'
                    }
                ]
            )
            alarms.append({
                'name': 'lambda-errors',
                'status': 'created'
            })
            
            # Glue job failure alarm
            self.cloudwatch_client.put_metric_alarm(
                AlarmName="data-engineering-glue-job-failures",
                ComparisonOperator="GreaterThanThreshold",
                EvaluationPeriods=1,
                MetricName="glue.driver.aggregate.elapsedTime",
                Namespace="AWS/Glue",
                Period=300,
                Statistic="Sum",
                Threshold=3600,
                AlarmDescription="Glue job taking too long",
                Dimensions=[
                    {
                        'Name': 'JobName',
                        'Value': 'data-engineering-etl-ecommerce-job'
                    }
                ]
            )
            alarms.append({
                'name': 'glue-job-failures',
                'status': 'created'
            })
            
            # S3 bucket size alarm
            self.cloudwatch_client.put_metric_alarm(
                AlarmName="data-engineering-s3-bucket-size",
                ComparisonOperator="GreaterThanThreshold",
                EvaluationPeriods=1,
                MetricName="BucketSizeBytes",
                Namespace="AWS/S3",
                Period=3600,
                Statistic="Average",
                Threshold=107374182400,  # 100 GB
                AlarmDescription="S3 bucket size too large",
                Dimensions=[
                    {
                        'Name': 'BucketName',
                        'Value': 'data-engineering-raw-zone'
                    }
                ]
            )
            alarms.append({
                'name': 's3-bucket-size',
                'status': 'created'
            })
            
        except Exception as e:
            logger.error("Failed to create CloudWatch alarms", error=str(e))
        
        return alarms
    
    def generate_test_data(self) -> Dict[str, Any]:
        """
        Generate test data for the pipeline.
        
        Returns:
            Test data generation results
        """
        results = {
            'files_generated': [],
            'total_size': 0,
            'errors': []
        }
        
        try:
            # Import data generator
            sys.path.append(str(self.project_root))
            from data_generator.generator import DataGenerator
            
            generator = DataGenerator()
            
            # Generate different types of data
            data_types = ['ecommerce', 'iot', 'logs']
            formats = ['csv', 'json', 'parquet']
            
            for data_type in data_types:
                for format in formats:
                    try:
                        logger.info(f"Generating {data_type} data in {format} format")
                        
                        if data_type == 'ecommerce':
                            file_path = generator.generate_ecommerce_data(
                                volume="small",
                                format=format
                            )
                        elif data_type == 'iot':
                            file_path = generator.generate_iot_data(
                                volume="small",
                                format=format
                            )
                        elif data_type == 'logs':
                            file_path = generator.generate_log_data(
                                volume="small",
                                format=format
                            )
                        
                        file_size = Path(file_path).stat().st_size
                        results['files_generated'].append({
                            'type': data_type,
                            'format': format,
                            'path': file_path,
                            'size': file_size
                        })
                        results['total_size'] += file_size
                        
                        logger.info(f"Generated {data_type} {format} data: {file_path}")
                        
                    except Exception as e:
                        logger.error(f"Failed to generate {data_type} {format} data", error=str(e))
                        results['errors'].append(f"{data_type}_{format}: {str(e)}")
            
            logger.info("Test data generation completed")
            
        except Exception as e:
            logger.error("Test data generation failed", error=str(e))
            results['errors'].append(str(e))
        
        return results
    
    def run_deployment_tests(self) -> Dict[str, Any]:
        """
        Run deployment tests to verify the pipeline.
        
        Returns:
            Test results
        """
        results = {
            'tests_passed': [],
            'tests_failed': [],
            'errors': []
        }
        
        try:
            # Test 1: Verify S3 buckets exist
            logger.info("Running S3 bucket tests")
            buckets_to_test = [
                self.config.get('s3', {}).get('raw_bucket'),
                self.config.get('s3', {}).get('processed_bucket'),
                self.config.get('s3', {}).get('analytics_bucket')
            ]
            
            for bucket in buckets_to_test:
                if bucket:
                    try:
                        self.s3_client.head_bucket(Bucket=bucket)
                        results['tests_passed'].append(f"S3 bucket {bucket} exists")
                    except Exception as e:
                        results['tests_failed'].append(f"S3 bucket {bucket} test failed: {str(e)}")
            
            # Test 2: Verify Lambda functions exist
            logger.info("Running Lambda function tests")
            lambda_functions = [
                'data-engineering-data-ingestion',
                'data-engineering-data-processing',
                'data-engineering-monitoring'
            ]
            
            for function_name in lambda_functions:
                try:
                    self.lambda_client.get_function(FunctionName=function_name)
                    results['tests_passed'].append(f"Lambda function {function_name} exists")
                except Exception as e:
                    results['tests_failed'].append(f"Lambda function {function_name} test failed: {str(e)}")
            
            # Test 3: Verify Glue jobs exist
            logger.info("Running Glue job tests")
            glue_jobs = [
                'data-engineering-etl-ecommerce-job',
                'data-engineering-etl-iot-job',
                'data-engineering-etl-logs-job'
            ]
            
            for job_name in glue_jobs:
                try:
                    self.glue_client.get_job(JobName=job_name)
                    results['tests_passed'].append(f"Glue job {job_name} exists")
                except Exception as e:
                    results['tests_failed'].append(f"Glue job {job_name} test failed: {str(e)}")
            
            # Test 4: Verify CloudWatch dashboards exist
            logger.info("Running CloudWatch dashboard tests")
            dashboards = [
                'data-engineering-pipeline-dashboard',
                'data-engineering-data-quality-dashboard',
                'data-engineering-cost-dashboard'
            ]
            
            for dashboard_name in dashboards:
                try:
                    self.cloudwatch_client.get_dashboard(DashboardName=dashboard_name)
                    results['tests_passed'].append(f"CloudWatch dashboard {dashboard_name} exists")
                except Exception as e:
                    results['tests_failed'].append(f"CloudWatch dashboard {dashboard_name} test failed: {str(e)}")
            
            # Test 5: Test data pipeline
            logger.info("Running data pipeline tests")
            try:
                # Trigger a test Lambda invocation
                test_event = {
                    'test': True,
                    'data_type': 'ecommerce',
                    'format': 'csv'
                }
                
                response = self.lambda_client.invoke(
                    FunctionName='data-engineering-data-ingestion',
                    InvocationType='RequestResponse',
                    Payload=json.dumps(test_event)
                )
                
                if response['StatusCode'] == 200:
                    results['tests_passed'].append("Lambda function invocation test passed")
                else:
                    results['tests_failed'].append("Lambda function invocation test failed")
                    
            except Exception as e:
                results['tests_failed'].append(f"Data pipeline test failed: {str(e)}")
            
            logger.info("Deployment tests completed")
            
        except Exception as e:
            logger.error("Deployment tests failed", error=str(e))
            results['errors'].append(str(e))
        
        return results
    
    def cleanup(self) -> Dict[str, Any]:
        """
        Clean up deployment resources.
        
        Returns:
            Cleanup results
        """
        results = {
            'resources_cleaned': [],
            'errors': []
        }
        
        try:
            logger.info("Starting cleanup")
            
            # Clean up Terraform resources
            infra_dir = self.project_root / "infrastructure" / "terraform"
            
            if infra_dir.exists():
                logger.info("Destroying Terraform resources")
                subprocess.run(
                    ["terraform", "destroy", "-auto-approve"],
                    cwd=infra_dir,
                    check=True,
                    capture_output=True
                )
                results['resources_cleaned'].append("Terraform resources")
            
            # Clean up generated files
            generated_dir = self.project_root / "generated_data"
            if generated_dir.exists():
                import shutil
                shutil.rmtree(generated_dir)
                results['resources_cleaned'].append("Generated data files")
            
            logger.info("Cleanup completed")
            
        except Exception as e:
            logger.error("Cleanup failed", error=str(e))
            results['errors'].append(str(e))
        
        return results


def main():
    """Main function to run the deployment."""
    parser = argparse.ArgumentParser(description='Deploy AWS Data Engineering Pipeline')
    parser.add_argument('--config', default='config/aws_config.yaml', 
                       help='Configuration file path')
    parser.add_argument('--skip-infrastructure', action='store_true',
                       help='Skip infrastructure deployment')
    parser.add_argument('--skip-lambda', action='store_true',
                       help='Skip Lambda function deployment')
    parser.add_argument('--skip-glue', action='store_true',
                       help='Skip Glue job deployment')
    parser.add_argument('--skip-monitoring', action='store_true',
                       help='Skip monitoring deployment')
    parser.add_argument('--skip-test-data', action='store_true',
                       help='Skip test data generation')
    parser.add_argument('--skip-tests', action='store_true',
                       help='Skip deployment tests')
    parser.add_argument('--cleanup', action='store_true',
                       help='Clean up all resources after deployment')
    parser.add_argument('--output', default='deployment_results.json',
                       help='Output file for deployment results')
    
    args = parser.parse_args()
    
    # Initialize deployer
    deployer = PipelineDeployer(args.config)
    
    # Deploy pipeline
    results = deployer.deploy_pipeline(
        deploy_infrastructure=not args.skip_infrastructure,
        deploy_lambda=not args.skip_lambda,
        deploy_glue=not args.skip_glue,
        deploy_monitoring=not args.skip_monitoring,
        generate_test_data=not args.skip_test_data,
        run_tests=not args.skip_tests
    )
    
    # Save results
    with open(args.output, 'w') as f:
        json.dump(results, f, indent=2, default=str)
    
    # Cleanup if requested
    if args.cleanup:
        logger.info("Performing cleanup")
        cleanup_results = deployer.cleanup()
        results['cleanup'] = cleanup_results
    
    # Print summary
    print(f"\nDeployment completed with status: {results['status']}")
    if 'duration' in results:
        print(f"Duration: {results['duration']:.2f} seconds")
    
    if results['errors']:
        print(f"Errors: {len(results['errors'])}")
        for error in results['errors']:
            print(f"  - {error}")
    
    print(f"Results saved to: {args.output}")


if __name__ == "__main__":
    main() 