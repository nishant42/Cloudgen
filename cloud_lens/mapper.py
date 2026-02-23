import asyncio
from typing import Dict, List, Optional
from cloud_lens.discovery.ec2 import EC2Scanner
from cloud_lens.discovery.vpc import VPCScanner
from cloud_lens.schema.models import EC2Instance, EC2DiscoveryResult
from cloud_lens.schema.vpc_models import Vpc, Subnet

class RegionCloudMap:
    """
    An in-memory materialized view of a region's infrastructure.
    This resolves the N+1 Query Problem by joining resources via Hash Maps.
    """
    def __init__(self, region: str, ec2s: List[EC2Instance], vpcs: List[Vpc], subnets: List[Subnet]):
        self.region = region
        self.ec2_instances = ec2s
        self.vpcs = {v.VpcId: v for v in vpcs}  # O(1) Lookup
        self.subnets = {s.SubnetId: s for s in subnets} # O(1) Lookup
        
        # Enriched graph
        self.vpc_to_subnets: Dict[str, List[Subnet]] = {v.VpcId: [] for v in vpcs}
        for sub in subnets:
            if sub.VpcId in self.vpc_to_subnets:
                self.vpc_to_subnets[sub.VpcId].append(sub)
                
        self.subnet_to_ec2s: Dict[str, List[EC2Instance]] = {s.SubnetId: [] for s in subnets}
        for ec2 in ec2s:
            if ec2.SubnetId and ec2.SubnetId in self.subnet_to_ec2s:
                self.subnet_to_ec2s[ec2.SubnetId].append(ec2)
            elif ec2.VpcId:
                # Fallback if SubnetId is missing but VpcId is present
                pass

    def chunk_for_rag(self) -> List[dict]:
        """
        Implements 'Semantic Chunking' by breaking the total cloud map
        into logical borders (one chunk per VPC). 
        Returns strings formatted for LLM ingestion with their VPC metadata attached.
        """
        from cloud_lens.schema.formatter import MarkdownFormatter
        
        chunks = []
        for vpc_id, vpc in self.vpcs.items():
            # Extract just this VPC's graph
            subnets = self.vpc_to_subnets.get(vpc_id, [])
            ec2s = []
            for s in subnets:
                ec2s.extend(self.subnet_to_ec2s.get(s.SubnetId, []))
            
            # Create an ephemeral map just for formatting
            isolated_map = RegionCloudMap(self.region, ec2s, [vpc], subnets)
            markdown_content = MarkdownFormatter.format_region_map(isolated_map)
            
            chunks.append({
                "chunk_id": f"aws_{self.region}_{vpc_id}",
                "vpc_id": vpc_id,
                "region": self.region,
                "content": markdown_content
            })
            
        return chunks

class CloudMapper:
    """
    Orchestrates multiple async scanners to build a complete cloud map.
    """
    def __init__(self, region_name: str):
        self.region_name = region_name
        
    async def build_region_map(self) -> RegionCloudMap:
        """
        Runs EC2, VPC, and Subnet scans concurrently.
        Total API calls: 3 (instead of 1 + N)
        """
        ec2_scanner = EC2Scanner(region_name=self.region_name)
        vpc_scanner = VPCScanner(region_name=self.region_name)
        
        try:
            # Gather all network primitives concurrently
            ec2_res, vpcs, subnets = await asyncio.gather(
                ec2_scanner.scan(),
                vpc_scanner.scan_vpcs(),
                vpc_scanner.scan_subnets()
            )
            
            return RegionCloudMap(
                region=self.region_name,
                ec2s=ec2_res.instances,
                vpcs=vpcs,
                subnets=subnets
            )
        finally:
            ec2_scanner.close()
            vpc_scanner.close()
