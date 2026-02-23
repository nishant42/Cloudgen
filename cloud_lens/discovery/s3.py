import asyncio
import boto3
import logging
from concurrent.futures import ThreadPoolExecutor
from typing import List
from botocore.exceptions import ClientError

from cloud_lens.resilience.circuit_breaker import CircuitBreaker
from cloud_lens.resilience.retry import with_exponential_backoff
from cloud_lens.schema.s3_models import S3Bucket

logger = logging.getLogger(__name__)

class S3Scanner:
    def __init__(self, max_workers: int = 10):
        self.circuit_breaker = CircuitBreaker()
        self._executor = ThreadPoolExecutor(max_workers=max_workers)
        
    @with_exponential_backoff()
    def _list_buckets_sync(self):
        session = boto3.Session()
        client = session.client('s3')
        return self.circuit_breaker.call(client.list_buckets)
        
    def _get_bucket_encryption_sync(self, bucket_name: str) -> dict:
        session = boto3.Session()
        client = session.client('s3')
        try:
            return client.get_bucket_encryption(Bucket=bucket_name)
        except ClientError as e:
            if "ServerSideEncryptionConfigurationNotFoundError" in str(e):
                return {} # No encryption
            raise
            
    def _get_public_access_block_sync(self, bucket_name: str) -> dict:
        session = boto3.Session()
        client = session.client('s3')
        try:
            return client.get_public_access_block(Bucket=bucket_name)
        except ClientError as e:
            if "NoSuchPublicAccessBlockConfiguration" in str(e):
                return {} # No block configured
            raise

    async def scan(self) -> List[S3Bucket]:
        loop = asyncio.get_running_loop()
        
        try:
            response = await loop.run_in_executor(self._executor, self._list_buckets_sync)
            raw_buckets = response.get('Buckets', [])
        except Exception as e:
            logger.error(f"Failed to list S3 buckets: {e}")
            return []

        buckets = []
        
        # Concurrently fetch encryption and public access blocks for all buckets
        async def enrich_bucket(raw_bucket):
            name = raw_bucket['Name']
            creation_date = str(raw_bucket['CreationDate'])
            
            # Run the two secondary API calls concurrently in the thread pool
            enc_task = loop.run_in_executor(self._executor, self._get_bucket_encryption_sync, name)
            pab_task = loop.run_in_executor(self._executor, self._get_public_access_block_sync, name)
            
            enc_resp, pab_resp = await asyncio.gather(enc_task, pab_task, return_exceptions=True)
            
            is_encrypted = False
            enc_type = "None"
            if not isinstance(enc_resp, Exception) and enc_resp:
                rules = enc_resp.get('ServerSideEncryptionConfiguration', {}).get('Rules', [])
                if rules:
                    is_encrypted = True
                    enc_type = rules[0].get('ApplyServerSideEncryptionByDefault', {}).get('SSEAlgorithm', 'Unknown')
                    
            blocks_acls = False
            ignore_acls = False
            block_policy = False
            restrict = False
            
            if not isinstance(pab_resp, Exception) and pab_resp:
                conf = pab_resp.get('PublicAccessBlockConfiguration', {})
                blocks_acls = conf.get('BlockPublicAcls', False)
                ignore_acls = conf.get('IgnorePublicAcls', False)
                block_policy = conf.get('BlockPublicPolicy', False)
                restrict = conf.get('RestrictPublicBuckets', False)
                
            return S3Bucket(
                Name=name,
                CreationDate=creation_date,
                IsEncrypted=is_encrypted,
                EncryptionType=enc_type,
                BlocksPublicAcls=blocks_acls,
                IgnorePublicAcls=ignore_acls,
                BlockPublicPolicy=block_policy,
                RestrictPublicBuckets=restrict
            )
            
        tasks = [enrich_bucket(b) for b in raw_buckets]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        for r in results:
            if isinstance(r, S3Bucket):
                buckets.append(r)
            else:
                logger.warning(f"Failed to enrich a bucket: {r}")
                
        return buckets

    def close(self):
        self._executor.shutdown(wait=False)
