import asyncio
import httpx
from app.main import app

async def test():
    print("Iniciando transporte ASGI...")
    transport = httpx.ASGITransport(app=app)
    print("Creando cliente httpx...")
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        print("Llamando a root...")
        res = await client.get("/")
        print("Respuesta recibida:", res.json())

if __name__ == "__main__":
    asyncio.run(test())
