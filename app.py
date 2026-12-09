# -*- coding: utf-8 -*-
"""
SISTEMA DE ESTACIONAMENTO COMPLETO - DESIGN MODERNO
Python + Flask + SQLite + HTML/CSS/JS — TUDO EM UM ARQUIVO

Como rodar:
    1) pip install flask
    2) python estacionamento.py
    3) Abra http://localhost:3000
"""
import sqlite3
from datetime import datetime
from flask import Flask, request, jsonify, Response

app = Flask(__name__)
DB_PATH = "estacionamento.db"


# ============================================================
# BANCO DE DADOS (SQLite)
# ============================================================
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    conn = get_db()
    c = conn.cursor()

    c.execute("""CREATE TABLE IF NOT EXISTS clientes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nome TEXT NOT NULL, documento TEXT NOT NULL,
        telefone TEXT, email TEXT, data_cadastro TEXT)""")

    c.execute("""CREATE TABLE IF NOT EXISTS veiculos (
        placa TEXT PRIMARY KEY, modelo TEXT NOT NULL,
        cor TEXT, ano INTEGER, cliente_id INTEGER,
        data_cadastro TEXT,
        FOREIGN KEY (cliente_id) REFERENCES clientes(id) ON DELETE SET NULL)""")

    c.execute("""CREATE TABLE IF NOT EXISTS vagas (
        numero INTEGER PRIMARY KEY, tipo TEXT NOT NULL,
        status TEXT DEFAULT 'available', placa TEXT, entrada TEXT,
        tempo_reservado TEXT, valor_reserva REAL, saida_programada TEXT)""")

    c.execute("""CREATE TABLE IF NOT EXISTS movimentacoes (
        id INTEGER PRIMARY KEY AUTOINCREMENT, placa TEXT NOT NULL,
        entrada TEXT, saida TEXT, valor REAL, tipo_vaga TEXT,
        vaga INTEGER, tempo_reservado TEXT, saida_programada TEXT)""")

    c.execute("""CREATE TABLE IF NOT EXISTS precos (
        id INTEGER PRIMARY KEY CHECK (id = 1),
        hora REAL DEFAULT 5.00, diaria REAL DEFAULT 80.00, mensal REAL DEFAULT 1500.00)""")

    if c.execute("SELECT COUNT(*) FROM vagas").fetchone()[0] == 0:
        for i in range(1, 26):
            tipo = "preferencial" if i <= 3 else "normal"
            c.execute("INSERT INTO vagas (numero, tipo) VALUES (?, ?)", (i, tipo))

    if c.execute("SELECT COUNT(*) FROM precos").fetchone()[0] == 0:
        c.execute("INSERT INTO precos (id, hora, diaria, mensal) VALUES (1, 5.00, 80.00, 1500.00)")

    conn.commit()
    conn.close()
    print("✅ Banco SQLite pronto:", DB_PATH)


# ============================================================
# ROTAS DA API
# ============================================================
@app.route("/")
def home():
    return Response(HTML, mimetype="text/html")


@app.route("/api/clientes", methods=["GET"])
def listar_clientes():
    conn = get_db()
    rows = conn.execute("SELECT * FROM clientes ORDER BY nome").fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


@app.route("/api/clientes", methods=["POST"])
def criar_cliente():
    d = request.json
    if not d.get("nome") or not d.get("documento"):
        return jsonify({"erro": "Nome e documento obrigatórios"}), 400
    conn = get_db()
    cur = conn.execute(
        "INSERT INTO clientes (nome, documento, telefone, email, data_cadastro) VALUES (?,?,?,?,?)",
        (d["nome"], d["documento"], d.get("telefone"), d.get("email"),
         datetime.now().strftime("%d/%m/%Y")))
    conn.commit()
    novo_id = cur.lastrowid
    conn.close()
    return jsonify({"id": novo_id})


@app.route("/api/clientes/<int:id>", methods=["DELETE"])
def excluir_cliente(id):
    conn = get_db()
    conn.execute("DELETE FROM clientes WHERE id = ?", (id,))
    conn.commit()
    conn.close()
    return jsonify({"ok": True})


@app.route("/api/veiculos", methods=["GET"])
def listar_veiculos():
    conn = get_db()
    rows = conn.execute("""SELECT v.*, c.nome AS cliente_nome FROM veiculos v
                           LEFT JOIN clientes c ON c.id = v.cliente_id
                           ORDER BY v.placa""").fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


@app.route("/api/veiculos", methods=["POST"])
def criar_veiculo():
    d = request.json
    if not d.get("placa") or not d.get("modelo"):
        return jsonify({"erro": "Placa e modelo obrigatórios"}), 400
    conn = get_db()
    try:
        conn.execute("""INSERT INTO veiculos (placa, modelo, cor, ano, cliente_id, data_cadastro)
                        VALUES (?,?,?,?,?,?)""",
                     (d["placa"].upper(), d["modelo"], d.get("cor"), d.get("ano"),
                      d.get("clienteId") or None,
                      datetime.now().strftime("%d/%m/%Y %H:%M")))
        conn.commit()
    except sqlite3.IntegrityError:
        conn.close()
        return jsonify({"erro": "Veículo já cadastrado"}), 400
    conn.close()
    return jsonify({"ok": True})


@app.route("/api/veiculos/<placa>", methods=["DELETE"])
def remover_veiculo(placa):
    conn = get_db()
    conn.execute("DELETE FROM veiculos WHERE placa = ?", (placa.upper(),))
    conn.commit()
    conn.close()
    return jsonify({"ok": True})


@app.route("/api/vagas", methods=["GET"])
def listar_vagas():
    conn = get_db()
    rows = conn.execute("SELECT * FROM vagas ORDER BY numero").fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


@app.route("/api/vagas/<int:numero>", methods=["PUT"])
def atualizar_vaga(numero):
    d = request.json
    conn = get_db()
    conn.execute("""UPDATE vagas SET status=?, placa=?, entrada=?, tempo_reservado=?,
                    valor_reserva=?, saida_programada=? WHERE numero=?""",
                 (d.get("status"), d.get("placa"), d.get("entrada"),
                  d.get("tempo_reservado"), d.get("valor_reserva"),
                  d.get("saida_programada"), numero))
    conn.commit()
    conn.close()
    return jsonify({"ok": True})


@app.route("/api/movimentacoes", methods=["GET"])
def listar_movimentacoes():
    conn = get_db()
    rows = conn.execute("SELECT * FROM movimentacoes ORDER BY id DESC LIMIT 100").fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


@app.route("/api/movimentacoes", methods=["POST"])
def criar_movimentacao():
    d = request.json
    conn = get_db()
    cur = conn.execute("""INSERT INTO movimentacoes
        (placa, entrada, valor, tipo_vaga, vaga, tempo_reservado, saida_programada)
        VALUES (?,?,?,?,?,?,?)""",
        (d.get("placa"), d.get("entrada"), d.get("valor"),
         d.get("tipo_vaga"), d.get("vaga"),
         d.get("tempo_reservado"), d.get("saida_programada")))
    conn.commit()
    novo_id = cur.lastrowid
    conn.close()
    return jsonify({"id": novo_id})


@app.route("/api/movimentacoes/saida/<placa>", methods=["PUT"])
def fechar_movimentacao(placa):
    d = request.json
    conn = get_db()
    row = conn.execute(
        "SELECT id FROM movimentacoes WHERE placa=? AND saida IS NULL ORDER BY id DESC LIMIT 1",
        (placa.upper(),)).fetchone()
    if not row:
        conn.close()
        return jsonify({"erro": "Movimentação aberta não encontrada"}), 404
    conn.execute("UPDATE movimentacoes SET saida=?, valor=? WHERE id=?",
                 (d.get("saida"), d.get("valor"), row["id"]))
    conn.commit()
    conn.close()
    return jsonify({"ok": True})


@app.route("/api/precos", methods=["GET"])
def obter_precos():
    conn = get_db()
    row = conn.execute("SELECT hora, diaria, mensal FROM precos WHERE id = 1").fetchone()
    conn.close()
    return jsonify(dict(row) if row else {"hora": 5, "diaria": 80, "mensal": 1500})


@app.route("/api/precos", methods=["PUT"])
def atualizar_precos():
    d = request.json
    conn = get_db()
    conn.execute("UPDATE precos SET hora=?, diaria=?, mensal=? WHERE id=1",
                 (d["hora"], d["diaria"], d["mensal"]))
    conn.commit()
    conn.close()
    return jsonify({"ok": True})


# ============================================================
# HTML + CSS + JS EMBUTIDOS (front-end completo)
# ============================================================
HTML = r"""<!DOCTYPE html>
<html lang="pt-br">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Sistema de Estacionamento — 25 Vagas</title>
<style>
* { margin:0; padding:0; box-sizing:border-box; }

:root {
  --bg-dark:#0f172a; --bg-panel:#1e293b; --bg-card:#334155;
  --border:#475569; --text:#e2e8f0; --text-muted:#94a3b8;
  --primary:#06b6d4; --primary-hover:#0891b2;
  --success:#10b981; --danger:#ef4444; --warning:#f59e0b;
  --pref:#a855f7; --shadow:0 4px 20px rgba(0,0,0,.4); --radius:12px;
}

body {
  font-family:'Segoe UI',Tahoma,sans-serif;
  background:var(--bg-dark);
  background-image:
    radial-gradient(circle at 20% 30%, rgba(6,182,212,.15), transparent 40%),
    radial-gradient(circle at 80% 70%, rgba(168,85,247,.15), transparent 40%);
  color:var(--text); min-height:100vh; padding:20px;
}

.container {
  max-width:1280px; margin:0 auto; background:var(--bg-panel);
  border-radius:var(--radius); box-shadow:var(--shadow);
  overflow:hidden; border:1px solid var(--border);
}

/* HEADER */
.header {
  padding:30px 20px; text-align:center; position:relative; overflow:hidden;
  background:linear-gradient(135deg,#06b6d4 0%,#a855f7 100%);
}
.header::before {
  content:''; position:absolute; inset:0;
  background:repeating-linear-gradient(45deg,
    rgba(255,255,255,.05) 0 20px, transparent 20px 40px);
}
.header h1 {
  font-size:28px; font-weight:800; color:#fff; letter-spacing:1px;
  text-shadow:0 2px 10px rgba(0,0,0,.4); position:relative;
}
.header p { color:rgba(255,255,255,.9); margin-top:6px; font-size:14px; position:relative; }

/* STATS */
.stats {
  display:grid; grid-template-columns:repeat(5,1fr); gap:12px;
  padding:20px; background:var(--bg-panel);
  border-bottom:1px solid var(--border);
}
.stat-card {
  background:var(--bg-card); padding:16px; border-radius:var(--radius);
  text-align:center; border:1px solid var(--border);
  transition:transform .2s, border-color .2s;
}
.stat-card:hover { transform:translateY(-3px); border-color:var(--primary); }
.stat-card h3 {
  font-size:11px; color:var(--text-muted);
  text-transform:uppercase; letter-spacing:1px; margin-bottom:8px;
}
.stat-number {
  font-size:28px; font-weight:800;
  background:linear-gradient(135deg,var(--primary),var(--pref));
  -webkit-background-clip:text; background-clip:text;
  -webkit-text-fill-color:transparent;
}

/* TABS */
.tabs {
  display:flex; background:var(--bg-panel); padding:0 20px;
  gap:4px; flex-wrap:wrap; border-bottom:1px solid var(--border);
}
.tab-btn {
  padding:14px 22px; background:transparent; border:none; cursor:pointer;
  font-size:13px; font-weight:600; color:var(--text-muted);
  transition:all .2s; border-bottom:3px solid transparent; letter-spacing:.5px;
}
.tab-btn:hover { color:var(--text); background:rgba(255,255,255,.03); }
.tab-btn.active {
  color:var(--primary); border-bottom-color:var(--primary);
  background:rgba(6,182,212,.08);
}

/* CONTENT */
.tab-content { display:none; padding:25px; animation:fadeIn .3s; }
.tab-content.active { display:block; }
@keyframes fadeIn {
  from { opacity:0; transform:translateY(-8px); }
  to   { opacity:1; transform:translateY(0); }
}
.tab-content h2 {
  font-size:20px; font-weight:700; color:var(--text);
  margin-bottom:20px; padding-bottom:12px;
  border-bottom:1px solid var(--border);
}

/* FORMS */
.form-group { margin-bottom:16px; }
label {
  display:block; margin-bottom:6px; font-size:12px; font-weight:600;
  color:var(--text-muted); text-transform:uppercase; letter-spacing:.5px;
}
input, select, textarea {
  width:100%; padding:11px 14px; background:var(--bg-dark);
  border:1px solid var(--border); border-radius:8px;
  font-size:14px; color:var(--text);
  transition:border-color .2s, box-shadow .2s;
}
input:focus, select:focus, textarea:focus {
  outline:none; border-color:var(--primary);
  box-shadow:0 0 0 3px rgba(6,182,212,.15);
}
input::placeholder { color:#64748b; }
select option { background:var(--bg-dark); color:var(--text); }

/* BUTTONS */
button {
  background:linear-gradient(135deg,var(--primary),#0891b2);
  color:#fff; padding:11px 22px; border:none; border-radius:8px;
  cursor:pointer; font-size:13px; font-weight:600;
  transition:transform .2s, box-shadow .2s;
  margin:5px 5px 5px 0; letter-spacing:.3px;
}
button:hover { transform:translateY(-2px); box-shadow:0 8px 20px rgba(6,182,212,.3); }
button:active { transform:translateY(0); }
.btn-danger  { background:linear-gradient(135deg,#ef4444,#dc2626); }
.btn-danger:hover  { box-shadow:0 8px 20px rgba(239,68,68,.3); }
.btn-success { background:linear-gradient(135deg,#10b981,#059669); }
.btn-success:hover { box-shadow:0 8px 20px rgba(16,185,129,.3); }
.btn-warning { background:linear-gradient(135deg,#f59e0b,#d97706); color:#fff; }
.btn-warning:hover { box-shadow:0 8px 20px rgba(245,158,11,.3); }

/* GRID */
.grid-2 { display:grid; grid-template-columns:1fr 1fr; gap:24px; }

/* TABLES */
.table-container {
  overflow-x:auto; margin-top:20px; border-radius:var(--radius);
  border:1px solid var(--border);
}
.table-container h3 {
  padding:16px; background:var(--bg-card); font-size:14px;
  text-transform:uppercase; letter-spacing:1px; color:var(--primary);
  border-bottom:1px solid var(--border); margin:0;
}
table { width:100%; border-collapse:collapse; }
th, td {
  padding:12px 16px; text-align:left;
  border-bottom:1px solid var(--border); font-size:13px;
}
th {
  background:var(--bg-card); font-weight:700; color:var(--text-muted);
  text-transform:uppercase; font-size:11px; letter-spacing:1px;
}
tr:hover td { background:rgba(6,182,212,.05); }
tr:last-child td { border-bottom:none; }

/* SPOTS */
.parking-spots {
  display:grid; grid-template-columns:repeat(auto-fill,minmax(120px,1fr));
  gap:14px; margin-bottom:20px; padding:10px 0;
}
.spot {
  padding:16px 12px; border-radius:var(--radius); text-align:center;
  cursor:pointer; transition:transform .25s, box-shadow .25s;
  border:2px solid; position:relative; overflow:hidden;
}
.spot::before {
  content:''; position:absolute; inset:0;
  background:linear-gradient(135deg,rgba(255,255,255,.1),transparent);
  pointer-events:none;
}
.spot.available { background:rgba(16,185,129,.12); border-color:var(--success); color:#6ee7b7; }
.spot.occupied  { background:rgba(239,68,68,.12); border-color:var(--danger);  color:#fca5a5; }
.spot.preferencial { background:rgba(168,85,247,.15); border-color:var(--pref); color:#d8b4fe; }
.spot.preferencial.available { background:rgba(168,85,247,.15); border-color:var(--pref); color:#e9d5ff; }
.spot.preferencial.occupied  { background:rgba(239,68,68,.15);  border-color:var(--danger); color:#fca5a5; }
.spot:hover { transform:scale(1.06); box-shadow:0 10px 30px rgba(0,0,0,.4); }
.spot-number { font-weight:800; font-size:17px; margin-bottom:6px; letter-spacing:1px; }
.spot-status { font-size:10px; opacity:.9; line-height:1.4; text-transform:uppercase; letter-spacing:.5px; }

/* MESSAGES */
.message {
  padding:14px 18px; border-radius:8px; margin-top:12px;
  display:none; font-size:13px; font-weight:500; border-left:4px solid;
}
.message.success {
  background:rgba(16,185,129,.15); color:#6ee7b7;
  border-color:var(--success); display:block;
}
.message.error {
  background:rgba(239,68,68,.15); color:#fca5a5;
  border-color:var(--danger); display:block;
}

/* SELECTED SPOT */
.selected-spot {
  background:linear-gradient(135deg,var(--primary),var(--pref));
  color:#fff; padding:14px 20px; border-radius:var(--radius);
  margin-bottom:20px; text-align:center; font-weight:600;
  letter-spacing:.5px; box-shadow:0 6px 20px rgba(6,182,212,.3);
}

/* FILTERS */
.filter-bar {
  display:flex; gap:10px; margin-bottom:20px; flex-wrap:wrap;
  padding:16px; background:var(--bg-card);
  border-radius:var(--radius); border:1px solid var(--border);
}
.filter-bar input, .filter-bar select { width:auto; flex:1; min-width:130px; }

/* TEMPO */
.tempo-container {
  background:var(--bg-dark); padding:20px; border-radius:var(--radius);
  margin-top:16px; border:1px solid var(--primary);
  box-shadow:0 0 20px rgba(6,182,212,.1);
}
.tempo-container h3 {
  color:var(--primary); font-size:14px; text-transform:uppercase;
  letter-spacing:1px; margin-bottom:14px;
}
.tempo-option { display:inline-block; margin:5px 8px 5px 0; }
.tempo-option input { display:none; }
.tempo-option label {
  display:inline-block; padding:8px 18px; background:var(--bg-card);
  border:1px solid var(--border); border-radius:30px; cursor:pointer;
  font-size:12px; font-weight:600; text-transform:none;
  letter-spacing:0; color:var(--text-muted); transition:all .2s;
}
.tempo-option label:hover { border-color:var(--primary); color:var(--text); }
.tempo-option input:checked + label {
  background:linear-gradient(135deg,var(--primary),var(--pref));
  color:#fff; border-color:transparent;
  box-shadow:0 4px 14px rgba(6,182,212,.4);
}

/* VALOR PREVIEW */
.valor-preview {
  background:linear-gradient(135deg,var(--success),#059669);
  color:#fff; padding:16px; border-radius:var(--radius);
  text-align:center; margin-top:16px; font-size:17px; font-weight:700;
  letter-spacing:.5px; box-shadow:0 6px 20px rgba(16,185,129,.3);
}

/* PARKING SECTIONS */
.parking-section { margin-bottom:30px; }
.parking-title {
  font-size:14px; font-weight:700; margin:20px 0 12px;
  padding:12px 16px; background:var(--bg-card); border-radius:8px;
  border-left:4px solid var(--primary); text-transform:uppercase;
  letter-spacing:1px; color:var(--text);
}

/* PERIOD INPUT */
.tempo-input-group { display:grid; grid-template-columns:1fr 1fr; gap:12px; }

/* VEHICLE INFO */
#veiculoInfo {
  background:var(--bg-dark) !important;
  border:1px solid var(--primary); border-radius:var(--radius);
  padding:16px !important; color:var(--text);
}
#veiculoInfo strong {
  color:var(--primary); display:block; margin-bottom:10px;
  text-transform:uppercase; font-size:12px; letter-spacing:1px;
}
#veiculoDetalhes p { margin:6px 0; font-size:13px; color:var(--text-muted); }
#veiculoDetalhes p strong {
  color:var(--text); display:inline; text-transform:none;
  letter-spacing:0; margin:0; font-size:13px;
}

/* PRECOS */
#precos .stat-card {
  background:linear-gradient(135deg,var(--bg-card),var(--bg-dark));
  padding:24px; border-left:4px solid var(--primary);
}
#precos .stat-card h3 { color:var(--primary); font-size:13px; margin-bottom:16px; }
#precos .stat-card p {
  font-size:15px; padding:10px 0;
  border-bottom:1px dashed var(--border); color:var(--text);
}
#precos .stat-card p:last-child { border-bottom:none; }
#precos .stat-card span { color:var(--success); font-weight:700; font-size:16px; }

/* SCROLLBAR */
::-webkit-scrollbar { width:8px; height:8px; }
::-webkit-scrollbar-track { background:var(--bg-dark); }
::-webkit-scrollbar-thumb { background:var(--border); border-radius:4px; }
::-webkit-scrollbar-thumb:hover { background:var(--primary); }

/* RESPONSIVE */
@media (max-width:900px) {
  .grid-2 { grid-template-columns:1fr; }
  .stats { grid-template-columns:repeat(2,1fr); }
  .tempo-input-group { grid-template-columns:1fr; }
  .tab-btn { padding:12px 16px; font-size:12px; }
  .header h1 { font-size:22px; }
}
@media (max-width:500px) {
  body { padding:10px; }
  .stats { grid-template-columns:1fr 1fr; padding:12px; }
  .stat-number { font-size:22px; }
  .parking-spots { grid-template-columns:repeat(auto-fill,minmax(90px,1fr)); }
}
</style>
</head>
<body>
<div class="container">
  <div class="header">
    <h1>🚗 SISTEMA DE ESTACIONAMENTO</h1>
    <p>✅ 25 VAGAS — Python + Flask + SQLite + JavaScript</p>
  </div>
  <div class="stats" id="stats"></div>
  <div class="tabs">
    <button class="tab-btn active" onclick="showTab('vagas',this)">🅿️ VAGAS (25)</button>
    <button class="tab-btn" onclick="showTab('entrada-saida',this)">📝 ENTRADA/SAÍDA</button>
    <button class="tab-btn" onclick="showTab('clientes',this)">👥 CLIENTES</button>
    <button class="tab-btn" onclick="showTab('veiculos',this)">🚙 VEÍCULOS</button>
    <button class="tab-btn" onclick="showTab('relatorios',this)">📊 RELATÓRIOS</button>
    <button class="tab-btn" onclick="showTab('precos',this)">💰 PREÇOS</button>
  </div>

  <div id="vagas" class="tab-content active">
    <h2>🅿️ MAPA DAS 25 VAGAS</h2>
    <div class="filter-bar">
      <input type="text" id="filtroPlaca" placeholder="Filtrar por placa...">
      <select id="filtroStatus">
        <option value="">Todos os status</option>
        <option value="available">Disponíveis</option>
        <option value="occupied">Ocupadas</option>
      </select>
      <select id="filtroTipo">
        <option value="">Todos os tipos</option>
        <option value="normal">Normais (22)</option>
        <option value="preferencial">Preferenciais (3)</option>
      </select>
      <button onclick="aplicarFiltroVagas()">🔍 Filtrar</button>
      <button onclick="limparFiltroVagas()">🗑️ Limpar</button>
    </div>
    <div id="parkingSpotsContainer"></div>
  </div>

  <div id="entrada-saida" class="tab-content">
    <h2>📝 REGISTRO DE ENTRADA E SAÍDA</h2>
    <div id="selectedSpotInfo" class="selected-spot" style="display:none;">
      Vaga Selecionada: <span id="selectedSpotNumber">-</span>
    </div>
    <div class="grid-2">
      <div>
        <div class="form-group">
          <label>Placa do Veículo</label>
          <input type="text" id="placaMovimento" placeholder="ABC-1234" autocomplete="off">
          <button onclick="buscarVeiculoPorPlaca()" style="margin-top:5px;">🔍 Buscar Veículo</button>
        </div>
        <div class="form-group">
          <label>Tipo de Vaga</label>
          <select id="tipoVagaMovimento">
            <option value="normal">Normal</option>
            <option value="preferencial">Preferencial</option>
          </select>
        </div>
        <div class="tempo-container">
          <h3>⏱️ TEMPO DE PERMANÊNCIA</h3>
          <div class="form-group">
            <label>Opção de Reserva</label>
            <div id="tempoOptionsEntrada">
              <div class="tempo-option">
                <input type="radio" name="tempoTipoEntrada" id="tempoPorHoraEntrada" value="hora" checked>
                <label for="tempoPorHoraEntrada">⏰ Por Hora</label>
              </div>
              <div class="tempo-option">
                <input type="radio" name="tempoTipoEntrada" id="tempoFixoEntrada" value="fixo">
                <label for="tempoFixoEntrada">📅 Tempo Fixo</label>
              </div>
              <div class="tempo-option">
                <input type="radio" name="tempoTipoEntrada" id="tempoPeriodoEntrada" value="periodo">
                <label for="tempoPeriodoEntrada">📆 Período Específico</label>
              </div>
            </div>
          </div>
          <div id="opcaoHoraEntrada">
            <div class="form-group">
              <label>Quantidade de Horas</label>
              <select id="quantidadeHorasEntrada">
                <option value="1">1 hora - R$ 5,00</option>
                <option value="2">2 horas - R$ 10,00</option>
                <option value="3">3 horas - R$ 15,00</option>
                <option value="4">4 horas - R$ 20,00</option>
                <option value="6">6 horas - R$ 30,00</option>
                <option value="8">8 horas (Diária) - R$ 40,00</option>
                <option value="12">12 horas - R$ 60,00</option>
                <option value="24">24 horas - R$ 80,00</option>
              </select>
            </div>
          </div>
          <div id="opcaoFixoEntrada" style="display:none;">
            <div class="form-group">
              <label>Tempo de Permanência</label>
              <select id="tempoFixoSelectEntrada">
                <option value="1h">1 Hora - R$ 5,00</option>
                <option value="2h">2 Horas - R$ 10,00</option>
                <option value="3h">3 Horas - R$ 15,00</option>
                <option value="4h">4 Horas - R$ 20,00</option>
                <option value="6h">6 Horas - R$ 30,00</option>
                <option value="8h">8 Horas (Diária) - R$ 40,00</option>
                <option value="1d">1 Diária - R$ 80,00</option>
                <option value="2d">2 Diárias - R$ 160,00</option>
                <option value="7d">7 Dias (Semanal) - R$ 500,00</option>
                <option value="30d">30 Dias (Mensal) - R$ 1.500,00</option>
              </select>
            </div>
          </div>
          <div id="opcaoPeriodoEntrada" style="display:none;">
            <div class="tempo-input-group">
              <div class="form-group">
                <label>Data/Hora Entrada</label>
                <input type="datetime-local" id="dataEntradaPeriodoEntrada">
              </div>
              <div class="form-group">
                <label>Data/Hora Saída</label>
                <input type="datetime-local" id="dataSaidaPeriodoEntrada">
              </div>
            </div>
          </div>
          <div id="valorPreviewEntrada" class="valor-preview" style="display:none;">
            💰 Valor Estimado: R$ <span id="valorEstimadoEntrada">0,00</span>
            <div id="tempoDescricaoEntrada" style="font-size:12px; margin-top:5px;"></div>
          </div>
        </div>
        <div class="form-group">
          <label>Observação (opcional)</label>
          <input type="text" id="observacaoMovimento" placeholder="Observações...">
        </div>
        <button onclick="registrarEntrada()" class="btn-success">✅ Registrar Entrada com Tempo</button>
        <button onclick="registrarSaida()" class="btn-danger">❌ Registrar Saída</button>
        <button onclick="limparVagaSelecionada()" class="btn-warning">🗑️ Limpar Seleção</button>
      </div>
      <div>
        <div id="messageMovimento" class="message"></div>
        <div id="veiculoInfo" style="margin-top:15px; display:none;">
          <strong>Informações do Veículo:</strong>
          <div id="veiculoDetalhes"></div>
        </div>
      </div>
    </div>
  </div>

  <div id="clientes" class="tab-content">
    <h2>📋 CADASTRO DE CLIENTES</h2>
    <div class="grid-2">
      <div>
        <div class="form-group"><label>Nome Completo *</label>
          <input type="text" id="clienteNome" placeholder="Nome do cliente"></div>
        <div class="form-group"><label>CPF/CNPJ *</label>
          <input type="text" id="clienteDocumento" placeholder="000.000.000-00"></div>
        <div class="form-group"><label>Telefone</label>
          <input type="text" id="clienteTelefone" placeholder="(00) 00000-0000"></div>
        <div class="form-group"><label>Email</label>
          <input type="email" id="clienteEmail" placeholder="email@exemplo.com"></div>
        <button onclick="cadastrarCliente()" class="btn-success">💾 Cadastrar Cliente</button>
        <div id="messageCliente" class="message"></div>
      </div>
      <div>
        <div class="table-container">
          <h3>Clientes Cadastrados</h3>
          <table id="tabelaClientes">
            <thead><tr><th>Nome</th><th>CPF</th><th>Telefone</th><th>Ações</th></tr></thead>
            <tbody></tbody>
          </table>
        </div>
      </div>
    </div>
  </div>

  <div id="veiculos" class="tab-content">
    <h2>🚙 CADASTRO DE VEÍCULOS</h2>
    <div class="grid-2">
      <div>
        <div class="form-group"><label>Placa *</label>
          <input type="text" id="veiculoPlaca" placeholder="ABC-1234"></div>
        <div class="form-group"><label>Modelo/Marca *</label>
          <input type="text" id="veiculoModelo" placeholder="Fiat Uno"></div>
        <div class="form-group"><label>Cor</label>
          <input type="text" id="veiculoCor" placeholder="Prata"></div>
        <div class="form-group"><label>Ano</label>
          <input type="number" id="veiculoAno" placeholder="2020"></div>
        <div class="form-group"><label>Cliente Associado</label>
          <select id="veiculoCliente"><option value="">Nenhum</option></select></div>
        <button onclick="cadastrarVeiculo()" class="btn-success">💾 Cadastrar Veículo</button>
        <div id="messageVeiculo" class="message"></div>
      </div>
      <div>
        <div class="table-container">
          <h3>Veículos Cadastrados</h3>
          <table id="tabelaVeiculos">
            <thead><tr><th>Placa</th><th>Modelo</th><th>Cor</th><th>Cliente</th><th>Ações</th></tr></thead>
            <tbody></tbody>
          </table>
        </div>
      </div>
    </div>
  </div>

  <div id="relatorios" class="tab-content">
    <h2>📊 RELATÓRIOS</h2>
    <div class="grid-2">
      <div><h3>Ocupação</h3><div id="relatorioOcupacao"></div></div>
      <div><h3>Faturamento</h3><div id="relatorioFaturamento"></div></div>
    </div>
    <div class="table-container">
      <h3>Movimentações Recentes</h3>
      <table id="tabelaMovimentacoes">
        <thead><tr><th>Placa</th><th>Entrada</th><th>Saída</th><th>Valor</th><th>Tempo Reservado</th></tr></thead>
        <tbody></tbody>
      </table>
    </div>
  </div>

  <div id="precos" class="tab-content">
    <h2>💰 TABELA DE PREÇOS</h2>
    <div class="grid-2">
      <div>
        <div class="form-group"><label>Preço por Hora (R$)</label>
          <input type="number" id="precoHora" step="0.01" value="5.00"></div>
        <div class="form-group"><label>Preço Diária (R$)</label>
          <input type="number" id="precoDiaria" step="0.01" value="80.00"></div>
        <div class="form-group"><label>Preço Mensal (R$)</label>
          <input type="number" id="precoMensal" step="0.01" value="1500.00"></div>
        <button onclick="atualizarPrecos()">Atualizar Preços</button>
        <div id="messagePrecos" class="message"></div>
      </div>
      <div>
        <div class="stat-card">
          <h3>Preços Vigentes</h3>
          <p>💰 Hora: R$ <span id="displayPrecoHora">5.00</span></p>
          <p>📅 Diária: R$ <span id="displayPrecoDiaria">80.00</span></p>
          <p>📆 Mensal: R$ <span id="displayPrecoMensal">1500.00</span></p>
        </div>
      </div>
    </div>
  </div>
</div>

<script>
const API = '/api';
let clients=[], vehicles=[], movements=[], currentSpots=[];
let prices={hora:5,diaria:80,mensal:1500};
let selectedSpot=null;

async function carregarTudo(){
  try{
    const [rC,rV,rS,rM,rP]=await Promise.all([
      fetch(`${API}/clientes`),fetch(`${API}/veiculos`),
      fetch(`${API}/vagas`),fetch(`${API}/movimentacoes`),fetch(`${API}/precos`)
    ]);
    clients=await rC.json();
    vehicles=await rV.json();
    currentSpots=await rS.json();
    movements=await rM.json();
    prices=await rP.json();
  }catch(e){console.error('Erro:',e);}
}

function calcularValorPorTempoEntrada(tipo,valor){
  if(tipo==='hora'){
    const h=parseInt(valor);
    if(h>=24){const d=Math.floor(h/24);return d*prices.diaria+(h%24)*prices.hora;}
    return h*prices.hora;
  }else if(tipo==='fixo'){
    if(valor.includes('h'))return parseInt(valor)*prices.hora;
    if(valor.includes('d'))return parseInt(valor)*prices.diaria;
  }else if(tipo==='periodo'){
    const diff=Math.ceil((new Date(valor.saida)-new Date(valor.entrada))/3600000);
    if(diff>=24){const d=Math.floor(diff/24);return d*prices.diaria+(diff%24)*prices.hora;}
    return diff*prices.hora;
  }
  return 0;
}

function atualizarPreviewValorEntrada(){
  const tipo=document.querySelector('input[name="tempoTipoEntrada"]:checked').value;
  let valor=0,desc='';
  if(tipo==='hora'){
    const h=document.getElementById('quantidadeHorasEntrada').value;
    valor=calcularValorPorTempoEntrada('hora',h); desc=`${h} hora(s)`;
  }else if(tipo==='fixo'){
    const t=document.getElementById('tempoFixoSelectEntrada').value;
    valor=calcularValorPorTempoEntrada('fixo',t); desc=`Tempo fixo: ${t}`;
  }else if(tipo==='periodo'){
    const e=document.getElementById('dataEntradaPeriodoEntrada').value;
    const s=document.getElementById('dataSaidaPeriodoEntrada').value;
    if(e&&s){valor=calcularValorPorTempoEntrada('periodo',{entrada:e,saida:s});
             desc=`${new Date(e).toLocaleString()} até ${new Date(s).toLocaleString()}`;}
  }
  document.getElementById('valorEstimadoEntrada').innerText=valor.toFixed(2);
  document.getElementById('tempoDescricaoEntrada').innerText=desc;
  document.getElementById('valorPreviewEntrada').style.display=valor>0?'block':'none';
}

['quantidadeHorasEntrada','tempoFixoSelectEntrada','dataEntradaPeriodoEntrada','dataSaidaPeriodoEntrada']
.forEach(id=>document.getElementById(id).addEventListener('change',atualizarPreviewValorEntrada));

document.querySelectorAll('input[name="tempoTipoEntrada"]').forEach(r=>{
  r.addEventListener('change',function(){
    document.getElementById('opcaoHoraEntrada').style.display=this.value==='hora'?'block':'none';
    document.getElementById('opcaoFixoEntrada').style.display=this.value==='fixo'?'block':'none';
    document.getElementById('opcaoPeriodoEntrada').style.display=this.value==='periodo'?'block':'none';
    atualizarPreviewValorEntrada();
  });
});

function updateStats(){
  const total=currentSpots.length;
  const occ=currentSpots.filter(s=>s.status==='occupied').length;
  const avail=total-occ;
  const prefAvail=currentSpots.filter(s=>s.tipo==='preferencial'&&s.status==='available').length;
  document.getElementById('stats').innerHTML=`
    <div class="stat-card"><h3>🚗 TOTAL VAGAS</h3><div class="stat-number">${total}</div></div>
    <div class="stat-card"><h3>🟢 LIVRES</h3><div class="stat-number">${avail}</div></div>
    <div class="stat-card"><h3>🔴 OCUPADAS</h3><div class="stat-number">${occ}</div></div>
    <div class="stat-card"><h3>⭐ PREF LIVRES</h3><div class="stat-number">${prefAvail}</div></div>
    <div class="stat-card"><h3>📊 TAXA</h3><div class="stat-number">${total?Math.round(occ/total*100):0}%</div></div>`;
}

function renderParkingSpots(){
  const pref=currentSpots.filter(s=>s.tipo==='preferencial');
  const norm=currentSpots.filter(s=>s.tipo==='normal');
  document.getElementById('parkingSpotsContainer').innerHTML=`
    <div class="parking-section">
      <div class="parking-title">⭐ PREFERENCIAIS (${pref.length} vagas)</div>
      <div class="parking-spots">${pref.map(renderSpotCard).join('')}</div>
    </div>
    <div class="parking-section">
      <div class="parking-title">🅿️ NORMAIS (${norm.length} vagas)</div>
      <div class="parking-spots">${norm.map(renderSpotCard).join('')}</div>
    </div>`;
}

function renderSpotCard(spot){
  return `<div class="spot ${spot.status} ${spot.tipo}" onclick="selecionarVaga(${spot.numero})">
    <div class="spot-number">VAGA ${spot.numero}</div>
    <div class="spot-status">${spot.tipo==='preferencial'?'⭐ PREFERENCIAL':'🅿️ NORMAL'}<br>
    ${spot.status==='occupied'?'🚗 '+spot.placa:'✅ DISPONÍVEL'}</div></div>`;
}

function selecionarVaga(num){
  const spot=currentSpots.find(s=>s.numero===num);
  if(spot.status==='available'){
    selectedSpot=spot;
    document.getElementById('selectedSpotInfo').style.display='block';
    document.getElementById('selectedSpotNumber').innerHTML=
      `${spot.numero} (${spot.tipo==='preferencial'?'PREFERENCIAL':'NORMAL'})`;
    document.getElementById('tipoVagaMovimento').value=spot.tipo;
    mostrarMensagem('movimento',`Vaga ${num} selecionada!`,'success');
    showTab('entrada-saida',document.querySelectorAll('.tab-btn')[1]);
  }else{
    mostrarMensagem('movimento',`Vaga ${num} ocupada por ${spot.placa}`,'error');
  }
}

function limparVagaSelecionada(){
  selectedSpot=null;
  document.getElementById('selectedSpotInfo').style.display='none';
  document.getElementById('placaMovimento').value='';
  document.getElementById('valorPreviewEntrada').style.display='none';
}

function buscarVeiculoPorPlaca(){
  const placa=document.getElementById('placaMovimento').value.toUpperCase();
  const v=vehicles.find(x=>x.placa===placa);
  const info=document.getElementById('veiculoInfo');
  if(v){
    const cli=clients.find(c=>c.id==v.cliente_id);
    document.getElementById('veiculoDetalhes').innerHTML=`
      <p><strong>Modelo:</strong> ${v.modelo}</p>
      <p><strong>Cor:</strong> ${v.cor||'-'}</p>
      <p><strong>Ano:</strong> ${v.ano||'-'}</p>
      ${cli?`<p><strong>Cliente:</strong> ${cli.nome}</p>`:''}`;
    info.style.display='block';
  }else{
    info.style.display='none';
    mostrarMensagem('movimento','Veículo não cadastrado!','error');
  }
}

async function registrarEntrada(){
  const placa=document.getElementById('placaMovimento').value.toUpperCase();
  if(!placa)return mostrarMensagem('movimento','Informe a placa!','error');

  const tipo=document.querySelector('input[name="tempoTipoEntrada"]:checked').value;
  let tempoRes='',valorRes=0,saidaProg=null;

  if(tipo==='hora'){
    const h=document.getElementById('quantidadeHorasEntrada').value;
    tempoRes=`${h} hora(s)`; valorRes=calcularValorPorTempoEntrada('hora',h);
    saidaProg=new Date(Date.now()+parseInt(h)*3600000).toISOString();
  }else if(tipo==='fixo'){
    const t=document.getElementById('tempoFixoSelectEntrada').value;
    tempoRes=t; valorRes=calcularValorPorTempoEntrada('fixo',t);
    const h=t.includes('h')?parseInt(t):parseInt(t)*24;
    saidaProg=new Date(Date.now()+h*3600000).toISOString();
  }else if(tipo==='periodo'){
    const e=document.getElementById('dataEntradaPeriodoEntrada').value;
    const s=document.getElementById('dataSaidaPeriodoEntrada').value;
    if(e&&s){
      tempoRes=`${new Date(e).toLocaleString()} até ${new Date(s).toLocaleString()}`;
      valorRes=calcularValorPorTempoEntrada('periodo',{entrada:e,saida:s});
      saidaProg=s;
    }
  }

  let target=selectedSpot;
  if(!target){
    const tv=document.getElementById('tipoVagaMovimento').value;
    target=currentSpots.find(s=>s.status==='available'&&s.tipo===tv);
    if(!target)return mostrarMensagem('movimento','Sem vagas disponíveis!','error');
  }

  await fetch(`${API}/vagas/${target.numero}`,{
    method:'PUT',headers:{'Content-Type':'application/json'},
    body:JSON.stringify({status:'occupied',placa,entrada:new Date().toISOString(),
      tempo_reservado:tempoRes,valor_reserva:valorRes,saida_programada:saidaProg})});

  await fetch(`${API}/movimentacoes`,{
    method:'POST',headers:{'Content-Type':'application/json'},
    body:JSON.stringify({placa,entrada:new Date().toLocaleString('pt-BR'),
      valor:valorRes,tipo_vaga:target.tipo,vaga:target.numero,
      tempo_reservado:tempoRes,
      saida_programada:saidaProg?new Date(saidaProg).toLocaleString('pt-BR'):null})});

  await carregarTudo(); renderParkingSpots(); updateStats(); updateReports();
  limparVagaSelecionada();
  mostrarMensagem('movimento',`✅ Entrada na vaga ${target.numero} - R$ ${valorRes.toFixed(2)}`,'success');
}

async function registrarSaida(){
  const placa=document.getElementById('placaMovimento').value.toUpperCase();
  if(!placa)return mostrarMensagem('movimento','Informe a placa!','error');
  const spot=currentSpots.find(s=>s.placa===placa);
  if(!spot)return mostrarMensagem('movimento','Veículo não encontrado!','error');

  const h=Math.ceil((new Date()-new Date(spot.entrada))/3600000);
  let valor=h*prices.hora;
  if(h>=8&&h<24)valor=Math.min(valor,prices.diaria);
  else if(h>=24){const d=Math.floor(h/24);valor=d*prices.diaria+(h%24)*prices.hora;}
  if(spot.valor_reserva&&spot.valor_reserva>0)valor=spot.valor_reserva;

  await fetch(`${API}/vagas/${spot.numero}`,{
    method:'PUT',headers:{'Content-Type':'application/json'},
    body:JSON.stringify({status:'available',placa:null,entrada:null,
      tempo_reservado:null,valor_reserva:null,saida_programada:null})});

  await fetch(`${API}/movimentacoes/saida/${placa}`,{
    method:'PUT',headers:{'Content-Type':'application/json'},
    body:JSON.stringify({saida:new Date().toLocaleString('pt-BR'),valor:valor.toFixed(2)})});

  await carregarTudo(); renderParkingSpots(); updateStats(); updateReports();
  document.getElementById('placaMovimento').value=''; limparVagaSelecionada();
  mostrarMensagem('movimento',`❌ Saída registrada. Valor: R$ ${valor.toFixed(2)}`,'success');
}

async function cadastrarCliente(){
  const c={nome:document.getElementById('clienteNome').value,
    documento:document.getElementById('clienteDocumento').value,
    telefone:document.getElementById('clienteTelefone').value,
    email:document.getElementById('clienteEmail').value};
  if(!c.nome||!c.documento)return mostrarMensagem('cliente','Preencha nome e documento!','error');
  const r=await fetch(`${API}/clientes`,{method:'POST',
    headers:{'Content-Type':'application/json'},body:JSON.stringify(c)});
  const d=await r.json();
  if(d.erro)return mostrarMensagem('cliente',d.erro,'error');
  await carregarTudo(); renderClientes(); atualizarSelectClientes();
  limparFormCliente();
  mostrarMensagem('cliente','Cliente cadastrado!','success');
}

async function excluirCliente(id){
  if(!confirm('Excluir cliente?'))return;
  await fetch(`${API}/clientes/${id}`,{method:'DELETE'});
  await carregarTudo(); renderClientes(); atualizarSelectClientes();
  mostrarMensagem('cliente','Cliente excluído!','success');
}

function renderClientes(){
  document.querySelector('#tabelaClientes tbody').innerHTML=clients.map(c=>`
    <tr><td>${c.nome}</td><td>${c.documento}</td><td>${c.telefone||'-'}</td>
    <td><button onclick="excluirCliente(${c.id})" class="btn-danger">🗑️</button></td></tr>`).join('');
}

async function cadastrarVeiculo(){
  const v={placa:document.getElementById('veiculoPlaca').value.toUpperCase(),
    modelo:document.getElementById('veiculoModelo').value,
    cor:document.getElementById('veiculoCor').value,
    ano:document.getElementById('veiculoAno').value,
    clienteId:document.getElementById('veiculoCliente').value||null};
  if(!v.placa||!v.modelo)return mostrarMensagem('veiculo','Preencha placa e modelo!','error');
  const r=await fetch(`${API}/veiculos`,{method:'POST',
    headers:{'Content-Type':'application/json'},body:JSON.stringify(v)});
  const d=await r.json();
  if(d.erro)return mostrarMensagem('veiculo',d.erro,'error');
  await carregarTudo(); renderVeiculos(); limparFormVeiculo();
  mostrarMensagem('veiculo','Veículo cadastrado!','success');
}

async function removerVeiculo(placa){
  if(!confirm('Remover veículo?'))return;
  await fetch(`${API}/veiculos/${placa}`,{method:'DELETE'});
  await carregarTudo(); renderVeiculos();
  mostrarMensagem('veiculo','Veículo removido!','success');
}

function renderVeiculos(){
  document.querySelector('#tabelaVeiculos tbody').innerHTML=vehicles.map(v=>`
    <tr><td>${v.placa}</td><td>${v.modelo}</td><td>${v.cor||'-'}</td>
    <td>${v.cliente_nome||'-'}</td>
    <td><button onclick="removerVeiculo('${v.placa}')" class="btn-danger">🗑️</button></td></tr>`).join('');
}

function atualizarSelectClientes(){
  document.getElementById('veiculoCliente').innerHTML=
    '<option value="">Nenhum</option>'+
    clients.map(c=>`<option value="${c.id}">${c.nome} - ${c.documento}</option>`).join('');
}

function updateReports(){
  const occ=currentSpots.filter(s=>s.status==='occupied').length;
  const tot=currentSpots.length;
  document.getElementById('relatorioOcupacao').innerHTML=`
    <div class="stat-card">📊 Ocupação: ${tot?Math.round(occ/tot*100):0}%</div>
    <div class="stat-card">🟢 Livres: ${tot-occ}</div>
    <div class="stat-card">🔴 Ocupadas: ${occ}</div>`;
  const fat=movements.filter(m=>m.saida&&m.valor)
    .reduce((s,m)=>s+parseFloat(m.valor),0);
  document.getElementById('relatorioFaturamento').innerHTML=`
    <div class="stat-card">💰 Total: R$ ${fat.toFixed(2)}</div>
    <div class="stat-card">🚗 Movimentações: ${movements.length}</div>`;
  document.querySelector('#tabelaMovimentacoes tbody').innerHTML=
    movements.slice(0,15).map(m=>`
      <tr><td>${m.placa}</td><td>${m.entrada||'-'}</td>
      <td>${m.saida||'Em andamento'}</td>
      <td>${m.valor?'R$ '+parseFloat(m.valor).toFixed(2):'-'}</td>
      <td>${m.tempo_reservado||'-'}</td></tr>`).join('');
}

async function atualizarPrecos(){
  const h=parseFloat(document.getElementById('precoHora').value);
  const d=parseFloat(document.getElementById('precoDiaria').value);
  const m=parseFloat(document.getElementById('precoMensal').value);
  await fetch(`${API}/precos`,{method:'PUT',
    headers:{'Content-Type':'application/json'},
    body:JSON.stringify({hora:h,diaria:d,mensal:m})});
  prices={hora:h,diaria:d,mensal:m};
  document.getElementById('displayPrecoHora').innerText=h.toFixed(2);
  document.getElementById('displayPrecoDiaria').innerText=d.toFixed(2);
  document.getElementById('displayPrecoMensal').innerText=m.toFixed(2);
  mostrarMensagem('precos','Preços atualizados!','success');
  atualizarPreviewValorEntrada();
}

function aplicarFiltroVagas(){
  const p=document.getElementById('filtroPlaca').value.toUpperCase();
  const s=document.getElementById('filtroStatus').value;
  const t=document.getElementById('filtroTipo').value;
  let f=[...currentSpots];
  if(p)f=f.filter(x=>x.placa&&x.placa.includes(p));
  if(s)f=f.filter(x=>x.status===s);
  if(t)f=f.filter(x=>x.tipo===t);
  const pref=f.filter(x=>x.tipo==='preferencial');
  const norm=f.filter(x=>x.tipo==='normal');
  document.getElementById('parkingSpotsContainer').innerHTML=`
    <div class="parking-section"><div class="parking-title">⭐ PREFERENCIAIS (${pref.length})</div>
    <div class="parking-spots">${pref.map(renderSpotCard).join('')}</div></div>
    <div class="parking-section"><div class="parking-title">🅿️ NORMAIS (${norm.length})</div>
    <div class="parking-spots">${norm.map(renderSpotCard).join('')}</div></div>`;
}

function limparFiltroVagas(){
  document.getElementById('filtroPlaca').value='';
  document.getElementById('filtroStatus').value='';
  document.getElementById('filtroTipo').value='';
  renderParkingSpots();
}

function limparFormCliente(){
  ['clienteNome','clienteDocumento','clienteTelefone','clienteEmail']
    .forEach(id=>document.getElementById(id).value='');
}

function limparFormVeiculo(){
  ['veiculoPlaca','veiculoModelo','veiculoCor','veiculoAno']
    .forEach(id=>document.getElementById(id).value='');
}

function mostrarMensagem(ctx,msg,tipo){
  const div=document.getElementById(`message${ctx.charAt(0).toUpperCase()+ctx.slice(1)}`);
  if(div){div.textContent=msg;div.className=`message ${tipo}`;
    setTimeout(()=>div.style.display='none',3000);}
}

function showTab(tabId,btn){
  document.querySelectorAll('.tab-content').forEach(t=>t.classList.remove('active'));
  document.querySelectorAll('.tab-btn').forEach(b=>b.classList.remove('active'));
  document.getElementById(tabId).classList.add('active');
  if(btn)btn.classList.add('active');
  if(tabId==='relatorios')updateReports();
  if(tabId==='clientes')renderClientes();
  if(tabId==='veiculos')renderVeiculos();
  if(tabId==='vagas')renderParkingSpots();
}

async function init(){
  await carregarTudo();
  renderParkingSpots(); updateStats(); renderClientes(); renderVeiculos();
  updateReports(); atualizarSelectClientes();
  document.getElementById('precoHora').value=prices.hora;
  document.getElementById('precoDiaria').value=prices.diaria;
  document.getElementById('precoMensal').value=prices.mensal;
  document.getElementById('displayPrecoHora').innerText=prices.hora.toFixed(2);
  document.getElementById('displayPrecoDiaria').innerText=prices.diaria.toFixed(2);
  document.getElementById('displayPrecoMensal').innerText=prices.mensal.toFixed(2);
}

init();
</script>
</body>
</html>
"""


# ============================================================
# MAIN
# ============================================================
if __name__ == "__main__":
    init_db()
    print("🚀 Sistema rodando em: http://localhost:3000")
    app.run(host="0.0.0.0", port=3000, debug=True)