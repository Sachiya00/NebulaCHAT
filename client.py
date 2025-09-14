import asyncio
import websockets
import json

async def chat_client():
    uri = "ws://localhost:2024"
    username = input("Enter username: ")
    room = input("Enter room name: ")

    async with websockets.connect(uri) as websocket:
        # Login
        await websocket.send(json.dumps({"action": "login", "username": username}))
        
        # Join room
        await websocket.send(json.dumps({"action": "join", "room": room}))

        async def send_messages():
            while True:
                msg = input()
                await websocket.send(json.dumps({"action": "message", "room": room, "message": msg}))

        async def receive_messages():
             async for response in websocket:
              data = json.loads(response)
             if data["type"] == "chat":
              print(f"{data['sender']}: {data['message']}")
             elif data["type"] == "system":
              print(f"[SYSTEM] {data['message']}")
             elif data["type"] == "history":
               print("\n--- Last 5 Messages ---")
               for m in data["messages"]:
                print(f"{m['sender']}: {m['message']}")
                print("------------------------")
             elif data["type"] == "error":
                print(f"[ERROR] {data['message']}")


        await asyncio.gather(send_messages(), receive_messages())

if __name__ == "__main__":
    asyncio.run(chat_client())
