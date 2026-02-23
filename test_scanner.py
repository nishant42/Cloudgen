import asyncio
import logging
from cloud_lens.discovery.ec2 import EC2Scanner

logging.basicConfig(level=logging.INFO)

async def main():
    scanner = EC2Scanner(region_name="us-east-1")
    try:
        markdown_output = await scanner.scan_to_markdown()
        print(f"--- Cloud-Lens EC2 Scan ---")
        print(markdown_output)
    finally:
        scanner.close()

if __name__ == "__main__":
    asyncio.run(main())
