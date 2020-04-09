"""
Data Generator Module

This module provides comprehensive data generation capabilities for AWS data engineering projects.
Supports multiple data formats, realistic data simulation, and configurable generation parameters.
"""

import os
import json
import csv
import logging
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Union
from pathlib import Path
import pyarrow as pa
import pyarrow.parquet as pq
from faker import Faker
import yaml
from tqdm import tqdm
import structlog

from .schemas import DataSchema
from .utils import DataUtils


class DataGenerator:
    """
    Comprehensive data generator for AWS data engineering projects.
    
    Supports generation of realistic data in multiple formats including:
    - CSV, JSON, TXT, Parquet
    - E-commerce data (orders, customers, products)
    - IoT sensor data
    - Application logs
    - Security logs
    """
    
    def __init__(self, config_path: str = "config/data_config.yaml"):
        """
        Initialize the data generator.
        
        Args:
            config_path: Path to the configuration file
        """
        self.logger = structlog.get_logger()
        self.fake = Faker()
        self.config = self._load_config(config_path)
        self.schema = DataSchema()
        self.utils = DataUtils()
        
        # Create output directory
        self.output_dir = Path(self.config.get('data_generation', {}).get('base_path', './generated_data'))
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        self.logger.info("DataGenerator initialized", config_path=config_path)
    
    def _load_config(self, config_path: str) -> Dict[str, Any]:
        """Load configuration from YAML file."""
        try:
            with open(config_path, 'r') as file:
                return yaml.safe_load(file)
        except FileNotFoundError:
            self.logger.warning(f"Config file {config_path} not found, using defaults")
            return {}
    
    def generate_ecommerce_data(self, 
                              volume: str = "medium",
                              format: str = "csv",
                              compression: bool = True) -> str:
        """
        Generate e-commerce data including orders, customers, and products.
        
        Args:
            volume: Data volume (small, medium, large, xlarge)
            format: Output format (csv, json, parquet)
            compression: Enable compression
            
        Returns:
            Path to generated data file
        """
        self.logger.info("Generating e-commerce data", volume=volume, format=format)
        
        # Get volume size
        volume_size = self.config.get('data_generation', {}).get('volumes', {}).get(volume, "1GB")
        target_size = self.utils.parse_size(volume_size)
        
        # Generate data
        data = []
        current_size = 0
        
        with tqdm(total=target_size, desc="Generating e-commerce data") as pbar:
            while current_size < target_size:
                batch = self._generate_ecommerce_batch()
                data.extend(batch)
                
                # Calculate current size
                if format == "csv":
                    current_size = len(str(data))  # Approximate
                elif format == "json":
                    current_size = len(json.dumps(data))
                elif format == "parquet":
                    df = pd.DataFrame(data)
                    current_size = len(df.to_parquet())
                
                pbar.update(current_size)
        
        # Save data
        filename = f"ecommerce_data_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        return self._save_data(data, filename, format, compression)
    
    def generate_iot_data(self, 
                         volume: str = "small",
                         format: str = "json",
                         compression: bool = True) -> str:
        """
        Generate IoT sensor data.
        
        Args:
            volume: Data volume
            format: Output format
            compression: Enable compression
            
        Returns:
            Path to generated data file
        """
        self.logger.info("Generating IoT data", volume=volume, format=format)
        
        volume_size = self.config.get('data_generation', {}).get('volumes', {}).get(volume, "100MB")
        target_size = self.utils.parse_size(volume_size)
        
        data = []
        current_size = 0
        
        with tqdm(total=target_size, desc="Generating IoT data") as pbar:
            while current_size < target_size:
                batch = self._generate_iot_batch()
                data.extend(batch)
                
                if format == "json":
                    current_size = len(json.dumps(data))
                elif format == "parquet":
                    df = pd.DataFrame(data)
                    current_size = len(df.to_parquet())
                
                pbar.update(current_size)
        
        filename = f"iot_data_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        return self._save_data(data, filename, format, compression)
    
    def generate_log_data(self, 
                         volume: str = "small",
                         format: str = "txt",
                         compression: bool = True) -> str:
        """
        Generate application and security logs.
        
        Args:
            volume: Data volume
            format: Output format
            compression: Enable compression
            
        Returns:
            Path to generated data file
        """
        self.logger.info("Generating log data", volume=volume, format=format)
        
        volume_size = self.config.get('data_generation', {}).get('volumes', {}).get(volume, "100MB")
        target_size = self.utils.parse_size(volume_size)
        
        data = []
        current_size = 0
        
        with tqdm(total=target_size, desc="Generating log data") as pbar:
            while current_size < target_size:
                batch = self._generate_log_batch()
                data.extend(batch)
                
                if format == "txt":
                    current_size = len('\n'.join([str(log) for log in data]))
                elif format == "json":
                    current_size = len(json.dumps(data))
                
                pbar.update(current_size)
        
        filename = f"log_data_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        return self._save_data(data, filename, format, compression)
    
    def _generate_ecommerce_batch(self, batch_size: int = 1000) -> List[Dict[str, Any]]:
        """Generate a batch of e-commerce data."""
        batch = []
        
        for _ in range(batch_size):
            # Generate order data
            order = {
                'order_id': self.fake.uuid4(),
                'customer_id': self.fake.uuid4(),
                'product_id': self.fake.uuid4(),
                'product_name': self.fake.product_name(),
                'category': self.fake.random_element(['Electronics', 'Clothing', 'Books', 'Home', 'Sports']),
                'price': round(self.fake.random_float(min_value=10.0, max_value=1000.0), 2),
                'quantity': self.fake.random_int(min_value=1, max_value=10),
                'order_date': self.fake.date_time_between(start_date='-1y', end_date='now'),
                'status': self.fake.random_element(['pending', 'processing', 'shipped', 'delivered', 'cancelled']),
                'payment_method': self.fake.random_element(['credit_card', 'debit_card', 'paypal', 'apple_pay', 'google_pay']),
                'shipping_address': self.fake.address(),
                'total_amount': 0  # Will be calculated
            }
            
            # Calculate total amount
            order['total_amount'] = round(order['price'] * order['quantity'], 2)
            
            batch.append(order)
        
        return batch
    
    def _generate_iot_batch(self, batch_size: int = 1000) -> List[Dict[str, Any]]:
        """Generate a batch of IoT sensor data."""
        batch = []
        
        for _ in range(batch_size):
            sensor_data = {
                'sensor_id': self.fake.uuid4(),
                'timestamp': self.fake.date_time_between(start_date='-1d', end_date='now'),
                'temperature': round(self.fake.random_float(min_value=-40.0, max_value=60.0), 2),
                'humidity': round(self.fake.random_float(min_value=0.0, max_value=100.0), 2),
                'pressure': round(self.fake.random_float(min_value=800.0, max_value=1200.0), 2),
                'location': self.fake.city(),
                'device_type': self.fake.random_element(['thermostat', 'security_camera', 'smart_light', 'air_quality_monitor']),
                'battery_level': round(self.fake.random_float(min_value=0.0, max_value=100.0), 2),
                'signal_strength': self.fake.random_int(min_value=1, max_value=5)
            }
            
            batch.append(sensor_data)
        
        return batch
    
    def _generate_log_batch(self, batch_size: int = 1000) -> List[Dict[str, Any]]:
        """Generate a batch of application logs."""
        batch = []
        
        for _ in range(batch_size):
            log_entry = {
                'log_id': self.fake.uuid4(),
                'timestamp': self.fake.date_time_between(start_date='-1d', end_date='now'),
                'level': self.fake.random_element(['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL']),
                'service': self.fake.random_element(['web_server', 'api_gateway', 'database', 'cache', 'payment_processor']),
                'message': self.fake.text(max_nb_chars=300),
                'user_id': self.fake.uuid4(),
                'session_id': self.fake.uuid4(),
                'ip_address': self.fake.ipv4(),
                'user_agent': self.fake.user_agent(),
                'response_time': round(self.fake.random_float(min_value=0.1, max_value=5.0), 3),
                'status_code': self.fake.random_element([200, 201, 400, 401, 403, 404, 500, 502, 503])
            }
            
            batch.append(log_entry)
        
        return batch
    
    def _save_data(self, 
                   data: List[Dict[str, Any]], 
                   filename: str, 
                   format: str, 
                   compression: bool = True) -> str:
        """
        Save data to file in specified format.
        
        Args:
            data: Data to save
            filename: Base filename
            format: Output format
            compression: Enable compression
            
        Returns:
            Path to saved file
        """
        filepath = self.output_dir / f"{filename}.{format}"
        
        if format == "csv":
            df = pd.DataFrame(data)
            df.to_csv(filepath, index=False, compression='gzip' if compression else None)
            
        elif format == "json":
            with open(filepath, 'w') as f:
                json.dump(data, f, indent=2, default=str)
                
        elif format == "parquet":
            df = pd.DataFrame(data)
            df.to_parquet(filepath, compression='gzip' if compression else None)
            
        elif format == "txt":
            with open(filepath, 'w') as f:
                for item in data:
                    f.write(f"{json.dumps(item, default=str)}\n")
        
        self.logger.info("Data saved", filepath=str(filepath), format=format, records=len(data))
        return str(filepath)
    
    def generate_all_data(self, 
                         volume: str = "medium",
                         formats: List[str] = None) -> Dict[str, str]:
        """
        Generate all types of data.
        
        Args:
            volume: Data volume
            formats: List of output formats
            
        Returns:
            Dictionary mapping data type to file path
        """
        if formats is None:
            formats = ["csv", "json", "parquet"]
        
        results = {}
        
        # Generate e-commerce data
        for fmt in formats:
            try:
                filepath = self.generate_ecommerce_data(volume=volume, format=fmt)
                results[f"ecommerce_{fmt}"] = filepath
            except Exception as e:
                self.logger.error("Failed to generate e-commerce data", error=str(e))
        
        # Generate IoT data
        for fmt in ["json", "parquet"]:
            try:
                filepath = self.generate_iot_data(volume=volume, format=fmt)
                results[f"iot_{fmt}"] = filepath
            except Exception as e:
                self.logger.error("Failed to generate IoT data", error=str(e))
        
        # Generate log data
        for fmt in ["txt", "json"]:
            try:
                filepath = self.generate_log_data(volume=volume, format=fmt)
                results[f"logs_{fmt}"] = filepath
            except Exception as e:
                self.logger.error("Failed to generate log data", error=str(e))
        
        self.logger.info("All data generation completed", results=results)
        return results
    
    def generate_realistic_dataset(self, 
                                 dataset_type: str,
                                 volume: str = "medium",
                                 format: str = "csv") -> str:
        """
        Generate realistic dataset based on type.
        
        Args:
            dataset_type: Type of dataset (ecommerce, iot, logs, healthcare, finance)
            volume: Data volume
            format: Output format
            
        Returns:
            Path to generated file
        """
        if dataset_type == "ecommerce":
            return self.generate_ecommerce_data(volume=volume, format=format)
        elif dataset_type == "iot":
            return self.generate_iot_data(volume=volume, format=format)
        elif dataset_type == "logs":
            return self.generate_log_data(volume=volume, format=format)
        else:
            raise ValueError(f"Unknown dataset type: {dataset_type}")
    
    def get_generation_stats(self) -> Dict[str, Any]:
        """Get statistics about generated data."""
        stats = {
            'output_directory': str(self.output_dir),
            'total_files': len(list(self.output_dir.glob('*'))),
            'file_types': {},
            'total_size': 0
        }
        
        for filepath in self.output_dir.glob('*'):
            if filepath.is_file():
                file_type = filepath.suffix[1:]  # Remove dot
                file_size = filepath.stat().st_size
                
                if file_type not in stats['file_types']:
                    stats['file_types'][file_type] = {'count': 0, 'size': 0}
                
                stats['file_types'][file_type]['count'] += 1
                stats['file_types'][file_type]['size'] += file_size
                stats['total_size'] += file_size
        
        return stats 