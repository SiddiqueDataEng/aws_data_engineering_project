"""
Data Schema Definitions

This module contains schema definitions for various data types used in the
AWS data engineering project. Includes validation rules and data type mappings.
"""

from typing import Dict, List, Any, Optional, Union
from datetime import datetime
import json
import yaml
from dataclasses import dataclass, field
from enum import Enum
import re


class DataType(Enum):
    """Supported data types."""
    STRING = "string"
    INTEGER = "integer"
    FLOAT = "float"
    BOOLEAN = "boolean"
    DATETIME = "datetime"
    DATE = "date"
    UUID = "uuid"
    EMAIL = "email"
    PHONE = "phone"
    ADDRESS = "address"
    IP_ADDRESS = "ip_address"
    JSON = "json"


class ValidationRule(Enum):
    """Validation rule types."""
    REQUIRED = "required"
    MIN_VALUE = "min_value"
    MAX_VALUE = "max_value"
    PATTERN = "pattern"
    ENUM = "enum"
    LENGTH = "length"
    CUSTOM = "custom"


@dataclass
class FieldDefinition:
    """Definition of a data field."""
    name: str
    data_type: DataType
    description: str = ""
    required: bool = True
    default_value: Any = None
    validation_rules: Dict[str, Any] = field(default_factory=dict)
    generator_config: Dict[str, Any] = field(default_factory=dict)


@dataclass
class SchemaDefinition:
    """Complete schema definition."""
    name: str
    version: str = "1.0"
    description: str = ""
    fields: List[FieldDefinition] = field(default_factory=list)
    validation_rules: Dict[str, Any] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)


class DataSchema:
    """
    Data schema management class.
    
    Provides schema definitions, validation, and metadata management
    for various data types in the data engineering project.
    """
    
    def __init__(self):
        """Initialize the data schema manager."""
        self.schemas = {}
        self._load_default_schemas()
    
    def _load_default_schemas(self):
        """Load default schema definitions."""
        self._load_ecommerce_schemas()
        self._load_iot_schemas()
        self._load_log_schemas()
        self._load_healthcare_schemas()
        self._load_finance_schemas()
    
    def _load_ecommerce_schemas(self):
        """Load e-commerce related schemas."""
        
        # Orders Schema
        orders_schema = SchemaDefinition(
            name="ecommerce_orders",
            description="E-commerce order data schema",
            fields=[
                FieldDefinition(
                    name="order_id",
                    data_type=DataType.UUID,
                    description="Unique order identifier",
                    validation_rules={"required": True, "unique": True}
                ),
                FieldDefinition(
                    name="customer_id",
                    data_type=DataType.UUID,
                    description="Customer identifier",
                    validation_rules={"required": True}
                ),
                FieldDefinition(
                    name="product_id",
                    data_type=DataType.UUID,
                    description="Product identifier",
                    validation_rules={"required": True}
                ),
                FieldDefinition(
                    name="product_name",
                    data_type=DataType.STRING,
                    description="Product name",
                    validation_rules={"required": True, "min_length": 1, "max_length": 200}
                ),
                FieldDefinition(
                    name="category",
                    data_type=DataType.STRING,
                    description="Product category",
                    validation_rules={"enum": ["Electronics", "Clothing", "Books", "Home", "Sports"]}
                ),
                FieldDefinition(
                    name="price",
                    data_type=DataType.FLOAT,
                    description="Product price",
                    validation_rules={"min_value": 0.01, "max_value": 10000.0}
                ),
                FieldDefinition(
                    name="quantity",
                    data_type=DataType.INTEGER,
                    description="Order quantity",
                    validation_rules={"min_value": 1, "max_value": 100}
                ),
                FieldDefinition(
                    name="order_date",
                    data_type=DataType.DATETIME,
                    description="Order date and time",
                    validation_rules={"required": True}
                ),
                FieldDefinition(
                    name="status",
                    data_type=DataType.STRING,
                    description="Order status",
                    validation_rules={"enum": ["pending", "processing", "shipped", "delivered", "cancelled"]}
                ),
                FieldDefinition(
                    name="payment_method",
                    data_type=DataType.STRING,
                    description="Payment method",
                    validation_rules={"enum": ["credit_card", "debit_card", "paypal", "apple_pay", "google_pay"]}
                ),
                FieldDefinition(
                    name="shipping_address",
                    data_type=DataType.ADDRESS,
                    description="Shipping address",
                    validation_rules={"required": True}
                ),
                FieldDefinition(
                    name="total_amount",
                    data_type=DataType.FLOAT,
                    description="Total order amount",
                    validation_rules={"min_value": 0.01}
                )
            ]
        )
        
        # Customers Schema
        customers_schema = SchemaDefinition(
            name="ecommerce_customers",
            description="E-commerce customer data schema",
            fields=[
                FieldDefinition(
                    name="customer_id",
                    data_type=DataType.UUID,
                    description="Unique customer identifier",
                    validation_rules={"required": True, "unique": True}
                ),
                FieldDefinition(
                    name="first_name",
                    data_type=DataType.STRING,
                    description="Customer first name",
                    validation_rules={"required": True, "min_length": 1, "max_length": 50}
                ),
                FieldDefinition(
                    name="last_name",
                    data_type=DataType.STRING,
                    description="Customer last name",
                    validation_rules={"required": True, "min_length": 1, "max_length": 50}
                ),
                FieldDefinition(
                    name="email",
                    data_type=DataType.EMAIL,
                    description="Customer email address",
                    validation_rules={"required": True, "unique": True}
                ),
                FieldDefinition(
                    name="phone",
                    data_type=DataType.PHONE,
                    description="Customer phone number"
                ),
                FieldDefinition(
                    name="date_of_birth",
                    data_type=DataType.DATE,
                    description="Customer date of birth"
                ),
                FieldDefinition(
                    name="registration_date",
                    data_type=DataType.DATETIME,
                    description="Customer registration date",
                    validation_rules={"required": True}
                ),
                FieldDefinition(
                    name="loyalty_points",
                    data_type=DataType.INTEGER,
                    description="Customer loyalty points",
                    default_value=0,
                    validation_rules={"min_value": 0}
                ),
                FieldDefinition(
                    name="is_active",
                    data_type=DataType.BOOLEAN,
                    description="Customer active status",
                    default_value=True
                )
            ]
        )
        
        # Products Schema
        products_schema = SchemaDefinition(
            name="ecommerce_products",
            description="E-commerce product data schema",
            fields=[
                FieldDefinition(
                    name="product_id",
                    data_type=DataType.UUID,
                    description="Unique product identifier",
                    validation_rules={"required": True, "unique": True}
                ),
                FieldDefinition(
                    name="name",
                    data_type=DataType.STRING,
                    description="Product name",
                    validation_rules={"required": True, "min_length": 1, "max_length": 200}
                ),
                FieldDefinition(
                    name="category",
                    data_type=DataType.STRING,
                    description="Product category",
                    validation_rules={"enum": ["Electronics", "Clothing", "Books", "Home", "Sports"]}
                ),
                FieldDefinition(
                    name="brand",
                    data_type=DataType.STRING,
                    description="Product brand",
                    validation_rules={"min_length": 1, "max_length": 100}
                ),
                FieldDefinition(
                    name="price",
                    data_type=DataType.FLOAT,
                    description="Product price",
                    validation_rules={"min_value": 0.01, "max_value": 10000.0}
                ),
                FieldDefinition(
                    name="description",
                    data_type=DataType.STRING,
                    description="Product description",
                    validation_rules={"max_length": 1000}
                ),
                FieldDefinition(
                    name="stock_quantity",
                    data_type=DataType.INTEGER,
                    description="Available stock quantity",
                    default_value=0,
                    validation_rules={"min_value": 0}
                ),
                FieldDefinition(
                    name="created_date",
                    data_type=DataType.DATETIME,
                    description="Product creation date",
                    validation_rules={"required": True}
                ),
                FieldDefinition(
                    name="is_active",
                    data_type=DataType.BOOLEAN,
                    description="Product active status",
                    default_value=True
                )
            ]
        )
        
        self.schemas.update({
            "ecommerce_orders": orders_schema,
            "ecommerce_customers": customers_schema,
            "ecommerce_products": products_schema
        })
    
    def _load_iot_schemas(self):
        """Load IoT related schemas."""
        
        # Sensor Data Schema
        sensor_schema = SchemaDefinition(
            name="iot_sensor_data",
            description="IoT sensor data schema",
            fields=[
                FieldDefinition(
                    name="sensor_id",
                    data_type=DataType.UUID,
                    description="Unique sensor identifier",
                    validation_rules={"required": True}
                ),
                FieldDefinition(
                    name="timestamp",
                    data_type=DataType.DATETIME,
                    description="Sensor reading timestamp",
                    validation_rules={"required": True}
                ),
                FieldDefinition(
                    name="temperature",
                    data_type=DataType.FLOAT,
                    description="Temperature reading in Celsius",
                    validation_rules={"min_value": -50.0, "max_value": 100.0}
                ),
                FieldDefinition(
                    name="humidity",
                    data_type=DataType.FLOAT,
                    description="Humidity reading in percentage",
                    validation_rules={"min_value": 0.0, "max_value": 100.0}
                ),
                FieldDefinition(
                    name="pressure",
                    data_type=DataType.FLOAT,
                    description="Pressure reading in hPa",
                    validation_rules={"min_value": 800.0, "max_value": 1200.0}
                ),
                FieldDefinition(
                    name="location",
                    data_type=DataType.STRING,
                    description="Sensor location",
                    validation_rules={"required": True}
                ),
                FieldDefinition(
                    name="device_type",
                    data_type=DataType.STRING,
                    description="Type of IoT device",
                    validation_rules={"enum": ["thermostat", "security_camera", "smart_light", "air_quality_monitor"]}
                ),
                FieldDefinition(
                    name="battery_level",
                    data_type=DataType.FLOAT,
                    description="Device battery level in percentage",
                    validation_rules={"min_value": 0.0, "max_value": 100.0}
                ),
                FieldDefinition(
                    name="signal_strength",
                    data_type=DataType.INTEGER,
                    description="Signal strength (1-5)",
                    validation_rules={"min_value": 1, "max_value": 5}
                )
            ]
        )
        
        # Device Events Schema
        events_schema = SchemaDefinition(
            name="iot_device_events",
            description="IoT device events schema",
            fields=[
                FieldDefinition(
                    name="event_id",
                    data_type=DataType.UUID,
                    description="Unique event identifier",
                    validation_rules={"required": True, "unique": True}
                ),
                FieldDefinition(
                    name="device_id",
                    data_type=DataType.UUID,
                    description="Device identifier",
                    validation_rules={"required": True}
                ),
                FieldDefinition(
                    name="event_type",
                    data_type=DataType.STRING,
                    description="Type of event",
                    validation_rules={"enum": ["motion_detected", "door_opened", "temperature_alert", "battery_low", "connection_lost"]}
                ),
                FieldDefinition(
                    name="timestamp",
                    data_type=DataType.DATETIME,
                    description="Event timestamp",
                    validation_rules={"required": True}
                ),
                FieldDefinition(
                    name="severity",
                    data_type=DataType.STRING,
                    description="Event severity level",
                    validation_rules={"enum": ["low", "medium", "high", "critical"]}
                ),
                FieldDefinition(
                    name="message",
                    data_type=DataType.STRING,
                    description="Event message",
                    validation_rules={"max_length": 500}
                ),
                FieldDefinition(
                    name="location",
                    data_type=DataType.ADDRESS,
                    description="Event location"
                )
            ]
        )
        
        self.schemas.update({
            "iot_sensor_data": sensor_schema,
            "iot_device_events": events_schema
        })
    
    def _load_log_schemas(self):
        """Load log related schemas."""
        
        # Application Logs Schema
        app_logs_schema = SchemaDefinition(
            name="application_logs",
            description="Application log data schema",
            fields=[
                FieldDefinition(
                    name="log_id",
                    data_type=DataType.UUID,
                    description="Unique log identifier",
                    validation_rules={"required": True, "unique": True}
                ),
                FieldDefinition(
                    name="timestamp",
                    data_type=DataType.DATETIME,
                    description="Log timestamp",
                    validation_rules={"required": True}
                ),
                FieldDefinition(
                    name="level",
                    data_type=DataType.STRING,
                    description="Log level",
                    validation_rules={"enum": ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]}
                ),
                FieldDefinition(
                    name="service",
                    data_type=DataType.STRING,
                    description="Service name",
                    validation_rules={"enum": ["web_server", "api_gateway", "database", "cache", "payment_processor"]}
                ),
                FieldDefinition(
                    name="message",
                    data_type=DataType.STRING,
                    description="Log message",
                    validation_rules={"required": True, "max_length": 1000}
                ),
                FieldDefinition(
                    name="user_id",
                    data_type=DataType.UUID,
                    description="User identifier"
                ),
                FieldDefinition(
                    name="session_id",
                    data_type=DataType.UUID,
                    description="Session identifier"
                ),
                FieldDefinition(
                    name="ip_address",
                    data_type=DataType.IP_ADDRESS,
                    description="Client IP address"
                ),
                FieldDefinition(
                    name="user_agent",
                    data_type=DataType.STRING,
                    description="User agent string",
                    validation_rules={"max_length": 500}
                ),
                FieldDefinition(
                    name="response_time",
                    data_type=DataType.FLOAT,
                    description="Response time in seconds",
                    validation_rules={"min_value": 0.0, "max_value": 60.0}
                ),
                FieldDefinition(
                    name="status_code",
                    data_type=DataType.INTEGER,
                    description="HTTP status code",
                    validation_rules={"min_value": 100, "max_value": 599}
                )
            ]
        )
        
        # Security Logs Schema
        security_logs_schema = SchemaDefinition(
            name="security_logs",
            description="Security log data schema",
            fields=[
                FieldDefinition(
                    name="log_id",
                    data_type=DataType.UUID,
                    description="Unique log identifier",
                    validation_rules={"required": True, "unique": True}
                ),
                FieldDefinition(
                    name="timestamp",
                    data_type=DataType.DATETIME,
                    description="Log timestamp",
                    validation_rules={"required": True}
                ),
                FieldDefinition(
                    name="event_type",
                    data_type=DataType.STRING,
                    description="Security event type",
                    validation_rules={"enum": ["login", "logout", "failed_login", "password_change", "permission_granted", "permission_denied"]}
                ),
                FieldDefinition(
                    name="user_id",
                    data_type=DataType.UUID,
                    description="User identifier",
                    validation_rules={"required": True}
                ),
                FieldDefinition(
                    name="ip_address",
                    data_type=DataType.IP_ADDRESS,
                    description="Client IP address"
                ),
                FieldDefinition(
                    name="user_agent",
                    data_type=DataType.STRING,
                    description="User agent string"
                ),
                FieldDefinition(
                    name="success",
                    data_type=DataType.BOOLEAN,
                    description="Event success status",
                    validation_rules={"required": True}
                ),
                FieldDefinition(
                    name="details",
                    data_type=DataType.STRING,
                    description="Event details",
                    validation_rules={"max_length": 1000}
                )
            ]
        )
        
        self.schemas.update({
            "application_logs": app_logs_schema,
            "security_logs": security_logs_schema
        })
    
    def _load_healthcare_schemas(self):
        """Load healthcare related schemas."""
        # Placeholder for healthcare schemas
        pass
    
    def _load_finance_schemas(self):
        """Load finance related schemas."""
        # Placeholder for finance schemas
        pass
    
    def get_schema(self, schema_name: str) -> Optional[SchemaDefinition]:
        """
        Get schema definition by name.
        
        Args:
            schema_name: Name of the schema
            
        Returns:
            Schema definition or None if not found
        """
        return self.schemas.get(schema_name)
    
    def list_schemas(self) -> List[str]:
        """
        List all available schema names.
        
        Returns:
            List of schema names
        """
        return list(self.schemas.keys())
    
    def validate_data(self, data: Dict[str, Any], schema_name: str) -> Dict[str, Any]:
        """
        Validate data against schema.
        
        Args:
            data: Data to validate
            schema_name: Name of the schema to validate against
            
        Returns:
            Validation result with errors and warnings
        """
        schema = self.get_schema(schema_name)
        if not schema:
            return {"valid": False, "errors": [f"Schema '{schema_name}' not found"]}
        
        errors = []
        warnings = []
        
        # Check required fields
        for field in schema.fields:
            if field.required and field.name not in data:
                errors.append(f"Required field '{field.name}' is missing")
            elif field.name in data:
                # Validate field value
                field_errors = self._validate_field(data[field.name], field)
                errors.extend(field_errors)
        
        return {
            "valid": len(errors) == 0,
            "errors": errors,
            "warnings": warnings,
            "schema_name": schema_name
        }
    
    def _validate_field(self, value: Any, field: FieldDefinition) -> List[str]:
        """
        Validate a single field value.
        
        Args:
            value: Field value to validate
            field: Field definition
            
        Returns:
            List of validation errors
        """
        errors = []
        
        # Type validation
        if not self._validate_type(value, field.data_type):
            errors.append(f"Field '{field.name}' has invalid type. Expected {field.data_type.value}")
            return errors
        
        # Validation rules
        for rule, rule_value in field.validation_rules.items():
            if rule == "min_value" and value < rule_value:
                errors.append(f"Field '{field.name}' value {value} is below minimum {rule_value}")
            elif rule == "max_value" and value > rule_value:
                errors.append(f"Field '{field.name}' value {value} is above maximum {rule_value}")
            elif rule == "min_length" and len(str(value)) < rule_value:
                errors.append(f"Field '{field.name}' length {len(str(value))} is below minimum {rule_value}")
            elif rule == "max_length" and len(str(value)) > rule_value:
                errors.append(f"Field '{field.name}' length {len(str(value))} is above maximum {rule_value}")
            elif rule == "enum" and value not in rule_value:
                errors.append(f"Field '{field.name}' value {value} is not in allowed values {rule_value}")
            elif rule == "pattern" and not re.match(rule_value, str(value)):
                errors.append(f"Field '{field.name}' value does not match pattern {rule_value}")
        
        return errors
    
    def _validate_type(self, value: Any, data_type: DataType) -> bool:
        """
        Validate data type.
        
        Args:
            value: Value to validate
            data_type: Expected data type
            
        Returns:
            True if type is valid, False otherwise
        """
        try:
            if data_type == DataType.STRING:
                return isinstance(value, str)
            elif data_type == DataType.INTEGER:
                return isinstance(value, int)
            elif data_type == DataType.FLOAT:
                return isinstance(value, (int, float))
            elif data_type == DataType.BOOLEAN:
                return isinstance(value, bool)
            elif data_type == DataType.DATETIME:
                return isinstance(value, datetime)
            elif data_type == DataType.DATE:
                return isinstance(value, datetime) or isinstance(value, str)
            elif data_type == DataType.UUID:
                return isinstance(value, str) and len(value) == 36
            else:
                return True  # For complex types, assume valid
        except:
            return False
    
    def export_schema(self, schema_name: str, format: str = "json") -> str:
        """
        Export schema to specified format.
        
        Args:
            schema_name: Name of the schema to export
            format: Export format (json, yaml)
            
        Returns:
            Schema in specified format
        """
        schema = self.get_schema(schema_name)
        if not schema:
            raise ValueError(f"Schema '{schema_name}' not found")
        
        # Convert schema to dict
        schema_dict = {
            "name": schema.name,
            "version": schema.version,
            "description": schema.description,
            "fields": [
                {
                    "name": field.name,
                    "data_type": field.data_type.value,
                    "description": field.description,
                    "required": field.required,
                    "default_value": field.default_value,
                    "validation_rules": field.validation_rules,
                    "generator_config": field.generator_config
                }
                for field in schema.fields
            ],
            "validation_rules": schema.validation_rules,
            "metadata": schema.metadata
        }
        
        if format == "json":
            return json.dumps(schema_dict, indent=2, default=str)
        elif format == "yaml":
            return yaml.dump(schema_dict, default_flow_style=False)
        else:
            raise ValueError(f"Unsupported format: {format}")
    
    def import_schema(self, schema_data: str, format: str = "json") -> str:
        """
        Import schema from specified format.
        
        Args:
            schema_data: Schema data in specified format
            format: Input format (json, yaml)
            
        Returns:
            Name of imported schema
        """
        if format == "json":
            schema_dict = json.loads(schema_data)
        elif format == "yaml":
            schema_dict = yaml.safe_load(schema_data)
        else:
            raise ValueError(f"Unsupported format: {format}")
        
        # Convert dict to SchemaDefinition
        fields = []
        for field_dict in schema_dict.get("fields", []):
            field = FieldDefinition(
                name=field_dict["name"],
                data_type=DataType(field_dict["data_type"]),
                description=field_dict.get("description", ""),
                required=field_dict.get("required", True),
                default_value=field_dict.get("default_value"),
                validation_rules=field_dict.get("validation_rules", {}),
                generator_config=field_dict.get("generator_config", {})
            )
            fields.append(field)
        
        schema = SchemaDefinition(
            name=schema_dict["name"],
            version=schema_dict.get("version", "1.0"),
            description=schema_dict.get("description", ""),
            fields=fields,
            validation_rules=schema_dict.get("validation_rules", {}),
            metadata=schema_dict.get("metadata", {})
        )
        
        self.schemas[schema.name] = schema
        return schema.name 