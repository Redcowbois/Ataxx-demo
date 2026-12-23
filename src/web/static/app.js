"use strict";

const botSelect = document.getElementById("bot-select");
const botDescription = document.getElementById("bot-description");
const boardSelect = document.getElementById("board-select");
const sideButtons = [
  document.getElementById("side-p1"),
  document.getElementById("side-p2"),
];
const newGameBtn = document.getElementById("new-game-btn");
const boardEl = document.getElementById("board");
const statusText = document.getElementById("status-text");
const noticeBanner = document.getElementById("notice-banner");
const scoreP1El = document.getElementById("score-p1");
const scoreP2El = document.getElementById("score-p2");
const roleP1El = document.getElementById("role-p1");
const roleP2El = document.getElementById("role-p2");
const playerP1El = document.getElementById("player-p1");
const playerP2El = document.getElementById("player-p2");
const barP1El = document.getElementById("bar-p1");
const barP2El = document.getElementById("bar-p2");
const moveCounterEl = document.getElementById("move-counter");
const welcomeDialog = document.getElementById("welcome-dialog");
const welcomeCloseBtn = document.getElementById("welcome-close-btn");

const FILES = "ABCDEFGHIJKLMNOPQRSTUVWXYZ";

let meta = { bots: [], boards: [] };
let gameState = null;
let humanSide = 1;
let selectedSrc = null; // [row, col] or null
let busy = false;
let gameGeneration = 0;
let gridSizeBuilt = 0;
let cellRefs = []; // 2D array of { button, disc }
let lastAnimatedMoveKey = null;

const REDUCED_MOTION = window.matchMedia("(prefers-reduced-motion: reduce)");

function animateLastMove(lastMove) {
  if (!lastMove || REDUCED_MOTION.matches) return;

  const moveKey = `${gameState.game_id}:${gameState.move_count}:${lastMove.src[0]},${lastMove.src[1]}->${lastMove.dest[0]},${lastMove.dest[1]}`;
  if (moveKey === lastAnimatedMoveKey) return;
  lastAnimatedMoveKey = moveKey;

  const srcCell = cellRefs[lastMove.src[0]]?.[lastMove.src[1]]?.button;
  const destRef = cellRefs[lastMove.dest[0]]?.[lastMove.dest[1]];
  if (!srcCell || !destRef || typeof destRef.disc.animate !== "function") return;

  const srcRect = srcCell.getBoundingClientRect();
  const destRect = destRef.button.getBoundingClientRect();
  const dx = srcRect.left - destRect.left;
  const dy = srcRect.top - destRect.top;
  if (dx === 0 && dy === 0) return;

  destRef.button.classList.add("moving");
  const anim = destRef.disc.animate(
    [
      { transform: `translate(${dx}px, ${dy}px)` },
      { transform: "translate(0, 0)" },
    ],
    {
      duration: lastMove.move_type === "jump" ? 380 : 280,
      easing: "cubic-bezier(0.22, 1, 0.36, 1)",
    }
  );
  anim.onfinish = anim.oncancel = () => {
    destRef.button.classList.remove("moving");
  };
}

function playerName(p) {
  return p === 1 ? "Blue" : "Brown";
}

function sameCoord(a, b) {
  return a && b && a[0] === b[0] && a[1] === b[1];
}

function squareName(r, c, size) {
  const file = FILES[c] || String(c);
  const rank = size - r;
  return `${file}${rank}`;
}

function getTargetsForSource(src) {
  const targets = new Map();
  if (!gameState || !src) return targets;
  for (const move of gameState.valid_moves || []) {
    if (move.src[0] === src[0] && move.src[1] === src[1]) {
      targets.set(`${move.dest[0]},${move.dest[1]}`, move.move_type);
    }
  }
  return targets;
}

function hasAnyMoveFrom(r, c) {
  if (!gameState || !gameState.valid_moves) return false;
  return gameState.valid_moves.some((m) => m.src[0] === r && m.src[1] === c);
}

function updateBotDescription() {
  const bot = meta.bots.find((b) => b.id === botSelect.value);
  botDescription.textContent = bot ? bot.description : "";
}

function updateSideButtons() {
  for (const btn of sideButtons) {
    const active = Number(btn.dataset.side) === humanSide;
    btn.classList.toggle("active", active);
    btn.setAttribute("aria-pressed", String(active));
  }
}

function setStatus(text, variant = "") {
  statusText.textContent = text;
  statusText.className = "status-text" + (variant ? ` ${variant}` : "");
}

function showNotice(text, isError = false) {
  if (!text) {
    noticeBanner.textContent = "";
    noticeBanner.className = "notice-strip hidden";
    return;
  }
  noticeBanner.textContent = text;
  noticeBanner.className = "notice-strip" + (isError ? " error" : "");
}

function buildBoardGrid(size) {
  boardEl.style.gridTemplateColumns = `repeat(${size}, 1fr)`;
  boardEl.innerHTML = "";
  cellRefs = [];

  for (let r = 0; r < size; r++) {
    const rowRefs = [];
    for (let c = 0; c < size; c++) {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "cell";
      btn.dataset.row = String(r);
      btn.dataset.col = String(c);
      btn.setAttribute("aria-label", squareName(r, c, size));

      if (c === 0) {
        const rank = document.createElement("span");
        rank.className = "coord coord-rank";
        rank.textContent = String(size - r);
        btn.appendChild(rank);
      }

      if (r === size - 1) {
        const file = document.createElement("span");
        file.className = "coord coord-file";
        file.textContent = FILES[c] || String(c);
        btn.appendChild(file);
      }

      const disc = document.createElement("span");
      disc.className = "disc hidden";
      btn.appendChild(disc);

      btn.addEventListener("click", () => handleCellClick(r, c));
      boardEl.appendChild(btn);
      rowRefs.push({ button: btn, disc });
    }
    cellRefs.push(rowRefs);
  }
  gridSizeBuilt = size;
}

function render() {
  if (!gameState) return;

  const size = gameState.board_size;
  if (gridSizeBuilt !== size) {
    buildBoardGrid(size);
  }

  // Scoreboard
  const p1Count = gameState.piece_counts["1"];
  const p2Count = gameState.piece_counts["2"];
  scoreP1El.textContent = String(p1Count);
  scoreP2El.textContent = String(p2Count);
  roleP1El.textContent = gameState.human_player === 1 ? "You" : "Bot";
  roleP2El.textContent = gameState.human_player === 2 ? "You" : "Bot";

  playerP1El.classList.toggle(
    "active-turn",
    gameState.status === "in_progress" && gameState.current_player === 1
  );
  playerP2El.classList.toggle(
    "active-turn",
    gameState.status === "in_progress" && gameState.current_player === 2
  );

  // Territory bar proportional to playable (non-obstacle) squares
  let playableSquares = 0;
  for (let r = 0; r < size; r++) {
    for (let c = 0; c < size; c++) {
      if (gameState.board[r][c] !== 3) playableSquares += 1;
    }
  }
  const denom = Math.max(playableSquares, 1);
  barP1El.style.width = `${(p1Count / denom) * 100}%`;
  barP2El.style.width = `${(p2Count / denom) * 100}%`;

  moveCounterEl.textContent = `Move ${gameState.move_count} / ${gameState.move_limit}`;
  showNotice(gameState.notice, false);

  // Concise editorial status
  if (gameState.status === "finished") {
    const s1 = gameState.scores["1"];
    const s2 = gameState.scores["2"];
    if (gameState.winner === 0) {
      setStatus(`Draw · ${s1}–${s2}`, "finished");
    } else {
      setStatus(`${playerName(gameState.winner)} wins · ${s1}–${s2}`, "finished");
    }
  } else if (busy || gameState.current_player === gameState.bot_player) {
    setStatus("Bot thinking…");
  } else if (selectedSrc) {
    setStatus("Select destination");
  } else {
    setStatus("Your turn");
  }

  // Update board cells in place
  const isHumanTurn =
    !busy &&
    gameState.status === "in_progress" &&
    gameState.current_player === gameState.human_player;
  const targetMap = isHumanTurn ? getTargetsForSource(selectedSrc) : new Map();
  const lastMove = gameState.last_move;

  for (let r = 0; r < size; r++) {
    for (let c = 0; c < size; c++) {
      const val = gameState.board[r][c];
      const { button, disc } = cellRefs[r][c];

      button.className = "cell";
      button.disabled = val === 3;

      if (val === 3) {
        button.classList.add("obstacle");
        disc.className = "disc hidden";
      } else if (val === 1 || val === 2) {
        disc.className = val === 1 ? "disc disc-p1" : "disc disc-p2";
        if (isHumanTurn && val === gameState.human_player && hasAnyMoveFrom(r, c)) {
          button.classList.add("selectable");
        }
        if (sameCoord(selectedSrc, [r, c])) {
          button.classList.add("selected");
        }
      } else {
        disc.className = "disc hidden";
        const moveType = targetMap.get(`${r},${c}`);
        if (moveType === "clone") {
          button.classList.add("target-clone");
        } else if (moveType === "jump") {
          button.classList.add("target-jump");
        }
      }

      if (
        lastMove &&
        (sameCoord(lastMove.src, [r, c]) || sameCoord(lastMove.dest, [r, c]))
      ) {
        button.classList.add("last-move");
      }
    }
  }

  animateLastMove(lastMove);
}

async function handleCellClick(r, c) {
  if (!gameState || busy || gameState.status !== "in_progress") return;
  if (gameState.current_player !== gameState.human_player) return;

  const val = gameState.board[r][c];

  if (val === gameState.human_player) {
    if (sameCoord(selectedSrc, [r, c])) {
      selectedSrc = null;
    } else if (hasAnyMoveFrom(r, c)) {
      selectedSrc = [r, c];
    }
    render();
    return;
  }

  if (selectedSrc && val === 0) {
    const targets = getTargetsForSource(selectedSrc);
    if (targets.has(`${r},${c}`)) {
      await submitHumanMove(selectedSrc, [r, c]);
      return;
    }
  }

  if (selectedSrc) {
    selectedSrc = null;
    render();
  }
}

const API_BASE = (
  (window.ATAXX_CONFIG && window.ATAXX_CONFIG.API_BASE_URL) ||
  "api"
).replace(/\/+$/, "");

function apiUrl(path) {
  const cleanPath = String(path).replace(/^\/+/, "");
  return `${API_BASE}/${cleanPath}`;
}

async function apiRequest(path, options = {}) {
  const res = await fetch(apiUrl(path), {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(data.detail || `Request failed (${res.status})`);
  }
  return data;
}

async function submitHumanMove(src, dest) {
  const gen = gameGeneration;
  busy = true;
  selectedSrc = null;
  render();

  try {
    const updated = await apiRequest(`games/${gameState.game_id}/move`, {
      method: "POST",
      body: JSON.stringify({ src, dest }),
    });
    if (gen !== gameGeneration) return;
    gameState = updated;
    busy = false;
    render();

    if (
      gameState.status === "in_progress" &&
      gameState.current_player === gameState.bot_player
    ) {
      await triggerBotTurn(gen);
    }
  } catch (err) {
    if (gen !== gameGeneration) return;
    busy = false;
    render();
    showNotice(err.message, true);
  }
}

async function triggerBotTurn(gen) {
  busy = true;
  render();

  try {
    const updated = await apiRequest(`games/${gameState.game_id}/bot-move`, {
      method: "POST",
    });
    if (gen !== gameGeneration) return;
    gameState = updated;
    busy = false;
    render();

    if (
      gameState.status === "in_progress" &&
      gameState.current_player === gameState.bot_player
    ) {
      await triggerBotTurn(gen);
    }
  } catch (err) {
    if (gen !== gameGeneration) return;
    busy = false;
    render();
    showNotice(err.message, true);
  }
}

async function startNewGame() {
  gameGeneration += 1;
  const gen = gameGeneration;
  selectedSrc = null;
  lastAnimatedMoveKey = null;
  busy = true;
  newGameBtn.disabled = true;
  setStatus("Starting…");

  try {
    const state = await apiRequest("games", {
      method: "POST",
      body: JSON.stringify({
        bot_id: botSelect.value,
        board_id: boardSelect.value,
        human_player: humanSide,
      }),
    });
    if (gen !== gameGeneration) return;
    gameState = state;
    busy = false;
    newGameBtn.disabled = false;
    render();

    if (
      gameState.status === "in_progress" &&
      gameState.current_player === gameState.bot_player
    ) {
      await triggerBotTurn(gen);
    }
  } catch (err) {
    if (gen !== gameGeneration) return;
    busy = false;
    newGameBtn.disabled = false;
    setStatus("Unable to start", "error");
    showNotice(err.message, true);
  }
}

function setupWelcomeDialog() {
  if (!welcomeDialog || typeof welcomeDialog.showModal !== "function") return;

  welcomeCloseBtn.addEventListener("click", () => {
    welcomeDialog.close();
  });

  welcomeDialog.addEventListener("click", (e) => {
    if (e.target === welcomeDialog) {
      welcomeDialog.close();
    }
  });

  welcomeDialog.showModal();
}

async function init() {
  setupWelcomeDialog();
  setStatus("Connecting…");
  try {
    // Lightweight ping on load (also wakes sleeping backend instances)
    await apiRequest("health");
    meta = await apiRequest("meta");

    botSelect.innerHTML = "";
    for (const bot of meta.bots) {
      const opt = document.createElement("option");
      opt.value = bot.id;
      opt.textContent = bot.label;
      botSelect.appendChild(opt);
    }
    if (meta.bots.some((b) => b.id === "greedy_corners_agent")) {
      botSelect.value = "greedy_corners_agent";
    }
    updateBotDescription();

    boardSelect.innerHTML = "";
    for (const board of meta.boards) {
      const opt = document.createElement("option");
      opt.value = board.id;
      opt.textContent = board.label;
      boardSelect.appendChild(opt);
    }

    botSelect.addEventListener("change", () => {
      updateBotDescription();
      startNewGame();
    });
    boardSelect.addEventListener("change", startNewGame);

    for (const btn of sideButtons) {
      btn.addEventListener("click", () => {
        const nextSide = Number(btn.dataset.side);
        if (nextSide === humanSide) return;
        humanSide = nextSide;
        updateSideButtons();
        startNewGame();
      });
    }

    newGameBtn.addEventListener("click", startNewGame);

    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape") {
        document.querySelectorAll(".rules-disclosure[open]").forEach((el) => {
          el.open = false;
        });
        if (selectedSrc) {
          selectedSrc = null;
          render();
        }
      }
    });

    // Keep Rules and Info popups mutually exclusive and close on outside click
    const disclosures = document.querySelectorAll(".rules-disclosure");
    disclosures.forEach((el) => {
      el.addEventListener("toggle", () => {
        if (!el.open) return;
        disclosures.forEach((other) => {
          if (other !== el) other.open = false;
        });
      });
    });
    document.addEventListener("click", (e) => {
      disclosures.forEach((el) => {
        if (el.open && !el.contains(e.target)) {
          el.open = false;
        }
      });
    });

    await startNewGame();
  } catch (err) {
    setStatus("Failed to load", "error");
    showNotice(err.message, true);
  }
}

init();
