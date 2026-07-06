from fastapi import APIRouter, Depends, HTTPException, status ,Body
from app.schemas.analysis import AnalysisStartResponse, AnalysisRequest, AnalysisStatusResponse ,ReportResponse , HistoryItem
from app.db.deps import get_db
from app.db.session import AsyncSessionLocal
from sqlalchemy import select
from app.models.query_history import QueryHistory
from sqlalchemy.ext.asyncio import AsyncSession
import uuid
import asyncio
import datetime
import json
from sse_starlette.sse import EventSourceResponse
from app.agents.graph import graph , stream_analysis
import traceback

analysis_router = APIRouter()

analysis_queues: dict[str, asyncio.Queue] = {} # module level

@analysis_router.post("/start", response_model=AnalysisStartResponse)
async def start_analysis(req: AnalysisRequest, db: AsyncSession = Depends(get_db)):
    thread_id = req.thread_id or str(uuid.uuid4())

    if req.thread_id:
        table = select(QueryHistory).where(QueryHistory.thread_id == thread_id)
        result = await db.scalars(table)
        existing_user = result.first()

        if existing_user and existing_user.status in ("complete", "running"):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Thread '{thread_id}' already {existing_user.status}"
            )

    new_user = QueryHistory(thread_id=thread_id, company=req.company, query=req.query)
    db.add(new_user)
    await db.commit()

    analysis_queues[thread_id] = asyncio.Queue()
    asyncio.create_task(run_analysis(new_user.thread_id, req.company, req.query))

    return {
        "thread_id": new_user.thread_id,
        "status": new_user.status,
        "message": "Analysis started successfully."
    }

async def run_analysis(thread_id, company, query):
    # local scope session for this function.
    async with AsyncSessionLocal() as session :    
        try :
            table = select(QueryHistory).where(QueryHistory.thread_id == thread_id)
            user = await session.scalars(table)
            user = user.first()

            if user : 
                user.status = "running"
                await session.commit() # user is being updated
            
            async for event in stream_analysis(company , query , thread_id):
                await analysis_queues[thread_id].put(event)
                # dont know what this means - put event into analysis_queues[thread_id]   (queue may not exist yet — that's fine, assume it's created in /start)

                if event["type"] =="step":
                    pass

                elif event["type"] == "complete":
                    print("COMPLETE EVENT =", event)
                    user.status = "complete"
                    user.final_report = event["report"]
                    user.sources = event["sources"]
                    user.errors = event["errors"]
                    user.completed_at =  datetime.datetime.now(datetime.timezone.utc)
                    await session.commit()


                elif event["type"] == "interrupt":
                    user.status = "awaiting_approval"
                    await session.commit()

             # after the loop so every update gets pushed at the same time.
            await analysis_queues[thread_id].put(None)
            # i dont know whats sentinel

        except Exception as e :
            table = select(QueryHistory).where(QueryHistory.thread_id == thread_id)
            user = await session.scalars(table)
            user = user.first()

            if user:
                user.status = "error"
                await session.commit()
                await analysis_queues[thread_id].put(None) # dont know whatss sentinel to put into the queue
                
            traceback.print_exc()


   


async def event_generator(thread_id):
    while True :
        queues = analysis_queues[thread_id]
        event = await queues.get()
        if event is None :
            break # no more steps remaining 

        yield json.dumps(event)



@analysis_router.get("/stream/{thread_id}")
async def stream_analysis_endpoint(thread_id: str):
    return EventSourceResponse(event_generator(thread_id))
    
@analysis_router.get("/status/{thread_id}" , response_model= AnalysisStatusResponse)
async def get_analysis_status( thread_id  , db : AsyncSession = Depends(get_db)  ):
    table = select(QueryHistory).where(QueryHistory.thread_id == thread_id)
    user = await db.scalars(table)
    user = user.first()

    if not user :
        raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Thread '{thread_id}'  does not exist"
            )

    return {
        "thread_id": user.thread_id,
        "company" : user.company ,
        "status" : user.status ,
        "intent" : user.intent,
        "created_at": user.created_at , 
        "completed_at" : user.completed_at
        }

@analysis_router.get("/report/{thread_id}" )#response_model=ReportResponse
async def get_analysis_report(thread_id , db : AsyncSession = Depends(get_db)):
    table = select(QueryHistory).where(QueryHistory.thread_id == thread_id)
    user = await db.scalars(table)
    user = user.first()

    if not user :
        raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Thread '{thread_id}'  does not exist"
            )
    elif user.status !="complete" :
        raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Thread '{thread_id}', it is still in-progress"
            )
    print(type(user.sources), user.sources)
    print(type(user.errors), user.errors)
    print(type(user.fallback_used), user.fallback_used)
    return {
    "thread_id" : user.thread_id,
    "company" : user.company,
    "query" : user.query ,
    "final_report" : user.final_report,
    "sources" : user.sources ,
    "errors" : user.errors , 
    "fallback_used" : user.fallback_used or [], 
    "created_at": user.created_at , 
    "completed_at" : user.completed_at
    }

@analysis_router.get("/history" , response_model=list[HistoryItem])
async def get_analysis_history(skip : int = 0 , limit : int=20 , db : AsyncSession = Depends(get_db)):
    history = select(QueryHistory).order_by(QueryHistory.created_at.desc()).offset(skip).limit(limit)
    users = await db.scalars(history)
    users = users.all()
    HistoryItems = []
    for user in users :
        HistoryItems.append({
         "thread_id": user.thread_id,
        "company" : user.company ,
        "status" : user.status ,
        "query":user.query,
        "created_at": user.created_at , 
        })

    return HistoryItems


@analysis_router.post("/approve/{thread_id}")
async def approve_analysis(thread_id ,feedback: str | None = Body(default=None) , db : AsyncSession = Depends(get_db) ):
    table = select(QueryHistory).where(QueryHistory.thread_id == thread_id)
    user = await db.scalars(table)
    user = user.first()

    if not user :
        raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Thread '{thread_id}'  does not exist"
            )
    
    elif user.status !="awaiting_approval" :
        raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Thread '{thread_id}', it is still awaiting the approval"
            )
    
    config = {"configurable": {"thread_id": thread_id}}
    if feedback:
        await graph.aupdate_state(config, {"human_feedback": feedback, "revision_count": 0})

    final_state = await graph.ainvoke(None, config)

    user.status = "complete"
    user.final_report = final_state.get("final_report", "")
    user.sources = final_state.get("sources", [])
    user.errors = final_state.get("errors", [])
    user.completed_at = datetime.datetime.now(datetime.timezone.utc)
    await db.commit()

    return {"message": "Report generation approved"}
