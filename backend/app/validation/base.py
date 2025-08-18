from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional
from pydantic import BaseModel
from enum import Enum


class ValidationSeverity(str, Enum):
    ERROR = "error"
    WARNING = "warning"
    INFO = "info"


class ValidationResult(BaseModel):
    """Result of a validation check"""
    is_valid: bool
    message: str
    severity: ValidationSeverity = ValidationSeverity.ERROR
    field_path: Optional[str] = None
    expected_value: Optional[Any] = None
    actual_value: Optional[Any] = None
    rule_name: Optional[str] = None


class ValidationRule(ABC):
    """Base class for all validation rules"""
    
    def __init__(self, name: str, config: Dict[str, Any], severity: ValidationSeverity = ValidationSeverity.ERROR):
        self.name = name
        self.config = config
        self.severity = severity
    
    @abstractmethod
    async def validate(self, metadata: Dict[str, Any]) -> List[ValidationResult]:
        """
        Validate metadata against this rule
        
        Args:
            metadata: The metadata dictionary to validate
            
        Returns:
            List of validation results
        """
        pass
    
    def applies_to(self, metadata: Dict[str, Any]) -> bool:
        """
        Check if this rule applies to the given metadata
        
        Args:
            metadata: The metadata to check
            
        Returns:
            True if the rule should be applied
        """
        # Default implementation - rule applies to all metadata
        # Override in subclasses for conditional rules
        return True


class QualityMetrics(BaseModel):
    """Quality metrics for a metadata record"""
    completeness_score: float  # 0.0 to 1.0
    accuracy_score: float      # 0.0 to 1.0
    consistency_score: float   # 0.0 to 1.0
    timeliness_score: float    # 0.0 to 1.0
    overall_score: float       # 0.0 to 1.0


class ValidationEngine:
    """Main validation engine that orchestrates all validation rules"""
    
    def __init__(self):
        self.rules: List[ValidationRule] = []
    
    def add_rule(self, rule: ValidationRule):
        """Add a validation rule to the engine"""
        self.rules.append(rule)
    
    def remove_rule(self, rule_name: str):
        """Remove a validation rule by name"""
        self.rules = [rule for rule in self.rules if rule.name != rule_name]
    
    async def validate(self, metadata: Dict[str, Any]) -> Tuple[List[ValidationResult], QualityMetrics]:
        """
        Run all applicable validation rules on metadata
        
        Args:
            metadata: The metadata to validate
            
        Returns:
            Tuple of (validation_results, quality_metrics)
        """
        all_results = []
        applicable_rules = []
        
        # Run all applicable rules
        for rule in self.rules:
            if rule.applies_to(metadata):
                applicable_rules.append(rule.name)
                try:
                    results = await rule.validate(metadata)
                    all_results.extend(results)
                except Exception as e:
                    # Log error and create error result
                    error_result = ValidationResult(
                        is_valid=False,
                        message=f"Rule execution failed: {str(e)}",
                        severity=ValidationSeverity.ERROR,
                        rule_name=rule.name
                    )
                    all_results.append(error_result)
        
        # Calculate quality metrics
        metrics = self._calculate_quality_metrics(all_results, metadata)
        
        return all_results, metrics, applicable_rules
    
    def _calculate_quality_metrics(self, results: List[ValidationResult], metadata: Dict[str, Any]) -> QualityMetrics:
        """Calculate quality metrics based on validation results"""
        
        # Separate results by severity
        errors = [r for r in results if r.severity == ValidationSeverity.ERROR and not r.is_valid]
        warnings = [r for r in results if r.severity == ValidationSeverity.WARNING and not r.is_valid]
        
        total_checks = len(results)
        if total_checks == 0:
            return QualityMetrics(
                completeness_score=1.0,
                accuracy_score=1.0,
                consistency_score=1.0,
                timeliness_score=1.0,
                overall_score=1.0
            )
        
        # Completeness score - based on required fields presence
        completeness_score = self._calculate_completeness_score(metadata)
        
        # Accuracy score - based on validation errors
        error_rate = len(errors) / total_checks
        accuracy_score = max(0.0, 1.0 - error_rate)
        
        # Consistency score - based on cross-field validation
        consistency_score = self._calculate_consistency_score(results, metadata)
        
        # Timeliness score - based on data freshness
        timeliness_score = self._calculate_timeliness_score(metadata)
        
        # Overall score - weighted average
        overall_score = (
            completeness_score * 0.3 +
            accuracy_score * 0.4 +
            consistency_score * 0.2 +
            timeliness_score * 0.1
        )
        
        return QualityMetrics(
            completeness_score=round(completeness_score, 3),
            accuracy_score=round(accuracy_score, 3),
            consistency_score=round(consistency_score, 3),
            timeliness_score=round(timeliness_score, 3),
            overall_score=round(overall_score, 3)
        )
    
    def _calculate_completeness_score(self, metadata: Dict[str, Any]) -> float:
        """Calculate completeness score based on required fields"""
        required_fields = ['dataset_id', 'file_path', 'tags']
        optional_important_fields = ['sensor_data', 'file_size_bytes', 'file_type']
        
        # Check required fields
        required_present = sum(1 for field in required_fields if metadata.get(field))
        required_score = required_present / len(required_fields)
        
        # Check optional important fields
        optional_present = sum(1 for field in optional_important_fields if metadata.get(field))
        optional_score = optional_present / len(optional_important_fields)
        
        # Weighted score (required fields are more important)
        return (required_score * 0.8) + (optional_score * 0.2)
    
    def _calculate_consistency_score(self, results: List[ValidationResult], metadata: Dict[str, Any]) -> float:
        """Calculate consistency score based on cross-field validation"""
        # This is a simplified implementation
        # In practice, you'd have specific consistency rules
        consistency_errors = [r for r in results if 'consistency' in r.message.lower() and not r.is_valid]
        
        if not results:
            return 1.0
        
        consistency_rate = 1.0 - (len(consistency_errors) / len(results))
        return max(0.0, consistency_rate)
    
    def _calculate_timeliness_score(self, metadata: Dict[str, Any]) -> float:
        """Calculate timeliness score based on data age"""
        # This is a simplified implementation
        # In practice, you'd check timestamps and data freshness requirements
        
        # For now, assume all data is timely unless specifically flagged
        return 1.0
