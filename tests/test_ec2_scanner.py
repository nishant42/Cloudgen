import pytest
from unittest.mock import patch, MagicMock
from botocore.exceptions import ClientError
from cloud_lens.discovery.ec2 import EC2Scanner
from cloud_lens.resilience.circuit_breaker import CircuitBreakerOpenException

@pytest.fixture
def scanner():
    s = EC2Scanner(region_name="us-east-1")
    yield s
    s.close()
    
def test_circuit_breaker_throttling_opens_circuit(scanner):
    """Test that consecutive throttling errors open the circuit breaker."""
    # Mock botocore client raise ThrottlingException
    error_response = {'Error': {'Code': 'ThrottlingException', 'Message': 'Rate exceeded'}}
    mock_client_error = ClientError(error_response, 'DescribeInstances')
    
    with patch('boto3.Session.client') as mock_session_client:
        mock_client = MagicMock()
        mock_client.describe_instances.side_effect = mock_client_error
        mock_session_client.return_value = mock_client
        
        # We need to bypass the exponential backoff retry for this specific test
        # to ensure we hit the circuit breaker threshold quickly.
        # Alternatively, we just call the sync method multiple times expecting
        # the retry decorator to eventually fail and bubble up the error to trigger the circuit.
        
        # Force the failure count up
        for _ in range(3):
            try:
                # Bypass retry decorator for rapid testing of the underlying breaker
                scanner.circuit_breaker.call(mock_client.describe_instances)
            except ClientError:
                pass
                
        # The 4th call should immediately raise CircuitBreakerOpenException
        # without even attempting to call boto3
        with pytest.raises(CircuitBreakerOpenException):
             scanner.circuit_breaker.call(mock_client.describe_instances)
