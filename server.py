import os, random, asyncio
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo, InlineQueryResultArticle, InputTextMessageContent
from telegram.ext import Application, CommandHandler, ContextTypes, InlineQueryHandler
import uvicorn

TOKEN = "9120331377:AAGhfAbd62OoyDYHhFVckkulSZ67UMzD6dA"
WEB_APP_URL = "https://miniplato.onrender.com"
BOT_USERNAME = "pletoplatobot"

app = FastAPI()
rooms = {}
stats = {}
COLS = ["R", "B", "G", "Y"]
VALS = ["1", "2", "3", "4", "5", "6", "7", "8", "9", "+2", "🚫"]
SUITS = ["♠", "♥", "♦", "♣"]
RANKS = ["A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K"]

def get_room(rid, title=None):
    if rid not in rooms:
        rooms[rid] = {
            "id": rid,
            "title": title or f"Stanza {rid[-4:]}",
            "game": "menu",
            "players": [],
            "state": {},
            "chat": [{"s": "Plato", "t": "Benvenuti! Usa Invita per aggiungere amici."}]
        }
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
    idx = (u.index(uid) + step) % len(u)
    return u[idx]

def draw_o():
    if random.random() < 0.15:
        return {"c": "W", "v": "🌈"}
    return {"c": random.choice(COLS), "v": random.choice(VALS)}

def draw_b():
    return {"s": random.choice(SUITS), "r": random.choice(RANKS)}

def bj_pts(h):
    t = 0
    a = 0
    for c in h:
        r = c["r"]
        if r in ["J", "Q", "K"]:
            t += 10
        elif r == "A":
            t += 11
            a += 1
        else:
            t += int(r)
    while t > 21 and a > 0:
        t -= 10
        a -= 1
    return t

def init_g(g, room):
    first = next(iter(room["players"]), {})
    u0 = first.get("uid")
    if g == "ocho":
        hands = {p["uid"]: [draw_o() for _ in range(5)] for p in room["players"]}
        return {"top": {"c": random.choice(COLS), "v": "5"}, "hands": hands, "turn": u0, "w": None}
    if g == "bj":
        hands = {p["uid"]: [draw_b(), draw_b()] for p in room["players"]}
        return {"hands": hands, "done": [], "w": None}
    if g == "tris":
        return {"b": [None] * 9, "turn": u0, "w": None}
    return {}

HTML = r"""<!DOCTYPE html><html><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no"><script src="https://telegram.org"></script><style>
*{box-sizing:border-box;user-select:none}body{font-family:sans-serif;margin:0;background:#0c0d14;color:#fff;display:flex;flex-direction:column;height:100vh;overflow:hidden}
.hdr,.nav{background:#161822;padding:10px 12px;display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid #252838;gap:6px}
.btn{background:#0088cc;color:#fff;border:none;padding:7px 11px;border-radius:20px;font-weight:bold;font-size:.76rem;cursor:pointer}
.pl{display:flex;gap:6px;padding:6px 12px;background:#12141d;overflow-x:auto}.chip{background:#1e212e;padding:4px 10px;border-radius:15px;font-size:.75rem;border:1px solid #2c3044;white-space:nowrap}.act{border-color:#06d6a0}
.main{flex:1;display:flex;flex-direction:column;padding:10px;overflow:hidden}.box{background:#161822;border-radius:16px;padding:12px;margin-bottom:8px;text-align:center;border:1px solid #252838}
.felt{background:#132a13;border-color:#2d6a4f}.grid{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin-top:8px}
.card{background:#232636;padding:12px 4px;border-radius:12px;font-weight:bold;font-size:.82rem;cursor:pointer}.hand{display:flex;flex-wrap:wrap;justify-content:center;gap:6px;margin-top:8px}
.oc{width:48px;height:70px;border-radius:8px;border:2px solid #fff;display:flex;align-items:center;justify-content:center;font-weight:900;cursor:pointer}
.oc-R{background:#e63946}.oc-B{background:#1d70b8}.oc-G{background:#2a9d8f}.oc-Y{background:#f4a261}.oc-W{background:conic-gradient(#e63946,#f4a261,#2a9d8f,#1d70b8)}
.oval{width:34px;height:46px;background:#fff;border-radius:50%;transform:rotate(20deg);display:flex;align-items:center;justify-content:center;color:#111}
.pc{width:46px;height:68px;background:#fff;border-radius:8px;display:flex;align-items:center;justify-content:center;font-size:1.3rem;font-weight:bold}.red{color:#d90429}.blk{color:#111}
.b3{display:grid;grid-template-columns:repeat(3,60px);gap:6px;justify-content:center;margin:8px auto}.c3{width:60px;height:60px;background:#232636;border-radius:10px;display:flex;align-items:center;justify-content:center;font-size:1.7rem;cursor:pointer}
.chat{flex:1;background:#161822;border-radius:16px;padding:10px;overflow-y:auto;margin-bottom:8px;font-size:.86rem}.cin{display:flex;gap:8px}
input{flex:1;padding:9px 14px;border-radius:20px;border:none;background:#232636;color:#fff;outline:none}.ni{flex:1;text-align:center;font-size:.8rem;color:#888;cursor:pointer}.ni.on{color:#4cc9f0;font-weight:bold}
.rk{display:flex;justify-content:space-between;align-items:center;padding:10px;background:#161822;border-radius:12px;margin-bottom:6px}
.mod{position:fixed;inset:0;background:rgba(0,0,0,.85);display:none;align-items:center;justify-content:center;padding:20px;z-index:99}.mbox{background:#1b1e2b;padding:18px;border-radius:18px;width:100%;max-width:320px;text-align:center}
</style></head><body>
<div class="hdr">
  <b id="cn" style="color:#ffd166;font-size:.8rem">🪙 150</b>
  <div>
    <button class="btn" style="background:#2a9d8f" onclick="inv()">👥 Invita</button>
    <button class="btn" onclick="document.getElementById('md').style.display='flex'">➕ Stanza</button>
  </div>
</div>
<div class="pl" id="pl"></div>
<div class="main" id="t1"><div class="box" id="ga"></div><div class="chat" id="ch"></div><div class="cin"><input id="ms" placeholder="Scrivi..." onkeypress="if(event.key==='Enter')sm()"><button class="btn" onclick="sm()">Invia</button></div></div>
<div class="main" id="t2" style="display:none;overflow-y:auto"><h3>🏠 Stanze Attive</h3><div id="rl"></div></div>
<div class="nav"><div class="ni on" id="n1" onclick="tab(1)">🎮 Tavolo</div><div class="ni" id="n2" onclick="tab(2)">🏠 Stanze</div></div>
<div class="mod" id="md"><div class="mbox"><h3>Nuova Stanza</h3><input id="rn" placeholder="Nome stanza..." style="width:100%;margin-bottom:10px"><button class="btn" style="width:100%;padding:10px" onclick="cr()">Crea ed Entra</button><button class="btn" style="width:100%;margin-top:8px;background:#333" onclick="document.getElementById('md').style.display='none'">Chiudi</button></div></div>
<script>
var tg=window.Telegram&&window.Telegram.WebApp,u=(tg&&tg.initDataUnsafe&&tg.initDataUnsafe.user)?tg.initDataUnsafe.user:{id:Math.floor(Math.random()*99999),first_name:"Ospite"};
var sp=(tg&&tg.initDataUnsafe&&tg.initDataUnsafe.start_param)?tg.initDataUnsafe.start_param:null;
var rm=sp||new URLSearchParams(location.search).get("room")||"lobby",lc=0;
if(tg){tg.ready();tg.expand();}
function inv(){
  if(tg&&tg.switchInlineQuery){
    tg.switchInlineQuery("room_"+rm,["users","groups","channels"]);
  } else {
    alert("Condividi link: https://t.me"+rm);
  }
}
function cr(){var n=document.getElementById("rn").value.trim()||("Stanza "+u.first_name);rm="r_"+Math.floor(1000+Math.random()*9000);lc=0;document.getElementById("md").style.display="none";tab(1);send({type:"create",title:n});}
function go(id){rm=id;lc=0;tab(1);send({type:"sync"});}
function tab(x){document.getElementById("t1").style.display=x===1?"flex":"none";document.getElementById("t2").style.display=x===2?"block":"none";document.getElementById("n1").className=x===1?"ni on":"ni";document.getElementById("n2").className=x===2?"ni on":"ni";}
function sm(){var i=document.getElementById("ms");if(i.value.trim()){send({type:"chat",text:i.value});i.value="";}}
function rg(g,s){
  var a=document.getElementById("ga"),hm='<button class="btn" style="background:#333;margin-left:6px" onclick="send({type:\'game\',g:\'menu\'})">🏠</button>';
  a.className=(g==="ocho"||g==="bj")?"box felt":"box";
  if(g==="menu")a.innerHTML='<b>Sala Giochi</b><div class="grid"><div class="card" onclick="send({type:\'game\',g:\'ocho\'})">🃏<br>Ocho</div><div class="card" onclick="send({type:\'game\',g:\'bj\'})">♠️<br>Blackjack</div><div class="card" onclick="send({type:\'game\',g:\'tris\'})">❌<br>Tris</div></div>';
  else if(g==="ocho"){var h='<b>'+(s.w?"🏆 "+s.w:"Turno: "+(s.tn||""))+'</b>'+hm+'<div class="hand">'+(s.top?'<div class="oc oc-'+s.top.c+'"><div class="oval">'+s.top.v+'</div></div>':'')+'<div class="oc" style="background:#252838" onclick="send({type:\'ocho\',draw:1})"><div class="oval" style="font-size:.7rem">PESCA</div></div></div><div class="hand">';(s.hand||[]).forEach(function(c,i){h+='<div class="oc oc-'+c.c+'" onclick="send({type:\'ocho\',i:'+i+'})"><div class="oval">'+c.v+'</div></div>';});a.innerHTML=h+'</div>';}
  else if(g==="bj"){var h='<b>'+(s.w?"🏆 "+s.w:"Punti: "+(s.sc||0)+"/21")+'</b>'+hm+'<div class="hand">';(s.hand||[]).forEach(function(c){h+='<div class="pc '+((c.s==="♥"||c.s==="♦")?"red":"blk")+'">'+c.r+c.s+'</div>';});a.innerHTML=h+'</div>'+(s.w||s.dn?'':'<div style="margin-top:8px"><button class="btn" onclick="send({type:\'bj\',a:\'hit\'})">➕ Carta</button> <button class="btn" style="background:#e63946" onclick="send({type:\'bj\',a:\'stand\'})">✋ Stai</button></div>');}
  else if(g==="tris"){var h='<b>'+(s.w?"🏆 "+s.w:"Turno: "+(s.tn||""))+'</b>'+hm+'<div class="b3">';(s.b||[]).forEach(function(c,i){h+='<div class="c3" onclick="send({type:\'tris\',i:'+i+'})">'+(c||"")+'</div>';});a.innerHTML=h+'</div>';}
}

function send(p){var x=new XMLHttpRequest();x.open("POST","/api/"+rm,true);x.setRequestHeader("Content-Type","application/json");x.onreadystatechange=function(){if(x.readyState===4&&x.status===200){var d=JSON.parse(x.responseText);document.getElementById("cn").innerText="🪙 "+d.coins+" • "+d.title;document.getElementById("pl").innerHTML=d.players.map(function(p){return''+p.n+'';}).join("");rg(d.game,d.state);if(d.chat.length!==lc){lc=d.chat.length;var c=document.getElementById("ch");c.innerHTML=d.chat.map(function(m){return''+m.s+': '+m.t+'';}).join("");c.scrollTop=c.scrollHeight;}document.getElementById("rl").innerHTML=d.rooms.map(function(r){return''+r.title+'
👥 '+r.c+' • '+r.g+''+(r.id===rm?'Qui':'Entra')+'';}).join("");}};x.send(JSON.stringify(Object.assign({uid:String(u.id),name:u.first_name},p)));}
rg("menu",{});send({type:"sync"});setInterval(function(){send({type:"sync"});},1500);
"""
@app.get("/")
async def index(): return HTMLResponse(HTML)
@app.post("/api/{rid}")
async def api(rid: str, req: Request):
d = await req.json()
uid = str(d.get("uid", "1"))
uname = d.get("name", "Giocatore")
act = d.get("type")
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
idx_c = d["i"]
c = hd[idx_c]
top = st["top"]
if c["c"] == "W" or top["c"] == "W" or c["c"] == top["c"] or c["v"] == top["v"]:
hd.pop(idx_c)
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
valid = []
for p in room["players"]:
sc = bj_pts(st["hands"].get(p["uid"], []))
if sc <= 21:
valid.append((sc, p["uid"], p["name"]))
if valid:
pts, wuid, wname = max(valid)
st["w"] = f"Vince {wname} ({pts} pt)!"
stats[wuid] += 50
else:
st["w"] = "Tutti sballati!"
elif act == "tris" and not st.get("w") and st.get("turn") == uid:
idx_t = d["i"]
if st["b"][idx_t] is None:
uids_list = [p["uid"] for p in room["players"]]
st["b"][idx_t] = "❌" if uids_list.index(uid) % 2 == 0 else "⭕"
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
"title": room["title"],
"game": room["game"],
"state": ss,
"coins": stats[uid],
"players": [{"n": p["name"], "t": st.get("turn") == p["uid"]} for p in room["players"]],
"chat": room["chat"],
"rooms": [{"id": r["id"], "title": r["title"], "c": len(r["players"]), "g": r["game"]} for r in rooms.values()]
})
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
rid = next(iter(context.args), "lobby")
kb = [[InlineKeyboardButton("🎮 Entra nella Stanza Plato", web_app=WebAppInfo(url=f"{WEB_APP_URL}?room={rid}"))]]
await update.message.reply_text("🎲 MiniPlato pronto! Entra per giocare:", parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(kb))
async def inline_inv(update: Update, context: ContextTypes.DEFAULT_TYPE):
q = update.inline_query.query
rid = q.replace("room_", "") if q.startswith("room_") else "lobby"
kb = [[InlineKeyboardButton("🎮 Unisciti alla mia Stanza!", url=f"t.me{BOT_USERNAME}?start={rid}")]]
res = [InlineQueryResultArticle(
id="1",
title="🎲 Invita nella tua Stanza Plato",
description="Tocca qui per inviare l'invito in questa chat!",
input_message_content=InputTextMessageContent("🎲 Ti ho invitato a giocare su MiniPlato!\nTocca il pulsante qui sotto per entrare nella mia stanza:"),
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
port = int(os.environ.get("PORT", 3000))
await uvicorn.Server(uvicorn.Config(app, host="0.0.0.0", port=port)).serve()
if name == "main":
asyncio.run(main())
