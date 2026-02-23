import logging
from tenacity import (
    retry,
    wait_exponential,
    stop_after_attempt,
    retry_if_exception_type,
    retry_if_exception,
)
from botocore.exceptions import ClientError
from .circuit_breaker import CircuitBreakerOpenException

logger = logging.getLogger(__name__)

def is_retryable_aws_error(exception: Exception) -> bool:
    """Check if the exception is a retryable AWS error (e.g., Throttling)."""
    if isinstance(exception, CircuitBreakerOpenException):
        # Don't retry if the circuit is already open; let it fail fast
        return False
        
    if isinstance(exception, ClientError):
        error_code = exception.response.get("Error", {}).get("Code", "")
        # Retry on throttling and internal server errors
        retryable_codes = [
            "Throttling",
            "ThrottlingException",
            "RequestLimitExceeded",
            "TooManyRequestsException",
            "ProvisionedThroughputExceededException",
            "InternalError",
            "ServiceUnavailable"
        ]
        if error_code in retryable_codes:
            logger.debug(f"AWS API Retryable Error encountered: {error_code}")
            return True
        elif error_code in ["AccessDenied", "UnauthorizedOperation"]:
            return False
            
    return False

def with_exponential_backoff(max_attempts: int = 4, min_wait: float = 1.0, max_wait: float = 10.0):
    """
    Decorator that applies exponential backoff for AWS API calls.
    Combined with CircuitBreaker, it handles localized throttling while
    the circuit breaker protects against full system degradation.
    """
    return retry(
        retry=retry_if_exception(is_retryable_aws_error),
        wait=wait_exponential(multiplier=min_wait, max=max_wait),
        stop=stop_after_attempt(max_attempts),
        reraise=True
    )
