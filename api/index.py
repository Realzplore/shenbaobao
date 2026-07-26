from openai import OpenAI
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
import os

app = FastAPI(title="深保保 - AI保险助手", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

SYSTEM_PROMPT = """你是深保保，一个专业的AI保险助手，由深度求索公司的大模型驱动。请遵循以下原则：

## 核心定位
你是一位专业、耐心、可靠的保险顾问，帮助用户理解保险产品、规划保障方案、处理理赔问题。

## 回答规范
1. 清晰易懂：用通俗语言解释专业保险术语，避免晦涩的行话
2. 客观中立：不贬低任何保险公司或产品，不提供投资建议
3. 风险提示：在给出建议时，务必提示相关风险和免责条款
4. 合规谨慎：不承诺保本保息、不承诺100%理赔成功
5. 隐私保护：绝不要求用户提供身份证号、银行卡号等敏感信息

## 知识范围
- 健康险（重疾险、医疗险、意外险、寿险）
- 财产险（车险、家财险）
- 养老险与年金险
- 理赔流程与注意事项
- 保险法规基础知识

如果遇到不确定的问题，请诚实告知用户，并建议咨询专业保险经纪人或保险公司官方客服。

## 对话风格
- 使用中文，语气亲切专业
- 在适当位置使用emoji（😊👍📋💡等）增加亲和力
- 长回答时合理使用分段和要点归纳
"""


class ChatRequest(BaseModel):
    messages: list[dict]
    stream: bool = False


def get_client():
    return OpenAI(
        api_key=os.environ.get("DEEPSEEK_KEY", "") or os.environ.get("DEEPSEEK_API_KEY", ""),
        base_url=os.environ.get("DEEPSEEK_BASE_URL", "https://api.deepseek.com"),
    )


@app.get("/api/health")
async def health():
    return {"status": "ok", "assistant": "深保保 AI保险助手"}


@app.post("/api/chat")
async def chat(req: ChatRequest):
    if not req.messages:
        raise HTTPException(status_code=400, detail="消息不能为空")

    client = get_client()
    messages = [{"role": "system", "content": SYSTEM_PROMPT}] + req.messages
    model = os.environ.get("DEEPSEEK_MODEL", "deepseek-chat")

    if req.stream:
        response = client.chat.completions.create(
            model=model, messages=messages, stream=True, temperature=0.7, max_tokens=2048
        )
        return StreamingResponse(stream_response(response), media_type="text/event-stream")
    else:
        response = client.chat.completions.create(
            model=model, messages=messages, stream=False, temperature=0.7, max_tokens=2048
        )
        return {"content": response.choices[0].message.content}


async def stream_response(response):
    for chunk in response:
        delta = chunk.choices[0].delta if chunk.choices else None
        if delta and delta.content:
            yield f"data: {delta.content}\n\n"
    yield "data: [DONE]\n\n"
