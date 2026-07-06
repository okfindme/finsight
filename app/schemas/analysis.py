from pydantic import BaseModel , Field 
from typing import Annotated 
import datetime


class AnalysisRequest(BaseModel):
    company : Annotated[str , Field(... , min_length=1)]
    query : Annotated[str , Field(... , min_length=10)]
    thread_id : str | None = None

class AnalysisStartResponse(BaseModel):
    thread_id : str 
    status : str 
    message : str 


class AnalysisStatusResponse(BaseModel):
    thread_id : str
    company : str 
    status : str 
    intent : str | None = None
    created_at: datetime.datetime
    completed_at : datetime.datetime| None = None


class ReportResponse(BaseModel):
    thread_id : str 
    company : str 
    query : str 
    final_report : str 
    sources : list[dict]
    errors : list[str]
    fallback_used : list[str] | None
    created_at: datetime.datetime
    completed_at : datetime.datetime | None = None

class HistoryItem(BaseModel):
    thread_id : str 
    company : str 
    query : str 
    status : str 
    created_at: datetime.datetime

class DocumentUploadResponse(BaseModel):
    filename :str 
    chunk_count : int 
    status : str 
    message : str 