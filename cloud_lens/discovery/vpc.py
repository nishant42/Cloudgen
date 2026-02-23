import asyncio
import boto3
import logging
from concurrent.futures import ThreadPoolExecutor
from typing import List, Dict

from cloud_lens.resilience.circuit_breaker import CircuitBreaker
from cloud_lens.resilience.retry import with_exponential_backoff
from cloud_lens.schema.vpc_models import Vpc, Subnet

logger = logging.getLogger(__name__)

class VPCScanner:
    """
    Asynchronous scanner for AWS VPCs and Subnets.
    Fetches ALL resources in a region to enable O(1) in-memory lookups
    and avoid the N+1 API query problem.
    """
    def __init__(self, region_name: str, max_workers: int = 4):
        self.region_name = region_name
        self.circuit_breaker = CircuitBreaker()
        self._executor = ThreadPoolExecutor(max_workers=max_workers)
        
    @with_exponential_backoff()
    def _fetch_vpcs_sync(self):
        session = boto3.Session(region_name=self.region_name)
        client = session.client('ec2')
        return self.circuit_breaker.call(client.describe_vpcs)
        
    @with_exponential_backoff()
    def _fetch_subnets_sync(self):
        session = boto3.Session(region_name=self.region_name)
        client = session.client('ec2')
        return self.circuit_breaker.call(client.describe_subnets)

    async def scan_vpcs(self) -> List[Vpc]:
        loop = asyncio.get_running_loop()
        try:
            response = await loop.run_in_executor(self._executor, self._fetch_vpcs_sync)
            return [Vpc(**vpc) for vpc in response.get('Vpcs', [])]
        except Exception as e:
            logger.error(f"Failed to scan VPCs for {self.region_name}: {e}")
            return []

    async def scan_subnets(self) -> List[Subnet]:
        loop = asyncio.get_running_loop()
        try:
            response = await loop.run_in_executor(self._executor, self._fetch_subnets_sync)
            return [Subnet(**subnet) for subnet in response.get('Subnets', [])]
        except Exception as e:
            logger.error(f"Failed to scan Subnets for {self.region_name}: {e}")
            return []

    def close(self):
        self._executor.shutdown(wait=False)
