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
rooms, leaderboard = {}, {}
WORDS = ["TELEGRAM", "PLATONE", "ELEFANTE", "CHITARRA", "VULCANO", "ASTRONAVE", "CIOCCOLATO", "LABIRINTO"]
COLORS = ["🔴", "🔵", "🟢", "🟡"]

def get_room(rid):
    if rid not in rooms:
        rooms[rid] = {"game": "menu", "players": {}, "state": {}, "chat": [{"sender": "Plato", "text": "Benvenuto! Scegli uno dei 6 giochi."}]}
    return rooms[rid]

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

def draw_card(): return f"{random.choice(COLORS)}{random.randint(1,9)}"
def add_win(room, w):
    if w in ["P1","P2"] and w in room["players"]:
        n = room["players"][w]["name"]; leaderboard[n] = leaderboard.get(n, 0) + 10

def init_state(g):
    if g=="tris": return {"board":[None]*9,"turn":"P1","winner":None}
    if g=="forza4": return {"board":[None]*42,"turn":"P1","winner":None}
    if g=="morra": return {"choices":{},"winner":None,"summary":None}
    if g=="navale": return {"ships":{"P1":random.sample(range(25),5),"P2":random.sample(range(25),5)},"hits":{"P1":[],"P2":[]},"turn":"P1","winner":None}
    if g=="ocho": return {"top":draw_card(),"hands":{"P1":[draw_card() for _ in range(5)],"P2":[draw_card() for _ in range(5)]},"turn":"P1","winner":None}
    if g=="parole": return {"word":random.choice(WORDS),"guessed":[],"errors":0,"turn":"P1","winner":None}
    return {}
HTML_PAGE = r"""<!DOCTYPE html><html lang="it"><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no">
<title>MiniPlato</title><script src="https://telegram.org"></script>
<style>
*{box-sizing:border-box}
body{font-family:sans-serif;margin:0;background:#12131a;color:#fff;display:flex;flex-direction:column;height:100vh;overflow:hidden}
.hdr{background:#1c1e29;padding:10px 14px;display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid #2a2d3d}
.pill{font-size:.8rem;background:#282b3b;padding:5px 10px;border-radius:20px}
.inv{background:#0088cc;color:#fff;border:none;padding:6px 12px;border-radius:20px;font-weight:bold;font-size:.8rem;cursor:pointer}
.main{flex:1;display:flex;flex-direction:column;padding:10px;overflow:hidden}
.panel{background:#1c1e29;border-radius:16px;padding:10px;margin-bottom:8px;text-align:center}
.grid{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin-top:8px}
.card{background:#262938;padding:10px 4px;border-radius:12px;cursor:pointer;border:1px solid #32364a;font-size:.82rem;font-weight:bold}
.icon{font-size:1.6rem;display:block;margin-bottom:3px}
.b3{display:grid;grid-template-columns:repeat(3,62px);gap:6px;justify-content:center;margin:8px auto}
.c3{width:62px;height:62px;background:#282b3b;border-radius:10px;display:flex;align-items:center;justify-content:center;font-size:1.8rem;font-weight:bold;cursor:pointer}
.b4{display:grid;grid-template-columns:repeat(7,34px);gap:4px;justify-content:center;margin:6px auto}
.c4{width:34px;height:34px;background:#282b3b;border-radius:50%;display:flex;align-items:center;justify-content:center;font-size:1.2rem;cursor:pointer}
.b5{display:grid;grid-template-columns:repeat(5,42px);gap:4px;justify-content:center;margin:6px auto}
.c5{width:42px;height:42px;background:#282b3b;border-radius:8px;display:flex;align-items:center;justify-content:center;font-size:1.2rem;cursor:pointer}
.mb{display:flex;justify-content:center;gap:12px;margin-top:8px}.mbtn{font-size:2rem;padding:8px 14px;border-radius:12px;background:#282b3b;border:none;cursor:pointer}
.hand{display:flex;flex-wrap:wrap;justify-content:center;gap:6px;margin-top:8px}.uno{background:#282b3b;border:2px solid #444860;border-radius:10px;padding:8px 10px;font-size:1.1rem;font-weight:bold;cursor:pointer}
.kb{display:flex;flex-wrap:wrap;justify-content:center;gap:4px;margin-top:8px}.key{background:#282b3b;color:#fff;border:none;border-radius:6px;padding:6px 8px;font-size:.85rem;font-weight:bold;cursor:pointer}.key:disabled{opacity:.3}
.chat{flex:1;background:#1c1e29;border-radius:16px;padding:10px 12px;overflow-y:auto;margin-bottom:8px;font-size:.88rem}.msg{margin-bottom:5px}.snd{color:#58a6ff;font-weight:bold}
.cin{display:flex;gap:8px;margin-bottom:4px}input{flex:1;padding:9px 14px;border-radius:20px;border:none;background:#282b3b;color:#fff;outline:none}
.sbtn{background:#5865f2;color:#fff;border:none;padding:0 16px;border-radius:20px;font-weight:bold;cursor:pointer}.nav{display:flex;background:#1c1e29;border-top:1px solid #2a2d3d;height:48px}
.ni{flex:1;display:flex;align-items:center;justify-content:center;font-size:.8rem;color:#8e9297;cursor:pointer}.ni.act{color:#58a6ff;font-weight:bold}
.rk{display:flex;justify-content:space-between;padding:8px 12px;background:#282b3b;border-radius:10px;margin-bottom:6px}.bm{background:#36394c;color:#fff;border:none;padding:4px 9px;border-radius:8px;font-size:.78rem;margin-left:5px;cursor:pointer}
</style></head><body>
<div class="hdr"><div class="pill" id="pi">Pronto</div><button class="inv" onclick="inv()">➕ Sfida Amico</button></div>
<div class="main" id="tp"><div class="panel" id="ga"></div><div class="chat" id="ch"></div><div class="cin"><input id="ms" placeholder="Scrivi nella stanza..." onkeypress="if(event.key==='Enter')sm()"><button class="sbtn" onclick="sm()">Invia</button></div></div>
<div class="main" id="tr" style="display:none;overflow-y:auto"><h3 style="margin-top:4px">🏆 Classifica</h3><div id="rl">Nessun punto.</div></div>
<div class="nav"><div class="ni act" id="np" onclick="st('play')">🎮 Giochi (6)</div><div class="ni" id="nr" onclick="st('rank')">🏆 Classifica</div></div>
<script>
var tg=window.Telegram&&window.Telegram.WebApp;
var u=(tg&&tg.initDataUnsafe&&tg.initDataUnsafe.user)?tg.initDataUnsafe.user:{id:Math.floor(Math.random()*99999),first_name:"Giocatore"};
var rm=new URLSearchParams(location.search).get("room")||"globale",role="P1",bot="aggbotto_bot",lc=0;
if(tg){tg.ready();tg.expand();}
function inv(){
  var l="https://t.me"+bot+"?start="+encodeURIComponent(rm);
  var sh="https://t.meshare/url?url="+encodeURIComponent(l)+"&text="+encodeURIComponent("Ti sfido su MiniPlato!");
  if(tg&&tg.openTelegramLink){tg.openTelegramLink(sh);}else{window.open(sh,"_blank");}
}
function act(p){send(p);}
function rg(g,s){
  var a=document.getElementById("ga"),mb='<button class="bm" onclick="act({type:\'select_game\',game:\'menu\'})">🏠</button>';
  if(g==="menu"){
    a.innerHTML='<div><b>Scegli un gioco ('+role+')</b></div><div class="grid">'
    +'<div class="card" onclick="act({type:\'select_game\',game:\'tris\'})"><span class="icon">❌⭕</span>Tris</div>'
    +'<div class="card" onclick="act({type:\'select_game\',game:\'forza4\'})"><span class="icon">🔴🟡</span>Forza 4</div>'
    +'<div class="card" onclick="act({type:\'select_game\',game:\'morra\'})"><span class="icon">✌️✊</span>Morra</div>'
    +'<div class="card" onclick="act({type:\'select_game\',game:\'navale\'})"><span class="icon">🚢💥</span>Navale</div>'
    +'<div class="card" onclick="act({type:\'select_game\',game:\'ocho\'})"><span class="icon">🃏🎨</span>Ocho</div>'
    +'<div class="card" onclick="act({type:\'select_game\',game:\'parole\'})"><span class="icon">🔤😵</span>Parole</div></div>';
  }
  else if(g==="tris"){
    var h='<div><b>'+(s.winner?"🏆 "+s.winner:"Turno: "+s.turn)+'</b><button class="bm" onclick="act({type:\'select_game\',game:\'tris\'})">🔄</button>'+mb+'</div><div class="b3">';
    (s.board||[]).forEach(function(c,i){h+='<div class="c3" onclick="act({type:\'move_tris\',index:'+i+'})">'+(c||"")+'</div>';});
    a.innerHTML=h+'</div>';
  } else if(g==="forza4"){
    var h='<div><b>'+(s.winner?"🏆 "+s.winner:"Turno: "+s.turn)+'</b><button class="bm" onclick="act({type:\'select_game\',game:\'forza4\'})">🔄</button>'+mb+'</div><div class="b4">';
    (s.board||[]).forEach(function(c,i){h+='<div class="c4" onclick="act({type:\'move_forza4\',col:'+(i%7)+'})">'+(c||"")+'</div>';});
    a.innerHTML=h+'</div>';
  } else if(g==="morra"){
    var stt=s.winner?"🏆 "+s.winner+" ("+s.summary+")":"Scelte: "+Object.keys(s.choices||{}).length+"/2";
    a.innerHTML='<div><b>'+stt+'</b><button class="bm" onclick="act({type:\'select_game\',game:\'morra\'})">🔄</button>'+mb+'</div>'
    +'<div class="mb"><button class="mbtn" onclick="act({type:\'move_morra\',choice:\'✊\'})">✊</button>'
    +'<button class="mbtn" onclick="act({type:\'move_morra\',choice:\'✋\'})">✋</button>'
    +'<button class="mbtn" onclick="act({type:\'move_morra\',choice:\'✌️\'})">✌️</button></div>';
  } else if(g==="navale"){
    var h='<div><b>'+(s.winner?"🏆 "+s.winner:"Turno: "+s.turn+" ("+(s.enemyShipsHit?s.enemyShipsHit.length:0)+"/5)")+'</b><button class="bm" onclick="act({type:\'select_game\',game:\'navale\'})">🔄</button>'+mb+'</div><div class="b5">';
    for(var i=0;i<25;i++){var ic="";if(s.myHits&&s.myHits.indexOf(i)!==-1)ic=(s.enemyShipsHit&&s.enemyShipsHit.indexOf(i)!==-1)?"💥":"🌊";h+='<div class="c5" onclick="act({type:\'move_navale\',index:'+i+'})">'+ic+'</div>';}
    a.innerHTML=h+'</div>';
  } else if(g==="ocho"){
    var h='<div><b>'+(s.winner?"🏆 "+s.winner:"Turno: "+s.turn+" | Avv: "+(s.enemyCount||0))+'</b><button class="bm" onclick="act({type:\'select_game\',game:\'ocho\'})">🔄</button>'+mb+'</div>';
    h+='<div style="margin:8px 0;font-size:1.4rem">Tavolo: <b>'+(s.top||"")+'</b></div><div class="hand">';
    (s.myHand||[]).forEach(function(c,x){h+='<div class="uno" onclick="act({type:\'move_ocho\',cardIndex:'+x+'})">'+c+'</div>';});
    a.innerHTML=h+'<div class="uno" style="background:#3a3f58" onclick="act({type:\'move_ocho\',draw:true})">+ Pesca</div></div>';
  } else if(g==="parole"){
    var h='<div><b>'+(s.winner?"🏆 "+s.winner:"Turno: "+s.turn+" | Errori: "+s.errors+"/6")+'</b><button class="bm" onclick="act({type:\'select_game\',game:\'parole\'})">🔄</button>'+mb+'</div>';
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
      var d=JSON.parse(x.responseText);role=d.role;if(d.botUsername)bot=d.botUsername;
      document.getElementById("pi").innerText="P1: "+(d.players.P1||"Libero")+" vs P2: "+(d.players.P2||"Libero");
      rg(d.game,d.state);
      if(d.chat.length!==lc){lc=d.chat.length;var c=document.getElementById("ch");c.innerHTML=d.chat.map(function(m){return'<div class="msg"><span class="snd">'+m.sender+':</span> '+m.text+'</div>';}).join("");c.scrollTop=c.scrollHeight;}
      var e=Object.entries(d.leaderboard||{}).sort(function(a,b){return b-a;});
      if(e.length)document.getElementById("rl").innerHTML=e.map(function(k,i){return'<div class="rk"><span>#'+(i+1)+' '+k+'</span><strong>'+k+' pt</strong></div>';}).join("");
    }
  };
  x.send(JSON.stringify(Object.assign({uid:u.id,name:u.first_name},p)));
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
    role = "Spettatore"
    if room["players"].get("P1",{}).get("uid")==uid: role="P1"
    elif room["players"].get("P2",{}).get("uid")==uid: role="P2"
    elif "P1" not in room["players"]:
        room["players"]["P1"]={"uid":uid,"name":uname}; role="P1"
        room["chat"].append({"sender":"Plato","text":f"👋 {uname} è entrato (P1)."})
    elif "P2" not in room["players"]:
        room["players"]["P2"]={"uid":uid,"name":uname}; role="P2"
        room["chat"].append({"sender":"Plato","text":f"👋 {uname} è entrato (P2)."})

    if act=="chat" and d.get("text"): room["chat"].append({"sender":uname,"text":d["text"]}); room["chat"]=room["chat"][-40:]
    elif act=="select_game": room["game"]=d["game"]; room["state"]=init_state(d["game"])
    elif act=="move_tris":
        st=room["state"]; i=d["index"]
        if not st["winner"] and st["turn"]==role and st["board"][i] is None:
            st["board"][i]="X" if role=="P1" else "O"; st["winner"]=check_tris(st["board"])
            if st["winner"]: add_win(room,st["winner"])
            else: st["turn"]="P2" if role=="P1" else "P1"
    elif act=="move_forza4":
        st=room["state"]; col=d["col"]
        if not st["winner"] and st["turn"]==role:
            for r in range(5,-1,-1):
                if st["board"][r*7+col] is None:
                    st["board"][r*7+col]="🔴" if role=="P1" else "🟡"; st["winner"]=check_f4(st["board"])
                    if st["winner"]: add_win(room,st["winner"])
                    else: st["turn"]="P2" if role=="P1" else "P1"
                    break
    elif act=="move_morra":
        st=room["state"]
        if not st["winner"] and role in ["P1","P2"] and role not in st["choices"]:
            st["choices"][role]=d["choice"]
            if "P1" in st["choices"] and "P2" in st["choices"]:
                c1,c2=st["choices"]["P1"],st["choices"]["P2"]
                st["winner"]="Pareggio" if c1==c2 else ("P1" if (c1=="✊"and c2=="✌️")or(c1=="✋"and c2=="✊")or(c1=="✌️"and c2=="✋") else "P2")
                st["summary"]=f"P1 {c1} vs {c2} P2"; add_win(room,st["winner"])
    elif act=="move_navale":
        st=room["state"]; idx=d["index"]; en="P2" if role=="P1" else "P1"
        if not st["winner"] and st["turn"]==role and idx not in st["hits"][role]:
            st["hits"][role].append(idx)
            if sum(1 for s in st["ships"][en] if s in st["hits"][role])==5: st["winner"]=role; add_win(room,role)
            elif idx not in st["ships"][en]: st["turn"]=en
    elif act=="move_ocho":
        st=room["state"]
        if not st["winner"] and st["turn"]==role:
            if d.get("draw"): st["hands"][role].append(draw_card()); st["turn"]="P2" if role=="P1" else "P1"
            else:
                ci=d["cardIndex"]; hd=st["hands"][role]
                if 0<=ci<len(hd) and (hd[ci]==st["top"] or hd[ci][1:]==st["top"][1:]):
                    st["top"]=hd.pop(ci)
                    if not hd: st["winner"]=role; add_win(room,role)
                    else: st["turn"]="P2" if role=="P1" else "P1"
    elif act=="move_parole":
        st=room["state"]; lt=d["letter"]
        if not st["winner"] and st["turn"]==role and lt not in st["guessed"]:
            st["guessed"].append(lt)
            if lt not in st["word"]:
                st["errors"]+=1
                if st["errors"]>=6: st["winner"]="Perso ("+st["word"]+")"
                else: st["turn"]="P2" if role=="P1" else "P1"
            elif all(c in st["guessed"] for c in st["word"]): st["winner"]=role; add_win(room,role)

    ss=dict(room["state"])
    if room["game"]=="navale":
        ar=role if role in ["P1","P2"] else "P1"; en="P2" if ar=="P1" else "P1"
        ss={"myHits":room["state"]["hits"][ar],"enemyShipsHit":[s for s in room["state"]["ships"][en] if s in room["state"]["hits"][ar]],"turn":room["state"]["turn"],"winner":room["state"]["winner"]}
    elif room["game"]=="ocho":
        ar=role if role in ["P1","P2"] else "P1"; en="P2" if ar=="P1" else "P1"
        ss={"top":room["state"]["top"],"myHand":room["state"]["hands"][ar],"enemyCount":len(room["state"]["hands"][en]),"turn":room["state"]["turn"],"winner":room["state"]["winner"]}
    elif room["game"]=="parole":
        ss={"masked":" ".join([c if c in room["state"]["guessed"] else "_" for c in room["state"]["word"]]),"guessed":room["state"]["guessed"],"errors":room["state"]["errors"],"turn":room["state"]["turn"],"winner":room["state"]["winner"]}

    return JSONResponse({"role":role,"botUsername":BOT_USERNAME.replace("@",""),"game":room["game"],"state":ss,"players":{k:v["name"] for k,v in room["players"].items()},"chat":room["chat"],"leaderboard":leaderboard})

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    rid = context.args if context.args else str(update.effective_chat.id)
    kb = [[InlineKeyboardButton("🎮 Entra nella Stanza Plato", web_app=WebAppInfo(url=f"{WEB_APP_URL}?room={rid}"))]]
    await update.message.reply_text("🎲 *MiniPlato* pronto! Entra per giocare e chattare:", parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(kb))

async def main():
    ptb = Application.builder().token(TOKEN).build()
    ptb.add_handler(CommandHandler("start", start))
    await ptb.initialize(); await ptb.start(); await ptb.updater.start_polling()
    await uvicorn.Server(uvicorn.Config(app, host="0.0.0.0", port=int(os.environ.get("PORT", 3000)))).serve()

if __name__ == "__main__": asyncio.run(main())
