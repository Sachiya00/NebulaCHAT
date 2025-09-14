import asyncio
import websockets
import json
from collections import defaultdict, deque
from aiohttp import web

# Store active users {username: websocket}
active_users = {}
# Store chat rooms {room_name: set of websockets}
chat_rooms = defaultdict(set)
# Store user -> room mapping {username: room}
user_rooms = {}
# Store message history {room_name: deque(maxlen=100)}
chat_logs = defaultdict(lambda: deque(maxlen=100))


async def register_user(websocket, username):
    """Register a new user if username not taken"""
    if username in active_users:
        await websocket.send(json.dumps({
            "type": "error",
            "message": "Username already taken"
        }))
        return False
    active_users[username] = websocket
    await websocket.send(json.dumps({
        "type": "info",
        "message": f"Welcome {username}!"
    }))
    return True


async def join_room(websocket, username, room):
    """User joins a room"""
    chat_rooms[room].add(websocket)
    user_rooms[username] = room

    # Send last 5 messages as history
    history = list(chat_logs[room])[-5:]
    await websocket.send(json.dumps({
        "type": "history",
        "messages": history
    }))

    await broadcast(room, f"{username} joined the room.", "system")
    await send_members_update(room)


async def leave_room(websocket, username, room):
    """User leaves a room"""
    if websocket in chat_rooms[room]:
        chat_rooms[room].remove(websocket)
        await broadcast(room, f"{username} left the room.", "system")
        await send_members_update(room)


async def broadcast(room, message, sender):
    """Broadcast chat/system messages to all users in room"""
    chat_logs[room].append({"sender": sender, "message": message})
    log_to_file(room, sender, message)

    dead_clients = []
    for client in chat_rooms[room]:
        try:
            await client.send(json.dumps({
                "type": "chat",
                "sender": sender,
                "message": message
            }))
        except:
            dead_clients.append(client)

    # Remove broken sockets
    for client in dead_clients:
        chat_rooms[room].discard(client)


async def send_members_update(room):
    """Send updated member list and count to all clients in room"""
    users_in_room = [
        name for name, ws in active_users.items()
        if ws in chat_rooms[room]
    ]
    data = {
        "type": "members",
        "count": len(users_in_room),
        "users": users_in_room
    }

    for client in list(chat_rooms[room]):
        try:
            await client.send(json.dumps(data))
        except:
            chat_rooms[room].discard(client)


def log_to_file(room, sender, message):
    """Save messages into room log file"""
    with open(f"{room}.txt", "a", encoding="utf-8") as f:
        f.write(f"{sender}: {message}\n")


async def handler(websocket):
    username = None
    room = None
    try:
        async for msg in websocket:
            data = json.loads(msg)
            action = data.get("action")

            if action == "login":
                username = data["username"]
                success = await register_user(websocket, username)
                if not success:
                    break

            elif action == "join":
                room = data["room"]
                await join_room(websocket, username, room)

            elif action == "message":
                room = data["room"]
                text = data["message"]
                await broadcast(room, text, username)

    except:
        pass
    finally:
        # Cleanup when user disconnects
        if username and username in active_users:
            del active_users[username]
        if username and room:
            await leave_room(websocket, username, room)


# ------------------- AIOHTTP web server -------------------
async def index(request):
    return web.FileResponse("index.html")


async def start_servers():
    # Start websocket server
    ws_server = await websockets.serve(handler, "localhost", 2024)

    # Start HTTP server for frontend
    app = web.Application()
    app.router.add_get("/", index)
    app.router.add_static("/", ".")  # serve index.html + assets
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "localhost", 8000)
    await site.start()

    print("WebSocket running at ws://localhost:2024")
    print("Frontend running at http://localhost:8000")

    # Keep running forever
    await asyncio.Future()


asyncio.run(start_servers())
