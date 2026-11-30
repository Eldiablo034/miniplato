import os, random, asyncio
from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo, InlineQueryResultArticle, InputTextMessageContent
from telegram.ext import Application, CommandHandler, ContextTypes, InlineQueryHandler
import uvicorn

TOKEN = "9120331377:AAGhfAbd62OoyDYHhFVckkulSZ67UMzD6dA"
WEB_APP_URL = "https://miniplato.onrender.com"
BOT_USERNAME = "pletoplatobot"

app = FastAPI()
rooms, stats = {}, {}
COLS, VALS = ["R", "B", "G", "Y"], ["1", "2", "3", "4", "5", "6", "7", "8", "9", "+2", "🚫"]
SUITS, RANKS = ["♠", "♥", "♦", "♣"], ["A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K"]

def get_room(rid, title=None):
    if rid not in rooms:
        rooms[rid] = {"id": rid, "title": title or f"Stanza {rid[-4:]}", "game": "menu", "players": [], "state": {}, "chat": [{"s": "Plato", "t": "Benvenuti!"}]}
    elif title:
        rooms[rid]["title"] = title
    return rooms[rid]

get_room("lobby", "🌍 Piazza Principale")

def nxt_p(room, uid, skip=False):
    u = [p["uid"] for p in room["players"]]
    if not u:
        return None
    if uid not in u:
        return next(iter(u), None)
    step = 2 if (skip and len(u) > 2) else 1
    return u[(u.index(uid) + step) % len(u)]

def draw_o():
    return {"c": "W", "v": "🌈"} if random.random() < 0.15 else {"c": random.choice(COLS), "v": random.choice(VALS)}

def draw_b():
    return {"s": random.choice(SUITS), "r": random.choice(RANKS)}

def bj_pts(h):
    t = sum(10 if c["r"] in ["J", "Q", "K"] else (11 if c["r"] == "A" else int(c["r"])) for c in h)
    a = sum(1 for c in h if c["r"] == "A")
    while t > 21 and a > 0:
        t -= 10
        a -= 1
    return t

def init_g(g, room):
    u0 = next(iter(room["players"]), {}).get("uid")
    if g == "ocho":
        return {"top": {"c": random.choice(COLS), "v": "5"}, "hands": {p["uid"]: [draw_o() for _ in range(5)] for p in room["players"]}, "turn": u0, "w": None}
    if g == "bj":
        return {"hands": {p["uid"]: [draw_b(), draw_b()] for p in room["players"]}, "done": [], "w": None}
    if g == "tris":
        return {"b": [None] * 9, "turn": u0, "w": None}
    return {}

@app.get("/")
async def index():
    return FileResponse("public/index.html")

@app.post("/api/{rid}")
async def api(rid: str, req: Request):
    d = await req.json()
    uid, uname, act = str(d.get("uid", "1")), d.get("name", "Giocatore"), d.get("type")
    room = get_room(rid, d.get("title") if act == "create" else None)
    if uid not in stats:
        stats[uid] = 150
    for k, v in rooms.items():
        if k != rid:
            v["players"] = [p for p in v["players"] if p["uid"] != uid]
    if not any(p["uid"] == uid for p in room["players"]):
        room["players"].append({"uid": uid, "name": uname})
        room["chat"].append({"s": "Plato", "t": f"👋 {uname} è entrato!"})

    st = room["state"]
    if act == "chat" and d.get("text"):
        room["chat"].append({"s": uname, "t": d["text"]})
        room["chat"] = room["chat"][-30:]
    elif act == "game":
        room["game"] = d["g"]
        room["state"] = init_g(d["g"], room)
    elif act == "ocho" and not st.get("w") and st.get("turn") == uid:
        if uid not in st["hands"]:
            st["hands"][uid] = [draw_o() for _ in range(5)]
        if d.get("draw"):
            st["hands"][uid].append(draw_o())
            st["turn"] = nxt_p(room, uid)
        else:
            hd = st["hands"][uid]
            c = hd[d["i"]]
            top = st["top"]
            if c["c"] == "W" or top["c"] == "W" or c["c"] == top["c"] or c["v"] == top["v"]:
                hd.pop(d["i"])
                st["top"] = c
                if not hd:
                    st["w"] = f"Vince {uname}!"
                    stats[uid] += 50
                else:
                    nx = nxt_p(room, uid, skip=(c["v"] == "🚫"))
                    if c["v"] == "+2" and nx in st["hands"]:
                        st["hands"][nx].extend([draw_o(), draw_o()])
                    st["turn"] = nx
    elif act == "bj" and not st.get("w"):
        if uid not in st["hands"]:
            st["hands"][uid] = [draw_b(), draw_b()]
        if uid not in st["done"]:
            if d.get("a") == "hit":
                st["hands"][uid].append(draw_b())
                if bj_pts(st["hands"][uid]) > 21:
                    st["done"].append(uid)
            else:
                st["done"].append(uid)
        if len(st["done"]) >= len(room["players"]):
            valid = [(bj_pts(st["hands"].get(p["uid"], [])), p["uid"], p["name"]) for p in room["players"] if bj_pts(st["hands"].get(p["uid"], [])) <= 21]
            if valid:
                pts, wuid, wname = max(valid)
                st["w"] = f"Vince {wname} ({pts} pt)!"
                stats[wuid] += 50
            else:
                st["w"] = "Tutti sballati!"
    elif act == "tris" and not st.get("w") and st.get("turn") == uid:
        if st["b"][d["i"]] is None:
            st["b"][d["i"]] = "❌" if [p["uid"] for p in room["players"]].index(uid) % 2 == 0 else "⭕"
            for x, y, z in [(0,1,2),(3,4,5),(6,7,8),(0,3,6),(1,4,7),(2,5,8),(0,4,8),(2,4,6)]:
                if st["b"][x] and st["b"][x] == st["b"][y] == st["b"][z]:
                    st["w"] = f"Vince {uname}!"
                    stats[uid] += 50
            if not st.get("w"):
                st["turn"] = nxt_p(room, uid)

    ss = dict(st)
    if "turn" in st:
        ss["tn"] = next((p["name"] for p in room["players"] if p["uid"] == st["turn"]), "")
    if room["game"] == "ocho":
        ss["hand"] = st.get("hands", {}).get(uid, [draw_o() for _ in range(5)])
    if room["game"] == "bj":
        h = st.get("hands", {}).get(uid, [draw_b(), draw_b()])
        ss["hand"] = h
        ss["sc"] = bj_pts(h)
        ss["dn"] = uid in st.get("done", [])
    return JSONResponse({
        "title": room["title"], "game": room["game"], "state": ss, "coins": stats[uid],
        "players": [{"n": p["name"], "t": st.get("turn") == p["uid"]} for p in room["players"]],
        "chat": room["chat"], "rooms": [{"id": r["id"], "title": r["title"], "c": len(r["players"]), "g": r["game"]} for r in rooms.values()]
    })

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    rid = next(iter(context.args), "lobby")
    kb = [[InlineKeyboardButton("🎮 Entra nella Stanza Plato", web_app=WebAppInfo(url=f"{WEB_APP_URL}?room={rid}"))]]
    await update.message.reply_text("🎲 *MiniPlato* pronto! Entra per giocare:", parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(kb))

async def inline_inv(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.inline_query.query
    rid = q.replace("room_", "") if q.startswith("room_") else "lobby"
    kb = [[InlineKeyboardButton("🎮 Unisciti alla mia Stanza!", url=f"https://t.me{BOT_USERNAME}?start={rid}")]]
    res = [InlineQueryResultArticle(
        id="1", title="🎲 Invita nella tua Stanza Plato",
        description="Tocca qui per inviare l'invito in questa chat!",
        input_message_content=InputTextMessageContent("🎲 *Ti ho invitato a giocare su MiniPlato!*\nTocca il pulsante qui sotto per entrare nella mia stanza:"),
        reply_markup=InlineKeyboardMarkup(kb)
    )]
    await update.inline_query.answer(res, cache_time=1)

async def main():
    ptb = Application.builder().token(TOKEN).build()
    ptb.add_handler(CommandHandler("start", start))
    ptb.add_handler(InlineQueryHandler(inline_inv))
    await ptb.initialize()
    await ptb.start()
    await ptb.updater.start_polling(drop_pending_updates=True)
    await uvicorn.Server(uvicorn.Config(app, host="0.0.0.0", port=int(os.environ.get("PORT", 3000)))).serve()

if __name__ == "__main__":
    asyncio.run(main())
