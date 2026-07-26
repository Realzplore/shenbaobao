from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from assistant import InsuranceAssistant

app = FastAPI(title="深保保 - AI保险助手", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

assistant = InsuranceAssistant()


class ChatRequest(BaseModel):
    messages: list[dict]
    stream: bool = False


@app.get("/health")
async def health():
    return {"status": "ok", "assistant": "深保保 AI保险助手"}


@app.post("/chat")
async def chat(req: ChatRequest):
    if not req.messages:
        raise HTTPException(status_code=400, detail="消息不能为空")

    if req.stream:
        response = assistant.chat(req.messages, stream=True)
        return StreamingResponse(
            stream_response(response),
            media_type="text/event-stream",
        )
    else:
        response = assistant.chat(req.messages, stream=False)
        return {"content": response.choices[0].message.content}


async def stream_response(response):
    for chunk in response:
        delta = chunk.choices[0].delta if chunk.choices else None
        if delta and delta.content:
            yield f"data: {delta.content}\n\n"
    yield "data: [DONE]\n\n"
