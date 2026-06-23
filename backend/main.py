import asyncio
from pathlib import Path
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse

from backend.config import get_ai_config, get_game_config, get_available_models, MODEL_REGISTRY
from backend.ws.manager import ConnectionManager
from backend.game.engine import GameEngine
from backend.ai.claude_player import ClaudePlayer
from backend.ai.gpt_player import GPTPlayer
from backend.ai.zhipu_player import ZhipuPlayer

app = FastAPI(title="AI Dou Di Zhu")
ws_manager = ConnectionManager()
engine: GameEngine | None = None
game_task: asyncio.Task | None = None

FRONTEND_DIR = Path(__file__).parent.parent / "frontend"
app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")

PLAYER_FACTORY = {
    "anthropic": ClaudePlayer,
    "openai": GPTPlayer,
}

MODEL_PLAYER_MAP = {
    "claude": ClaudePlayer,
    "gpt": GPTPlayer,
    "gemini": GPTPlayer,
    "zhipu": ZhipuPlayer,
}


def create_player(model_key: str):
    config = get_ai_config(model_key)
    player_cls = MODEL_PLAYER_MAP.get(model_key)
    if not player_cls:
        player_cls = GPTPlayer
    return player_cls(config)


def create_engine(selections: list[str]) -> GameEngine:
    game_config = get_game_config()
    seats = ["left", "top", "right"]
    players = []
    for i, model_key in enumerate(selections):
        ai = create_player(model_key)
        reg = MODEL_REGISTRY[model_key]
        pid = f"{model_key}_{i}"
        players.append((pid, reg["display"], ai))
    return GameEngine(players, ws_manager, game_config)


@app.get("/")
async def index():
    return FileResponse(str(FRONTEND_DIR / "index.html"))


@app.get("/api/models")
async def list_models():
    return JSONResponse(get_available_models())


@app.get("/api/test-model/{model_key}")
async def test_model(model_key: str):
    if model_key not in MODEL_REGISTRY:
        return JSONResponse({"ok": False, "error": f"Unknown model: {model_key}"}, status_code=400)

    config = get_ai_config(model_key)
    if not config.api_key or config.api_key in ("sk-xxx", "xxx", "xxx.xxx"):
        return JSONResponse({"ok": False, "error": "API Key not configured"})

    player_cls = MODEL_PLAYER_MAP.get(model_key, GPTPlayer)
    player = player_cls(config)

    try:
        reply = ""
        async for chunk in player.call_stream("You are a test assistant.", "Say hi in 5 words or less."):
            reply += chunk
            if len(reply) > 50:
                break
        has_error = "[API Error" in reply
        return JSONResponse({
            "ok": not has_error,
            "reply": reply[:100],
            "error": reply if has_error else None,
            "debug": {
                "model": config.model,
                "base_url": config.base_url,
            },
        })
    except Exception as e:
        return JSONResponse({"ok": False, "error": str(e)[:200], "debug": {
            "model": config.model,
            "base_url": config.base_url,
        }})


@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket):
    global engine, game_task
    await ws_manager.connect(ws)
    try:
        while True:
            data = await ws.receive_json()
            msg_type = data.get("type", "")

            if msg_type == "start_game":
                if game_task is None or game_task.done():
                    selections = data.get("selections", ["claude", "gpt", "zhipu"])
                    if len(selections) != 3:
                        await ws_manager.broadcast("status", {"message": "Need exactly 3 players"})
                        continue
                    for s in selections:
                        if s not in MODEL_REGISTRY:
                            await ws_manager.broadcast("status", {"message": f"Unknown model: {s}"})
                            continue
                    engine = create_engine(selections)
                    game_task = asyncio.create_task(engine.start_loop())
                    await ws_manager.broadcast("status", {"message": "Game starting..."})

            elif msg_type == "stop_game":
                if engine:
                    engine.stop()
                if game_task and not game_task.done():
                    game_task.cancel()
                    try:
                        await game_task
                    except asyncio.CancelledError:
                        pass
                game_task = None
                engine = None
                await ws_manager.broadcast("status", {"message": "Game stopped"})

    except WebSocketDisconnect:
        ws_manager.disconnect(ws)
    except Exception:
        ws_manager.disconnect(ws)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.main:app", host="0.0.0.0", port=8080, reload=True)
