from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime

class ContractUploadResponse(BaseModel):
    session_id: str
    filename: str
    contract_type: str
    status: str
    message: str

class ContractSummary(BaseModel):
    id: str
    filename: str
    status: str  # e.g., 'HIGH RISK', 'LOW RISK', 'ANALYZING...'
    created_at: datetime

class RecentContractsResponse(BaseModel):
    success: bool
    data: List[ContractSummary]