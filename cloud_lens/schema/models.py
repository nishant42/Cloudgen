from typing import List, Optional, Dict
from pydantic import BaseModel, Field

class Tag(BaseModel):
    Key: str
    Value: str

class SecurityGroup(BaseModel):
    GroupName: str
    GroupId: str

class InstanceState(BaseModel):
    Code: int
    Name: str

class InstanceMetadataOptions(BaseModel):
    HttpTokens: Optional[str] = None
    
class EC2Instance(BaseModel):
    """
    RAG-ready Pydantic model for an EC2 instance.
    Focuses on the fields most relevant for AI Context.
    """
    InstanceId: str
    InstanceType: Optional[str] = "Unknown"
    State: InstanceState
    PrivateIpAddress: Optional[str] = None
    PublicIpAddress: Optional[str] = None
    VpcId: Optional[str] = None
    SubnetId: Optional[str] = None
    SecurityGroups: List[SecurityGroup] = Field(default_factory=list)
    Tags: List[Tag] = Field(default_factory=list)
    MetadataOptions: Optional[InstanceMetadataOptions] = None

    @property
    def name(self) -> str:
        for tag in self.Tags:
            if tag.Key == "Name":
                return tag.Value
        return "Unknown"

class EC2DiscoveryResult(BaseModel):
    """
    Groups instances by VPC for logical chunking in Context Windows.
    """
    region: str
    instances: List[EC2Instance]
    
    def by_vpc(self) -> Dict[str, List[EC2Instance]]:
        grouped = {}
        for instance in self.instances:
            vpc = instance.VpcId or "No_VPC"
            if vpc not in grouped:
                grouped[vpc] = []
            grouped[vpc].append(instance)
        return grouped
