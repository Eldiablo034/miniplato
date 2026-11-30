import os
import asyncio
from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo
from telegram.ext import Application, CommandHandler, ContextTypes
import uvicorn

TOKEN = "9120331377:AAGhfAbd62OoyDYHhFVckkulSZ67UMzD6dA"
WEB_APP_URL = "https://miniplato.onrender.com"
BOT_USERNAME = "aggbotto_bot"
<!DOCTYPE html>
<html lang="it">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
  <title>MiniPlato</title>
  <script src="https://telegram.org"></script>
  <style>
    * { box-sizing: border-box; }
    body {
      font-family: -apple-system, BlinkMacSystemFont, sans-serif;
      margin: 0; background: #12131a; color: #ffffff;
      display: flex; flex-direction: column; height: 100vh; overflow: hidden;
    }
    .hdr {
      background: #1c1e29; padding: 10px 14px;
      display: flex; justify-content: space-between; align-items: center;
      border-bottom: 1px solid #2a2d3d;
    }
    .pill { font-size: 0.8rem; background: #282b3b; padding: 5px 10px; border-radius: 20px; }
    .inv {
      background: #0088cc; color: #fff; border: none; padding: 6px 12px;
      border-radius: 20px; font-weight: bold; font-size: 0.8rem; cursor: pointer; text-decoration: none;
    }
    .main { flex: 1; display: flex; flex-direction: column; padding: 10px; overflow: hidden; }
    .panel {
      background: #1c1e29; border-radius: 16px; padding: 10px;
      margin-bottom: 8px; text-align: center;
    }
    .grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; margin-top: 8px; }
    .card {
      background: #262938; padding: 10px 4px; border-radius: 12px;
      cursor: pointer; border: 1px solid #32364a; font-size: 0.82rem; font-weight: bold;
    }
    .icon { font-size: 1.6rem; display: block; margin-bottom: 3px; }
    .b3 { display: grid; grid-template-columns: repeat(3, 62px); gap: 6px; justify-content: center; margin: 8px auto; }
    .c3 {
      width: 62px; height: 62px; background: #282b3b; border-radius: 10px;
      display: flex; align-items: center; justify-content: center;
      font-size: 1.8rem; font-weight: bold; cursor: pointer;
    }
    .b4 { display: grid; grid-template-columns: repeat(7, 34px); gap: 4px; justify-content: center; margin: 6px auto; }
    .c4 {
      width: 34px; height: 34px; background: #282b3b; border-radius: 50%;
      display: flex; align-items: center; justify-content: center; font-size: 1.2rem; cursor: pointer;
    }
    .b5 { display: grid; grid-template-columns: repeat(5, 42px); gap: 4px; justify-content: center; margin: 6px auto; }
    .c5 {
      width: 42px; height: 42px; background: #282b3b; border-radius: 8px;
      display: flex; align-items: center; justify-content: center; font-size: 1.2rem; cursor: pointer;
    }
    .mb { display: flex; justify-content: center; gap: 12px; margin-top: 8px; }
    .mbtn { font-size: 2rem; padding: 8px 14px; border-radius: 12px; background: #282b3b; border: none; cursor: pointer; }
    .hand { display: flex; flex-wrap: wrap; justify-content: center; gap: 6px; margin-top: 8px; }
    .uno-card {
      background: #282b3b; border: 2px solid #444860; border-radius: 10px;
      padding: 8px 10px; font-size: 1.1rem; font-weight: bold; cursor: pointer;
    }
    .kb { display: flex; flex-wrap: wrap; justify-content: center; gap: 4px; margin-top: 8px; }
    .key {
      background: #282b3b; color: #fff; border: none; border-radius: 6px;
      padding: 6px 8px; font-size: 0.85rem; font-weight: bold; cursor: pointer;
    }
    .key:disabled { opacity: 0.3; }
    .chat {
      flex: 1; background: #1c1e29; border-radius: 16px; padding: 10px 12px;
      overflow-y: auto; margin-bottom: 8px; font-size: 0.88rem;
    }
    .msg { margin-bottom: 5px; }
    .snd { color: #58a6ff; font-weight: bold; }
    .cin { display: flex; gap: 8px; margin-bottom: 4px; }
    input {
      flex: 1; padding: 9px 14px; border-radius: 20px; border: none;
      background: #282b3b; color: #fff; outline: none;
    }
    .sbtn {
      background: #5865f2; color: #fff; border: none; padding: 0 16px;
      border-radius: 20px; font-weight: bold; cursor: pointer;
    }
    .nav { display: flex; background: #1c1e29; border-top: 1px solid #2a2d3d; height: 48px; }
    .ni {
      flex: 1; display: flex; align-items: center; justify-content: center;
      font-size: 0.8rem; color: #8e9297; cursor: pointer;
    }
    .ni.act { color: #58a6ff; font-weight: bold; }
    .rk {
      display: flex; justify-content: space-between; padding: 8px 12px;
      background: #282b3b; border-radius: 10px; margin-bottom: 6px;
    }
    .bm {
      background: #36394c; color: #fff; border: none; padding: 4px 9px;
      border-radius: 8px; font-size: 0.78rem; margin-left: 5px; cursor: pointer;
    }
  </style>
</head>
<body>

  <div class="hdr">
    <div class="pill" id="pi">Pronto</div>
    <button class="inv" onclick="inv()">➕ Sfida Amico</button>
  </div>

  <div class="main" id="tp">
    <div class="panel" id="ga"></div>
    <div class="chat" id="ch"></div>
    <div class="cin">
      <input id="ms" placeholder="Scrivi nella stanza..." onkeypress="if(event.key==='Enter') sm()">
      <button class="sbtn" onclick="sm()">Invia</button>
    </div>
  </div>

  <div class="main" id="tr" style="display:none; overflow-y:auto;">
    <h3 style="margin-top:4px;">🏆 Classifica</h3>
    <div id="rl">Nessun punto.</div>
  </div>

  <div class="nav">
    <div class="ni act" id="np" onclick="st('play')">🎮 Giochi (6)</div>
    <div class="ni" id="nr" onclick="st('rank')">🏆 Classifica</div>
  </div>

  <script>
    var tg = window.Telegram && window.Telegram.WebApp;
    var u = (tg && tg.initDataUnsafe && tg.initDataUnsafe.user) ? tg.initDataUnsafe.user : {id: Math.floor(Math.random()*99999), first_name: "Giocatore"};
    var rm = new URLSearchParams(window.location.search).get("room") || "globale";
    var role = "P1", bot = "", lastChat = 0;
    if (tg) { tg.ready(); tg.expand(); }

    function act(payload) { send(payload); }

    function renderGAME(g, s) {
      var a = document.getElementById("ga");
      var mb = '<button class="bm" onclick="act({type:\'select_game\',game:\'menu\'})">🏠</button>';
      if (g === "menu") {
        a.innerHTML = '<div><b>Scegli un gioco (' + role + ')</b></div><div class="grid">' +
          '<div class="card" onclick="act({type:\'select_game\',game:\'tris\'})"><span class="icon">❌⭕</span>Tris</div>' +
          '<div class="card" onclick="act({type:\'select_game\',game:\'forza4\'})"><span class="icon">🔴🟡</span>Forza 4</div>' +
          '<div class="card" onclick="act({type:\'select_game\',game:\'morra\'})"><span class="icon">✌️✊</span>Morra</div>' +
          '<div class="card" onclick="act({type:\'select_game\',game:\'navale\'})"><span class="icon">🚢💥</span>Navale</div>' +
          '<div class="card" onclick="act({type:\'select_game\',game:\'ocho\'})"><span class="icon">🃏🎨</span>Ocho</div>' +
          '<div class="card" onclick="act({type:\'select_game\',game:\'parole\'})"><span class="icon">🔤😵</span>Parole</div></div>';
      } else if (g === "tris") {
        var h = '<div><b>' + (s.winner ? "🏆 " + s.winner : "Turno: " + s.turn) + '</b><button class="bm" onclick="act({type:\'select_game\',game:\'tris\'})">🔄</button>' + mb + '</div><div class="b3">';
        s.board.forEach(function(c, i) { h += '<div class="c3" onclick="act({type:\'move_tris\',index:' + i + '})">' + (c || "") + '</div>'; });
        a.innerHTML = h + '</div>';
      } else if (g === "forza4") {
        var h = '<div><b>' + (s.winner ? "🏆 " + s.winner : "Turno: " + s.turn) + '</b><button class="bm" onclick="act({type:\'select_game\',game:\'forza4\'})">🔄</button>' + mb + '</div><div class="b4">';
        s.board.forEach(function(c, i) { h += '<div class="c4" onclick="act({type:\'move_forza4\',col:' + (i%7) + '})">' + (c || "") + '</div>'; });
        a.innerHTML = h + '</div>';
      } else if (g === "morra") {
        var stt = s.winner ? "🏆 " + s.winner + " (" + s.summary + ")" : "Scelte: " + Object.keys(s.choices).length + "/2";
        a.innerHTML = '<div><b>' + stt + '</b><button class="bm" onclick="act({type:\'select_game\',game:\'morra\'})">🔄</button>' + mb + '</div>' +
          '<div class="mb"><button class="mbtn" onclick="act({type:\'move_morra\',choice:\'✊\'})">✊</button><button class="mbtn" onclick="act({type:\'move_morra\',choice:\'✋\'})">✋</button><button class="mbtn" onclick="act({type:\'move_morra\',choice:\'✌️\'})">✌️</button></div>';
      } else if (g === "navale") {
        var h = '<div><b>' + (s.winner ? "🏆 " + s.winner : "Turno: " + s.turn + " (Affondate: " + (s.enemyShipsHit ? s.enemyShipsHit.length : 0) + "/5)") + '</b><button class="bm" onclick="act({type:\'select_game\',game:\'navale\'})">🔄</button>' + mb + '</div><div class="b5">';
        for (var i = 0; i < 25; i++) {
          var icon = "";
          if (s.myHits && s.myHits.indexOf(i) !== -1) {
            icon = (s.enemyShipsHit && s.enemyShipsHit.indexOf(i) !== -1) ? "💥" : "🌊";
          }
          h += '<div class="c5" onclick="act({type:\'move_navale\',index:' + i + '})">' + icon + '</div>';
        }
        a.innerHTML = h + '</div>';
      } else if (g === "ocho") {
        var h = '<div><b>' + (s.winner ? "🏆 " + s.winner : "Turno: " + s.turn + " | Avversario: " + (s.enemyCount || 0) + " carte") + '</b><button class="bm" onclick="act({type:\'select_game\',game:\'ocho\'})">🔄</button>' + mb + '</div>';
        h += '<div style="margin:8px 0; font-size:1.4rem;">Carta sul tavolo: <strong>' + (s.top || "") + '</strong></div><div class="hand">';
        (s.myHand || []).forEach(function(c, idx) {
          h += '<div class="uno-card" onclick="act({type:\'move_ocho\',cardIndex:' + idx + '})">' + c + '</div>';
        });
        h += '<div class="uno-card" style="background:#3a3f58;" onclick="act({type:\'move_ocho\',draw:true})">+ Pesca</div></div>';
        a.innerHTML = h;
      } else if (g === "parole") {
        var h = '<div><b>' + (s.winner ? "🏆 " + s.winner : "Turno: " + s.turn + " | Errori: " + s.errors + "/6") + '</b><button class="bm" onclick="act({type:\'select_game\',game:\'parole\'})">🔄</button>' + mb + '</div>';
