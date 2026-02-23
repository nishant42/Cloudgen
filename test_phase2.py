import asyncio
import logging
from cloud_lens.mapper import CloudMapper
from cloud_lens.discovery.s3 import S3Scanner
from cloud_lens.schema.formatter import MarkdownFormatter

logging.basicConfig(level=logging.INFO)

async def main():
    region = "us-east-1"
    
    print(f"--- Cloud-Lens Phase 2 Scan ({region}) ---")
    print("Initiating concurrent Discovery Scanners...")
    
    # 1. Network & Compute Graph (CloudMapper handles EC2, VPC, Subnets concurrently)
    mapper = CloudMapper(region_name=region)
    cloud_map = await mapper.build_region_map()
    
    # 2. Storage Graph
    s3_scanner = S3Scanner()
    buckets = await s3_scanner.scan()
    s3_scanner.close()
    
    # 3. Format Output
    print("\n")
    print(MarkdownFormatter.format_region_map(cloud_map))
    print("\n")
    print(MarkdownFormatter.format_s3_buckets(buckets))

if __name__ == "__main__":
    asyncio.run(main())
