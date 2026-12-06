"""
VoxCart - FastAPI bridge to Gemini Live API
Supports Vertex AI and AI Studio fallback.
"""

import os
import json
import asyncio
import base64
import logging

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
from google import genai
from google.genai import types

from tools import TOOL_DECLARATIONS, execute_tool

load_dotenv()
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("voxcart")

app = FastAPI(title="VoxCart")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

API_KEY = os.getenv("GEMINI_API_KEY")
PROJECT = os.getenv("GOOGLE_CLOUD_PROJECT")
LOCATION = os.getenv("GOOGLE_CLOUD_LOCATION", "us-central1")
MODEL = os.getenv("MODEL", "gemini-live-2.5-flash-native-audio")

if PROJECT:
    client = genai.Client(
        vertexai=True,
        project=PROJECT,
        location=LOCATION,
        http_options={"api_version": "v1beta1"}
    )
    logger.info(f"Using Vertex AI: project={PROJECT}, location={LOCATION}, model={MODEL}")
else:
    client = genai.Client(api_key=API_KEY, http_options={"api_version": "v1beta"}) if API_KEY else None
    logger.info("Using AI Studio API key")

SYSTEM_INSTRUCTION = """You are VoxCart, an in-store shopping assistant in India.
Greet briefly, then help. When asked for a product type, call search_products with only the category.
If the user asks what products you have in general, call search_products with an empty category.
When the user wants to reserve a product, ALWAYS ask for their name first. Do not call reserve_product until you have a clear customer name.
Do not invent budget or features. Use tools for all product data. Reply short and clear. Branch is branch-1."""

@app.get("/")
async def root():
    return {
        "service": "VoxCart",
        "status": "ok",
        "model": MODEL,
        "vertexai": bool(PROJECT),
        "project": PROJECT,
        "location": LOCATION if PROJECT else None,
        "key_set": bool(API_KEY)
    }

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    logger.info("Client connected")

    if not client:
        await websocket.send_json({"type": "error", "message": "No Gemini credentials configured"})
        await websocket.close()
        return

    try:
        config = types.LiveConnectConfig(
            response_modalities=["AUDIO"],
            system_instruction=SYSTEM_INSTRUCTION,
            tools=[types.Tool(function_declarations=TOOL_DECLARATIONS)],
            input_audio_transcription=types.AudioTranscriptionConfig(),
            output_audio_transcription=types.AudioTranscriptionConfig(),
        )

        async with client.aio.live.connect(model=MODEL, config=config) as session:
            logger.info("Gemini Live session open")

            stop_event = asyncio.Event()

            async def continuous_receiver():
                while not stop_event.is_set():
                    try:
                        async for response in session.receive():
                            # Audio out
                            if response.data:
                                b64 = base64.b64encode(response.data).decode()
                                await websocket.send_json({"type": "audio", "data": b64, "sample_rate": 24000})

                            # Tool calls
                            if response.tool_call and response.tool_call.function_calls:
                                fcs = response.tool_call.function_calls
                                responses = []
                                for fc in fcs:
                                    args = dict(fc.args or {})
                                    logger.info(f"Tool: {fc.name} {args}")
                                    result = execute_tool(fc.name, args)
                                    await websocket.send_json({"type": "tool_result", "name": fc.name, "result": result})
                                    if fc.name == "search_products" and result.get("products"):
                                        await websocket.send_json({
                                            "type": "show_products",
                                            "category": args.get("category", "products"),
                                            "products": result["products"]
                                        })
                                    responses.append(types.FunctionResponse(id=fc.id, name=fc.name, response=result))
                                if responses:
                                    await session.send_tool_response(function_responses=responses)

                            # Transcripts (user + assistant)
                            sc = getattr(response, "server_content", None)
                            if sc:
                                # User speech transcript
                                if getattr(sc, "input_transcription", None) and getattr(sc.input_transcription, "text", None):
                                    text = sc.input_transcription.text.strip()
                                    if text:
                                        logger.info(f"User transcript: {text}")
                                        await websocket.send_json({"type": "transcript", "role": "user", "text": text})
                                        # Detect session-close intent
                                        lower = text.lower()
                                        if any(phrase in lower for phrase in [
                                            "close the session", "end the session", "end session",
                                            "close session", "bye", "goodbye", "stop the session",
                                            "that's all", "thank you bye", "please close"
                                        ]):
                                            logger.info("Close intent detected from voice")
                                            await websocket.send_json({"type": "close_session"})
                                            stop_event.set()
                                            break

                                # Assistant speech transcript
                                if getattr(sc, "output_transcription", None) and getattr(sc.output_transcription, "text", None):
                                    text = sc.output_transcription.text.strip()
                                    if text:
                                        logger.info(f"Assistant transcript: {text}")
                                        await websocket.send_json({"type": "transcript", "role": "assistant", "text": text})

                                if getattr(sc, "turn_complete", False):
                                    logger.info("Turn complete")
                                    await websocket.send_json({"type": "turn_complete"})
                                    break
                    except Exception as e:
                        logger.error(f"Receiver error: {e}")
                        if stop_event.is_set():
                            break
                        await asyncio.sleep(0.05)

            receiver_task = asyncio.create_task(continuous_receiver())

            # Initial greeting
            await session.send_client_content(
                turns=types.Content(role="user", parts=[types.Part(text="Customer connected. Greet briefly as VoxCart.")]),
                turn_complete=True
            )

            while not stop_event.is_set():
                try:
                    raw = await asyncio.wait_for(websocket.receive_text(), timeout=180.0)
                except asyncio.TimeoutError:
                    continue

                try:
                    msg = json.loads(raw)
                except json.JSONDecodeError:
                    continue

                mtype = msg.get("type")
                if mtype == "audio":
                    audio = base64.b64decode(msg["data"])
                    await session.send_realtime_input(audio=types.Blob(data=audio, mime_type="audio/pcm;rate=16000"))
                elif mtype == "text":
                    text = (msg.get("text") or "").strip()
                    if text:
                        logger.info(f"User text: {text}")
                        await session.send_client_content(
                            turns=types.Content(role="user", parts=[types.Part(text=text)]),
                            turn_complete=True
                        )
                elif mtype == "close":
                    stop_event.set()
                    break

            stop_event.set()
            receiver_task.cancel()
            try:
                await receiver_task
            except asyncio.CancelledError:
                pass

    except WebSocketDisconnect:
        logger.info("Client disconnected")
    except Exception as e:
        logger.error(f"Session error: {e}")
        try:
            await websocket.send_json({"type": "error", "message": str(e)})
        except:
            pass
    finally:
        logger.info("Session closed")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8080, reload=True)
