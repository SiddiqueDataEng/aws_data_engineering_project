"""
AWS Data Engineering Project - Data Generator Module

This module provides comprehensive data generation capabilities for testing
and development of AWS data engineering pipelines.

Features:
- Multi-format data generation (CSV, JSON, TXT, Parquet)
- Realistic data simulation for various domains
- Configurable volume and frequency
- Scheduled data generation
- Data quality and validation

Author: Data Engineering Team
Version: 1.0.0
"""

from .generator import DataGenerator
from .schemas import DataSchema
from .utils import DataUtils

__version__ = "1.0.0"
__author__ = "Data Engineering Team"

__all__ = [
    "DataGenerator",
    "DataSchema", 
    "DataUtils"
] 