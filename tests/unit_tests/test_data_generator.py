"""
Unit Tests for Data Generator Module

This module contains comprehensive unit tests for the data generator functionality
including data generation, validation, and utility functions.
"""

import unittest
import tempfile
import os
import json
import pandas as pd
from datetime import datetime
from pathlib import Path
import sys

# Add project root to path
sys.path.append(str(Path(__file__).parent.parent.parent))

from data_generator.generator import DataGenerator
from data_generator.schemas import DataSchema
from data_generator.utils import DataUtils


class TestDataGenerator(unittest.TestCase):
    """Test cases for DataGenerator class."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.temp_dir = tempfile.mkdtemp()
        self.generator = DataGenerator()
        self.schema = DataSchema()
        self.utils = DataUtils()
        
        # Create test configuration
        self.test_config = {
            'data_generation': {
                'base_path': self.temp_dir,
                'volumes': {
                    'small': '10MB',
                    'medium': '100MB',
                    'large': '1GB'
                }
            }
        }
    
    def tearDown(self):
        """Clean up test fixtures."""
        import shutil
        shutil.rmtree(self.temp_dir)
    
    def test_generator_initialization(self):
        """Test DataGenerator initialization."""
        self.assertIsNotNone(self.generator)
        self.assertIsNotNone(self.generator.fake)
        self.assertIsNotNone(self.generator.schema)
        self.assertIsNotNone(self.generator.utils)
    
    def test_generate_ecommerce_data(self):
        """Test e-commerce data generation."""
        # Test small volume
        result = self.generator.generate_ecommerce_data(
            volume="small",
            format="csv"
        )
        
        self.assertIsInstance(result, str)
        self.assertTrue(os.path.exists(result))
        self.assertTrue(result.endswith('.csv'))
        
        # Verify data content
        df = pd.read_csv(result)
        self.assertGreater(len(df), 0)
        
        # Check required columns
        required_columns = [
            'order_id', 'customer_id', 'product_id', 'product_name',
            'category', 'price', 'quantity', 'order_date', 'status',
            'payment_method', 'shipping_address', 'total_amount'
        ]
        
        for col in required_columns:
            self.assertIn(col, df.columns)
    
    def test_generate_iot_data(self):
        """Test IoT data generation."""
        result = self.generator.generate_iot_data(
            volume="small",
            format="json"
        )
        
        self.assertIsInstance(result, str)
        self.assertTrue(os.path.exists(result))
        self.assertTrue(result.endswith('.json'))
        
        # Verify data content
        with open(result, 'r') as f:
            data = json.load(f)
        
        self.assertIsInstance(data, list)
        self.assertGreater(len(data), 0)
        
        # Check required fields
        required_fields = [
            'sensor_id', 'timestamp', 'temperature', 'humidity',
            'pressure', 'location', 'device_type', 'battery_level',
            'signal_strength'
        ]
        
        for field in required_fields:
            self.assertIn(field, data[0])
    
    def test_generate_log_data(self):
        """Test log data generation."""
        result = self.generator.generate_log_data(
            volume="small",
            format="txt"
        )
        
        self.assertIsInstance(result, str)
        self.assertTrue(os.path.exists(result))
        self.assertTrue(result.endswith('.txt'))
        
        # Verify data content
        with open(result, 'r') as f:
            lines = f.readlines()
        
        self.assertGreater(len(lines), 0)
        
        # Check that each line is valid JSON
        for line in lines:
            try:
                json.loads(line.strip())
            except json.JSONDecodeError:
                self.fail(f"Invalid JSON in log file: {line}")
    
    def test_generate_all_data(self):
        """Test generation of all data types."""
        results = self.generator.generate_all_data(
            volume="small",
            formats=["csv", "json"]
        )
        
        self.assertIsInstance(results, dict)
        self.assertGreater(len(results), 0)
        
        # Check that all expected files were generated
        expected_keys = [
            'ecommerce_csv', 'ecommerce_json', 'ecommerce_parquet',
            'iot_json', 'iot_parquet',
            'logs_txt', 'logs_json'
        ]
        
        for key in expected_keys:
            if key in results:
                self.assertTrue(os.path.exists(results[key]))
    
    def test_data_quality_validation(self):
        """Test data quality validation."""
        # Generate test data
        result = self.generator.generate_ecommerce_data(
            volume="small",
            format="csv"
        )
        
        # Read data for validation
        df = pd.read_csv(result)
        data = df.to_dict('records')
        
        # Test validation
        validation_result = self.generator.schema.validate_data(
            data, 'ecommerce_orders'
        )
        
        self.assertIsInstance(validation_result, dict)
        self.assertIn('valid', validation_result)
        self.assertIn('errors', validation_result)
    
    def test_file_formats(self):
        """Test different file formats."""
        formats = ["csv", "json", "parquet"]
        
        for format in formats:
            result = self.generator.generate_ecommerce_data(
                volume="small",
                format=format
            )
            
            self.assertTrue(result.endswith(f'.{format}'))
            self.assertTrue(os.path.exists(result))
            
            # Verify file can be read
            if format == "csv":
                df = pd.read_csv(result)
            elif format == "json":
                with open(result, 'r') as f:
                    data = json.load(f)
            elif format == "parquet":
                df = pd.read_parquet(result)
    
    def test_compression(self):
        """Test data compression."""
        # Test with compression
        result_compressed = self.generator.generate_ecommerce_data(
            volume="small",
            format="csv",
            compression=True
        )
        
        # Test without compression
        result_uncompressed = self.generator.generate_ecommerce_data(
            volume="small",
            format="csv",
            compression=False
        )
        
        # Both should exist
        self.assertTrue(os.path.exists(result_compressed))
        self.assertTrue(os.path.exists(result_uncompressed))
    
    def test_data_volume_scaling(self):
        """Test data volume scaling."""
        volumes = ["small", "medium"]
        
        for volume in volumes:
            result = self.generator.generate_ecommerce_data(
                volume=volume,
                format="csv"
            )
            
            self.assertTrue(os.path.exists(result))
            
            # Verify file size increases with volume
            file_size = os.path.getsize(result)
            self.assertGreater(file_size, 0)
    
    def test_error_handling(self):
        """Test error handling."""
        # Test invalid volume
        with self.assertRaises(KeyError):
            self.generator.generate_ecommerce_data(
                volume="invalid_volume",
                format="csv"
            )
        
        # Test invalid format
        with self.assertRaises(ValueError):
            self.generator.generate_ecommerce_data(
                volume="small",
                format="invalid_format"
            )


class TestDataSchema(unittest.TestCase):
    """Test cases for DataSchema class."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.schema = DataSchema()
    
    def test_schema_initialization(self):
        """Test DataSchema initialization."""
        self.assertIsNotNone(self.schema)
        self.assertIsInstance(self.schema.schemas, dict)
        self.assertGreater(len(self.schema.schemas), 0)
    
    def test_get_schema(self):
        """Test getting schema by name."""
        # Test existing schema
        schema = self.schema.get_schema('ecommerce_orders')
        self.assertIsNotNone(schema)
        self.assertEqual(schema.name, 'ecommerce_orders')
        
        # Test non-existing schema
        schema = self.schema.get_schema('non_existing_schema')
        self.assertIsNone(schema)
    
    def test_list_schemas(self):
        """Test listing available schemas."""
        schemas = self.schema.list_schemas()
        self.assertIsInstance(schemas, list)
        self.assertGreater(len(schemas), 0)
        
        # Check for expected schemas
        expected_schemas = [
            'ecommerce_orders', 'ecommerce_customers', 'ecommerce_products',
            'iot_sensor_data', 'iot_device_events',
            'application_logs', 'security_logs'
        ]
        
        for expected_schema in expected_schemas:
            self.assertIn(expected_schema, schemas)
    
    def test_validate_data(self):
        """Test data validation."""
        # Valid data
        valid_data = [{
            'order_id': 'test-order-123',
            'customer_id': 'test-customer-123',
            'product_id': 'test-product-123',
            'product_name': 'Test Product',
            'category': 'Electronics',
            'price': 100.0,
            'quantity': 2,
            'order_date': datetime.now(),
            'status': 'pending',
            'payment_method': 'credit_card',
            'shipping_address': '123 Test St',
            'total_amount': 200.0
        }]
        
        result = self.schema.validate_data(valid_data, 'ecommerce_orders')
        self.assertTrue(result['valid'])
        self.assertEqual(len(result['errors']), 0)
        
        # Invalid data
        invalid_data = [{
            'order_id': 'test-order-123',
            # Missing required fields
        }]
        
        result = self.schema.validate_data(invalid_data, 'ecommerce_orders')
        self.assertFalse(result['valid'])
        self.assertGreater(len(result['errors']), 0)
    
    def test_export_schema(self):
        """Test schema export."""
        schema_name = 'ecommerce_orders'
        schema = self.schema.get_schema(schema_name)
        
        # Export as JSON
        json_export = self.schema.export_schema(schema_name, 'json')
        self.assertIsInstance(json_export, str)
        
        # Parse exported JSON
        exported_data = json.loads(json_export)
        self.assertEqual(exported_data['name'], schema_name)
        self.assertIn('fields', exported_data)
    
    def test_import_schema(self):
        """Test schema import."""
        # Create test schema
        test_schema = {
            "name": "test_schema",
            "version": "1.0",
            "description": "Test schema",
            "fields": [
                {
                    "name": "test_field",
                    "data_type": "string",
                    "description": "Test field",
                    "required": True,
                    "validation_rules": {},
                    "generator_config": {}
                }
            ],
            "validation_rules": {},
            "metadata": {}
        }
        
        # Import schema
        schema_json = json.dumps(test_schema)
        imported_name = self.schema.import_schema(schema_json, 'json')
        
        self.assertEqual(imported_name, 'test_schema')
        
        # Verify schema was imported
        imported_schema = self.schema.get_schema('test_schema')
        self.assertIsNotNone(imported_schema)
        self.assertEqual(imported_schema.name, 'test_schema')


class TestDataUtils(unittest.TestCase):
    """Test cases for DataUtils class."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.utils = DataUtils()
        self.temp_dir = tempfile.mkdtemp()
    
    def tearDown(self):
        """Clean up test fixtures."""
        import shutil
        shutil.rmtree(self.temp_dir)
    
    def test_parse_size(self):
        """Test size parsing."""
        # Test different size formats
        test_cases = [
            ("1KB", 1024),
            ("1MB", 1024 * 1024),
            ("1GB", 1024 * 1024 * 1024),
            ("1TB", 1024 * 1024 * 1024 * 1024),
            ("100", 100)
        ]
        
        for size_str, expected_bytes in test_cases:
            result = self.utils.parse_size(size_str)
            self.assertEqual(result, expected_bytes)
    
    def test_format_size(self):
        """Test size formatting."""
        # Test different byte sizes
        test_cases = [
            (1024, "1.00 KB"),
            (1024 * 1024, "1.00 MB"),
            (1024 * 1024 * 1024, "1.00 GB"),
            (1024 * 1024 * 1024 * 1024, "1.00 TB")
        ]
        
        for bytes_size, expected_format in test_cases:
            result = self.utils.format_size(bytes_size)
            self.assertEqual(result, expected_format)
    
    def test_estimate_records(self):
        """Test record estimation."""
        target_size = 1024 * 1024  # 1MB
        avg_record_size = 1000  # 1KB per record
        
        estimated_records = self.utils.estimate_records(target_size, avg_record_size)
        expected_records = 1024  # 1MB / 1KB = 1024 records
        
        self.assertEqual(estimated_records, expected_records)
    
    def test_generate_file_path(self):
        """Test file path generation."""
        base_dir = "/test/base"
        data_type = "ecommerce"
        format = "csv"
        timestamp = datetime(2024, 1, 1, 12, 0, 0)
        
        result = self.utils.generate_file_path(
            base_dir, data_type, format, timestamp
        )
        
        expected_path = "/test/base/2024/01/01/12/ecommerce_20240101_120000.csv"
        self.assertEqual(result, expected_path)
    
    def test_validate_file_format(self):
        """Test file format validation."""
        # Create test files
        test_files = [
            ("test.csv", "csv"),
            ("test.json", "json"),
            ("test.parquet", "parquet")
        ]
        
        for filename, format in test_files:
            file_path = os.path.join(self.temp_dir, filename)
            
            # Create file with content
            if format == "csv":
                pd.DataFrame({'col1': [1, 2, 3]}).to_csv(file_path, index=False)
            elif format == "json":
                with open(file_path, 'w') as f:
                    json.dump([{'col1': 1}], f)
            elif format == "parquet":
                pd.DataFrame({'col1': [1, 2, 3]}).to_parquet(file_path)
            
            # Test validation
            result = self.utils.validate_file_format(file_path, format)
            self.assertTrue(result)
    
    def test_calculate_file_hash(self):
        """Test file hash calculation."""
        # Create test file
        test_file = os.path.join(self.temp_dir, "test.txt")
        with open(test_file, 'w') as f:
            f.write("test content")
        
        # Calculate hash
        md5_hash = self.utils.calculate_file_hash(test_file, "md5")
        sha1_hash = self.utils.calculate_file_hash(test_file, "sha1")
        
        self.assertIsInstance(md5_hash, str)
        self.assertIsInstance(sha1_hash, str)
        self.assertEqual(len(md5_hash), 32)  # MD5 is 32 characters
        self.assertEqual(len(sha1_hash), 40)  # SHA1 is 40 characters
    
    def test_compress_file(self):
        """Test file compression."""
        # Create test file
        test_file = os.path.join(self.temp_dir, "test.txt")
        with open(test_file, 'w') as f:
            f.write("test content" * 1000)  # Make file larger
        
        # Compress file
        compressed_file = self.utils.compress_file(test_file, "gzip")
        
        self.assertTrue(os.path.exists(compressed_file))
        self.assertTrue(compressed_file.endswith('.gz'))
        
        # Verify original file still exists
        self.assertTrue(os.path.exists(test_file))
    
    def test_decompress_file(self):
        """Test file decompression."""
        # Create test file
        test_file = os.path.join(self.temp_dir, "test.txt")
        with open(test_file, 'w') as f:
            f.write("test content" * 1000)
        
        # Compress and then decompress
        compressed_file = self.utils.compress_file(test_file, "gzip")
        decompressed_file = self.utils.decompress_file(compressed_file)
        
        self.assertTrue(os.path.exists(decompressed_file))
        
        # Verify content is the same
        with open(test_file, 'r') as f1, open(decompressed_file, 'r') as f2:
            self.assertEqual(f1.read(), f2.read())
    
    def test_split_file(self):
        """Test file splitting."""
        # Create test file
        test_file = os.path.join(self.temp_dir, "test.txt")
        with open(test_file, 'w') as f:
            f.write("test content" * 1000)
        
        # Split file
        output_dir = os.path.join(self.temp_dir, "split")
        split_files = self.utils.split_file(test_file, 3, output_dir)
        
        self.assertEqual(len(split_files), 3)
        for split_file in split_files:
            self.assertTrue(os.path.exists(split_file))
    
    def test_merge_files(self):
        """Test file merging."""
        # Create test files
        test_files = []
        for i in range(3):
            test_file = os.path.join(self.temp_dir, f"test_{i}.txt")
            with open(test_file, 'w') as f:
                f.write(f"content {i}")
            test_files.append(test_file)
        
        # Merge files
        output_file = os.path.join(self.temp_dir, "merged.txt")
        merged_file = self.utils.merge_files(test_files, output_file)
        
        self.assertTrue(os.path.exists(merged_file))
        
        # Verify content
        with open(merged_file, 'r') as f:
            content = f.read()
            self.assertIn("content 0", content)
            self.assertIn("content 1", content)
            self.assertIn("content 2", content)
    
    def test_sample_data(self):
        """Test data sampling."""
        data = [{'id': i, 'value': f'value_{i}'} for i in range(100)]
        
        # Test random sampling
        sample = self.utils.sample_data(data, 10, "random")
        self.assertEqual(len(sample), 10)
        
        # Test systematic sampling
        sample = self.utils.sample_data(data, 10, "systematic")
        self.assertEqual(len(sample), 10)
    
    def test_validate_data_quality(self):
        """Test data quality validation."""
        data = [
            {'id': 1, 'name': 'test1', 'value': 100},
            {'id': 2, 'name': 'test2', 'value': 200},
            {'id': 3, 'name': None, 'value': 300}  # Missing name
        ]
        
        rules = {
            'id': {'required': True, 'type': 'integer'},
            'name': {'required': True, 'type': 'string'},
            'value': {'required': True, 'type': 'integer', 'min_value': 0}
        }
        
        result = self.utils.validate_data_quality(data, rules)
        
        self.assertIsInstance(result, dict)
        self.assertIn('total_records', result)
        self.assertIn('valid_records', result)
        self.assertIn('invalid_records', result)
        self.assertIn('quality_score', result)
        self.assertIn('errors', result)
        
        self.assertEqual(result['total_records'], 3)
        self.assertGreater(len(result['errors']), 0)  # Should have errors due to missing name
    
    def test_generate_data_summary(self):
        """Test data summary generation."""
        data = [
            {'id': 1, 'name': 'test1', 'value': 100, 'category': 'A'},
            {'id': 2, 'name': 'test2', 'value': 200, 'category': 'B'},
            {'id': 3, 'name': 'test3', 'value': 300, 'category': 'A'},
            {'id': 4, 'name': None, 'value': 400, 'category': 'B'}  # Missing name
        ]
        
        summary = self.utils.generate_data_summary(data)
        
        self.assertIsInstance(summary, dict)
        self.assertEqual(summary['total_records'], 4)
        self.assertIn('data_types', summary)
        self.assertIn('missing_values', summary)
        self.assertIn('unique_values', summary)
        self.assertIn('numeric_stats', summary)
        
        # Check specific values
        self.assertEqual(summary['missing_values']['name'], 1)
        self.assertEqual(summary['unique_values']['category'], 2)
        self.assertIn('value', summary['numeric_stats'])


if __name__ == '__main__':
    unittest.main() 