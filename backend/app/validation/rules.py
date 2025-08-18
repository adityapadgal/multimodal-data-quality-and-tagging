from typing import Dict, Any, List
import re
from datetime import datetime, timedelta

from .base import ValidationRule, ValidationResult, ValidationSeverity


class SchemaValidationRule(ValidationRule):
    """Validates metadata against a required schema"""
    
    async def validate(self, metadata: Dict[str, Any]) -> List[ValidationResult]:
        results = []
        required_fields = self.config.get('required_fields', [])
        
        for field in required_fields:
            if field not in metadata or metadata[field] is None:
                results.append(ValidationResult(
                    is_valid=False,
                    message=f"Required field '{field}' is missing",
                    severity=self.severity,
                    field_path=field,
                    rule_name=self.name
                ))
            elif isinstance(metadata[field], str) and not metadata[field].strip():
                results.append(ValidationResult(
                    is_valid=False,
                    message=f"Required field '{field}' is empty",
                    severity=self.severity,
                    field_path=field,
                    rule_name=self.name
                ))
        
        return results


class RangeValidationRule(ValidationRule):
    """Validates numeric values are within specified ranges"""
    
    async def validate(self, metadata: Dict[str, Any]) -> List[ValidationResult]:
        results = []
        ranges = self.config.get('ranges', {})
        
        for field_path, range_config in ranges.items():
            value = self._get_nested_value(metadata, field_path)
            
            if value is None:
                continue  # Skip validation if field is not present
            
            try:
                numeric_value = float(value)
                min_val = range_config.get('min')
                max_val = range_config.get('max')
                
                if min_val is not None and numeric_value < min_val:
                    results.append(ValidationResult(
                        is_valid=False,
                        message=f"Value {numeric_value} is below minimum {min_val} for field '{field_path}'",
                        severity=self.severity,
                        field_path=field_path,
                        expected_value=f">= {min_val}",
                        actual_value=numeric_value,
                        rule_name=self.name
                    ))
                
                if max_val is not None and numeric_value > max_val:
                    results.append(ValidationResult(
                        is_valid=False,
                        message=f"Value {numeric_value} is above maximum {max_val} for field '{field_path}'",
                        severity=self.severity,
                        field_path=field_path,
                        expected_value=f"<= {max_val}",
                        actual_value=numeric_value,
                        rule_name=self.name
                    ))
                    
            except (ValueError, TypeError):
                results.append(ValidationResult(
                    is_valid=False,
                    message=f"Field '{field_path}' should be numeric but got '{value}'",
                    severity=self.severity,
                    field_path=field_path,
                    actual_value=value,
                    rule_name=self.name
                ))
        
        return results
    
    def _get_nested_value(self, data: Dict[str, Any], path: str) -> Any:
        """Get value from nested dictionary using dot notation"""
        keys = path.split('.')
        current = data
        
        for key in keys:
            if isinstance(current, dict) and key in current:
                current = current[key]
            else:
                return None
        
        return current


class CompletenessValidationRule(ValidationRule):
    """Validates data completeness requirements"""
    
    async def validate(self, metadata: Dict[str, Any]) -> List[ValidationResult]:
        results = []
        
        # Check required tags
        required_tags = self.config.get('required_tags', [])
        tags = metadata.get('tags', {})
        
        for tag in required_tags:
            if tag not in tags or not tags[tag]:
                results.append(ValidationResult(
                    is_valid=False,
                    message=f"Required tag '{tag}' is missing or empty",
                    severity=self.severity,
                    field_path=f"tags.{tag}",
                    rule_name=self.name
                ))
        
        # Check sensor data completeness
        required_sensors = self.config.get('required_sensors', [])
        sensor_data = metadata.get('sensor_data', {})
        
        for sensor in required_sensors:
            if sensor not in sensor_data or sensor_data[sensor] is None:
                results.append(ValidationResult(
                    is_valid=False,
                    message=f"Required sensor data '{sensor}' is missing",
                    severity=self.severity,
                    field_path=f"sensor_data.{sensor}",
                    rule_name=self.name
                ))
        
        return results


class LidarValidationRule(ValidationRule):
    """Specific validation for LiDAR sensor data"""
    
    async def validate(self, metadata: Dict[str, Any]) -> List[ValidationResult]:
        results = []
        sensor_data = metadata.get('sensor_data', {})
        
        # Check LiDAR point count
        lidar_points = sensor_data.get('lidar_points')
        if lidar_points is not None:
            try:
                points = int(lidar_points)
                min_points = self.config.get('min_points', 10000)
                max_points = self.config.get('max_points', 2000000)
                
                if points < min_points:
                    results.append(ValidationResult(
                        is_valid=False,
                        message=f"LiDAR point count {points} is below minimum threshold {min_points}",
                        severity=self.severity,
                        field_path="sensor_data.lidar_points",
                        expected_value=f">= {min_points}",
                        actual_value=points,
                        rule_name=self.name
                    ))
                
                if points > max_points:
                    results.append(ValidationResult(
                        is_valid=False,
                        message=f"LiDAR point count {points} exceeds maximum threshold {max_points}",
                        severity=ValidationSeverity.WARNING,
                        field_path="sensor_data.lidar_points",
                        expected_value=f"<= {max_points}",
                        actual_value=points,
                        rule_name=self.name
                    ))
                    
            except (ValueError, TypeError):
                results.append(ValidationResult(
                    is_valid=False,
                    message=f"LiDAR point count should be an integer, got '{lidar_points}'",
                    severity=self.severity,
                    field_path="sensor_data.lidar_points",
                    actual_value=lidar_points,
                    rule_name=self.name
                ))
        
        return results


class CameraValidationRule(ValidationRule):
    """Specific validation for camera sensor data"""
    
    async def validate(self, metadata: Dict[str, Any]) -> List[ValidationResult]:
        results = []
        sensor_data = metadata.get('sensor_data', {})
        
        # Check camera resolution
        resolution = sensor_data.get('camera_resolution')
        if resolution is not None:
            # Validate resolution format (e.g., "1920x1080")
            resolution_pattern = r'^\d+x\d+$'
            if not re.match(resolution_pattern, str(resolution)):
                results.append(ValidationResult(
                    is_valid=False,
                    message=f"Camera resolution '{resolution}' is not in valid format (e.g., '1920x1080')",
                    severity=self.severity,
                    field_path="sensor_data.camera_resolution",
                    expected_value="Format: WIDTHxHEIGHT",
                    actual_value=resolution,
                    rule_name=self.name
                ))
            else:
                # Check if resolution meets minimum requirements
                width, height = map(int, str(resolution).split('x'))
                min_width = self.config.get('min_width', 640)
                min_height = self.config.get('min_height', 480)
                
                if width < min_width or height < min_height:
                    results.append(ValidationResult(
                        is_valid=False,
                        message=f"Camera resolution {resolution} is below minimum {min_width}x{min_height}",
                        severity=self.severity,
                        field_path="sensor_data.camera_resolution",
                        expected_value=f">= {min_width}x{min_height}",
                        actual_value=resolution,
                        rule_name=self.name
                    ))
        
        return results


class GPSValidationRule(ValidationRule):
    """Specific validation for GPS sensor data"""
    
    async def validate(self, metadata: Dict[str, Any]) -> List[ValidationResult]:
        results = []
        sensor_data = metadata.get('sensor_data', {})
        
        # Check GPS accuracy
        gps_accuracy = sensor_data.get('gps_accuracy')
        if gps_accuracy is not None:
            try:
                accuracy = float(gps_accuracy)
                max_accuracy = self.config.get('max_accuracy_meters', 10.0)
                
                if accuracy > max_accuracy:
                    results.append(ValidationResult(
                        is_valid=False,
                        message=f"GPS accuracy {accuracy}m exceeds maximum threshold {max_accuracy}m",
                        severity=ValidationSeverity.WARNING,
                        field_path="sensor_data.gps_accuracy",
                        expected_value=f"<= {max_accuracy}m",
                        actual_value=f"{accuracy}m",
                        rule_name=self.name
                    ))
                    
            except (ValueError, TypeError):
                results.append(ValidationResult(
                    is_valid=False,
                    message=f"GPS accuracy should be numeric, got '{gps_accuracy}'",
                    severity=self.severity,
                    field_path="sensor_data.gps_accuracy",
                    actual_value=gps_accuracy,
                    rule_name=self.name
                ))
        
        return results


class FileValidationRule(ValidationRule):
    """Validates file-related metadata"""
    
    async def validate(self, metadata: Dict[str, Any]) -> List[ValidationResult]:
        results = []
        
        # Check file path format
        file_path = metadata.get('file_path')
        if file_path:
            # Check for valid file extensions
            allowed_extensions = self.config.get('allowed_extensions', [])
            if allowed_extensions:
                file_ext = file_path.split('.')[-1].lower()
                if file_ext not in allowed_extensions:
                    results.append(ValidationResult(
                        is_valid=False,
                        message=f"File extension '.{file_ext}' is not allowed. Allowed: {allowed_extensions}",
                        severity=self.severity,
                        field_path="file_path",
                        expected_value=f"Extension in {allowed_extensions}",
                        actual_value=f".{file_ext}",
                        rule_name=self.name
                    ))
        
        # Check file size
        file_size = metadata.get('file_size_bytes')
        if file_size is not None:
            try:
                size = int(file_size)
                max_size = self.config.get('max_size_bytes', 1024 * 1024 * 1024)  # 1GB default
                
                if size > max_size:
                    results.append(ValidationResult(
                        is_valid=False,
                        message=f"File size {size} bytes exceeds maximum {max_size} bytes",
                        severity=ValidationSeverity.WARNING,
                        field_path="file_size_bytes",
                        expected_value=f"<= {max_size} bytes",
                        actual_value=f"{size} bytes",
                        rule_name=self.name
                    ))
                    
            except (ValueError, TypeError):
                results.append(ValidationResult(
                    is_valid=False,
                    message=f"File size should be numeric, got '{file_size}'",
                    severity=self.severity,
                    field_path="file_size_bytes",
                    actual_value=file_size,
                    rule_name=self.name
                ))
        
        return results


class ConsistencyValidationRule(ValidationRule):
    """Validates consistency between related fields"""
    
    async def validate(self, metadata: Dict[str, Any]) -> List[ValidationResult]:
        results = []
        
        # Check consistency between tags and sensor data
        tags = metadata.get('tags', {})
        sensor_data = metadata.get('sensor_data', {})
        
        # If weather is "rain", there should be appropriate sensor readings
        weather = tags.get('weather')
        if weather == 'rain':
            # Check if visibility or other weather-related sensors show consistent data
            visibility = sensor_data.get('visibility_meters')
            if visibility is not None:
                try:
                    vis = float(visibility)
                    if vis > 1000:  # Good visibility in rain is suspicious
                        results.append(ValidationResult(
                            is_valid=False,
                            message=f"High visibility ({vis}m) inconsistent with rainy weather",
                            severity=ValidationSeverity.WARNING,
                            field_path="sensor_data.visibility_meters",
                            rule_name=self.name
                        ))
                except (ValueError, TypeError):
                    pass
        
        # Check time consistency
        time_of_day = tags.get('time_of_day')
        if time_of_day in ['night', 'evening']:
            # Check if camera settings are appropriate for low light
            camera_iso = sensor_data.get('camera_iso')
            if camera_iso is not None:
                try:
                    iso = int(camera_iso)
                    if iso < 800:  # Low ISO for night driving might be problematic
                        results.append(ValidationResult(
                            is_valid=False,
                            message=f"Low camera ISO ({iso}) for {time_of_day} conditions",
                            severity=ValidationSeverity.WARNING,
                            field_path="sensor_data.camera_iso",
                            rule_name=self.name
                        ))
                except (ValueError, TypeError):
                    pass
        
        return results
