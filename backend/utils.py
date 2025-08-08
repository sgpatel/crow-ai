import asyncio, time, json
from typing import Any, Dict

def now_ms() -> int:
    return int(time.time() * 1000)

def jdump(obj: Any) -> str:
    try:
        return json.dumps(obj, indent=2, ensure_ascii=False)
    except Exception:
        return str(obj)

async def async_sleep_ms(ms: int):
    await asyncio.sleep(ms / 1000.0)