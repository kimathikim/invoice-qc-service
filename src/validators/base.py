"""Base classes and enums for validation rules"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import Optional

from src.schemas.invoice import Invoice


class ValidationSeverity(str, Enum):
    """Severity level of validation issues"""

    ERROR = "error"  # Critical: Invoice that cannot be processed
    WARNING = "warning"  # Non-critical: Invoice that can proceed with caution
    INFO = "info"  # Informational: Just for awareness


class ValidationCategory(str, Enum):
    """Category of validation rule"""

    COMPLETENESS = "completeness"
    FORMAT = "format"
    BUSINESS = "business"
    ANOMALY = "anomaly"
    DUPLICATE = "duplicate"


@dataclass
class ValidationResult:
    """Result of a single validation check"""

    rule_id: str
    rule_name: str
    category: ValidationCategory
    severity: ValidationSeverity
    passed: bool
    message: str
    field: Optional[str] = None
    expected: Optional[str] = None
    actual: Optional[str] = None


class ValidationRule(ABC):
    """Abstract base class for validation rules"""

    def __init__(
        self,
        rule_id: str,
        name: str,
        category: ValidationCategory,
        severity: ValidationSeverity,
        description: str,
    ):
        self.rule_id = rule_id
        self.name = name
        self.category = category
        self.severity = severity
        self.description = description

    @abstractmethod
    def validate(self, invoice: Invoice) -> ValidationResult:
        """Execute the validation rule against an invoice"""
        pass

    def _pass(self, message: str = "Validation passed") -> ValidationResult:
        return ValidationResult(
            rule_id=self.rule_id,
            rule_name=self.name,
            category=self.category,
            severity=self.severity,
            passed=True,
            message=message,
        )

    def _fail(
        self,
        message: str,
        field: Optional[str] = None,
        expected: Optional[str] = None,
        actual: Optional[str] = None,
    ) -> ValidationResult:
        return ValidationResult(
            rule_id=self.rule_id,
            rule_name=self.name,
            category=self.category,
            severity=self.severity,
            passed=False,
            message=message,
            field=field,
            expected=expected,
            actual=actual,
        )

