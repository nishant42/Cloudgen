from cloud_lens.schema.models import EC2Instance
from cloud_lens.schema.vpc_models import Vpc, Subnet
from cloud_lens.mapper import RegionCloudMap
from cloud_lens.schema.formatter import MarkdownFormatter

def test_markdown_formatter_includes_security_fields():
    """
    Test that the Markdown formatter properly extracts and displays
    the security-critical fields identified by the Browser Subagent:
    IMDSv2 (HttpTokens), PublicIpAddress, and SecurityGroups.
    """
    
    mock_instance = EC2Instance(**{
        "InstanceId": "i-0abcd1234efgh5678",
        "InstanceType": "t3.micro",
        "State": {"Code": 16, "Name": "running"},
        "PublicIpAddress": "203.0.113.5",
        "PrivateIpAddress": "10.0.0.15",
        "SubnetId": "subnet-1234",
        "VpcId": "vpc-0123456789abcdef0",
        "SecurityGroups": [{"GroupName": "launch-wizard-1", "GroupId": "sg-0123"}],
        "Tags": [{"Key": "Name", "Value": "Vulnerable-Web-App"}],
        "MetadataOptions": {"HttpTokens": "optional"} # VULNERABLE TO SSRF
    })
    
    mock_subnet = Subnet(**{
        "SubnetId": "subnet-1234",
        "VpcId": "vpc-0123456789abcdef0",
        "CidrBlock": "10.0.0.0/24",
        "AvailabilityZone": "us-east-1a",
        "AvailableIpAddressCount": 250,
        "MapPublicIpOnLaunch": True
    })
    
    mock_vpc = Vpc(**{
        "VpcId": "vpc-0123456789abcdef0",
        "CidrBlock": "10.0.0.0/16",
        "IsDefault": True,
        "State": "available"
    })
    
    cloud_map = RegionCloudMap(
        region="us-east-1",
        ec2s=[mock_instance],
        vpcs=[mock_vpc],
        subnets=[mock_subnet]
    )
    
    markdown_output = MarkdownFormatter.format_region_map(cloud_map)
    
    # Assert critical fields are rendered in the RAG markdown
    assert "203.0.113.5" in markdown_output
    assert "launch-wizard-1" in markdown_output
    assert "optional" in markdown_output # Agent needs to see that IMDSv1 is enabled
    
    # Output structure checks
    assert "IMDSv2 Tokens" in markdown_output
    assert "Public IP" in markdown_output
    assert "vpc-0123456789abcdef0" in markdown_output
    assert "subnet-1234" in markdown_output
