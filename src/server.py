import asyncio

import uvicorn


async def run_server():
    """Run the HTTP server (controller mode)."""
    from api.app import create_app

    app = create_app()

    config = uvicorn.Config(app, host="0.0.0.0", port=3000)
    server = uvicorn.Server(config)

    try:
        await server.serve()
    finally:
        pass


async def main():
    try:
        await run_server()

    except asyncio.CancelledError:
        print("Tasks cancelled (shutdown).")


if __name__ == "__main__":
    asyncio.run(main())
