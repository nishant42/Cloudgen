import time
import logging
import threading
from enum import Enum
from typing import Callable, Any
from botocore.exceptions import ClientError

logger = logging.getLogger(__name__)

class CircuitState(Enum):
    CLOSED = "CLOSED"
    OPEN = "OPEN"
    HALF_OPEN = "HALF_OPEN"

class CircuitBreakerOpenException(Exception):
    """Raised when the circuit breaker is open and fast-failing requests."""
    pass

class CircuitBreaker:
    """
    A thread-safe Circuit Breaker pattern to protect against persistent failures
    and AWS throttling incidents.
    """
    def __init__(self, failure_threshold: int = 5, recovery_timeout: float = 30.0):
        self.state = CircuitState.CLOSED
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.failure_count = 0
        self.last_failure_time = 0.0
        self._lock = threading.Lock()

    def call(self, func: Callable, *args, **kwargs) -> Any:
        with self._lock:
            if self.state == CircuitState.OPEN:
                if time.time() - self.last_failure_time > self.recovery_timeout:
                    logger.info("Circuit breaker transitioning to HALF_OPEN")
                    self.state = CircuitState.HALF_OPEN
                else:
                    raise CircuitBreakerOpenException("Circuit breaker is OPEN. Failing fast.")

        try:
            result = func(*args, **kwargs)
            
            with self._lock:
                if self.state == CircuitState.HALF_OPEN:
                    logger.info("Circuit breaker transitioning to CLOSED")
                    self.state = CircuitState.CLOSED
                    self.failure_count = 0
            
            return result
            
        except ClientError as e:
            error_code = e.response.get("Error", {}).get("Code", "")
            if error_code in ["Throttling", "ThrottlingException", "RequestLimitExceeded", "TooManyRequestsException", "ProvisionedThroughputExceededException"]:
                self._record_failure()
                raise
            elif error_code in ["AccessDenied", "UnauthorizedOperation"]:
                logger.warning(f"Permission denied executing {func.__name__}: {e}")
                # Auth errors shouldn't trip the circuit breaker for AWS throttling
                raise
            else:
                self._record_failure()
                raise
        except Exception as e:
            self._record_failure()
            raise

    def _record_failure(self):
        with self._lock:
            self.failure_count += 1
            self.last_failure_time = time.time()
            if self.failure_count >= self.failure_threshold:
                if self.state != CircuitState.OPEN:
                    logger.error("Circuit breaker transitioning to OPEN state due to threshold breach.")
                self.state = CircuitState.OPEN
