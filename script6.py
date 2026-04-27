"""
SAY THE WORD! - On The Beat Challenge
Run this file in PyCharm. Then open http://localhost:5000 in your browser.

Install dependencies first:
    pip install flask

The game uses the Web Speech API (built into Chrome/Edge) for voice recognition.
For best results, use Google Chrome.
"""

from flask import Flask, render_template_string, request, jsonify
import json, os

app = Flask(__name__)

# ---------- persistent leaderboard ----------
SCORES_FILE = "scores.json"

def load_scores():
    if os.path.exists(SCORES_FILE):
        with open(SCORES_FILE) as f:
            return json.load(f)
    return []

def save_scores(scores):
    with open(SCORES_FILE, "w") as f:
        json.dump(scores, f)

# ---------- word pairs per level ----------
WORD_PAIRS = {
    "easy": [
        ("Cat", "Hat"), ("Dog", "Log"), ("Sun", "Run"), ("Bee", "Tree"),
        ("Fish", "Dish"), ("Cake", "Lake"), ("Ball", "Wall"), ("Ring", "King"),
        ("Frog", "Blog"), ("Rain", "Train"),
    ],
    "medium": [
        ("Flower", "Tower"), ("Slide", "Pride"), ("Light", "Night"), ("Stone", "Bone"),
        ("Cloud", "Crowd"), ("Dream", "Cream"), ("Flame", "Game"), ("Space", "Race"),
        ("Brush", "Crush"), ("Gloom", "Bloom"),
    ],
    "hard": [
        ("Blanket", "Planet"), ("Crayon", "Canyon"), ("Dragon", "Flagon"), ("Butter", "Flutter"),
        ("Clover", "Dover"), ("Penguin", "Mengin"), ("Lantern", "Pattern"), ("Thunder", "Wonder"),
        ("Crimson", "Brimstone"), ("Marble", "Garble"),
    ],
    "extreme": [
        ("Velvet", "Helmet"), ("Phantom", "Fandom"), ("Mirage", "Garage"), ("Cactus", "Practise"),
        ("Glacier", "Brazier"), ("Fortress", "Goddess"), ("Sparkle", "Darkle"), ("Whisper", "Crisper"),
        ("Eclipse", "Ellipse"), ("Solstice", "Justice"),
    ],
}

EMOJIS = ["🎩","🐱","🐶","🪵","☀️","🐝","🌳","🐟","🍽️","🎂","🏞️","⚽","🧱","💍","👑","🐸","🌧️","🚂","🌸","🗼"]

HTML = r"""
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1.0"/>
<title>SAY THE WORD!</title>
<link href="https://fonts.googleapis.com/css2?family=Boogaloo&family=Nunito:wght@400;700;900&display=swap" rel="stylesheet"/>
<style>
  :root{
    --bg:#f5f0e8;--card:#fff;--teal:#2ab8a0;--orange:#f4845f;--red:#e84545;--yellow:#f9c846;
    --dark:#1a1a2e;--border:#ddd;--radius:14px;
  }
  *{box-sizing:border-box;margin:0;padding:0;}
  body{background:var(--bg);font-family:'Nunito',sans-serif;min-height:100vh;padding:20px;}
  h1{font-family:'Boogaloo',cursive;font-size:2.8rem;color:var(--dark);text-align:center;letter-spacing:2px;text-transform:uppercase;}
  .subtitle{text-align:center;color:var(--orange);font-weight:700;font-size:.9rem;letter-spacing:3px;margin-bottom:20px;}

  .layout{display:flex;gap:20px;max-width:900px;margin:0 auto;}
  .main{flex:1;min-width:0;}
  .sidebar{width:220px;flex-shrink:0;}

  /* Leaderboard */
  .leaderboard{background:var(--card);border:2px solid var(--border);border-radius:var(--radius);padding:16px;}
  .leaderboard h2{font-family:'Boogaloo',cursive;font-size:1.1rem;display:flex;align-items:center;gap:6px;margin-bottom:10px;}
  .lb-entry{display:flex;justify-content:space-between;font-size:.85rem;padding:4px 0;border-bottom:1px solid #eee;}
  .lb-empty{color:#aaa;font-size:.85rem;text-align:center;padding:10px 0;}

  /* Controls */
  .controls{background:var(--card);border:2px solid var(--border);border-radius:var(--radius);padding:14px;margin-bottom:12px;}
  .input-row{display:flex;align-items:center;gap:8px;margin-bottom:10px;}
  .input-row input{flex:1;padding:10px 14px;border:2px solid var(--border);border-radius:10px;font-size:1rem;font-family:'Nunito',sans-serif;}
  .levels{display:flex;gap:8px;flex-wrap:wrap;}
  .level-btn{padding:6px 14px;border-radius:20px;border:2px solid;font-weight:700;font-size:.8rem;cursor:pointer;background:transparent;transition:.2s;}
  .level-btn.easy{border-color:var(--teal);color:var(--teal);}
  .level-btn.medium{border-color:#6c63ff;color:#6c63ff;}
  .level-btn.hard{border-color:var(--red);color:var(--red);}
  .level-btn.extreme{border-color:var(--orange);color:var(--orange);}
  .level-btn.active{color:#fff;}
  .level-btn.easy.active{background:var(--teal);}
  .level-btn.medium.active{background:#6c63ff;}
  .level-btn.hard.active{background:var(--red);}
  .level-btn.extreme.active{background:var(--orange);}

  /* Debug bar */
  #mic-debug{background:var(--dark);color:#0f0;font-size:.75rem;padding:6px 12px;border-radius:8px;margin-bottom:12px;font-family:monospace;}

  /* Game area */
  .game-box{background:var(--card);border:2.5px solid var(--dark);border-radius:var(--radius);padding:18px;}
  .round-header{display:flex;justify-content:space-between;align-items:center;margin-bottom:4px;}
  .round-header h3{font-family:'Boogaloo',cursive;font-size:1.3rem;}
  .score-badge{font-size:1.1rem;font-weight:900;}
  .instruction{text-align:center;color:#888;font-size:.8rem;letter-spacing:2px;margin-bottom:14px;}

  /* Word preview */
  .word-preview{text-align:center;margin-bottom:10px;}
  .preview-words{font-family:'Boogaloo',cursive;font-size:1.6rem;color:var(--dark);}
  .vs{font-size:.9rem;color:#aaa;margin:0 6px;}

  /* Card grid */
  .card-grid{display:grid;grid-template-columns:repeat(4,1fr);gap:10px;margin-bottom:16px;}
  .word-card{border:2px solid var(--border);border-radius:12px;padding:14px 8px;text-align:center;cursor:pointer;transition:.15s;background:#fff;user-select:none;}
  .word-card .emoji{font-size:1.8rem;display:block;margin-bottom:4px;}
  .word-card .label{font-weight:700;font-size:.85rem;}
  .word-card.flash{background:#2ab8a0;border-color:#2ab8a0;color:#fff;transform:scale(1.05);}
  .word-card.correct{background:#4caf50;border-color:#4caf50;color:#fff;}
  .word-card.wrong{background:#e84545;border-color:#e84545;color:#fff;}

  /* Start button */
  #start-btn{display:block;margin:0 auto;background:var(--teal);color:#fff;border:none;border-radius:30px;padding:12px 36px;font-size:1rem;font-weight:900;font-family:'Nunito',sans-serif;cursor:pointer;letter-spacing:1px;transition:.2s;}
  #start-btn:hover{opacity:.88;}
  #start-btn:disabled{opacity:.5;cursor:not-allowed;}

  /* Status message */
  #status-msg{text-align:center;font-weight:700;font-size:1rem;margin:8px 0;min-height:24px;color:var(--dark);}

  /* How to play */
  .how-to{background:var(--card);border:2px solid var(--border);border-radius:var(--radius);padding:14px;margin-top:12px;}
  .how-to h4{color:var(--red);font-family:'Boogaloo',cursive;font-size:1rem;margin-bottom:8px;}
  .how-to ol{padding-left:18px;font-size:.85rem;line-height:1.9;}
  .how-to strong{color:var(--red);}

  @media(max-width:680px){
    .layout{flex-direction:column;}
    .sidebar{width:100%;}
    .card-grid{grid-template-columns:repeat(2,1fr);}
  }
</style>
</head>
<body>
<h1>🎤 Say The Word!</h1>
<p class="subtitle">ON THE BEAT CHALLENGE 🎵</p>

<div class="layout">
  <div class="main">
    <!-- Controls -->
    <div class="controls">
      <div class="input-row">
        <span>🎤</span>
        <input id="name-input" type="text" placeholder="Enter your name, then click START"/>
      </div>
      <div class="levels">
        <button class="level-btn easy active" onclick="setLevel('easy')">LVL 1 – EASY</button>
        <button class="level-btn medium" onclick="setLevel('medium')">LVL 2 – MEDIUM</button>
        <button class="level-btn hard" onclick="setLevel('hard')">LVL 3 – HARD</button>
        <button class="level-btn extreme" onclick="setLevel('extreme')">LVL 4 – EXTREME</button>
      </div>
    </div>

    <div id="mic-debug">🎙 MIC DEBUG: Waiting for mic...</div>

    <!-- Game -->
    <div class="game-box">
      <div class="round-header">
        <h3 id="round-label">ROUND 1 / 5</h3>
        <span class="score-badge">⭐ <span id="score-display">0</span></span>
      </div>
      <p class="instruction" id="instruction">GET READY — MEMORISE THESE WORDS!</p>

      <div class="word-preview" id="word-preview">
        <span class="preview-words" id="preview-text">? <span class="vs">- VS -</span> ?</span>
      </div>

      <div class="card-grid" id="card-grid"></div>

      <div id="status-msg"></div>
      <button id="start-btn" onclick="startGame()">▶ START</button>
    </div>

    <div class="how-to">
      <h4>HOW TO PLAY</h4>
      <ol>
        <li>Enter your name, pick a level, click START.</li>
        <li>2s countdown — memorise the two rhyming words.</li>
        <li>GO! All 8 cards flash green in <strong>3 SECONDS</strong>. Say each word as it lights up!</li>
        <li>Score added to the leaderboard on the right!</li>
      </ol>
    </div>
  </div>

  <!-- Sidebar -->
  <div class="sidebar">
    <div class="leaderboard">
      <h2>🏆 Leaderboard</h2>
      <div id="lb-list"><p class="lb-empty">No scores yet!<br/>Be the first to play.</p></div>
    </div>
  </div>
</div>

<script>
// ---------- Game state ----------
const WORD_PAIRS = {{ word_pairs | tojson }};
const EMOJIS = {{ emojis | tojson }};

let level = "easy";
let score = 0;
let round = 0;
const TOTAL_ROUNDS = 5;
let currentPair = [];
let cards = [];
let recognition = null;
let gameRunning = false;

// ---------- Speech Recognition ----------
function setupMic(){
  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  if(!SpeechRecognition){
    document.getElementById("mic-debug").textContent = "❌ MIC: Speech API not supported. Use Chrome.";
    return;
  }
  recognition = new SpeechRecognition();
  recognition.continuous = true;
  recognition.interimResults = true;
  recognition.lang = "en-US";
  recognition.onstart = () => setDebug("🎙 Mic LIVE — listening...");
  recognition.onerror = e => setDebug("⚠️ Mic error: " + e.error);
  recognition.onresult = handleSpeech;
  try{ recognition.start(); } catch(e){}
}

function setDebug(msg){ document.getElementById("mic-debug").textContent = msg; }

function handleSpeech(event){
  if(!gameRunning) return;
  const transcript = Array.from(event.results)
    .map(r => r[0].transcript).join(" ").toLowerCase();
  setDebug("🎙 Heard: " + transcript);

  // Check if any currently flashing card word was spoken
  cards.forEach((c,i)=>{
    if(c.flashing && !c.done){
      const word = c.word.toLowerCase();
      if(transcript.includes(word)){
        markCard(i, true);
      }
    }
  });
}

// ---------- Level ----------
function setLevel(lv){
  level = lv;
  document.querySelectorAll(".level-btn").forEach(b=>{
    b.classList.toggle("active", b.classList.contains(lv));
  });
}

// ---------- Build card grid ----------
function buildGrid(pair){
  const grid = document.getElementById("card-grid");
  grid.innerHTML = "";
  cards = [];

  // 4 of word A + 4 of word B, shuffled
  let words = [pair[0],pair[0],pair[0],pair[0],pair[1],pair[1],pair[1],pair[1]];
  words = words.sort(()=>Math.random()-.5);

  // Assign emojis per word
  const emojiA = EMOJIS[Math.floor(Math.random()*EMOJIS.length)];
  let emojiB;
  do{ emojiB = EMOJIS[Math.floor(Math.random()*EMOJIS.length)]; }while(emojiB===emojiA);

  words.forEach((w,i)=>{
    const em = w===pair[0] ? emojiA : emojiB;
    const div = document.createElement("div");
    div.className = "word-card";
    div.innerHTML = `<span class="emoji">${em}</span><span class="label">${w}</span>`;
    grid.appendChild(div);
    cards.push({el:div, word:w, flashing:false, done:false});
  });

  document.getElementById("preview-text").innerHTML =
    `${pair[0]} <span class="vs">- VS -</span> ${pair[1]}`;
}

// ---------- Game flow ----------
async function startGame(){
  const name = document.getElementById("name-input").value.trim();
  if(!name){ alert("Please enter your name first!"); return; }

  document.getElementById("start-btn").disabled = true;
  score = 0;
  round = 0;
  document.getElementById("score-display").textContent = "0";

  for(let r=0;r<TOTAL_ROUNDS;r++){
    round = r+1;
    document.getElementById("round-label").textContent = `ROUND ${round} / ${TOTAL_ROUNDS}`;
    await runRound();
  }

  // Submit score
  await fetch("/submit_score", {
    method:"POST",
    headers:{"Content-Type":"application/json"},
    body: JSON.stringify({name, score})
  });
  loadLeaderboard();
  document.getElementById("status-msg").textContent = `🎉 Game over! Final score: ${score}`;
  document.getElementById("start-btn").disabled = false;
}

async function runRound(){
  const pairs = WORD_PAIRS[level];
  currentPair = pairs[Math.floor(Math.random()*pairs.length)];
  buildGrid(currentPair);

  document.getElementById("instruction").textContent = "GET READY — MEMORISE THESE WORDS!";
  setStatus("Memorise… 3");
  await delay(1000);
  setStatus("Memorise… 2");
  await delay(1000);
  setStatus("GO!");
  await delay(500);

  document.getElementById("instruction").textContent = "SAY EACH WORD AS IT FLASHES!";

  // Flash each card one by one
  gameRunning = true;
  let roundScore = 0;

  for(let i=0;i<cards.length;i++){
    cards[i].flashing = true;
    cards[i].el.classList.add("flash");
    setStatus(`Say: "${cards[i].word}"`);
    await delay(1500); // 1.5s window per card
    if(!cards[i].done){
      cards[i].el.classList.remove("flash");
    }
    cards[i].flashing = false;
  }

  gameRunning = false;

  // Count correct
  const correct = cards.filter(c=>c.done).length;
  roundScore = correct;
  score += roundScore;
  document.getElementById("score-display").textContent = score;
  setStatus(`Round ${round} done! +${roundScore} pts`);
  await delay(1500);
  setStatus("");
}

function markCard(i, correct){
  if(cards[i].done) return;
  cards[i].done = true;
  cards[i].el.classList.remove("flash");
  cards[i].el.classList.add(correct?"correct":"wrong");
}

function setStatus(msg){ document.getElementById("status-msg").textContent = msg; }
function delay(ms){ return new Promise(r=>setTimeout(r,ms)); }

// ---------- Leaderboard ----------
async function loadLeaderboard(){
  const res = await fetch("/scores");
  const data = await res.json();
  const el = document.getElementById("lb-list");
  if(!data.length){
    el.innerHTML = '<p class="lb-empty">No scores yet!<br/>Be the first to play.</p>';
    return;
  }
  el.innerHTML = data.map((s,i)=>
    `<div class="lb-entry"><span>${i+1}. ${s.name}</span><span>⭐${s.score}</span></div>`
  ).join("");
}

// ---------- Init ----------
setupMic();
loadLeaderboard();
buildGrid(WORD_PAIRS.easy[0]);
</script>
</body>
</html>
"""

@app.route("/")
def index():
    return render_template_string(HTML, word_pairs=WORD_PAIRS, emojis=EMOJIS)

@app.route("/scores")
def get_scores():
    scores = load_scores()
    scores.sort(key=lambda x: x["score"], reverse=True)
    return jsonify(scores[:10])

@app.route("/submit_score", methods=["POST"])
def submit_score():
    data = request.get_json()
    scores = load_scores()
    scores.append({"name": data["name"], "score": data["score"]})
    save_scores(scores)
    return jsonify({"ok": True})

if __name__ == "__main__":
    print("\n🎤 SAY THE WORD! is starting...")
    print("👉 Open this in Chrome: http://localhost:5000")
    print("   (Chrome is required for voice recognition)\n")
    app.run(debug=True, port=5000)