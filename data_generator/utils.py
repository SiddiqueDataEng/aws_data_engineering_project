"""
Data Generator Utilities

This module provides utility functions for data generation, file handling,
and data processing operations.
"""

import os
import re
import json
import csv
import logging
import hashlib
import structlog
from typing import Dict, List, Any, Optional, Union, Tuple
from pathlib import Path
from datetime import datetime, timedelta
import pandas as pd
import numpy as np
from faker import Faker
import yaml


class DataUtils:
    """
    Utility class for data generation and processing operations.
    
    Provides helper functions for file operations, data validation,
    format conversion, and other common data engineering tasks.
    """
    
    def __init__(self):
        """Initialize the data utilities."""
        self.logger = structlog.get_logger()
        self.fake = Faker()
    
    def parse_size(self, size_str: str) -> int:
        """
        Parse size string to bytes.
        
        Args:
            size_str: Size string (e.g., "1GB", "500MB", "100KB")
            
        Returns:
            Size in bytes
        """
        size_str = size_str.upper()
        
        if size_str.endswith('KB'):
            return int(float(size_str[:-2]) * 1024)
        elif size_str.endswith('MB'):
            return int(float(size_str[:-2]) * 1024 * 1024)
        elif size_str.endswith('GB'):
            return int(float(size_str[:-2]) * 1024 * 1024 * 1024)
        elif size_str.endswith('TB'):
            return int(float(size_str[:-2]) * 1024 * 1024 * 1024 * 1024)
        else:
            return int(size_str)
    
    def format_size(self, bytes_size: int) -> str:
        """
        Format bytes to human readable string.
        
        Args:
            bytes_size: Size in bytes
            
        Returns:
            Formatted size string
        """
        for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
            if bytes_size < 1024.0:
                return f"{bytes_size:.2f} {unit}"
            bytes_size /= 1024.0
        return f"{bytes_size:.2f} PB"
    
    def estimate_records(self, target_size: int, avg_record_size: int = 1000) -> int:
        """
        Estimate number of records needed for target size.
        
        Args:
            target_size: Target size in bytes
            avg_record_size: Average record size in bytes
            
        Returns:
            Estimated number of records
        """
        return max(1, target_size // avg_record_size)
    
    def generate_file_path(self, 
                          base_dir: str,
                          data_type: str,
                          format: str,
                          timestamp: Optional[datetime] = None) -> str:
        """
        Generate file path for data file.
        
        Args:
            base_dir: Base directory
            data_type: Type of data
            format: File format
            timestamp: Timestamp for file naming
            
        Returns:
            Generated file path
        """
        if timestamp is None:
            timestamp = datetime.now()
        
        date_str = timestamp.strftime('%Y%m%d')
        time_str = timestamp.strftime('%H%M%S')
        
        filename = f"{data_type}_{date_str}_{time_str}.{format}"
        return os.path.join(base_dir, date_str, filename)
    
    def create_directory_structure(self, base_path: str, structure: Dict[str, Any]) -> None:
        """
        Create directory structure.
        
        Args:
            base_path: Base path
            structure: Directory structure definition
        """
        base_path = Path(base_path)
        
        for key, value in structure.items():
            if isinstance(value, dict):
                # Create subdirectory
                subdir = base_path / key
                subdir.mkdir(parents=True, exist_ok=True)
                self.create_directory_structure(str(subdir), value)
            else:
                # Create file or directory
                path = base_path / key
                if isinstance(value, str):
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.touch()
                else:
                    path.mkdir(parents=True, exist_ok=True)
    
    def validate_file_format(self, file_path: str, expected_format: str) -> bool:
        """
        Validate file format.
        
        Args:
            file_path: Path to file
            expected_format: Expected format
            
        Returns:
            True if format is valid, False otherwise
        """
        file_path = Path(file_path)
        
        if not file_path.exists():
            return False
        
        # Check file extension
        if file_path.suffix.lower() != f".{expected_format.lower()}":
            return False
        
        # Additional format-specific validation
        try:
            if expected_format.lower() == "csv":
                with open(file_path, 'r') as f:
                    csv.reader(f)
            elif expected_format.lower() == "json":
                with open(file_path, 'r') as f:
                    json.load(f)
            elif expected_format.lower() == "parquet":
                pd.read_parquet(file_path)
            elif expected_format.lower() == "yaml":
                with open(file_path, 'r') as f:
                    yaml.safe_load(f)
        except Exception as e:
            self.logger.warning(f"File format validation failed", file_path=str(file_path), error=str(e))
            return False
        
        return True
    
    def calculate_file_hash(self, file_path: str, algorithm: str = "md5") -> str:
        """
        Calculate file hash.
        
        Args:
            file_path: Path to file
            algorithm: Hash algorithm (md5, sha1, sha256)
            
        Returns:
            File hash
        """
        hash_func = hashlib.new(algorithm)
        
        with open(file_path, 'rb') as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hash_func.update(chunk)
        
        return hash_func.hexdigest()
    
    def compress_file(self, file_path: str, compression: str = "gzip") -> str:
        """
        Compress file.
        
        Args:
            file_path: Path to file
            compression: Compression type (gzip, bz2, lzma)
            
        Returns:
            Path to compressed file
        """
        import gzip
        import bz2
        import lzma
        
        file_path = Path(file_path)
        compressed_path = file_path.with_suffix(f"{file_path.suffix}.{compression}")
        
        if compression == "gzip":
            with open(file_path, 'rb') as f_in:
                with gzip.open(compressed_path, 'wb') as f_out:
                    f_out.writelines(f_in)
        elif compression == "bz2":
            with open(file_path, 'rb') as f_in:
                with bz2.open(compressed_path, 'wb') as f_out:
                    f_out.writelines(f_in)
        elif compression == "lzma":
            with open(file_path, 'rb') as f_in:
                with lzma.open(compressed_path, 'wb') as f_out:
                    f_out.writelines(f_in)
        else:
            raise ValueError(f"Unsupported compression: {compression}")
        
        return str(compressed_path)
    
    def decompress_file(self, file_path: str) -> str:
        """
        Decompress file.
        
        Args:
            file_path: Path to compressed file
            
        Returns:
            Path to decompressed file
        """
        import gzip
        import bz2
        import lzma
        
        file_path = Path(file_path)
        
        if file_path.suffix.endswith('.gz'):
            decompressed_path = file_path.with_suffix('')
            with gzip.open(file_path, 'rb') as f_in:
                with open(decompressed_path, 'wb') as f_out:
                    f_out.writelines(f_in)
        elif file_path.suffix.endswith('.bz2'):
            decompressed_path = file_path.with_suffix('')
            with bz2.open(file_path, 'rb') as f_in:
                with open(decompressed_path, 'wb') as f_out:
                    f_out.writelines(f_in)
        elif file_path.suffix.endswith('.xz'):
            decompressed_path = file_path.with_suffix('')
            with lzma.open(file_path, 'rb') as f_in:
                with open(decompressed_path, 'wb') as f_out:
                    f_out.writelines(f_in)
        else:
            raise ValueError(f"Unknown compression format: {file_path.suffix}")
        
        return str(decompressed_path)
    
    def split_file(self, file_path: str, num_parts: int, output_dir: str) -> List[str]:
        """
        Split file into multiple parts.
        
        Args:
            file_path: Path to file
            num_parts: Number of parts to split into
            output_dir: Output directory
            
        Returns:
            List of output file paths
        """
        file_path = Path(file_path)
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        
        # Get file size
        file_size = file_path.stat().st_size
        part_size = file_size // num_parts
        
        output_files = []
        
        with open(file_path, 'rb') as f_in:
            for i in range(num_parts):
                output_file = output_dir / f"{file_path.stem}_part_{i+1}{file_path.suffix}"
                output_files.append(str(output_file))
                
                with open(output_file, 'wb') as f_out:
                    if i == num_parts - 1:
                        # Last part gets remaining bytes
                        f_out.write(f_in.read())
                    else:
                        f_out.write(f_in.read(part_size))
        
        return output_files
    
    def merge_files(self, file_paths: List[str], output_path: str) -> str:
        """
        Merge multiple files into one.
        
        Args:
            file_paths: List of file paths to merge
            output_path: Output file path
            
        Returns:
            Path to merged file
        """
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_path, 'wb') as f_out:
            for file_path in file_paths:
                with open(file_path, 'rb') as f_in:
                    f_out.write(f_in.read())
        
        return str(output_path)
    
    def sample_data(self, data: List[Dict[str, Any]], sample_size: int, method: str = "random") -> List[Dict[str, Any]]:
        """
        Sample data from list.
        
        Args:
            data: Input data
            sample_size: Size of sample
            method: Sampling method (random, systematic, stratified)
            
        Returns:
            Sampled data
        """
        if len(data) <= sample_size:
            return data
        
        if method == "random":
            return np.random.choice(data, sample_size, replace=False).tolist()
        elif method == "systematic":
            step = len(data) // sample_size
            return [data[i] for i in range(0, len(data), step)][:sample_size]
        elif method == "stratified":
            # Simple stratified sampling - can be enhanced for complex cases
            return np.random.choice(data, sample_size, replace=False).tolist()
        else:
            raise ValueError(f"Unknown sampling method: {method}")
    
    def validate_data_quality(self, data: List[Dict[str, Any]], rules: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validate data quality based on rules.
        
        Args:
            data: Data to validate
            rules: Quality rules
            
        Returns:
            Validation results
        """
        results = {
            "total_records": len(data),
            "valid_records": 0,
            "invalid_records": 0,
            "quality_score": 0.0,
            "errors": []
        }
        
        if not data:
            return results
        
        valid_count = 0
        
        for i, record in enumerate(data):
            record_valid = True
            
            for field, rule in rules.items():
                if field in record:
                    value = record[field]
                    
                    # Check required fields
                    if rule.get("required", False) and value is None:
                        results["errors"].append(f"Record {i}: Required field '{field}' is missing")
                        record_valid = False
                    
                    # Check data types
                    if "type" in rule:
                        expected_type = rule["type"]
                        if not self._check_data_type(value, expected_type):
                            results["errors"].append(f"Record {i}: Field '{field}' has wrong type")
                            record_valid = False
                    
                    # Check value ranges
                    if "min_value" in rule and value < rule["min_value"]:
                        results["errors"].append(f"Record {i}: Field '{field}' value {value} below minimum {rule['min_value']}")
                        record_valid = False
                    
                    if "max_value" in rule and value > rule["max_value"]:
                        results["errors"].append(f"Record {i}: Field '{field}' value {value} above maximum {rule['max_value']}")
                        record_valid = False
                    
                    # Check patterns
                    if "pattern" in rule and not re.match(rule["pattern"], str(value)):
                        results["errors"].append(f"Record {i}: Field '{field}' does not match pattern {rule['pattern']}")
                        record_valid = False
                else:
                    if rule.get("required", False):
                        results["errors"].append(f"Record {i}: Required field '{field}' is missing")
                        record_valid = False
            
            if record_valid:
                valid_count += 1
        
        results["valid_records"] = valid_count
        results["invalid_records"] = len(data) - valid_count
        results["quality_score"] = valid_count / len(data) if data else 0.0
        
        return results
    
    def _check_data_type(self, value: Any, expected_type: str) -> bool:
        """
        Check if value matches expected type.
        
        Args:
            value: Value to check
            expected_type: Expected type
            
        Returns:
            True if type matches, False otherwise
        """
        try:
            if expected_type == "string":
                return isinstance(value, str)
            elif expected_type == "integer":
                return isinstance(value, int)
            elif expected_type == "float":
                return isinstance(value, (int, float))
            elif expected_type == "boolean":
                return isinstance(value, bool)
            elif expected_type == "datetime":
                return isinstance(value, datetime)
            elif expected_type == "uuid":
                return isinstance(value, str) and len(value) == 36
            else:
                return True
        except:
            return False
    
    def generate_data_summary(self, data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Generate summary statistics for data.
        
        Args:
            data: Data to summarize
            
        Returns:
            Summary statistics
        """
        if not data:
            return {"error": "No data provided"}
        
        summary = {
            "total_records": len(data),
            "fields": {},
            "data_types": {},
            "missing_values": {},
            "unique_values": {},
            "numeric_stats": {}
        }
        
        # Get all field names
        all_fields = set()
        for record in data:
            all_fields.update(record.keys())
        
        for field in all_fields:
            values = [record.get(field) for record in data]
            
            # Count missing values
            missing_count = sum(1 for v in values if v is None)
            summary["missing_values"][field] = missing_count
            
            # Count unique values
            unique_values = set(v for v in values if v is not None)
            summary["unique_values"][field] = len(unique_values)
            
            # Determine data type
            non_null_values = [v for v in values if v is not None]
            if non_null_values:
                sample_value = non_null_values[0]
                if isinstance(sample_value, str):
                    summary["data_types"][field] = "string"
                elif isinstance(sample_value, int):
                    summary["data_types"][field] = "integer"
                elif isinstance(sample_value, float):
                    summary["data_types"][field] = "float"
                elif isinstance(sample_value, bool):
                    summary["data_types"][field] = "boolean"
                elif isinstance(sample_value, datetime):
                    summary["data_types"][field] = "datetime"
                else:
                    summary["data_types"][field] = "unknown"
                
                # Calculate numeric statistics
                if summary["data_types"][field] in ["integer", "float"]:
                    numeric_values = [v for v in non_null_values if isinstance(v, (int, float))]
                    if numeric_values:
                        summary["numeric_stats"][field] = {
                            "min": min(numeric_values),
                            "max": max(numeric_values),
                            "mean": np.mean(numeric_values),
                            "median": np.median(numeric_values),
                            "std": np.std(numeric_values)
                        }
        
        return summary
    
    def export_summary_report(self, summary: Dict[str, Any], output_path: str, format: str = "json") -> str:
        """
        Export summary report to file.
        
        Args:
            summary: Summary data
            output_path: Output file path
            format: Output format (json, csv, html)
            
        Returns:
            Path to exported file
        """
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        if format == "json":
            with open(output_path, 'w') as f:
                json.dump(summary, f, indent=2, default=str)
        elif format == "csv":
            # Flatten summary for CSV export
            flattened_data = []
            for field, stats in summary.get("numeric_stats", {}).items():
                row = {"field": field}
                row.update(stats)
                flattened_data.append(row)
            
            if flattened_data:
                df = pd.DataFrame(flattened_data)
                df.to_csv(output_path, index=False)
        elif format == "html":
            # Create simple HTML report
            html_content = f"""
            <html>
            <head><title>Data Summary Report</title></head>
            <body>
                <h1>Data Summary Report</h1>
                <p>Total Records: {summary.get('total_records', 0)}</p>
                <h2>Field Statistics</h2>
                <table border="1">
                    <tr><th>Field</th><th>Type</th><th>Missing</th><th>Unique</th></tr>
            """
            
            for field in summary.get("fields", {}):
                html_content += f"""
                    <tr>
                        <td>{field}</td>
                        <td>{summary.get('data_types', {}).get(field, 'unknown')}</td>
                        <td>{summary.get('missing_values', {}).get(field, 0)}</td>
                        <td>{summary.get('unique_values', {}).get(field, 0)}</td>
                    </tr>
                """
            
            html_content += "</table></body></html>"
            
            with open(output_path, 'w') as f:
                f.write(html_content)
        else:
            raise ValueError(f"Unsupported format: {format}")
        
        return str(output_path) 