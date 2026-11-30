import os
import asyncio
from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo
from telegram.ext import Application, CommandHandler, ContextTypes
import uvicorn

TOKEN = "9120331377:AAGhfAbd62OoyDYHhFVckkulSZ67UMzD6dA"
WEB_APP_URL = "https://c896ff9756bf4ea4-94-163-135-172.serveousercontent.com"
BOT_USERNAME = "aggbotto_bot"

app = FastAPI()
rooms = {}
leaderboard = {}

def get_room(room_id):
    if room_id not in rooms:
        rooms[room_id] = {"game": "menu", "players": {}, "state": {}, "chat": [{"sender": "Plato", "text": "Benvenuto! Scegli un gioco."}]}
    return rooms[room_id]

def check_tris(b):
    for x,y,z in [(0,1,2),(3,4,5),(6,7,8),(0,3,6),(1,4,7),(2,5,8),(0,4,8),(2,4,6)]:
        if b[x] and b[x]==b[y]==b[z]: return "P1" if b[x]=="X" else "P2"
    return "Pareggio" if all(b) else None

def check_f4(b):
    for r in range(6):
        for c in range(7):
            p = b[r*7+c]
            if not p: continue
            if c<=3 and all(b[r*7+c+i]==p for i in range(4)): return "P1" if p=="🔴" else "P2"
            if r<=2 and all(b[(r+i)*7+c]==p for i in range(4)): return "P1" if p=="🔴" else "P2"
            if r<=2 and c<=3 and all(b[(r+i)*7+c+i]==p for i in range(4)): return "P1" if p=="🔴" else "P2"
            if r>=3 and c<=3 and all(b[(r-i)*7+c+i]==p for i in range(4)): return "P1" if p=="🔴" else "P2"
    return "Pareggio" if all(b) else None

def init_state(g):
    if g=="tris": return {"board":[None]*9,"turn":"P1","winner":None}
    if g=="forza4": return {"board":[None]*42,"turn":"P1","winner":None}
    if g=="morra": return {"choices":{},"winner":None,"summary":None}
    return {}

@app.get("/")
async def index():
    return FileResponse("public/index.html")

@app.post("/api/action/{room_id}")
async def action(room_id: str, req: Request):
    data = await req.json()
    room = get_room(room_id)
    uid = str(data.get("uid", "anon"))
    uname = data.get("name", "Giocatore")
    act = data.get("type")

    role = "Spettatore"
    if room["players"].get("P1", {}).get("uid") == uid: role = "P1"
    elif room["players"].get("P2", {}).get("uid") == uid: role = "P2"
    elif "P1" not in room["players"]:
        room["players"]["P1"] = {"uid": uid, "name": uname}
        role = "P1"
        room["chat"].append({"sender": "Plato", "text": f"👋 {uname} è entrato (P1)."})
    elif "P2" not in room["players"]:
        room["players"]["P2"] = {"uid": uid, "name": uname}
        role = "P2"
        room["chat"].append({"sender": "Plato", "text": f"👋 {uname} è entrato (P2)."})

    if act == "chat" and data.get("text"):
        room["chat"].append({"sender": uname, "text": data["text"]})
        room["chat"] = room["chat"][-40:]
    elif act == "select_game":
        room["game"] = data["game"]
        room["state"] = init_state(data["game"])
    elif act == "move_tris":
        st = room["state"]
        i = data["index"]
        if not st["winner"] and st["turn"] == role and st["board"][i] is None:
            st["board"][i] = "X" if role=="P1" else "O"
            st["winner"] = check_tris(st["board"])
            if st["winner"] in ["P1","P2"]:
                wname = room["players"][st["winner"]]["name"]
                leaderboard[wname] = leaderboard.get(wname, 0) + 10
            elif not st["winner"]:
                st["turn"] = "P2" if role=="P1" else "P1"
    elif act == "move_forza4":
        st = room["state"]
        col = data["col"]
        if not st["winner"] and st["turn"] == role:
            for r in range(5,-1,-1):
                if st["board"][r*7+col] is None:
                    st["board"][r*7+col] = "🔴" if role=="P1" else "🟡"
                    st["winner"] = check_f4(st["board"])
                    if st["winner"] in ["P1","P2"]:
                        wname = room["players"][st["winner"]]["name"]
                        leaderboard[wname] = leaderboard.get(wname, 0) + 10
                    elif not st["winner"]:
                        st["turn"] = "P2" if role=="P1" else "P1"
                    break
    elif act == "move_morra":
        st = room["state"]
        if not st["winner"] and role in ["P1","P2"] and role not in st["choices"]:
            st["choices"][role] = data["choice"]
            if "P1" in st["choices"] and "P2" in st["choices"]:
                c1, c2 = st["choices"]["P1"], st["choices"]["P2"]
                if c1==c2: st["winner"]="Pareggio"
                elif (c1=="✊" and c2=="✌️") or (c1=="✋" and c2=="✊") or (c1=="✌️" and c2=="✋"): st["winner"]="P1"
                else: st["winner"]="P2"
                st["summary"] = f"P1 {c1} vs {c2} P2"
                if st["winner"] in ["P1","P2"]:
                    wname = room["players"][st["winner"]]["name"]
                    leaderboard[wname] = leaderboard.get(wname, 0) + 10

    return JSONResponse({
        "role": role, "botUsername": BOT_USERNAME, "game": room["game"], "state": room["state"],
        "players": {k: v["name"] for k, v in room["players"].items()}, "chat": room["chat"], "leaderboard": leaderboard
    })

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    room_id = context.args if context.args else str(update.effective_chat.id)
    url = f"{WEB_APP_URL}?room={room_id}"
    kb = [[InlineKeyboardButton("🎮 Entra nella Stanza Plato", web_app=WebAppInfo(url=url))]]
    await update.message.reply_text("🎲 *MiniPlato* pronto! Entra per giocare e chattare:", parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(kb))

async def main():
    ptb = Application.builder().token(TOKEN).build()
    ptb.add_handler(CommandHandler("start", start))
    await ptb.initialize()
    await ptb.start()
    await ptb.updater.start_polling()
    await uvicorn.Server(uvicorn.Config(app, host="0.0.0.0", port=int(os.environ.get("PORT", 3000)))).serve()

if __name__ == "__main__":
    asyncio.run(main())
