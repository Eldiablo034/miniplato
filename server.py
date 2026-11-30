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
rooms, stats = {}, {}
WORDS = ["TELEGRAM", "PLATONE", "ELEFANTE", "CHITARRA", "VULCANO", "ASTRONAVE", "CIOCCOLATO", "LABIRINTO"]
OCHO_COLS = ["R", "B", "G", "Y"]
OCHO_VALS = ["1","2","3","4","5","6","7","8","9","+2","🚫"]
SUITS = ["♠", "♥", "♦", "♣"]
RANKS = ["A","2","3","4","5","6","7","8","9","10","J","Q","K"]

def get_room(rid):
    if rid not in rooms:
        rooms[rid] = {"game": "menu", "players": [], "state": {}, "chat": [{"sender": "Plato", "text": "Benvenuti! Scegliete un gioco di carte o da tavolo."}]}
    return rooms[rid]

def next_player(room, current_uid, skip=False):
    uids = [p["uid"] for p in room["players"]]
    if not uids: return None
    if current_uid not in uids: return uids
    step = 2 if (skip and len(uids) > 2) else 1
    return uids[(uids.index(current_uid) + step) % len(uids)]

def get_name(room, uid):
    for p in room["players"]:
        if p["uid"] == uid: return p["name"]
    return "Giocatore"

def add_reward(uid, name, coins=50):
    if uid not in stats: stats[uid] = {"name": name, "coins": 100, "wins": 0}
    stats[uid]["coins"] += coins; stats[uid]["wins"] += 1

def draw_ocho():
    if random.random() < 0.12: return {"c": "W", "v": "🌈"}
    return {"c": random.choice(OCHO_COLS), "v": random.choice(OCHO_VALS)}

def draw_bj():
    return {"s": random.choice(SUITS), "r": random.choice(RANKS)}

def bj_score(hand):
    tot, aces = 0, 0
    for c in hand:
        if c["r"] in ["J","Q","K"]: tot += 10
        elif c["r"] == "A": tot += 11; aces += 1
        else: tot += int(c["r"])
    while tot > 21 and aces > 0:
        tot -= 10; aces -= 1
    return tot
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

def init_state(g, room):
    plist = room["players"]
    f_uid = plist["uid"] if plist else None
    if g=="ocho":
        top = {"c": random.choice(OCHO_COLS), "v": str(random.randint(1,9))}
        hands = {p["uid"]: [draw_ocho() for _ in range(5)] for p in plist}
        return {"top": top, "hands": hands, "turn": f_uid, "winner": None}
    if g=="bj":
        hands = {p["uid"]: [draw_bj(), draw_bj()] for p in plist}
        return {"hands": hands, "done": [], "winner": None}
    if g=="tris": return {"board":[None]*9, "turn":f_uid, "winner":None}
    if g=="forza4": return {"board":[None]*42, "turn":f_uid, "winner":None}
    if g=="navale": return {"ships":random.sample(range(25),6), "hits":[], "found":[], "turn":f_uid, "winner":None}
    if g=="parole": return {"word":random.choice(WORDS), "guessed":[], "errors":0, "turn":f_uid, "winner":None}
    return {}
HTML_PAGE = r"""<!DOCTYPE html><html lang="it"><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no">
<title>Plato</title><script src="https://telegram.org"></script>
<style>
*{box-sizing:border-box;user-select:none}
body{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;margin:0;background:#0d0e15;color:#fff;display:flex;flex-direction:column;height:100vh;overflow:hidden}
.hdr{background:#171923;padding:10px 14px;display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid #252838}
.coins{background:#232636;padding:5px 12px;border-radius:20px;font-size:.82rem;font-weight:800;color:#ffd166}
.inv{background:linear-gradient(135deg,#0088cc,#00a8ff);color:#fff;border:none;padding:7px 14px;border-radius:20px;font-weight:700;font-size:.8rem;cursor:pointer;box-shadow:0 3px 10px rgba(0,136,204,.4)}
.plist{display:flex;gap:8px;padding:7px 12px;background:#13151e;overflow-x:auto;border-bottom:1px solid #202330}
.pchip{background:#1f2230;padding:4px 10px 4px 5px;border-radius:20px;font-size:.76rem;white-space:nowrap;display:flex;align-items:center;gap:6px;border:1px solid #2d3145}
.av{width:20px;height:20px;border-radius:50%;background:#5865f2;display:flex;align-items:center;justify-content:center;font-weight:bold;font-size:.7rem}
.main{flex:1;display:flex;flex-direction:column;padding:10px;overflow:hidden}
.panel{background:#171923;border-radius:18px;padding:12px;margin-bottom:8px;text-align:center;border:1px solid #252838}
.grid{display:grid;grid-template-columns:repeat(3,1fr);gap:9px;margin-top:8px}
.card{background:linear-gradient(160deg,#232636,#1a1c28);padding:12px 4px;border-radius:14px;cursor:pointer;border:1px solid #31354a;font-size:.8rem;font-weight:700}
.icon{font-size:1.7rem;display:block;margin-bottom:4px}
.hand{display:flex;flex-wrap:wrap;justify-content:center;gap:7px;margin-top:8px}
.oc{width:50px;height:74px;border-radius:9px;border:2.5px solid #fff;position:relative;display:flex;align-items:center;justify-content:center;font-weight:900;cursor:pointer;box-shadow:0 4px 8px rgba(0,0,0,.5);transition:transform .1s}
.oc:active{transform:translateY(-6px)}
.oc-R{background:#e63946}.oc-B{background:#1d70b8}.oc-G{background:#2a9d8f}.oc-Y{background:#f4a261;color:#111}.oc-W{background:linear-gradient(135deg,#e63946,#f4a261,#2a9d8f,#1d70b8)}
.oval{width:38px;height:52px;background:rgba(255,255,255,.92);border-radius:50%;transform:rotate(22deg);display:flex;align-items:center;justify-content:center;font-size:1.15rem;color:#111;font-weight:900}
.tl{position:absolute;top:2px;left:4px;font-size:.65rem;color:#fff;text-shadow:0 1px 2px #000}
.br{position:absolute;bottom:2px;right:4px;font-size:.65rem;color:#fff;text-shadow:0 1px 2px #000}
.pc{width:48px;height:70px;background:#fff;border-radius:8px;border:1px solid #ccc;position:relative;display:flex;align-items:center;justify-content:center;font-size:1.4rem;font-weight:bold;box-shadow:0 3px 7px rgba(0,0,0,.4)}
.red{color:#d90429}.blk{color:#111}
.ptl{position:absolute;top:3px;left:5px;font-size:.75rem;line-height:1}
.b3{display:grid;grid-template-columns:repeat(3,62px);gap:6px;justify-content:center;margin:8px auto}
.c3{width:62px;height:62px;background:#232636;border-radius:12px;display:flex;align-items:center;justify-content:center;font-size:1.8rem;font-weight:bold;cursor:pointer}
.b4{display:grid;grid-template-columns:repeat(7,34px);gap:4px;justify-content:center;margin:6px auto}
.c4{width:34px;height:34px;background:#232636;border-radius:50%;display:flex;align-items:center;justify-content:center;font-size:1.2rem;cursor:pointer}
.b5{display:grid;grid-template-columns:repeat(5,40px);gap:4px;justify-content:center;margin:6px auto}
.c5{width:40px;height:40px;background:#232636;border-radius:8px;display:flex;align-items:center;justify-content:center;font-size:1.2rem;cursor:pointer}
.kb{display:flex;flex-wrap:wrap;justify-content:center;gap:4px;margin-top:8px}.key{background:#232636;color:#fff;border:none;border-radius:7px;padding:6px 8px;font-size:.82rem;font-weight:bold;cursor:pointer}.key:disabled{opacity:.25}
.chat{flex:1;background:#171923;border-radius:18px;padding:10px 12px;overflow-y:auto;margin-bottom:8px;font-size:.88rem;border:1px solid #252838}
.msg{margin-bottom:6px;line-height:1.3}.snd{color:#4cc9f0;font-weight:bold}
.cin{display:flex;gap:8px;margin-bottom:2px}input{flex:1;padding:10px 14px;border-radius:22px;border:none;background:#232636;color:#fff;outline:none}
.sbtn{background:#5865f2;color:#fff;border:none;padding:0 16px;border-radius:22px;font-weight:bold;cursor:pointer}
.nav{display:flex;background:#171923;border-top:1px solid #252838;height:52px}
.ni{flex:1;display:flex;flex-direction:column;align-items:center;justify-content:center;font-size:.78rem;color:#8e9297;cursor:pointer}.ni.act{color:#4cc9f0;font-weight:bold}
.rk{display:flex;justify-content:space-between;padding:10px 14px;background:#171923;border-radius:12px;margin-bottom:7px;border:1px solid #252838}
.bm{background:#2e3247;color:#fff;border:none;padding:5px 10px;border-radius:9px;font-size:.78rem;margin-left:5px;cursor:pointer}
</style></head><body>
<div class="hdr"><div class="coins" id="cn">🪙 100</div><button class="inv" onclick="inv()">➕ Invita Amici</button></div>
<div class="plist" id="pl"></div>
<div class="main" id="tp"><div class="panel" id="ga"></div><div class="chat" id="ch"></div><div class="cin"><input id="ms" placeholder="Scrivi nella stanza..." onkeypress="if(event.key==='Enter')sm()"><button class="sbtn" onclick="sm()">Invia</button></div></div>
<div class="main" id="tr" style="display:none;overflow-y:auto"><h3 style="margin-top:4px">🏆 Classifica</h3><div id="rl">Nessuna vittoria.</div></div>
<div class="nav"><div class="ni act" id="np" onclick="st('play')">🎮 Tavolo & Chat</div><div class="ni" id="nr" onclick="st('rank')">🏆 Classifica</div></div>
<script>
var tg=window.Telegram&&window.Telegram.WebApp;
var u=(tg&&tg.initDataUnsafe&&tg.initDataUnsafe.user)?tg.initDataUnsafe.user:{id:Math.floor(Math.random()*99999),first_name:"Giocatore"};
var rm=new URLSearchParams(location.search).get("room")||"globale",bot="aggbotto_bot",lc=0;
if(tg){tg.ready();tg.expand();}
function inv(){
  var l="https://t.me"+bot+"?start="+encodeURIComponent(rm);
  if(navigator.clipboard)navigator.clipboard.writeText(l);
  if(tg&&tg.switchInlineQuery){tg.switchInlineQuery("room_"+rm,["users","groups","channels"]);}
  else if(tg&&tg.openTelegramLink){tg.openTelegramLink("https://t.meshare/url?url="+encodeURIComponent(l));}
}
function act(p){send(p);}
function drawOchoHTML(c, extraAttr){
  return '<div class="oc oc-'+c.c+'" '+extraAttr+'><span class="tl">'+c.v+'</span><div class="oval">'+c.v+'</div><span class="br">'+c.v+'</span></div>';
}
function drawPokerHTML(c){
  var cls=(c.s==="♥"||c.s==="♦")?"red":"blk";
  return '<div class="pc '+cls+'"><span class="ptl">'+c.r+'<br>'+c.s+'</span>'+c.s+'</div>';
}
function rg(g,s){
  var a=document.getElementById("ga"),mb='<button class="bm" onclick="act({type:\'select_game\',game:\'menu\'})">🏠</button>';
  if(g==="menu"){
    a.innerHTML='<div><b>Scegli un gioco Plato</b></div><div class="grid">'
    +'<div class="card" onclick="act({type:\'select_game\',game:\'ocho\'})"><span class="icon">🃏🎨</span>Ocho</div>'
    +'<div class="card" onclick="act({type:\'select_game\',game:\'bj\'})"><span class="icon">♠️♥️</span>Blackjack 21</div>'
    +'<div class="card" onclick="act({type:\'select_game\',game:\'navale\'})"><span class="icon">🚢💥</span>Navale</div>'
    +'<div class="card" onclick="act({type:\'select_game\',game:\'forza4\'})"><span class="icon">🔴🟡</span>Forza 4</div>'
    +'<div class="card" onclick="act({type:\'select_game\',game:\'tris\'})"><span class="icon">❌⭕</span>Tris</div>'
    +'<div class="card" onclick="act({type:\'select_game\',game:\'parole\'})"><span class="icon">🔤😵</span>Parole</div></div>';
  } else if(g==="ocho"){
    var h='<div><b>'+(s.winner?"🏆 "+s.winner:"Turno: "+s.turnName)+'</b><button class="bm" onclick="act({type:\'select_game\',game:\'ocho\'})">🔄</button>'+mb+'</div>';
    h+='<div style="display:flex;justify-content:center;align-items:center;gap:14px;margin-top:8px">'+(s.top?drawOchoHTML(s.top,""):"")+'<div class="oc" style="background:#252838" onclick="act({type:\'move_ocho\',draw:true})"><div class="oval" style="font-size:.8rem">PESCA</div></div></div><div class="hand">';
    (s.myHand||[]).forEach(function(c,x){h+=drawOchoHTML(c,'onclick="act({type:\'move_ocho\',cardIndex:'+x+'})"');});
    a.innerHTML=h+'</div>';
  } else if(g==="bj"){
    var h='<div><b>'+(s.winner?"🏆 "+s.winner:"Punti: "+s.myScore+"/21")+'</b><button class="bm" onclick="act({type:\'select_game\',game:\'bj\'})">🔄</button>'+mb+'</div><div class="hand">';
    (s.myHand||[]).forEach(function(c){h+=drawPokerHTML(c);});
    h+='</div>';
    if(!s.winner && !s.isDone){
      h+='<div style="margin-top:8px"><button class="bm" style="background:#2a9d8f;padding:7px 14px" onclick="act({type:\'move_bj\',act:\'hit\'})">➕ Carta</button><button class="bm" style="background:#e63946;padding:7px 14px" onclick="act({type:\'move_bj\',act:\'stand\'})">✋ Stai</button></div>';
    }
    a.innerHTML=h;
  } else if(g==="tris"){
    var h='<div><b>'+(s.winner?"🏆 "+s.winner:"Turno: "+s.turnName)+'</b><button class="bm" onclick="act({type:\'select_game\',game:\'tris\'})">🔄</button>'+mb+'</div><div class="b3">';
    (s.board||[]).forEach(function(c,i){h+='<div class="c3" onclick="act({type:\'move_tris\',index:'+i+'})">'+(c||"")+'</div>';});
    a.innerHTML=h+'</div>';
  } else if(g==="forza4"){
    var h='<div><b>'+(s.winner?"🏆 "+s.winner:"Turno: "+s.turnName)+'</b><button class="bm" onclick="act({type:\'select_game\',game:\'forza4\'})">🔄</button>'+mb+'</div><div class="b4">';
    (s.board||[]).forEach(function(c,i){h+='<div class="c4" onclick="act({type:\'move_forza4\',col:'+(i%7)+'})">'+(c||"")+'</div>';});
    a.innerHTML=h+'</div>';
  } else if(g==="navale"){
    var h='<div><b>'+(s.winner?"🏆 "+s.winner:"Turno: "+s.turnName+" ("+(s.found?s.found.length:0)+"/6)")+'</b><button class="bm" onclick="act({type:\'select_game\',game:\'navale\'})">🔄</button>'+mb+'</div><div class="b5">';
    for(var i=0;i<25;i++){var ic="";if(s.hits&&s.hits.indexOf(i)!==-1)ic=(s.found&&s.found.indexOf(i)!==-1)?"💥":"🌊";h+='<div class="c5" onclick="act({type:\'move_navale\',index:'+i+'})">'+ic+'</div>';}
    a.innerHTML=h+'</div>';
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
      document.getElementById("pl").innerHTML=d.players.map(function(n){return'<div class="pchip"><span class="av">'+n[0].toUpperCase()+'</span>'+n+'</div>';}).join("");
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
        room["chat"].append({"sender": "Plato", "text": f"👋 {uname} è entrato al tavolo!"})

    st = room["state"]
    if act=="chat" and d.get("text"):
        room["chat"].append({"sender": uname, "text": d["text"]}); room["chat"] = room["chat"][-40:]
    elif act=="select_game":
        room["game"] = d["game"]; room["state"] = init_state(d["game"], room)
    elif act=="move_ocho" and not st.get("winner") and st.get("turn")==uid:
        if uid not in st["hands"]: st["hands"][uid] = [draw_ocho() for _ in range(5)]
        if d.get("draw"):
            st["hands"][uid].append(draw_ocho()); st["turn"] = next_player(room, uid)
        else:
            ci = d["cardIndex"]; hd = st["hands"][uid]
            if 0<=ci<len(hd):
                c = hd[ci]; top = st["top"]
                if c["c"]=="W" or top["c"]=="W" or c["c"]==top["c"] or c["v"]==top["v"]:
                    st["top"] = hd.pop(ci)
                    if not hd: st["winner"] = f"Vince {uname}!"; add_reward(uid, uname)
                    else:
                        nxt = next_player(room, uid, skip=(c["v"]=="🚫"))
                        if c["v"]=="+2" and nxt in st["hands"]:
                            st["hands"][nxt].extend([draw_ocho(), draw_ocho()])
                        st["turn"] = nxt
    elif act=="move_bj" and not st.get("winner"):
        if uid not in st["hands"]: st["hands"][uid] = [draw_bj(), draw_bj()]
        if uid not in st["done"]:
            if d.get("act")=="hit":
                st["hands"][uid].append(draw_bj())
                if bj_score(st["hands"][uid]) > 21: st["done"].append(uid)
            elif d.get("act")=="stand":
                st["done"].append(uid)
        if len(st["done"]) >= len(room["players"]):
            best_u, best_s = None, -1
            for p in room["players"]:
                sc = bj_score(st["hands"].get(p["uid"], []))
                if sc <= 21 and sc > best_s: best_s = sc; best_u = p
            if best_u: st["winner"] = f"Vince {best_u['name']} ({best_s} pt)!"; add_reward(best_u["uid"], best_u["name"])
            else: st["winner"] = "Tutti sballati!"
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
        col = d["col"]; idx_p = [p["uid"] for p in room["players"]].index(uid)
        sym = "🔴" if idx_p%2==0 else "🟡"
        for r in range(5,-1,-1):
            if st["board"][r*7+col] is None:
                st["board"][r*7+col] = sym
                w = check_f4(st["board"])
                if w=="DRAW": st["winner"] = "Pareggio!"
                elif w: st["winner"] = f"Vince {uname}!"; add_reward(uid, uname)
                else: st["turn"] = next_player(room, uid)
                break
    elif act=="move_navale" and not st.get("winner") and st.get("turn")==uid:
        idx = d["index"]
        if idx not in st["hits"]:
            st["hits"].append(idx)
            if idx in st["ships"]:
                st["found"].append(idx)
                if len(st["found"])==6: st["winner"] = f"Vince {uname}!"; add_reward(uid, uname)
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
    if room["game"]=="ocho": ss["myHand"] = st.get("hands",{}).get(uid, [draw_ocho() for _ in range(5)])
    if room["game"]=="bj":
        hnd = st.get("hands",{}).get(uid, [draw_bj(), draw_bj()])
        ss["myHand"] = hnd; ss["myScore"] = bj_score(hnd); ss["isDone"] = uid in st.get("done",[])
    if room["game"]=="parole": ss["masked"] = " ".join([c if c in st["guessed"] else "_" for c in st["word"]])

    rk = sorted(stats.values(), key=lambda x: x["coins"], reverse=True)
    return JSONResponse({
        "botUsername": BOT_USERNAME, "game": room["game"], "state": ss,
        "players": [p["name"] for p in room["players"]], "chat": room["chat"],
        "myCoins": stats[uid]["coins"], "rank": rk
    })

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    rid = context.args if context.args else str(update.effective_chat.id)
    kb = [[InlineKeyboardButton("🎮 Entra al Tavolo Plato", web_app=WebAppInfo(url=f"{WEB_APP_URL}?room={rid}"))]]
    await update.message.reply_text("🎲 *Plato* è pronto! Entra per giocare con le carte:", parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(kb))

async def inline_invite(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.inline_query.query
    rid = q.replace("room_", "") if q.startswith("room_") else "globale"
    kb = [[InlineKeyboardButton("🎮 Unisciti al Tavolo!", url=f"https://t.me{BOT_USERNAME}?start={rid}")]]
    res = [InlineQueryResultArticle(
        id="1", title="🃏 Invita al tuo Tavolo Plato",
        description="Tocca qui per inviare l'invito in chat!",
        input_message_content=InputTextMessageContent("🎲 *Ti ho invitato al mio tavolo su Plato!*\nPremi il pulsante qui sotto per unirti:"),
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
