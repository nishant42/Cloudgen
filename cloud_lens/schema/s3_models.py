from typing import Optional
from pydantic import BaseModel

class S3Bucket(BaseModel):
    """
    RAG-ready Pydantic model for an S3 Bucket.
    """
    Name: str
    CreationDate: str
    IsEncrypted: bool = False
    EncryptionType: Optional[str] = "None"
    BlocksPublicAcls: bool = False
    IgnorePublicAcls: bool = False
    BlockPublicPolicy: bool = False
    RestrictPublicBuckets: bool = False
    
    @property
    def is_public(self) -> bool:
        """Heuristic: If any public access blocks are false, it might be exposed."""
        return not (self.BlocksPublicAcls and self.IgnorePublicAcls and 
                    self.BlockPublicPolicy and self.RestrictPublicBuckets)
