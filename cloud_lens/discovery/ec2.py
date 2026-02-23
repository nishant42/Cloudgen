import asyncio
import boto3
import logging
from concurrent.futures import ThreadPoolExecutor
from typing import List, Optional

from cloud_lens.resilience.circuit_breaker import CircuitBreaker
from cloud_lens.resilience.retry import with_exponential_backoff
from cloud_lens.schema.models import EC2Instance, EC2DiscoveryResult
from cloud_lens.schema.formatter import MarkdownFormatter

logger = logging.getLogger(__name__)

class EC2Scanner:
    """
    Asynchronous scanner for AWS EC2 instances.
    Uses boto3 with ThreadPoolExecutor to prevent blocking the event loop.
    Protected by CircuitBreaker and Exponential Backoff.
    """
    def __init__(self, region_name: str, max_workers: int = 4):
        self.region_name = region_name
        self.circuit_breaker = CircuitBreaker(failure_threshold=3, recovery_timeout=60.0)
        self._executor = ThreadPoolExecutor(max_workers=max_workers)
        # Create client per thread/instance or globally?
        # boto3 client is not thread-safe if credentials refresh, but generally okay.
        # Prefer creating a session/client in the thread for safety.
        
    @with_exponential_backoff(max_attempts=4)
    def _fetch_instances_sync(self, next_token: Optional[str] = None):
        """
        Synchronous AWS API call wrapped in backoff and circuit breaker.
        """
        session = boto3.Session(region_name=self.region_name)
        client = session.client('ec2')
        
        kwargs = {}
        if next_token:
            kwargs['NextToken'] = next_token
            
        def _call_aws():
            return client.describe_instances(**kwargs)
            
        return self.circuit_breaker.call(_call_aws)

    async def _fetch_all_instances(self) -> List[dict]:
        """
        Paginates through all EC2 instances asynchronously mapping sync calls to threads.
        """
        instances = []
        next_token = None
        
        while True:
            logger.debug(f"Fetching EC2 instances for {self.region_name} (Token: {next_token})")
            
            # Offload synchronous boto3 call to thread pool
            loop = asyncio.get_running_loop()
            response = await loop.run_in_executor(
                self._executor, 
                self._fetch_instances_sync, 
                next_token
            )
            
            for reservation in response.get('Reservations', []):
                instances.extend(reservation.get('Instances', []))
                
            next_token = response.get('NextToken')
            if not next_token:
                break
                
        return instances

    async def scan(self) -> EC2DiscoveryResult:
        """
        Main entrypoint to scan EC2. Fetches raw data and parses into Pydantic models.
        """
        try:
            raw_instances = await self._fetch_all_instances()
            
            parsed_instances = []
            for raw in raw_instances:
                try:
                    # Pydantic validates and parses only the fields we care about
                    parsed = EC2Instance(**raw)
                    parsed_instances.append(parsed)
                except Exception as e:
                    logger.warning(f"Failed to parse instance payload: {e}")
                    
            return EC2DiscoveryResult(region=self.region_name, instances=parsed_instances)
            
        except Exception as e:
            logger.error(f"EC2 scan failed for {self.region_name}: {e}")
            # Return empty result with graceful degradation instead of crashing
            return EC2DiscoveryResult(region=self.region_name, instances=[])
            
    async def scan_to_markdown(self) -> str:
        """
        Scans and directly returns the RAG-ready Markdown table.
        """
        result = await self.scan()
        return MarkdownFormatter.format_ec2_instances(result)

    def close(self):
        """Cleanup thread pool."""
        self._executor.shutdown(wait=False)
