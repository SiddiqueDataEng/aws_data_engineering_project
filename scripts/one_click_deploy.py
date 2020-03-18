#!/usr/bin/env python3
"""
One-Click AWS Data Engineering Pipeline Deployment

This script provides a simple one-command deployment for the entire
data engineering pipeline with automated setup and configuration.

Usage:
    python one_click_deploy.py [options]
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


class OneClickDeployer:
    """
    One-click deployment orchestrator for the AWS data engineering pipeline.
    """
    
    def __init__(self):
        """Initialize the one-click deployer."""
        self.project_root = Path(__file__).parent.parent
        self.deployment_config = self._load_deployment_config()
        
        # Initialize AWS clients
        self.s3_client = boto3.client('s3')
        self.cloudformation_client = boto3.client('cloudformation')
        self.lambda_client = boto3.client('lambda')
        self.glue_client = boto3.client('glue')
        self.cloudwatch_client = boto3.client('cloudwatch')
        
        logger.info("One-click deployer initialized")
    
    def _load_deployment_config(self) -> Dict[str, Any]:
        """Load deployment configuration."""
        config_file = self.project_root / "config" / "deployment_config.yaml"
        
        if config_file.exists():
            with open(config_file, 'r') as f:
                return yaml.safe_load(f)
        else:
            # Default configuration
            return {
                'project_name': 'data-engineering',
                'environment': 'dev',
                'aws_region': 'us-east-1',
                'deployment_timeout': 1800,
                'enable_monitoring': True,
                'enable_encryption': True,
                'data_volume': 'medium',
                'auto_generate_data': True,
                'run_tests': True
            }
    
    def deploy(self, 
               environment: str = "dev",
               region: str = "us-east-1",
               data_volume: str = "medium",
               enable_monitoring: bool = True,
               enable_encryption: bool = True,
               auto_generate_data: bool = True,
               run_tests: bool = True,
               skip_infrastructure: bool = False,
               skip_lambda: bool = False,
               skip_glue: bool = False,
               skip_monitoring: bool = False) -> Dict[str, Any]:
        """
        Deploy the complete pipeline with one command.
        
        Args:
            environment: Deployment environment
            region: AWS region
            data_volume: Data volume for testing
            enable_monitoring: Enable monitoring
            enable_encryption: Enable encryption
            auto_generate_data: Auto-generate test data
            run_tests: Run deployment tests
            skip_infrastructure: Skip infrastructure deployment
            skip_lambda: Skip Lambda deployment
            skip_glue: Skip Glue deployment
            skip_monitoring: Skip monitoring deployment
            
        Returns:
            Deployment results
        """
        results = {
            'start_time': time.time(),
            'environment': environment,
            'region': region,
            'steps_completed': [],
            'errors': [],
            'warnings': []
        }
        
        try:
            logger.info("Starting one-click deployment", 
                       environment=environment, 
                       region=region)
            
            # Step 1: Validate prerequisites
            self._validate_prerequisites()
            results['steps_completed'].append('prerequisites_validation')
            
            # Step 2: Deploy infrastructure
            if not skip_infrastructure:
                self._deploy_infrastructure(environment, region, enable_monitoring, enable_encryption)
                results['steps_completed'].append('infrastructure_deployment')
            
            # Step 3: Deploy Lambda functions
            if not skip_lambda:
                self._deploy_lambda_functions()
                results['steps_completed'].append('lambda_deployment')
            
            # Step 4: Deploy Glue jobs
            if not skip_glue:
                self._deploy_glue_jobs()
                results['steps_completed'].append('glue_deployment')
            
            # Step 5: Deploy monitoring
            if not skip_monitoring and enable_monitoring:
                self._deploy_monitoring()
                results['steps_completed'].append('monitoring_deployment')
            
            # Step 6: Generate test data
            if auto_generate_data:
                self._generate_test_data(data_volume)
                results['steps_completed'].append('test_data_generation')
            
            # Step 7: Run tests
            if run_tests:
                self._run_deployment_tests()
                results['steps_completed'].append('deployment_tests')
            
            # Step 8: Setup monitoring and alerting
            if enable_monitoring:
                self._setup_monitoring_and_alerting()
                results['steps_completed'].append('monitoring_setup')
            
            # Step 9: Create deployment summary
            self._create_deployment_summary(results)
            results['steps_completed'].append('deployment_summary')
            
            results['end_time'] = time.time()
            results['duration'] = results['end_time'] - results['start_time']
            results['status'] = 'completed'
            
            logger.info("One-click deployment completed successfully")
            
        except Exception as e:
            logger.error("One-click deployment failed", error=str(e), exc_info=True)
            results['status'] = 'failed'
            results['errors'].append(str(e))
        
        return results
    
    def _validate_prerequisites(self):
        """Validate deployment prerequisites."""
        logger.info("Validating prerequisites")
        
        # Check AWS CLI
        try:
            subprocess.run(['aws', '--version'], check=True, capture_output=True)
        except (subprocess.CalledProcessError, FileNotFoundError):
            raise Exception("AWS CLI is not installed or not in PATH")
        
        # Check AWS credentials
        try:
            boto3.client('sts').get_caller_identity()
        except Exception:
            raise Exception("AWS credentials are not configured. Run 'aws configure' first")
        
        # Check Python dependencies
        required_packages = ['boto3', 'pyyaml', 'structlog']
        for package in required_packages:
            try:
                __import__(package)
            except ImportError:
                raise Exception(f"Required Python package '{package}' is not installed")
        
        # Check project structure
        required_dirs = ['config', 'data_generator', 'lambda_functions', 'infrastructure']
        for dir_name in required_dirs:
            if not (self.project_root / dir_name).exists():
                raise Exception(f"Required directory '{dir_name}' not found")
        
        logger.info("Prerequisites validation passed")
    
    def _deploy_infrastructure(self, environment: str, region: str, enable_monitoring: bool, enable_encryption: bool):
        """Deploy infrastructure using CloudFormation."""
        logger.info("Deploying infrastructure")
        
        stack_name = f"data-engineering-{environment}"
        template_file = self.project_root / "infrastructure" / "cloudformation" / "template.yaml"
        
        # Create S3 bucket for CloudFormation artifacts
        bucket_name = f"data-engineering-deployment-{environment}-{int(time.time())}"
        
        try:
            self.s3_client.create_bucket(
                Bucket=bucket_name,
                CreateBucketConfiguration={'LocationConstraint': region}
            )
            
            # Enable versioning and encryption
            self.s3_client.put_bucket_versioning(
                Bucket=bucket_name,
                VersioningConfiguration={'Status': 'Enabled'}
            )
            
            self.s3_client.put_bucket_encryption(
                Bucket=bucket_name,
                ServerSideEncryptionConfiguration={
                    'Rules': [{
                        'ApplyServerSideEncryptionByDefault': {
                            'SSEAlgorithm': 'AES256'
                        }
                    }]
                }
            )
            
        except Exception as e:
            logger.warning(f"Failed to create deployment bucket: {e}")
            bucket_name = f"data-engineering-deployment-{environment}"
        
        # Package and deploy CloudFormation stack
        try:
            # Package template
            subprocess.run([
                'aws', 'cloudformation', 'package',
                '--template-file', str(template_file),
                '--s3-bucket', bucket_name,
                '--output-template-file', str(template_file.parent / 'packaged-template.yaml'),
                '--region', region
            ], check=True)
            
            # Deploy stack
            parameters = [
                f"ParameterKey=ProjectName,ParameterValue=data-engineering",
                f"ParameterKey=Environment,ParameterValue={environment}",
                f"ParameterKey=DataVolume,ParameterValue=medium",
                f"ParameterKey=EnableMonitoring,ParameterValue={'true' if enable_monitoring else 'false'}",
                f"ParameterKey=EnableEncryption,ParameterValue={'true' if enable_encryption else 'false'}"
            ]
            
            subprocess.run([
                'aws', 'cloudformation', 'deploy',
                '--template-file', str(template_file.parent / 'packaged-template.yaml'),
                '--stack-name', stack_name,
                '--parameter-overrides', ' '.join(parameters),
                '--capabilities', 'CAPABILITY_NAMED_IAM',
                '--region', region,
                '--no-fail-on-empty-changeset'
            ], check=True)
            
            logger.info(f"Infrastructure deployed successfully: {stack_name}")
            
        except subprocess.CalledProcessError as e:
            raise Exception(f"Infrastructure deployment failed: {e}")
    
    def _deploy_lambda_functions(self):
        """Deploy Lambda functions."""
        logger.info("Deploying Lambda functions")
        
        lambda_dir = self.project_root / "lambda_functions"
        
        for function_dir in lambda_dir.iterdir():
            if function_dir.is_dir() and (function_dir / "requirements.txt").exists():
                function_name = function_dir.name
                logger.info(f"Deploying Lambda function: {function_name}")
                
                try:
                    # Install dependencies
                    subprocess.run([
                        'pip', 'install', '-r', 'requirements.txt', '-t', '.'
                    ], cwd=function_dir, check=True)
                    
                    # Create deployment package
                    zip_file = function_dir / f"{function_name}.zip"
                    subprocess.run([
                        'zip', '-r', str(zip_file), '.'
                    ], cwd=function_dir, check=True)
                    
                    # Update Lambda function
                    with open(zip_file, 'rb') as f:
                        self.lambda_client.update_function_code(
                            FunctionName=f"data-engineering-{function_name}",
                            ZipFile=f.read()
                        )
                    
                    logger.info(f"Lambda function {function_name} deployed successfully")
                    
                except Exception as e:
                    logger.error(f"Failed to deploy Lambda function {function_name}: {e}")
                    raise
    
    def _deploy_glue_jobs(self):
        """Deploy Glue jobs."""
        logger.info("Deploying Glue jobs")
        
        # Get analytics bucket from CloudFormation outputs
        try:
            response = self.cloudformation_client.describe_stacks(
                StackName="data-engineering-dev"
            )
            
            outputs = response['Stacks'][0]['Outputs']
            analytics_bucket = None
            
            for output in outputs:
                if output['OutputKey'] == 'AnalyticsDataBucketName':
                    analytics_bucket = output['OutputValue']
                    break
            
            if not analytics_bucket:
                raise Exception("Could not find analytics bucket in CloudFormation outputs")
            
            # Upload Glue scripts
            glue_dir = self.project_root / "glue_jobs"
            
            for script_file in glue_dir.rglob("*.py"):
                if script_file.is_file():
                    script_name = script_file.name
                    s3_key = f"glue-scripts/{script_name}"
                    
                    logger.info(f"Uploading Glue script: {script_name}")
                    
                    with open(script_file, 'rb') as f:
                        self.s3_client.put_object(
                            Bucket=analytics_bucket,
                            Key=s3_key,
                            Body=f.read()
                        )
                    
                    logger.info(f"Glue script {script_name} uploaded successfully")
            
        except Exception as e:
            logger.error(f"Failed to deploy Glue jobs: {e}")
            raise
    
    def _deploy_monitoring(self):
        """Deploy monitoring and alerting."""
        logger.info("Deploying monitoring and alerting")
        
        try:
            # Create CloudWatch dashboard
            dashboard_file = self.project_root / "monitoring" / "cloudwatch_dashboards" / "pipeline_dashboard.json"
            
            if dashboard_file.exists():
                with open(dashboard_file, 'r') as f:
                    dashboard_body = f.read()
                
                self.cloudwatch_client.put_dashboard(
                    DashboardName="data-engineering-pipeline-dashboard",
                    DashboardBody=dashboard_body
                )
                
                logger.info("CloudWatch dashboard created successfully")
            
            # Create CloudWatch alarms
            self._create_cloudwatch_alarms()
            
            logger.info("Monitoring deployment completed")
            
        except Exception as e:
            logger.error(f"Failed to deploy monitoring: {e}")
            raise
    
    def _create_cloudwatch_alarms(self):
        """Create CloudWatch alarms."""
        try:
            # Lambda errors alarm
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
            
            # S3 bucket size alarm
            self.cloudwatch_client.put_metric_alarm(
                AlarmName="data-engineering-s3-bucket-size",
                ComparisonOperator="GreaterThanThreshold",
                EvaluationPeriods=1,
                MetricName="BucketSizeBytes",
                Namespace="AWS/S3",
                Statistic="Average",
                Period=3600,
                Threshold=107374182400,  # 100 GB
                AlarmDescription="S3 bucket size too large",
                Dimensions=[
                    {
                        'Name': 'BucketName',
                        'Value': 'data-engineering-raw-zone'
                    }
                ]
            )
            
            logger.info("CloudWatch alarms created successfully")
            
        except Exception as e:
            logger.error(f"Failed to create CloudWatch alarms: {e}")
            raise
    
    def _generate_test_data(self, data_volume: str):
        """Generate test data."""
        logger.info("Generating test data")
        
        try:
            # Run data generation script
            subprocess.run([
                'python', 'scripts/start_pipeline.py',
                '--skip-ingestion',
                '--skip-processing',
                '--skip-monitoring',
                '--volume', data_volume,
                '--formats', 'csv', 'json', 'parquet'
            ], cwd=self.project_root, check=True)
            
            logger.info("Test data generated successfully")
            
        except subprocess.CalledProcessError as e:
            logger.error(f"Failed to generate test data: {e}")
            raise
    
    def _run_deployment_tests(self):
        """Run deployment tests."""
        logger.info("Running deployment tests")
        
        try:
            # Run unit tests
            subprocess.run([
                'python', '-m', 'pytest', 'tests/unit_tests/',
                '-v', '--tb=short'
            ], cwd=self.project_root, check=True)
            
            # Run integration tests
            subprocess.run([
                'python', '-m', 'pytest', 'tests/integration_tests/',
                '-v', '--tb=short'
            ], cwd=self.project_root, check=True)
            
            logger.info("Deployment tests completed successfully")
            
        except subprocess.CalledProcessError as e:
            logger.error(f"Deployment tests failed: {e}")
            raise
    
    def _setup_monitoring_and_alerting(self):
        """Setup monitoring and alerting."""
        logger.info("Setting up monitoring and alerting")
        
        try:
            # Create SNS topics
            sns_client = boto3.client('sns')
            
            pipeline_alerts_topic = sns_client.create_topic(
                Name="data-engineering-pipeline-alerts"
            )
            
            data_quality_alerts_topic = sns_client.create_topic(
                Name="data-engineering-data-quality-alerts"
            )
            
            # Subscribe to topics (you can add email subscriptions here)
            # sns_client.subscribe(
            #     TopicArn=pipeline_alerts_topic['TopicArn'],
            #     Protocol='email',
            #     Endpoint='your-email@example.com'
            # )
            
            logger.info("Monitoring and alerting setup completed")
            
        except Exception as e:
            logger.error(f"Failed to setup monitoring and alerting: {e}")
            raise
    
    def _create_deployment_summary(self, results: Dict[str, Any]):
        """Create deployment summary."""
        logger.info("Creating deployment summary")
        
        summary_file = self.project_root / f"deployment-summary-{int(time.time())}.json"
        
        with open(summary_file, 'w') as f:
            json.dump(results, f, indent=2, default=str)
        
        logger.info(f"Deployment summary saved to {summary_file}")
    
    def destroy(self, environment: str = "dev", region: str = "us-east-1"):
        """Destroy the deployed infrastructure."""
        logger.info("Destroying infrastructure")
        
        try:
            stack_name = f"data-engineering-{environment}"
            
            # Delete CloudFormation stack
            self.cloudformation_client.delete_stack(
                StackName=stack_name
            )
            
            # Wait for stack deletion
            waiter = self.cloudformation_client.get_waiter('stack_delete_complete')
            waiter.wait(StackName=stack_name)
            
            logger.info("Infrastructure destroyed successfully")
            
        except Exception as e:
            logger.error(f"Failed to destroy infrastructure: {e}")
            raise


def main():
    """Main function for one-click deployment."""
    parser = argparse.ArgumentParser(description='One-Click AWS Data Engineering Pipeline Deployment')
    parser.add_argument('--environment', default='dev', choices=['dev', 'staging', 'prod'],
                       help='Deployment environment')
    parser.add_argument('--region', default='us-east-1', help='AWS region')
    parser.add_argument('--data-volume', default='medium', choices=['small', 'medium', 'large', 'xlarge'],
                       help='Data volume for testing')
    parser.add_argument('--no-monitoring', action='store_true', help='Disable monitoring')
    parser.add_argument('--no-encryption', action='store_true', help='Disable encryption')
    parser.add_argument('--no-test-data', action='store_true', help='Skip test data generation')
    parser.add_argument('--no-tests', action='store_true', help='Skip deployment tests')
    parser.add_argument('--skip-infrastructure', action='store_true', help='Skip infrastructure deployment')
    parser.add_argument('--skip-lambda', action='store_true', help='Skip Lambda deployment')
    parser.add_argument('--skip-glue', action='store_true', help='Skip Glue deployment')
    parser.add_argument('--skip-monitoring', action='store_true', help='Skip monitoring deployment')
    parser.add_argument('--destroy', action='store_true', help='Destroy infrastructure')
    parser.add_argument('--output', default='deployment_results.json', help='Output file for results')
    
    args = parser.parse_args()
    
    # Initialize deployer
    deployer = OneClickDeployer()
    
    if args.destroy:
        # Destroy infrastructure
        deployer.destroy(args.environment, args.region)
        print("Infrastructure destroyed successfully")
    else:
        # Deploy pipeline
        results = deployer.deploy(
            environment=args.environment,
            region=args.region,
            data_volume=args.data_volume,
            enable_monitoring=not args.no_monitoring,
            enable_encryption=not args.no_encryption,
            auto_generate_data=not args.no_test_data,
            run_tests=not args.no_tests,
            skip_infrastructure=args.skip_infrastructure,
            skip_lambda=args.skip_lambda,
            skip_glue=args.skip_glue,
            skip_monitoring=args.skip_monitoring
        )
        
        # Save results
        with open(args.output, 'w') as f:
            json.dump(results, f, indent=2, default=str)
        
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