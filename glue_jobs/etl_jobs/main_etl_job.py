"""
Main ETL Glue Job

This Glue job processes data from the raw zone to the processed zone,
applying transformations, data quality checks, and partitioning.
"""

import sys
import boto3
import logging
from datetime import datetime, timedelta
from pyspark.sql import SparkSession
from pyspark.sql.functions import *
from pyspark.sql.types import *
import json
import yaml

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize Spark session
spark = SparkSession.builder \
    .appName("DataEngineeringETL") \
    .config("spark.sql.adaptive.enabled", "true") \
    .config("spark.sql.adaptive.coalescePartitions.enabled", "true") \
    .config("spark.sql.adaptive.skewJoin.enabled", "true") \
    .getOrCreate()

# Initialize AWS clients
s3_client = boto3.client('s3')
glue_client = boto3.client('glue')


def main():
    """Main ETL job function."""
    try:
        logger.info("Starting ETL job")
        
        # Get job parameters
        args = getResolvedOptions(sys.argv, [
            'JOB_NAME',
            's3_key',
            'data_type',
            'raw_bucket',
            'processed_bucket',
            'glue_database'
        ])
        
        job_name = args['JOB_NAME']
        s3_key = args['s3_key']
        data_type = args['data_type']
        raw_bucket = args['raw_bucket']
        processed_bucket = args['processed_bucket']
        glue_database = args['glue_database']
        
        logger.info(f"Processing data", 
                   job_name=job_name,
                   s3_key=s3_key,
                   data_type=data_type)
        
        # Process data based on type
        if data_type == 'ecommerce':
            process_ecommerce_data(s3_key, raw_bucket, processed_bucket, glue_database)
        elif data_type == 'iot':
            process_iot_data(s3_key, raw_bucket, processed_bucket, glue_database)
        elif data_type == 'logs':
            process_log_data(s3_key, raw_bucket, processed_bucket, glue_database)
        else:
            process_generic_data(s3_key, data_type, raw_bucket, processed_bucket, glue_database)
        
        # Update job bookmark
        update_job_bookmark(job_name, s3_key)
        
        logger.info("ETL job completed successfully")
        
    except Exception as e:
        logger.error(f"ETL job failed: {str(e)}", exc_info=True)
        raise


def process_ecommerce_data(s3_key: str, raw_bucket: str, processed_bucket: str, glue_database: str):
    """
    Process e-commerce data.
    
    Args:
        s3_key: S3 key of the data
        raw_bucket: Raw data bucket
        processed_bucket: Processed data bucket
        glue_database: Glue database name
    """
    logger.info("Processing e-commerce data")
    
    # Read data from raw zone
    raw_path = f"s3://{raw_bucket}/{s3_key}"
    df = read_data(raw_path)
    
    if df is None or df.count() == 0:
        logger.warning("No data found for processing")
        return
    
    # Apply transformations
    df_transformed = apply_ecommerce_transformations(df)
    
    # Apply data quality checks
    quality_result = apply_data_quality_checks(df_transformed, 'ecommerce')
    
    if quality_result['quality_score'] < 0.8:
        logger.warning("Data quality below threshold", 
                      quality_score=quality_result['quality_score'])
    
    # Write to processed zone
    write_processed_data(df_transformed, s3_key, processed_bucket, 'ecommerce')
    
    # Update Glue catalog
    update_glue_catalog(df_transformed, 'ecommerce_orders', glue_database, processed_bucket)


def process_iot_data(s3_key: str, raw_bucket: str, processed_bucket: str, glue_database: str):
    """
    Process IoT data.
    
    Args:
        s3_key: S3 key of the data
        raw_bucket: Raw data bucket
        processed_bucket: Processed data bucket
        glue_database: Glue database name
    """
    logger.info("Processing IoT data")
    
    # Read data from raw zone
    raw_path = f"s3://{raw_bucket}/{s3_key}"
    df = read_data(raw_path)
    
    if df is None or df.count() == 0:
        logger.warning("No data found for processing")
        return
    
    # Apply transformations
    df_transformed = apply_iot_transformations(df)
    
    # Apply data quality checks
    quality_result = apply_data_quality_checks(df_transformed, 'iot')
    
    if quality_result['quality_score'] < 0.8:
        logger.warning("Data quality below threshold", 
                      quality_score=quality_result['quality_score'])
    
    # Write to processed zone
    write_processed_data(df_transformed, s3_key, processed_bucket, 'iot')
    
    # Update Glue catalog
    update_glue_catalog(df_transformed, 'iot_sensor_data', glue_database, processed_bucket)


def process_log_data(s3_key: str, raw_bucket: str, processed_bucket: str, glue_database: str):
    """
    Process log data.
    
    Args:
        s3_key: S3 key of the data
        raw_bucket: Raw data bucket
        processed_bucket: Processed data bucket
        glue_database: Glue database name
    """
    logger.info("Processing log data")
    
    # Read data from raw zone
    raw_path = f"s3://{raw_bucket}/{s3_key}"
    df = read_data(raw_path)
    
    if df is None or df.count() == 0:
        logger.warning("No data found for processing")
        return
    
    # Apply transformations
    df_transformed = apply_log_transformations(df)
    
    # Apply data quality checks
    quality_result = apply_data_quality_checks(df_transformed, 'logs')
    
    if quality_result['quality_score'] < 0.8:
        logger.warning("Data quality below threshold", 
                      quality_score=quality_result['quality_score'])
    
    # Write to processed zone
    write_processed_data(df_transformed, s3_key, processed_bucket, 'logs')
    
    # Update Glue catalog
    update_glue_catalog(df_transformed, 'application_logs', glue_database, processed_bucket)


def process_generic_data(s3_key: str, data_type: str, raw_bucket: str, processed_bucket: str, glue_database: str):
    """
    Process generic data.
    
    Args:
        s3_key: S3 key of the data
        data_type: Type of data
        raw_bucket: Raw data bucket
        processed_bucket: Processed data bucket
        glue_database: Glue database name
    """
    logger.info(f"Processing generic {data_type} data")
    
    # Read data from raw zone
    raw_path = f"s3://{raw_bucket}/{s3_key}"
    df = read_data(raw_path)
    
    if df is None or df.count() == 0:
        logger.warning("No data found for processing")
        return
    
    # Apply generic transformations
    df_transformed = apply_generic_transformations(df)
    
    # Apply data quality checks
    quality_result = apply_data_quality_checks(df_transformed, data_type)
    
    if quality_result['quality_score'] < 0.8:
        logger.warning("Data quality below threshold", 
                      quality_score=quality_result['quality_score'])
    
    # Write to processed zone
    write_processed_data(df_transformed, s3_key, processed_bucket, data_type)
    
    # Update Glue catalog
    table_name = f"{data_type}_data"
    update_glue_catalog(df_transformed, table_name, glue_database, processed_bucket)


def read_data(s3_path: str):
    """
    Read data from S3 path.
    
    Args:
        s3_path: S3 path to read from
        
    Returns:
        Spark DataFrame
    """
    try:
        # Determine file format
        if s3_path.endswith('.csv'):
            df = spark.read.csv(s3_path, header=True, inferSchema=True)
        elif s3_path.endswith('.json'):
            df = spark.read.json(s3_path)
        elif s3_path.endswith('.parquet'):
            df = spark.read.parquet(s3_path)
        else:
            # Try to read as JSON by default
            df = spark.read.json(s3_path)
        
        logger.info(f"Read data from {s3_path}", record_count=df.count())
        return df
        
    except Exception as e:
        logger.error(f"Failed to read data from {s3_path}: {str(e)}")
        return None


def apply_ecommerce_transformations(df):
    """
    Apply e-commerce specific transformations.
    
    Args:
        df: Input DataFrame
        
    Returns:
        Transformed DataFrame
    """
    logger.info("Applying e-commerce transformations")
    
    # Add calculated fields
    df = df.withColumn("total_amount", 
                       when(col("price").isNotNull() & col("quantity").isNotNull(),
                            col("price") * col("quantity"))
                       .otherwise(0))
    
    # Add order size category
    df = df.withColumn("order_size",
                       when(col("total_amount") < 100, "small")
                       .when(col("total_amount") < 500, "medium")
                       .when(col("total_amount") < 1000, "large")
                       .otherwise("xlarge"))
    
    # Extract date parts
    df = df.withColumn("order_year", year(col("order_date")))
    df = df.withColumn("order_month", month(col("order_date")))
    df = df.withColumn("order_day", dayofmonth(col("order_date")))
    df = df.withColumn("order_weekday", dayofweek(col("order_date")))
    
    # Clean and standardize data
    df = df.withColumn("product_name", trim(col("product_name")))
    df = df.withColumn("category", lower(trim(col("category"))))
    df = df.withColumn("status", lower(trim(col("status"))))
    
    # Remove duplicates
    df = df.dropDuplicates(["order_id"])
    
    # Filter out invalid records
    df = df.filter(col("order_id").isNotNull() & 
                   col("customer_id").isNotNull() & 
                   col("product_id").isNotNull() &
                   col("price") > 0)
    
    return df


def apply_iot_transformations(df):
    """
    Apply IoT specific transformations.
    
    Args:
        df: Input DataFrame
        
    Returns:
        Transformed DataFrame
    """
    logger.info("Applying IoT transformations")
    
    # Add calculated fields
    df = df.withColumn("temperature_f", col("temperature") * 9/5 + 32)
    
    # Add sensor status
    df = df.withColumn("sensor_status",
                       when(col("battery_level") < 10, "low_battery")
                       .when(col("signal_strength") < 2, "weak_signal")
                       .when(col("temperature") > 50, "high_temperature")
                       .when(col("temperature") < -30, "low_temperature")
                       .otherwise("normal"))
    
    # Extract date parts
    df = df.withColumn("timestamp_year", year(col("timestamp")))
    df = df.withColumn("timestamp_month", month(col("timestamp")))
    df = df.withColumn("timestamp_day", dayofmonth(col("timestamp")))
    df = df.withColumn("timestamp_hour", hour(col("timestamp")))
    
    # Clean and standardize data
    df = df.withColumn("location", trim(col("location")))
    df = df.withColumn("device_type", lower(trim(col("device_type"))))
    
    # Remove duplicates
    df = df.dropDuplicates(["sensor_id", "timestamp"])
    
    # Filter out invalid records
    df = df.filter(col("sensor_id").isNotNull() & 
                   col("timestamp").isNotNull() &
                   col("temperature").between(-50, 100) &
                   col("humidity").between(0, 100))
    
    return df


def apply_log_transformations(df):
    """
    Apply log specific transformations.
    
    Args:
        df: Input DataFrame
        
    Returns:
        Transformed DataFrame
    """
    logger.info("Applying log transformations")
    
    # Add calculated fields
    df = df.withColumn("response_time_category",
                       when(col("response_time") < 1, "fast")
                       .when(col("response_time") < 3, "normal")
                       .otherwise("slow"))
    
    # Add log level severity
    df = df.withColumn("severity_level",
                       when(col("level") == "CRITICAL", 5)
                       .when(col("level") == "ERROR", 4)
                       .when(col("level") == "WARNING", 3)
                       .when(col("level") == "INFO", 2)
                       .when(col("level") == "DEBUG", 1)
                       .otherwise(0))
    
    # Extract date parts
    df = df.withColumn("timestamp_year", year(col("timestamp")))
    df = df.withColumn("timestamp_month", month(col("timestamp")))
    df = df.withColumn("timestamp_day", dayofmonth(col("timestamp")))
    df = df.withColumn("timestamp_hour", hour(col("timestamp")))
    
    # Clean and standardize data
    df = df.withColumn("service", lower(trim(col("service"))))
    df = df.withColumn("level", upper(trim(col("level"))))
    df = df.withColumn("message", trim(col("message")))
    
    # Remove duplicates
    df = df.dropDuplicates(["log_id"])
    
    # Filter out invalid records
    df = df.filter(col("log_id").isNotNull() & 
                   col("timestamp").isNotNull() &
                   col("level").isNotNull())
    
    return df


def apply_generic_transformations(df):
    """
    Apply generic transformations.
    
    Args:
        df: Input DataFrame
        
    Returns:
        Transformed DataFrame
    """
    logger.info("Applying generic transformations")
    
    # Remove duplicates
    df = df.dropDuplicates()
    
    # Clean string columns
    string_columns = [field.name for field in df.schema.fields if field.dataType == StringType()]
    for col_name in string_columns:
        df = df.withColumn(col_name, trim(col(col_name)))
    
    # Handle null values
    numeric_columns = [field.name for field in df.schema.fields 
                      if isinstance(field.dataType, (IntegerType, LongType, FloatType, DoubleType))]
    for col_name in numeric_columns:
        df = df.na.fill(0, subset=[col_name])
    
    return df


def apply_data_quality_checks(df, data_type: str):
    """
    Apply data quality checks.
    
    Args:
        df: DataFrame to check
        data_type: Type of data
        
    Returns:
        Quality check results
    """
    logger.info(f"Applying data quality checks for {data_type}")
    
    total_records = df.count()
    if total_records == 0:
        return {'quality_score': 0.0, 'issues': ['No records found']}
    
    issues = []
    valid_records = total_records
    
    # Check for null values in required fields
    if data_type == 'ecommerce':
        required_fields = ['order_id', 'customer_id', 'product_id', 'price']
    elif data_type == 'iot':
        required_fields = ['sensor_id', 'timestamp', 'temperature']
    elif data_type == 'logs':
        required_fields = ['log_id', 'timestamp', 'level']
    else:
        required_fields = []
    
    for field in required_fields:
        if field in df.columns:
            null_count = df.filter(col(field).isNull()).count()
            if null_count > 0:
                issues.append(f"Field {field} has {null_count} null values")
                valid_records -= null_count
    
    # Check for duplicates
    duplicate_count = total_records - df.dropDuplicates().count()
    if duplicate_count > 0:
        issues.append(f"Found {duplicate_count} duplicate records")
        valid_records -= duplicate_count
    
    # Check value ranges
    if data_type == 'ecommerce':
        invalid_price_count = df.filter(col("price") <= 0).count()
        if invalid_price_count > 0:
            issues.append(f"Found {invalid_price_count} records with invalid price")
            valid_records -= invalid_price_count
    
    elif data_type == 'iot':
        invalid_temp_count = df.filter(~col("temperature").between(-50, 100)).count()
        if invalid_temp_count > 0:
            issues.append(f"Found {invalid_temp_count} records with invalid temperature")
            valid_records -= invalid_temp_count
    
    quality_score = valid_records / total_records if total_records > 0 else 0.0
    
    result = {
        'quality_score': quality_score,
        'total_records': total_records,
        'valid_records': valid_records,
        'issues': issues
    }
    
    logger.info("Data quality check completed", 
                quality_score=quality_score,
                total_records=total_records,
                valid_records=valid_records,
                issues_count=len(issues))
    
    return result


def write_processed_data(df, s3_key: str, processed_bucket: str, data_type: str):
    """
    Write processed data to S3.
    
    Args:
        df: DataFrame to write
        s3_key: Original S3 key
        processed_bucket: Processed bucket name
        data_type: Type of data
    """
    logger.info("Writing processed data")
    
    # Generate processed path
    timestamp = datetime.now().strftime('%Y/%m/%d/%H')
    filename = s3_key.split('/')[-1]
    processed_key = f"{data_type}/processed/{timestamp}/{filename}"
    
    processed_path = f"s3://{processed_bucket}/{processed_key}"
    
    # Write in Parquet format for better performance
    df.write.mode("overwrite") \
        .partitionBy("year", "month", "day") \
        .parquet(processed_path)
    
    logger.info(f"Data written to {processed_path}", record_count=df.count())


def update_glue_catalog(df, table_name: str, database_name: str, bucket_name: str):
    """
    Update Glue catalog with new table.
    
    Args:
        df: DataFrame
        table_name: Table name
        database_name: Database name
        bucket_name: Bucket name
    """
    try:
        # Create temporary view
        df.createOrReplaceTempView(table_name)
        
        # Write to Glue catalog
        df.write.mode("overwrite") \
            .format("parquet") \
            .option("path", f"s3://{bucket_name}/{table_name}/") \
            .saveAsTable(f"{database_name}.{table_name}")
        
        logger.info(f"Glue catalog updated for table {table_name}")
        
    except Exception as e:
        logger.error(f"Failed to update Glue catalog for {table_name}: {str(e)}")


def update_job_bookmark(job_name: str, s3_key: str):
    """
    Update job bookmark to track processed files.
    
    Args:
        job_name: Job name
        s3_key: S3 key that was processed
    """
    try:
        # This would typically be handled by Glue's built-in bookmark mechanism
        # For custom tracking, we could store in DynamoDB
        logger.info(f"Job bookmark updated for {job_name}", s3_key=s3_key)
        
    except Exception as e:
        logger.error(f"Failed to update job bookmark: {str(e)}")


if __name__ == "__main__":
    main() 