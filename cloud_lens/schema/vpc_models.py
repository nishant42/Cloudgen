from typing import List, Optional
from pydantic import BaseModel, Field

class Subnet(BaseModel):
    SubnetId: str
    VpcId: str
    CidrBlock: str
    AvailabilityZone: str
    AvailableIpAddressCount: int
    MapPublicIpOnLaunch: bool

class Vpc(BaseModel):
    VpcId: str
    CidrBlock: str
    IsDefault: bool
    State: str
