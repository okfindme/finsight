
from typing import List, Optional
from sqlalchemy import ForeignKey, String , JSON , DateTime , Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base
import datetime


class QueryHistory(Base):
    
    __tablename__ = "QueryHistory"

    id : Mapped[int] = mapped_column(primary_key=True)
    thread_id : Mapped[str] = mapped_column(String(100) , unique= True , nullable=False)
    company : Mapped[Optional[str]] = mapped_column(String(255) ,  nullable=False)
    query : Mapped[Optional[str]] = mapped_column(Text , nullable=False)
    intent : Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    status : Mapped[str] = mapped_column(String(20), default="pending")
    final_report : Mapped[Optional[str]] = mapped_column(Text ,nullable=True)
    sources : Mapped[Optional[list]] = mapped_column(JSON , nullable= True)
    errors : Mapped[Optional[list]] = mapped_column(JSON , nullable=True)
    fallback_used : Mapped[Optional[list]] = mapped_column(JSON , nullable=True)
    created_at : Mapped[datetime.datetime] = mapped_column(DateTime , default= lambda : datetime.datetime.now(datetime.timezone.utc))
    completed_at : Mapped[Optional[datetime.datetime]] = mapped_column(DateTime , nullable=True)
    citations: Mapped[list["SourceCitation"]] = relationship(back_populates="query_history")

class SourceCitation(Base):

    __tablename__ = "SourceCitation"

    id : Mapped[int] = mapped_column(primary_key=True)
    thread_id : Mapped[str] = mapped_column(String(100) , ForeignKey("QueryHistory.thread_id"))
    source_type : Mapped[str] = mapped_column(String(50))
    source_name : Mapped[str] = mapped_column(String(255))
    source_url : Mapped[Optional[str]] = mapped_column(nullable=True)
    source_data : Mapped[Optional[str]] = mapped_column(nullable=True)
    content_snippet : Mapped[Optional[str]] = mapped_column(nullable=True)
    created_at : Mapped[datetime.datetime] = mapped_column(default=lambda : datetime.datetime.now(datetime.timezone.utc))
    query_history: Mapped["QueryHistory"] = relationship(back_populates="citations")