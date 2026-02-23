from typing import Dict, List
from .models import EC2DiscoveryResult, EC2Instance

class MarkdownFormatter:
    """
    Translates validated AWS Pydantic models into Markdown tables
    optimized for Large Language Models.
    """
    
    @staticmethod
    def format_region_map(cloud_map) -> str:
        """
        Formats infrastructure hierarchically:
        Region -> VPC -> Subnet -> EC2 Instances
        """
        output = [f"## AWS Cloud Map (Region: {cloud_map.region})\n"]
        
        for vpc_id, vpc in cloud_map.vpcs.items():
            cidr = vpc.CidrBlock
            output.append(f"### VPC: `{vpc_id}` (CIDR: {cidr})")
            
            subnets = cloud_map.vpc_to_subnets.get(vpc_id, [])
            if not subnets:
                output.append("*No subnets found.*\n")
                continue
                
            for subnet in subnets:
                s_id = subnet.SubnetId
                ec2s = cloud_map.subnet_to_ec2s.get(s_id, [])
                
                # HALUCINATION FIX: Do not print subnets that are empty.
                # 1B param models get confused by "No instances found" and invent IDs.
                if not ec2s:
                    continue
                    
                s_cidr = subnet.CidrBlock
                s_az = subnet.AvailabilityZone
                pub_launch = "Yes" if subnet.MapPublicIpOnLaunch else "No"
                
                output.append(f"#### Subnet: `{s_id}` | AZ: {s_az} | CIDR: {s_cidr} | Auto-Public IP: {pub_launch}")
                output.append("| Name | Instance ID | Type | State | Private IP | Public IP | SG | IMDSv2 Tokens |")
                output.append("|---|---|---|---|---|---|---|---|")
                
                for inst in ec2s:
                    name = inst.name
                    sg_names = ", ".join([sg.GroupName for sg in inst.SecurityGroups]) or "None"
                    private_ip = inst.PrivateIpAddress or "N/A"
                    public_ip = inst.PublicIpAddress or "N/A"
                    type_ = inst.InstanceType
                    state = inst.State.Name
                    
                    imds = "Unknown"
                    if inst.MetadataOptions and inst.MetadataOptions.HttpTokens:
                        imds = inst.MetadataOptions.HttpTokens
                    
                    output.append(
                        f"| {name} | `{inst.InstanceId}` | {type_} | **{state}** | {private_ip} | {public_ip} | {sg_names} | {imds} |"
                    )
                output.append("\n")
                
        return "\n".join(output)

    @staticmethod
    def format_s3_buckets(buckets: List) -> str:
        """
        Formats S3 Buckets into a Markdown Security Matrix.
        """
        if not buckets:
            return "### S3 Storage\n\nNo buckets found.\n"
            
        output = ["### S3 Storage (Global/Region)\n"]
        output.append("| Bucket Name | Created | Encrypted | Encryption Type | Public Access Blocked |")
        output.append("|---|---|---|---|---|")
        
        for b in buckets:
            enc = "✅ Yes" if b.IsEncrypted else "❌ No"
            pub = "✅ Blocked" if not b.is_public else "❌ Potentially Exposed"
            output.append(f"| `{b.Name}` | {b.CreationDate[:10]} | {enc} | {b.EncryptionType} | {pub} |")
            
        return "\n".join(output)

    @staticmethod
    def format_billing_report(cost_data: dict) -> str:
        """
        Formats AWS Cost Explorer JSON into a clean Markdown table.
        """
        if 'Error' in cost_data and cost_data['Error'] == 'AccessDenied':
            return (
                "### AWS Billing Report - ACCESS DENIED\n\n"
                "AWS Cost Explorer is disabled or the credentials lack `ce:GetCostAndUsage` permission. "
                "To enable Cost Explorer:\n"
                "1. Log into the AWS Console.\n"
                "2. Go to 'Billing and Cost Management'.\n"
                "3. Click 'Cost Explorer'.\n"
                "4. Click 'Enable Cost Explorer' (it takes up to 24 hours to populate data).\n\n"
                "**INSTRUCTION FOR LLM AGENT:** Explain exactly how to enable Cost Explorer in the AWS Console, based on the steps above."
            )

        if not cost_data or 'ResultsByTime' not in cost_data:
            return "### AWS Billing Report\n\nNo cost data available."
            
        output = ["### AWS Billing Report\n"]
        output.append("| Service | Usage Cost (Sticker Price) | Estimated Net Cost (After Credits) |")
        output.append("|---|---|---|")
        
        total_unblended = 0.0
        total_net = 0.0
        
        for time_period in cost_data.get('ResultsByTime', []):
            groups = time_period.get('Groups', [])
            for group in groups:
                service_name = group['Keys'][0]
                amount = float(group['Metrics'].get('UnblendedCost', {}).get('Amount', 0.0))
                net_amount = float(group['Metrics'].get('NetUnblendedCost', {}).get('Amount', amount))
                
                # Only include services that cost at least a fraction of a cent
                if amount > 0.001 or net_amount > 0.001:
                    output.append(f"| {service_name} | ${amount:.4f} | ${net_amount:.4f} |")
                    total_unblended += amount
                    total_net += net_amount
                    
        output.append(f"| **TOTAL** | **${total_unblended:.4f}** | **${total_net:.4f}** |")
        
        # Only require action if the total cost is actually notable
        if total_net > 0.01:
            output.append("\n**ACTION REQUIRED FOR AGENT:** Costs are > $0. You MUST autonomously call `search_cloud_memory` using a query to see if there are orphaned resources (like an unattached Elastic IP or an old NAT Gateway) causing this charge.")

        return "\n".join(output)
