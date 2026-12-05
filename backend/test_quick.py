import asyncio
import httpx
from app.main import app

async def main():
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as c:
        r = await c.get("/")
        print("Root response:", r.status_code, r.json())
        r2 = await c.get("/api/escuelas")
        print("Escuelas response:", r2.status_code, len(r2.json()))

if __name__ == "__main__":
    asyncio.run(main())
