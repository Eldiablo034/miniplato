import os, random, asyncio
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo
from telegram.ext import Application, CommandHandler, ContextTypes
import uvicorn

TOKEN = "9120331377:AAGhfAbd62OoyDYHhFVckkulSZ67UMzD6dA"
WEB_APP_URL = "https://miniplato.onrender.com"
BOT_USERNAME = "pletoplatobot"

app = FastAPI()
rooms, stats = {}, {}
WORDS = ["TELEGRAM", "PLATONE", "ELEFANTE", "CHITARRA", "VULCANO", "ASTRONAVE", "CIOCCOLATO", "LABIRINTO"]
COLORS = ["🔴", "🔵", "🟢", "🟡"]

def get_room(rid):
    if rid not in rooms:
        rooms[rid] = {"game": "menu", "players": [], "state": {}, "chat": [{"sender": "Plato", "text": "Benvenuti! Invita quanti amici vuoi e scegli un gioco."}]}
    return rooms[rid]

def next_player(room, current_uid):
    plist = room["players"]
    if not plist: return None
    uids = [p["uid"] for p in plist]
    if current_uid not in uids: return uids[0]
    return uids[(uids.index(current_uid) + 1) % len(uids)]

def get_name(room, uid):
    for p in room["players"]:
        if p["uid"] == uid: return p["name"]
    return "Giocatore"

def add_reward(uid, name, coins=50):
    if uid not in stats: stats[uid] = {"name": name, "coins": 100, "wins": 0}
    stats[uid]["coins"] += coins
    stats[uid]["wins"] += 1

def check_tris(b):
    for x,y,z in [(0,1,2),(3,4,5),(6,7,8),(0,3,6),(1,4,7),(2,5,8),(0,4,8),(2,4,6)]:
        if b[x] and b[x]==b[y]==b[z]: return b[x]
    return "DRAW" if all(b) else None

def check_f4(b):
    for r in range(6):
        for c in range(7):
            p = b[r*7+c]
            if not p: continue
            if c<=3 and all(b[r*7+c+i]==p for i in range(4)): return p
            if r<=2 and all(b[(r+i)*7+c]==p for i in range(4)): return p
            if r<=2 and c<=3 and all(b[(r+i)*7+c+i]==p for i in range(4)): return p
            if r>=3 and c<=3 and all(b[(r-i)*7+c+i]==p for i in range(4)): return p
    return "DRAW" if all(b) else None

def draw_card(): return f"{random.choice(COLORS)}{random.randint(1,9)}"
def init_state(g, room):
    plist = room["players"]
    first_uid = plist[0]["uid"] if plist else None
    if g=="tris": return {"board":[None]*9, "turn":first_uid, "winner":None}
    if g=="forza4": return {"board":[None]*42, "turn":first_uid, "winner":None}
    if g=="morra": return {"choices":{}, "winner":None, "summary":""}
    if g=="navale":
        return {"ships":random.sample(range(25),6), "hits":[], "found":[], "turn":first_uid, "winner":None}
    if g=="ocho":
        hands = {p["uid"]: [draw_card() for _ in range(5)] for p in plist}
        return {"top":draw_card(), "hands":hands, "turn":first_uid, "winner":None}
    if g=="parole":
        return {"word":random.choice(WORDS), "guessed":[], "errors":0, "turn":first_uid, "winner":None}
    return {}
HTML_PAGE = r"""<!DOCTYPE html><html lang="it"><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no">
<title>Plato</title><script src="https://telegram.org"></script>
<style>
*{box-sizing:border-box;user-select:none}
body{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;margin:0;background:#0f1017;color:#fff;display:flex;flex-direction:column;height:100vh;overflow:hidden}
.hdr{background:#181a24;padding:10px 14px;display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid #262938}
.coins{background:#252838;padding:5px 11px;border-radius:20px;font-size:.82rem;font-weight:bold;color:#ffd166}
.inv{background:linear-gradient(135deg,#0088cc,#00a8ff);color:#fff;border:none;padding:7px 13px;border-radius:20px;font-weight:bold;font-size:.8rem;cursor:pointer;box-shadow:0 2px 8px rgba(0,136,204,.4)}
.plist{display:flex;gap:6px;padding:7px 12px;background:#14161f;overflow-x:auto;border-bottom:1px solid #222533}
.pchip{background:#222534;padding:4px 10px;border-radius:14px;font-size:.75rem;white-space:nowrap;display:flex;align-items:center;gap:5px}
.dot{width:8px;height:8px;border-radius:50%;background:#06d6a0}
.main{flex:1;display:flex;flex-direction:column;padding:10px;overflow:hidden}
.panel{background:#181a24;border-radius:18px;padding:12px;margin-bottom:8px;text-align:center;border:1px solid #262938}
.grid{display:grid;grid-template-columns:repeat(3,1fr);gap:9px;margin-top:8px}
.card{background:linear-gradient(160deg,#242736,#1c1e2b);padding:12px 4px;border-radius:14px;cursor:pointer;border:1px solid #32364a;font-size:.82rem;font-weight:700}
.icon{font-size:1.7rem;display:block;margin-bottom:4px}
.b3{display:grid;grid-template-columns:repeat(3,64px);gap:6px;justify-content:center;margin:8px auto}
.c3{width:64px;height:64px;background:#252838;border-radius:12px;display:flex;align-items:center;justify-content:center;font-size:1.9rem;font-weight:bold;cursor:pointer}
.b4{display:grid;grid-template-columns:repeat(7,35px);gap:4px;justify-content:center;margin:6px auto}
.c4{width:35px;height:35px;background:#252838;border-radius:50%;display:flex;align-items:center;justify-content:center;font-size:1.2rem;cursor:pointer}
.b5{display:grid;grid-template-columns:repeat(5,42px);gap:4px;justify-content:center;margin:6px auto}
.c5{width:42px;height:42px;background:#252838;border-radius:9px;display:flex;align-items:center;justify-content:center;font-size:1.2rem;cursor:pointer}
.mb{display:flex;justify-content:center;gap:12px;margin-top:8px}.mbtn{font-size:2rem;padding:8px 14px;border-radius:14px;background:#252838;border:none;cursor:pointer}
.hand{display:flex;flex-wrap:wrap;justify-content:center;gap:6px;margin-top:8px}.uno{background:#252838;border:2px solid #454a66;border-radius:11px;padding:8px 11px;font-size:1.1rem;font-weight:bold;cursor:pointer}
.kb{display:flex;flex-wrap:wrap;justify-content:center;gap:4px;margin-top:8px}.key{background:#252838;color:#fff;border:none;border-radius:7px;padding:6px 8px;font-size:.85rem;font-weight:bold;cursor:pointer}.key:disabled{opacity:.25}
.chat{flex:1;background:#181a24;border-radius:18px;padding:10px 12px;overflow-y:auto;margin-bottom:8px;font-size:.88rem;border:1px solid #262938}
.msg{margin-bottom:6px;line-height:1.3}.snd{color:#4cc9f0;font-weight:bold}
.cin{display:flex;gap:8px;margin-bottom:2px}input{flex:1;padding:10px 14px;border-radius:22px;border:none;background:#252838;color:#fff;outline:none}
.sbtn{background:#5865f2;color:#fff;border:none;padding:0 16px;border-radius:22px;font-weight:bold;cursor:pointer}
.nav{display:flex;background:#181a24;border-top:1px solid #262938;height:52px}
.ni{flex:1;display:flex;flex-direction:column;align-items:center;justify-content:center;font-size:.78rem;color:#8e9297;cursor:pointer}.ni.act{color:#4cc9f0;font-weight:bold}
.rk{display:flex;justify-content:space-between;padding:10px 14px;background:#181a24;border-radius:12px;margin-bottom:7px;border:1px solid #262938}
.bm{background:#2f3346;color:#fff;border:none;padding:5px 10px;border-radius:9px;font-size:.78rem;margin-left:5px;cursor:pointer}
</style></head><body>
<div class="hdr"><div class="coins" id="cn">🪙 100</div><button class="inv" onclick="inv()">➕ Aggiungi Amici</button></div>
<div class="plist" id="pl"></div>
<div class="main" id="tp"><div class="panel" id="ga"></div><div class="chat" id="ch"></div><div class="cin"><input id="ms" placeholder="Scrivi al gruppo..." onkeypress="if(event.key==='Enter')sm()"><button class="sbtn" onclick="sm()">Invia</button></div></div>
<div class="main" id="tr" style="display:none;overflow-y:auto"><h3 style="margin-top:4px">🏆 Classifica Globale</h3><div id="rl">Nessuna partita vinta.</div></div>
<div class="nav"><div class="ni act" id="np" onclick="st('play')">🎮 Giochi & Chat</div><div class="ni" id="nr" onclick="st('rank')">🏆 Classifica</div></div>
<script>
var tg=window.Telegram&&window.Telegram.WebApp;
var u=(tg&&tg.initDataUnsafe&&tg.initDataUnsafe.user)?tg.initDataUnsafe.user:{id:Math.floor(Math.random()*99999),first_name:"Giocatore"};
var rm=new URLSearchParams(location.search).get("room")||"globale",bot="aggbotto_bot",lc=0;
if(tg){tg.ready();tg.expand();}
function inv(){
  var l="https://t.me"+bot+"?start="+encodeURIComponent(rm);
  if(navigator.clipboard)navigator.clipboard.writeText(l);
  if(tg&&tg.switchInlineQuery){
    tg.switchInlineQuery("room_"+rm,["users","groups","channels"]);
  }else if(tg&&tg.openTelegramLink){
    tg.openTelegramLink("https://t.meshare/url?url="+encodeURIComponent(l)+"&text="+encodeURIComponent("Entra nella mia stanza Plato!"));
  }
}
function act(p){send(p);}
function rg(g,s){
  var a=document.getElementById("ga"),mb='<button class="bm" onclick="act({type:\'select_game\',game:\'menu\'})">🏠</button>';
  if(g==="menu"){
    a.innerHTML='<div><b>Scegli un gioco per il gruppo</b></div><div class="grid">'
    +'<div class="card" onclick="act({type:\'select_game\',game:\'ocho\'})"><span class="icon">🃏🎨</span>Ocho (2-8)</div>'
    +'<div class="card" onclick="act({type:\'select_game\',game:\'parole\'})"><span class="icon">🔤😵</span>Parole (2-8)</div>'
    +'<div class="card" onclick="act({type:\'select_game\',game:\'navale\'})"><span class="icon">🚢💥</span>Navale (2-8)</div>'
    +'<div class="card" onclick="act({type:\'select_game\',game:\'tris\'})"><span class="icon">❌⭕</span>Tris</div>'
    +'<div class="card" onclick="act({type:\'select_game\',game:\'forza4\'})"><span class="icon">🔴🟡</span>Forza 4</div>'
    +'<div class="card" onclick="act({type:\'select_game\',game:\'morra\'})"><span class="icon">✌️✊</span>Morra (2-8)</div></div>';
  } else if(g==="tris"){
    var h='<div><b>'+(s.winner?"🏆 "+s.winner:"Turno: "+s.turnName)+'</b><button class="bm" onclick="act({type:\'select_game\',game:\'tris\'})">🔄</button>'+mb+'</div><div class="b3">';
    (s.board||[]).forEach(function(c,i){h+='<div class="c3" onclick="act({type:\'move_tris\',index:'+i+'})">'+(c||"")+'</div>';});
    a.innerHTML=h+'</div>';
  } else if(g==="forza4"){
    var h='<div><b>'+(s.winner?"🏆 "+s.winner:"Turno: "+s.turnName)+'</b><button class="bm" onclick="act({type:\'select_game\',game:\'forza4\'})">🔄</button>'+mb+'</div><div class="b4">';
    (s.board||[]).forEach(function(c,i){h+='<div class="c4" onclick="act({type:\'move_forza4\',col:'+(i%7)+'})">'+(c||"")+'</div>';});
    a.innerHTML=h+'</div>';
  } else if(g==="morra"){
    var stt=s.winner?"🏆 "+s.winner+" ("+s.summary+")":"Voti: "+s.count+"/"+s.total;
    a.innerHTML='<div><b>'+stt+'</b><button class="bm" onclick="act({type:\'select_game\',game:\'morra\'})">🔄</button>'+mb+'</div>'
    +'<div class="mb"><button class="mbtn" onclick="act({type:\'move_morra\',choice:\'✊\'})">✊</button>'
    +'<button class="mbtn" onclick="act({type:\'move_morra\',choice:\'✋\'})">✋</button>'
    +'<button class="mbtn" onclick="act({type:\'move_morra\',choice:\'✌️\'})">✌️</button></div>';
  } else if(g==="navale"){
    var h='<div><b>'+(s.winner?"🏆 "+s.winner:"Turno: "+s.turnName+" ("+(s.found?s.found.length:0)+"/6)")+'</b><button class="bm" onclick="act({type:\'select_game\',game:\'navale\'})">🔄</button>'+mb+'</div><div class="b5">';
    for(var i=0;i<25;i++){var ic="";if(s.hits&&s.hits.indexOf(i)!==-1)ic=(s.found&&s.found.indexOf(i)!==-1)?"💥":"🌊";h+='<div class="c5" onclick="act({type:\'move_navale\',index:'+i+'})">'+ic+'</div>';}
    a.innerHTML=h+'</div>';
  } else if(g==="ocho"){
    var h='<div><b>'+(s.winner?"🏆 "+s.winner:"Turno: "+s.turnName)+'</b><button class="bm" onclick="act({type:\'select_game\',game:\'ocho\'})">🔄</button>'+mb+'</div>';
    h+='<div style="margin:8px 0;font-size:1.4rem">Tavolo: <b>'+(s.top||"")+'</b></div><div class="hand">';
    (s.myHand||[]).forEach(function(c,x){h+='<div class="uno" onclick="act({type:\'move_ocho\',cardIndex:'+x+'})">'+c+'</div>';});
    a.innerHTML=h+'<div class="uno" style="background:#3a3f58" onclick="act({type:\'move_ocho\',draw:true})">+ Pesca</div></div>';
  } else if(g==="parole"){
    var h='<div><b>'+(s.winner?"🏆 "+s.winner:"Turno: "+s.turnName+" | Errori: "+s.errors+"/6")+'</b><button class="bm" onclick="act({type:\'select_game\',game:\'parole\'})">🔄</button>'+mb+'</div>';
    h+='<div style="font-size:1.3rem;letter-spacing:3px;margin:8px 0;font-weight:bold">'+(s.masked||"")+'</div><div class="kb">';
    "ABCDEFGHILMNOPQRSTUVZ".split("").forEach(function(l){var dis=(s.guessed&&s.guessed.indexOf(l)!==-1)?"disabled":"";h+='<button class="key" '+dis+' onclick="act({type:\'move_parole\',letter:\''+l+'\'})">'+l+'</button>';});
    a.innerHTML=h+'</div>';
  }
}
function send(p){
  var x=new XMLHttpRequest();x.open("POST","/api/action/"+encodeURIComponent(rm),true);
  x.setRequestHeader("Content-Type","application/json");
  x.onreadystatechange=function(){
    if(x.readyState===4&&x.status===200){
      var d=JSON.parse(x.responseText);if(d.botUsername)bot=d.botUsername;
      document.getElementById("cn").innerText="🪙 "+d.myCoins+" | 👥 "+d.players.length;
      document.getElementById("pl").innerHTML=d.players.map(function(n){return'<div class="pchip"><span class="dot"></span>'+n+'</div>';}).join("");
      rg(d.game,d.state);
      if(d.chat.length!==lc){lc=d.chat.length;var c=document.getElementById("ch");c.innerHTML=d.chat.map(function(m){return'<div class="msg"><span class="snd">'+m.sender+':</span> '+m.text+'</div>';}).join("");c.scrollTop=c.scrollHeight;}
      if(d.rank.length)document.getElementById("rl").innerHTML=d.rank.map(function(r,i){return'<div class="rk"><span>#'+(i+1)+' '+r.name+' ('+r.wins+'V)</span><strong>🪙 '+r.coins+'</strong></div>';}).join("");
    }
  };
  x.send(JSON.stringify(Object.assign({uid:String(u.id),name:u.first_name},p)));
}
function st(t){document.getElementById("tp").style.display=t==="play"?"flex":"none";document.getElementById("tr").style.display=t==="rank"?"block":"none";document.getElementById("np").className=t==="play"?"ni act":"ni";document.getElementById("nr").className=t==="rank"?"ni act":"ni";}
function sm(){var i=document.getElementById("ms");if(i.value.trim()){send({type:"chat",text:i.value});i.value="";}}
rg("menu",{});send({type:"sync"});setInterval(function(){send({type:"sync"});},1500);
</script></body></html>"""
from telegram import InlineQueryResultArticle, InputTextMessageContent
from telegram.ext import InlineQueryHandler

@app.get("/")
async def index(): return HTMLResponse(HTML_PAGE)

@app.post("/api/action/{rid}")
async def action(rid: str, req: Request):
    d = await req.json()
    room = get_room(rid)
    uid, uname, act = str(d.get("uid","anon")), d.get("name","Giocatore"), d.get("type")
    if uid not in stats: stats[uid] = {"name": uname, "coins": 100, "wins": 0}
    if not any(p["uid"]==uid for p in room["players"]):
        room["players"].append({"uid": uid, "name": uname})
        room["chat"].append({"sender": "Plato", "text": f"👋 {uname} si è unito alla stanza!"})

    st = room["state"]
    if act=="chat" and d.get("text"):
        room["chat"].append({"sender": uname, "text": d["text"]}); room["chat"] = room["chat"][-40:]
    elif act=="select_game":
        room["game"] = d["game"]; room["state"] = init_state(d["game"])
    elif act=="move_tris" and not st.get("winner") and st.get("turn")==uid:
        i = d["index"]
        if st["board"][i] is None:
            idx_p = [p["uid"] for p in room["players"]].index(uid)
            st["board"][i] = "❌" if idx_p%2==0 else "⭕"
            w = check_tris(st["board"])
            if w=="DRAW": st["winner"] = "Pareggio!"
            elif w: st["winner"] = f"Vince {uname}!"; add_reward(uid, uname)
            else: st["turn"] = next_player(room, uid)
    elif act=="move_forza4" and not st.get("winner") and st.get("turn")==uid:
        col = d["col"]
        idx_p = [p["uid"] for p in room["players"]].index(uid)
        sym = "🔴" if idx_p%2==0 else "🟡"
        for r in range(5,-1,-1):
            if st["board"][r*7+col] is None:
                st["board"][r*7+col] = sym
                w = check_f4(st["board"])
                if w=="DRAW": st["winner"] = "Pareggio!"
                elif w: st["winner"] = f"Vince {uname}!"; add_reward(uid, uname)
                else: st["turn"] = next_player(room, uid)
                break
    elif act=="move_morra" and not st.get("winner"):
        st["choices"][uid] = d["choice"]
        if len(st["choices"]) >= max(2, len(room["players"])):
            res = [f"{get_name(room,k)}: {v}" for k,v in st["choices"].items()]
            st["winner"] = "Esito"; st["summary"] = " | ".join(res)
    elif act=="move_navale" and not st.get("winner") and st.get("turn")==uid:
        idx = d["index"]
        if idx not in st["hits"]:
            st["hits"].append(idx)
            if idx in st["ships"]:
                st["found"].append(idx)
                if len(st["found"])==6: st["winner"] = f"Vince {uname}!"; add_reward(uid, uname)
            else: st["turn"] = next_player(room, uid)
    elif act=="move_ocho" and not st.get("winner") and st.get("turn")==uid:
        if uid not in st["hands"]: st["hands"][uid] = [draw_card() for _ in range(5)]
        if d.get("draw"):
            st["hands"][uid].append(draw_card()); st["turn"] = next_player(room, uid)
        else:
            ci = d["cardIndex"]; hd = st["hands"][uid]
            if 0<=ci<len(hd) and (hd[ci]==st["top"] or hd[ci][1:]==st["top"][1:]):
                st["top"] = hd.pop(ci)
                if not hd: st["winner"] = f"Vince {uname}!"; add_reward(uid, uname)
                else: st["turn"] = next_player(room, uid)
    elif act=="move_parole" and not st.get("winner") and st.get("turn")==uid:
        lt = d["letter"]
        if lt not in st["guessed"]:
            st["guessed"].append(lt)
            if lt not in st["word"]:
                st["errors"] += 1
                if st["errors"]>=6: st["winner"] = f"Perso! Era {st['word']}"
                else: st["turn"] = next_player(room, uid)
            elif all(c in st["guessed"] for c in st["word"]):
                st["winner"] = f"Vince {uname}!"; add_reward(uid, uname)

    st = room["state"]
    ss = dict(st)
    if "turn" in st and st["turn"]: ss["turnName"] = get_name(room, st["turn"])
    if room["game"]=="ocho": ss["myHand"] = st.get("hands",{}).get(uid, [draw_card() for _ in range(5)])
    if room["game"]=="parole": ss["masked"] = " ".join([c if c in st["guessed"] else "_" for c in st["word"]])
    if room["game"]=="morra": ss["count"] = len(st.get("choices",{})); ss["total"] = max(2, len(room["players"]))

    rk = sorted(stats.values(), key=lambda x: x["coins"], reverse=True)
    return JSONResponse({
        "botUsername": BOT_USERNAME, "game": room["game"], "state": ss,
        "players": [p["name"] for p in room["players"]], "chat": room["chat"],
        "myCoins": stats[uid]["coins"], "rank": rk
    })

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    rid = context.args[0] if context.args else str(update.effective_chat.id)
    kb = [[InlineKeyboardButton("🎮 Entra nella Stanza Plato", web_app=WebAppInfo(url=f"{WEB_APP_URL}?room={rid}"))]]
    await update.message.reply_text("🎲 *Plato* è pronto! Entra nella stanza:", parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(kb))

async def inline_invite(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.inline_query.query
    rid = q.replace("room_", "") if q.startswith("room_") else "globale"
    kb = [[InlineKeyboardButton("🎮 Unisciti alla Partita!", url=f"https://t.me{BOT_USERNAME}?start={rid}")]]
    res = [InlineQueryResultArticle(
        id="1", title="🎮 Invita nella tua Stanza Plato",
        description="Tocca qui per inviare l'invito in questa chat!",
        input_message_content=InputTextMessageContent(f"🎲 *Ti ho invitato a giocare su Plato!*\nPremi il pulsante qui sotto per entrare nella mia stanza:"),
        reply_markup=InlineKeyboardMarkup(kb)
    )]
    await update.inline_query.answer(res, cache_time=1)

async def main():
    ptb = Application.builder().token(TOKEN).build()
    ptb.add_handler(CommandHandler("start", start))
    ptb.add_handler(InlineQueryHandler(inline_invite))
    await ptb.initialize(); await ptb.start(); await ptb.updater.start_polling()
    await uvicorn.Server(uvicorn.Config(app, host="0.0.0.0", port=int(os.environ.get("PORT", 3000)))).serve()

if __name__ == "__main__": asyncio.run(main())
from telegram import InlineQueryResultArticle, InputTextMessageContent
from telegram.ext import InlineQueryHandler

@app.get("/")
async def index(): return HTMLResponse(HTML_PAGE)

@app.post("/api/action/{rid}")
async def action(rid: str, req: Request):
    d = await req.json()
    room = get_room(rid)
    uid, uname, act = str(d.get("uid","anon")), d.get("name","Giocatore"), d.get("type")
    if uid not in stats: stats[uid] = {"name": uname, "coins": 100, "wins": 0}
    if not any(p["uid"]==uid for p in room["players"]):
        room["players"].append({"uid": uid, "name": uname})
        room["chat"].append({"sender": "Plato", "text": f"👋 {uname} si è unito alla stanza!"})

    st = room["state"]
    if act=="chat" and d.get("text"):
        room["chat"].append({"sender": uname, "text": d["text"]}); room["chat"] = room["chat"][-40:]
    elif act=="select_game":
        room["game"] = d["game"]; room["state"] = init_state(d["game"])
    elif act=="move_tris" and not st.get("winner") and st.get("turn")==uid:
        i = d["index"]
        if st["board"][i] is None:
            idx_p = [p["uid"] for p in room["players"]].index(uid)
            st["board"][i] = "❌" if idx_p%2==0 else "⭕"
            w = check_tris(st["board"])
            if w=="DRAW": st["winner"] = "Pareggio!"
            elif w: st["winner"] = f"Vince {uname}!"; add_reward(uid, uname)
            else: st["turn"] = next_player(room, uid)
    elif act=="move_forza4" and not st.get("winner") and st.get("turn")==uid:
        col = d["col"]
        idx_p = [p["uid"] for p in room["players"]].index(uid)
        sym = "🔴" if idx_p%2==0 else "🟡"
        for r in range(5,-1,-1):
            if st["board"][r*7+col] is None:
                st["board"][r*7+col] = sym
                w = check_f4(st["board"])
                if w=="DRAW": st["winner"] = "Pareggio!"
                elif w: st["winner"] = f"Vince {uname}!"; add_reward(uid, uname)
                else: st["turn"] = next_player(room, uid)
                break
    elif act=="move_morra" and not st.get("winner"):
        st["choices"][uid] = d["choice"]
        if len(st["choices"]) >= max(2, len(room["players"])):
            res = [f"{get_name(room,k)}: {v}" for k,v in st["choices"].items()]
            st["winner"] = "Esito"; st["summary"] = " | ".join(res)
    elif act=="move_navale" and not st.get("winner") and st.get("turn")==uid:
        idx = d["index"]
        if idx not in st["hits"]:
            st["hits"].append(idx)
            if idx in st["ships"]:
                st["found"].append(idx)
                if len(st["found"])==6: st["winner"] = f"Vince {uname}!"; add_reward(uid, uname)
            else: st["turn"] = next_player(room, uid)
    elif act=="move_ocho" and not st.get("winner") and st.get("turn")==uid:
        if uid not in st["hands"]: st["hands"][uid] = [draw_card() for _ in range(5)]
        if d.get("draw"):
            st["hands"][uid].append(draw_card()); st["turn"] = next_player(room, uid)
        else:
            ci = d["cardIndex"]; hd = st["hands"][uid]
            if 0<=ci<len(hd) and (hd[ci]==st["top"] or hd[ci][1:]==st["top"][1:]):
                st["top"] = hd.pop(ci)
                if not hd: st["winner"] = f"Vince {uname}!"; add_reward(uid, uname)
                else: st["turn"] = next_player(room, uid)
    elif act=="move_parole" and not st.get("winner") and st.get("turn")==uid:
        lt = d["letter"]
        if lt not in st["guessed"]:
            st["guessed"].append(lt)
            if lt not in st["word"]:
                st["errors"] += 1
                if st["errors"]>=6: st["winner"] = f"Perso! Era {st['word']}"
                else: st["turn"] = next_player(room, uid)
            elif all(c in st["guessed"] for c in st["word"]):
                st["winner"] = f"Vince {uname}!"; add_reward(uid, uname)

    st = room["state"]
    ss = dict(st)
    if "turn" in st and st["turn"]: ss["turnName"] = get_name(room, st["turn"])
    if room["game"]=="ocho": ss["myHand"] = st.get("hands",{}).get(uid, [draw_card() for _ in range(5)])
    if room["game"]=="parole": ss["masked"] = " ".join([c if c in st["guessed"] else "_" for c in st["word"]])
    if room["game"]=="morra": ss["count"] = len(st.get("choices",{})); ss["total"] = max(2, len(room["players"]))

    rk = sorted(stats.values(), key=lambda x: x["coins"], reverse=True)
    return JSONResponse({
        "botUsername": BOT_USERNAME, "game": room["game"], "state": ss,
        "players": [p["name"] for p in room["players"]], "chat": room["chat"],
        "myCoins": stats[uid]["coins"], "rank": rk
    })

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    rid = context.args[0] if context.args else str(update.effective_chat.id)
    kb = [[InlineKeyboardButton("🎮 Entra nella Stanza Plato", web_app=WebAppInfo(url=f"{WEB_APP_URL}?room={rid}"))]]
    await update.message.reply_text("🎲 *Plato* è pronto! Entra nella stanza:", parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(kb))

async def inline_invite(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.inline_query.query
    rid = q.replace("room_", "") if q.startswith("room_") else "globale"
    kb = [[InlineKeyboardButton("🎮 Unisciti alla Partita!", url=f"https://t.me{BOT_USERNAME}?start={rid}")]]
    res = [InlineQueryResultArticle(
        id="1", title="🎮 Invita nella tua Stanza Plato",
        description="Tocca qui per inviare l'invito in questa chat!",
        input_message_content=InputTextMessageContent(f"🎲 *Ti ho invitato a giocare su Plato!*\nPremi il pulsante qui sotto per entrare nella mia stanza:"),
        reply_markup=InlineKeyboardMarkup(kb)
    )]
    await update.inline_query.answer(res, cache_time=1)

async def main():
    ptb = Application.builder().token(TOKEN).build()
    ptb.add_handler(CommandHandler("start", start))
    ptb.add_handler(InlineQueryHandler(inline_invite))
    await ptb.initialize(); await ptb.start(); await ptb.updater.start_polling()
    await uvicorn.Server(uvicorn.Config(app, host="0.0.0.0", port=int(os.environ.get("PORT", 3000)))).serve()

if __name__ == "__main__": asyncio.run(main())
