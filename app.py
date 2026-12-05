"""
RH Vision — Sistema de RH (projeto fictício / estudo)
Flask + SQLite. Login com 3 níveis: funcionario, gerente, admin (RH).
Cadastro de funcionários, departamentos, cargos, ponto, férias,
folha simples, vagas e candidatos, painel com métricas.
"""
from __future__ import annotations

import hashlib
import logging
import os
import secrets
import sqlite3
from collections import defaultdict
from datetime import date, datetime, timedelta
from functools import wraps

from flask import Flask, g, jsonify, redirect, render_template, request, session, url_for

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("rh_vision")

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.environ.get("FLASK_ENV") == "production",
    PERMANENT_SESSION_LIFETIME=timedelta(hours=8),
    DB_PATH=os.environ.get("DB_PATH", "database.db"),
    MAX_LOGIN_ATTEMPTS=5,
    LOCKOUT_MINUTES=15,
)

NIVEL_HIERARQUIA = {"funcionario": 1, "gerente": 2, "admin": 3}
_login_attempts: dict[str, list[datetime]] = defaultdict(list)


def get_db() -> sqlite3.Connection:
    if "db" not in g:
        g.db = sqlite3.connect(app.config["DB_PATH"])
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA journal_mode=WAL")
        g.db.execute("PRAGMA foreign_keys=ON")
    return g.db


@app.teardown_appcontext
def close_db(exc=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def hash_senha(senha: str) -> str:
    # Projeto de estudo: SHA-256 + salt. Em produção use bcrypt/argon2.
    salt = os.environ.get("PASSWORD_SALT", "rh_vision_salt_2026")
    return hashlib.sha256(f"{salt}{senha}".encode()).hexdigest()


def dict_row(row):
    return dict(row) if row else None


def dict_rows(rows):
    return [dict(r) for r in rows]


def nivel_pode(nivel_usuario, nivel_minimo):
    return NIVEL_HIERARQUIA.get(nivel_usuario, 0) >= NIVEL_HIERARQUIA.get(nivel_minimo, 99)


def sessao_expirada():
    ultimo = session.get("ultimo_acesso")
    if not ultimo:
        return True
    try:
        return datetime.utcnow() - datetime.fromisoformat(ultimo) > timedelta(hours=8)
    except (ValueError, TypeError):
        return True


def login_required(f):
    @wraps(f)
    def d(*a, **kw):
        if "usuario_id" not in session:
            return redirect(url_for("index")) if not request.is_json else (jsonify({"erro": "Não autenticado."}), 401)
        if sessao_expirada():
            session.clear()
            return redirect(url_for("index")) if not request.is_json else (jsonify({"erro": "Não autenticado."}), 401)
        session["ultimo_acesso"] = datetime.utcnow().isoformat()
        session.modified = True
        return f(*a, **kw)
    return d


def nivel_required(nivel_minimo):
    def deco(f):
        @wraps(f)
        def d(*a, **kw):
            if "usuario_id" not in session:
                return jsonify({"erro": "Não autenticado."}), 401
            if sessao_expirada():
                session.clear()
                return jsonify({"erro": "Não autenticado."}), 401
            if not nivel_pode(session.get("nivel", "funcionario"), nivel_minimo):
                return jsonify({"erro": "Acesso negado. Nível insuficiente."}), 403
            return f(*a, **kw)
        return d
    return deco


# ---------------------------------------------------------------- banco
def init_db() -> None:
    with app.app_context():
        db = get_db()
        db.executescript("""
        CREATE TABLE IF NOT EXISTS usuarios (
            id INTEGER PRIMARY KEY AUTOINCREMENT, usuario_id TEXT UNIQUE NOT NULL,
            senha_hash TEXT NOT NULL, nome TEXT, nivel TEXT DEFAULT 'funcionario',
            funcionario_id INTEGER,
            ativo INTEGER DEFAULT 1, criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS departamentos (
            id INTEGER PRIMARY KEY AUTOINCREMENT, nome TEXT UNIQUE NOT NULL,
            responsavel TEXT, descricao TEXT,
            ativo INTEGER DEFAULT 1, criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS cargos (
            id INTEGER PRIMARY KEY AUTOINCREMENT, nome TEXT NOT NULL,
            departamento_id INTEGER, salario_base REAL DEFAULT 0,
            descricao TEXT, ativo INTEGER DEFAULT 1,
            FOREIGN KEY(departamento_id) REFERENCES departamentos(id));
        CREATE TABLE IF NOT EXISTS funcionarios (
            id INTEGER PRIMARY KEY AUTOINCREMENT, nome TEXT NOT NULL,
            cpf TEXT UNIQUE, email TEXT, telefone TEXT,
            cargo_id INTEGER, departamento_id INTEGER,
            data_admissao TEXT, salario REAL DEFAULT 0,
            status TEXT DEFAULT 'ativo',
            criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(cargo_id) REFERENCES cargos(id),
            FOREIGN KEY(departamento_id) REFERENCES departamentos(id));
        CREATE TABLE IF NOT EXISTS ponto (
            id INTEGER PRIMARY KEY AUTOINCREMENT, funcionario_id INTEGER NOT NULL,
            data TEXT NOT NULL, entrada TEXT, saida_almoco TEXT,
            retorno_almoco TEXT, saida TEXT, observacao TEXT,
            FOREIGN KEY(funcionario_id) REFERENCES funcionarios(id));
        CREATE TABLE IF NOT EXISTS ferias (
            id INTEGER PRIMARY KEY AUTOINCREMENT, funcionario_id INTEGER NOT NULL,
            data_inicio TEXT NOT NULL, data_fim TEXT NOT NULL,
            dias INTEGER, status TEXT DEFAULT 'pendente', motivo TEXT,
            criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(funcionario_id) REFERENCES funcionarios(id));
        CREATE TABLE IF NOT EXISTS vagas (
            id INTEGER PRIMARY KEY AUTOINCREMENT, titulo TEXT NOT NULL,
            departamento_id INTEGER, cargo TEXT, salario REAL DEFAULT 0,
            descricao TEXT, status TEXT DEFAULT 'aberta',
            criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(departamento_id) REFERENCES departamentos(id));
        CREATE TABLE IF NOT EXISTS candidatos (
            id INTEGER PRIMARY KEY AUTOINCREMENT, nome TEXT NOT NULL,
            email TEXT, telefone TEXT, vaga_id INTEGER NOT NULL,
            status TEXT DEFAULT 'em analise', observacao TEXT,
            criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(vaga_id) REFERENCES vagas(id));
        CREATE TABLE IF NOT EXISTS logs_acesso (
            id INTEGER PRIMARY KEY AUTOINCREMENT, usuario_id TEXT, ip TEXT,
            sucesso INTEGER, mensagem TEXT, criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP);
        """)
        db.commit()
        _seed(db)


def _senha_demo(uid, padrao):
    return os.environ.get("RH_SENHA_" + uid.upper().replace("-", "_"), padrao)


def _seed(db):
    if db.execute("SELECT COUNT(*) FROM usuarios").fetchone()[0] == 0:
        if not any(k.startswith("RH_SENHA_") for k in os.environ):
            logger.warning("Usando senhas de demonstração padrão (públicas). Troque com RH_SENHA_<USUARIO>.")
        usuarios = [
            ("admin", _senha_demo("admin", "admin123"), "Patrícia Almeida", "admin", None),
            ("gerente", _senha_demo("gerente", "gerente123"), "Ricardo Souza", "gerente", 2),
            ("funcionario", _senha_demo("funcionario", "func123"), "Camila Ferreira", "funcionario", 1),
        ]
        db.executemany(
            "INSERT INTO usuarios (usuario_id, senha_hash, nome, nivel, funcionario_id) VALUES (?,?,?,?,?)",
            [(u, hash_senha(s), n, nv, fid) for u, s, n, nv, fid in usuarios])
    if db.execute("SELECT COUNT(*) FROM departamentos").fetchone()[0] == 0:
        db.executemany("INSERT INTO departamentos (nome, responsavel, descricao) VALUES (?,?,?)", [
            ("Tecnologia", "Ricardo Souza", "Desenvolvimento e suporte de sistemas."),
            ("Recursos Humanos", "Patrícia Almeida", "Gestão de pessoas, admissão e benefícios."),
            ("Financeiro", "Marcos Lima", "Contas, folha de pagamento e orçamento."),
            ("Marketing", "Juliana Rocha", "Comunicação, redes sociais e campanhas."),
            ("Operações", "Fernando Alves", "Logística e operação do dia a dia."),
        ])
    if db.execute("SELECT COUNT(*) FROM cargos").fetchone()[0] == 0:
        db.executemany("INSERT INTO cargos (nome, departamento_id, salario_base, descricao) VALUES (?,?,?,?)", [
            ("Desenvolvedor(a) Front-end", 1, 5200.0, "Desenvolvimento de interfaces web."),
            ("Desenvolvedor(a) Back-end", 1, 5800.0, "APIs e banco de dados."),
            ("Analista de RH", 2, 4500.0, "Recrutamento, seleção e admissão."),
            ("Gerente de Projetos", 1, 8500.0, "Gestão de projetos e equipes."),
            ("Analista Financeiro", 3, 4800.0, "Contas a pagar e receber."),
            ("Designer UI/UX", 4, 5000.0, "Interfaces e experiência do usuário."),
            ("Auxiliar Administrativo", 5, 2800.0, "Rotinas administrativas e atendimento."),
        ])
    if db.execute("SELECT COUNT(*) FROM funcionarios").fetchone()[0] == 0:
        db.executemany(
            "INSERT INTO funcionarios (nome, cpf, email, telefone, cargo_id, departamento_id, data_admissao, salario, status) VALUES (?,?,?,?,?,?,?,?,?)", [
                ("Camila Ferreira", "111.222.333-44", "camila@rhvision.com.br", "(11) 98801-2001", 1, 1, "2023-02-06", 5200.0, "ativo"),
                ("Ricardo Souza", "222.333.444-55", "ricardo@rhvision.com.br", "(11) 98801-2002", 4, 1, "2021-05-10", 8500.0, "ativo"),
                ("Patrícia Almeida", "333.444.555-66", "patricia@rhvision.com.br", "(11) 98801-2003", 3, 2, "2020-08-17", 6200.0, "ativo"),
                ("Marcos Lima", "444.555.666-77", "marcos@rhvision.com.br", "(11) 98801-2004", 5, 3, "2022-01-12", 4800.0, "ativo"),
                ("Juliana Rocha", "555.666.777-88", "juliana@rhvision.com.br", "(11) 98801-2005", 6, 4, "2022-09-05", 5000.0, "ativo"),
                ("Fernando Alves", "666.777.888-99", "fernando@rhvision.com.br", "(11) 98801-2006", 7, 5, "2021-11-22", 2800.0, "ativo"),
                ("Beatriz Santos", "777.888.999-00", "beatriz@rhvision.com.br", "(11) 98801-2007", 2, 1, "2024-03-04", 5800.0, "ativo"),
                ("Thiago Oliveira", "888.999.000-11", "thiago@rhvision.com.br", "(11) 98801-2008", 3, 2, "2024-07-15", 4500.0, "ativo"),
            ])
    if db.execute("SELECT COUNT(*) FROM vagas").fetchone()[0] == 0:
        db.executemany(
            "INSERT INTO vagas (titulo, departamento_id, cargo, salario, descricao, status) VALUES (?,?,?,?,?,?)", [
                ("Desenvolvedor(a) Front-end", 1, "Desenvolvedor(a) Front-end", 5200.0, "React/HTML/CSS, trabalho híbrido em Osasco-SP.", "aberta"),
                ("Analista de RH", 2, "Analista de RH", 4500.0, "Recrutamento e seleção, experiência com admissão.", "aberta"),
                ("Auxiliar Administrativo", 5, "Auxiliar Administrativo", 2800.0, "Rotinas administrativas, atendimento e planilhas.", "aberta"),
                ("Designer UI/UX", 4, "Designer UI/UX", 5000.0, "Criação de interfaces e protótipos no Figma.", "fechada"),
            ])
    if db.execute("SELECT COUNT(*) FROM candidatos").fetchone()[0] == 0:
        db.executemany(
            "INSERT INTO candidatos (nome, email, telefone, vaga_id, status, observacao) VALUES (?,?,?,?,?,?)", [
                ("Ana Beatriz Costa", "ana.costa@email.com", "(11) 97701-3001", 1, "entrevista", "Boa experiência com React."),
                ("Lucas Mendes", "lucas.mendes@email.com", "(11) 97701-3002", 1, "em analise", "Currículo recebido ontem."),
                ("Mariana Lopes", "mariana.lopes@email.com", "(11) 97701-3003", 2, "aprovado", "Aprovada — aguardando admissão."),
                ("Pedro Henrique Silva", "pedro.h@email.com", "(11) 97701-3004", 2, "em analise", "Sem experiência, mas bom perfil."),
                ("Larissa Gomes", "larissa.gomes@email.com", "(11) 97701-3005", 3, "entrevista", "Entrevista marcada para esta semana."),
                ("Rafael Duarte", "rafael.duarte@email.com", "(11) 97701-3006", 3, "reprovado", "Fora do perfil da vaga."),
            ])
    if db.execute("SELECT COUNT(*) FROM ponto").fetchone()[0] == 0:
        hoje = date.today().isoformat()
        db.executemany(
            "INSERT INTO ponto (funcionario_id, data, entrada, saida_almoco, retorno_almoco, saida) VALUES (?,?,?,?,?,?)", [
                (1, hoje, "08:00", "12:00", "13:00", None),
                (2, hoje, "08:05", "12:10", "13:05", None),
                (3, hoje, "08:00", None, None, None),
                (4, hoje, "08:15", "12:00", "13:00", "18:00"),
                (5, hoje, "09:00", None, None, None),
            ])
    if db.execute("SELECT COUNT(*) FROM ferias").fetchone()[0] == 0:
        db.executemany(
            "INSERT INTO ferias (funcionario_id, data_inicio, data_fim, dias, status, motivo) VALUES (?,?,?,?,?,?)", [
                (1, "2027-02-15", "2027-03-01", 15, "aprovada", "Férias de verão."),
                (5, "2026-12-21", "2027-01-04", 15, "pendente", "Fim de ano com a família."),
                (6, "2026-12-07", "2026-12-21", 15, "aprovada", "Descanso."),
            ])
    db.commit()


# ---------------------------------------------------------------- erros
@app.errorhandler(403)
def e403(e):
    return (jsonify({"erro": "Acesso negado."}), 403) if request.is_json else (render_template("403.html"), 403)


@app.errorhandler(404)
def e404(e):
    return (jsonify({"erro": "Recurso não encontrado."}), 404) if request.is_json else (render_template("404.html"), 404)


@app.errorhandler(500)
def e500(e):
    logger.exception("Erro interno: %s", e)
    return (jsonify({"erro": "Erro interno do servidor."}), 500) if request.is_json else (render_template("500.html"), 500)


# ---------------------------------------------------------------- páginas
@app.route("/")
def index():
    if "usuario_id" in session and not sessao_expirada():
        return redirect(url_for("dashboard"))
    session.clear()
    return render_template("login.html")


@app.route("/dashboard")
@login_required
def dashboard():
    return render_template("dashboard.html")


def _funcionarios_rows():
    return get_db().execute("""
        SELECT f.*, c.nome AS cargo, d.nome AS departamento
        FROM funcionarios f
        LEFT JOIN cargos c ON c.id = f.cargo_id
        LEFT JOIN departamentos d ON d.id = f.departamento_id
        ORDER BY f.nome""").fetchall()


@app.route("/funcionarios")
@login_required
def funcionarios_page():
    return render_template("funcionarios.html", funcionarios=dict_rows(_funcionarios_rows()),
                           departamentos=dict_rows(get_db().execute("SELECT * FROM departamentos ORDER BY nome").fetchall()),
                           cargos=dict_rows(get_db().execute("SELECT * FROM cargos ORDER BY nome").fetchall()))


@app.route("/departamentos")
@login_required
def departamentos_page():
    rows = get_db().execute("""
        SELECT d.*, (SELECT COUNT(*) FROM funcionarios f WHERE f.departamento_id = d.id AND f.status='ativo') AS total_funcionarios
        FROM departamentos d ORDER BY d.nome""").fetchall()
    return render_template("departamentos.html", departamentos=dict_rows(rows))


@app.route("/vagas")
@login_required
def vagas_page():
    rows = get_db().execute("""
        SELECT v.*, d.nome AS departamento,
               (SELECT COUNT(*) FROM candidatos c WHERE c.vaga_id = v.id) AS total_candidatos
        FROM vagas v LEFT JOIN departamentos d ON d.id = v.departamento_id
        ORDER BY v.status, v.titulo""").fetchall()
    candidatos = get_db().execute("""
        SELECT c.*, v.titulo AS vaga FROM candidatos c
        JOIN vagas v ON v.id = c.vaga_id ORDER BY c.criado_em DESC""").fetchall()
    return render_template("vagas.html", vagas=dict_rows(rows), candidatos=dict_rows(candidatos))


@app.route("/ponto")
@login_required
def ponto_page():
    hoje = date.today().isoformat()
    rows = get_db().execute("""
        SELECT p.*, f.nome AS funcionario FROM ponto p
        JOIN funcionarios f ON f.id = p.funcionario_id
        WHERE p.data = ? ORDER BY p.entrada""", (hoje,)).fetchall()
    return render_template("ponto.html", registros=dict_rows(rows), hoje=hoje,
                           funcionarios=dict_rows(_funcionarios_rows()))


@app.route("/ferias")
@login_required
def ferias_page():
    rows = get_db().execute("""
        SELECT fe.*, f.nome AS funcionario FROM ferias fe
        JOIN funcionarios f ON f.id = fe.funcionario_id
        ORDER BY fe.data_inicio""").fetchall()
    return render_template("ferias.html", ferias=dict_rows(rows),
                           funcionarios=dict_rows(_funcionarios_rows()))


@app.route("/folha")
@login_required
def folha_page():
    rows = get_db().execute("""
        SELECT f.nome, c.nome AS cargo, d.nome AS departamento, f.salario
        FROM funcionarios f
        LEFT JOIN cargos c ON c.id = f.cargo_id
        LEFT JOIN departamentos d ON d.id = f.departamento_id
        WHERE f.status = 'ativo' ORDER BY f.nome""").fetchall()
    folha = []
    for r in rows:
        bruto = r["salario"] or 0
        desconto = round(bruto * 0.11, 2)  # INSS fictício (11%) — só para demonstração
        folha.append({**dict(r), "desconto": desconto, "liquido": round(bruto - desconto, 2)})
    total_bruto = round(sum(x["salario"] for x in folha), 2)
    return render_template("folha.html", folha=folha, total_bruto=total_bruto,
                           total_liquido=round(sum(x["liquido"] for x in folha), 2),
                           custo_total=round(total_bruto * 1.28, 2))


# ---------------------------------------------------------------- API auth
@app.route("/api/login", methods=["POST"])
def api_login():
    if "usuario_id" in session:
        return jsonify({"sucesso": False, "mensagem": "Já autenticado."}), 400
    dados = request.get_json(silent=True) or {}
    uid, senha, ip = dados.get("id", "").strip(), dados.get("senha", ""), request.remote_addr
    if not uid or not senha:
        return jsonify({"sucesso": False, "mensagem": "Preencha todos os campos."}), 400
    tent = [t for t in _login_attempts[ip] if t > datetime.utcnow() - timedelta(minutes=app.config["LOCKOUT_MINUTES"])]
    _login_attempts[ip] = tent
    if len(tent) >= app.config["MAX_LOGIN_ATTEMPTS"]:
        return jsonify({"sucesso": False, "mensagem": f"Muitas tentativas. Tente novamente em {app.config['LOCKOUT_MINUTES']} minutos."}), 429
    row = get_db().execute("SELECT * FROM usuarios WHERE usuario_id=? AND ativo=1", (uid,)).fetchone()
    u = dict_row(row)
    if u and u["senha_hash"] == hash_senha(senha):
        _login_attempts.pop(ip, None)
        session.clear()
        session.permanent = True
        session.update({"usuario_id": u["usuario_id"], "nome": u["nome"], "nivel": u["nivel"],
                        "funcionario_id": u.get("funcionario_id"),
                        "ultimo_acesso": datetime.utcnow().isoformat()})
        get_db().execute("INSERT INTO logs_acesso (usuario_id, ip, sucesso, mensagem) VALUES (?,?,1,?)", (uid, ip, "Acesso concedido."))
        get_db().commit()
        return jsonify({"sucesso": True, "mensagem": "Acesso concedido. Bem-vindo ao RH Vision.", "usuario": u["nome"], "nivel": u["nivel"], "redirect": "/dashboard"}), 200
    _login_attempts[ip].append(datetime.utcnow())
    get_db().execute("INSERT INTO logs_acesso (usuario_id, ip, sucesso, mensagem) VALUES (?,?,0,?)", (uid, ip, "Credenciais inválidas."))
    get_db().commit()
    return jsonify({"sucesso": False, "mensagem": "Credenciais inválidas. Tente novamente."}), 401


@app.route("/api/logout", methods=["POST"])
def api_logout():
    session.clear()
    return jsonify({"sucesso": True, "redirect": "/"}), 200


@app.route("/api/sessao")
@login_required
def api_sessao():
    return jsonify({"usuario_id": session.get("usuario_id"), "nome": session.get("nome"), "nivel": session.get("nivel")})


@app.route("/api/dashboard/resumo")
@login_required
def api_dashboard_resumo():
    db = get_db()
    hoje = date.today().isoformat()
    folha_bruta = db.execute("SELECT COALESCE(SUM(salario),0) FROM funcionarios WHERE status='ativo'").fetchone()[0]
    metricas = {
        "total_funcionarios": db.execute("SELECT COUNT(*) FROM funcionarios WHERE status='ativo'").fetchone()[0],
        "total_departamentos": db.execute("SELECT COUNT(*) FROM departamentos WHERE ativo=1").fetchone()[0],
        "vagas_abertas": db.execute("SELECT COUNT(*) FROM vagas WHERE status='aberta'").fetchone()[0],
        "total_candidatos": db.execute("SELECT COUNT(*) FROM candidatos").fetchone()[0],
        "ponto_hoje": db.execute("SELECT COUNT(*) FROM ponto WHERE data=?", (hoje,)).fetchone()[0],
        "ferias_pendentes": db.execute("SELECT COUNT(*) FROM ferias WHERE status='pendente'").fetchone()[0],
        "folha_bruta": folha_bruta,
        "custo_folha": round(folha_bruta * 1.28, 2),
    }
    por_departamento = db.execute("""
        SELECT d.nome, COUNT(f.id) AS total FROM departamentos d
        LEFT JOIN funcionarios f ON f.departamento_id = d.id AND f.status='ativo'
        GROUP BY d.id ORDER BY total DESC""").fetchall()
    ferias_pend = db.execute("""
        SELECT fe.*, f.nome AS funcionario FROM ferias fe
        JOIN funcionarios f ON f.id = fe.funcionario_id
        WHERE fe.status='pendente' ORDER BY fe.data_inicio""").fetchall()
    vagas_abertas = db.execute("""
        SELECT v.*, d.nome AS departamento,
               (SELECT COUNT(*) FROM candidatos c WHERE c.vaga_id = v.id) AS total_candidatos
        FROM vagas v LEFT JOIN departamentos d ON d.id = v.departamento_id
        WHERE v.status='aberta' ORDER BY v.titulo""").fetchall()
    return jsonify({"metricas": metricas, "por_departamento": dict_rows(por_departamento),
                    "ferias_pendentes": dict_rows(ferias_pend), "vagas_abertas": dict_rows(vagas_abertas)})


# ---------------------------------------------------------------- API CRUD
@app.route("/api/funcionarios", methods=["GET"])
@login_required
def api_funcionarios():
    return jsonify(dict_rows(_funcionarios_rows()))


@app.route("/api/funcionarios", methods=["POST"])
@nivel_required("gerente")
def api_funcionario_criar():
    d = request.get_json(silent=True) or {}
    if not d.get("nome"):
        return jsonify({"erro": "Nome é obrigatório."}), 400
    try:
        get_db().execute(
            "INSERT INTO funcionarios (nome, cpf, email, telefone, cargo_id, departamento_id, data_admissao, salario, status) VALUES (?,?,?,?,?,?,?,?,?)",
            (d["nome"], d.get("cpf"), d.get("email"), d.get("telefone"), d.get("cargo_id"),
             d.get("departamento_id"), d.get("data_admissao"), d.get("salario", 0), d.get("status", "ativo")))
        get_db().commit()
        return jsonify({"sucesso": True}), 201
    except sqlite3.IntegrityError:
        return jsonify({"erro": "CPF já cadastrado."}), 409


@app.route("/api/funcionarios/<int:fid>", methods=["PUT"])
@nivel_required("gerente")
def api_funcionario_atualizar(fid):
    d = request.get_json(silent=True) or {}
    if d.get("status") not in {None, "ativo", "afastado", "desligado"}:
        return jsonify({"erro": "Status inválido."}), 400
    get_db().execute("UPDATE funcionarios SET status=? WHERE id=?", (d.get("status", "ativo"), fid))
    get_db().commit()
    return jsonify({"sucesso": True})


@app.route("/api/departamentos", methods=["GET"])
@login_required
def api_departamentos():
    return jsonify(dict_rows(get_db().execute("SELECT * FROM departamentos ORDER BY nome").fetchall()))


@app.route("/api/departamentos", methods=["POST"])
@nivel_required("gerente")
def api_departamento_criar():
    d = request.get_json(silent=True) or {}
    if not d.get("nome"):
        return jsonify({"erro": "Nome é obrigatório."}), 400
    try:
        get_db().execute("INSERT INTO departamentos (nome, responsavel, descricao) VALUES (?,?,?)",
                         (d["nome"], d.get("responsavel"), d.get("descricao", "")))
        get_db().commit()
        return jsonify({"sucesso": True}), 201
    except sqlite3.IntegrityError:
        return jsonify({"erro": "Departamento já existe."}), 409


@app.route("/api/cargos", methods=["GET"])
@login_required
def api_cargos():
    return jsonify(dict_rows(get_db().execute("SELECT * FROM cargos ORDER BY nome").fetchall()))


@app.route("/api/vagas", methods=["GET"])
@login_required
def api_vagas():
    rows = get_db().execute("""
        SELECT v.*, d.nome AS departamento,
               (SELECT COUNT(*) FROM candidatos c WHERE c.vaga_id = v.id) AS total_candidatos
        FROM vagas v LEFT JOIN departamentos d ON d.id = v.departamento_id
        ORDER BY v.status, v.titulo""").fetchall()
    return jsonify(dict_rows(rows))


@app.route("/api/vagas", methods=["POST"])
@nivel_required("gerente")
def api_vaga_criar():
    d = request.get_json(silent=True) or {}
    if not d.get("titulo"):
        return jsonify({"erro": "Título é obrigatório."}), 400
    get_db().execute("INSERT INTO vagas (titulo, departamento_id, cargo, salario, descricao, status) VALUES (?,?,?,?,?,?)",
                     (d["titulo"], d.get("departamento_id"), d.get("cargo", d["titulo"]),
                      d.get("salario", 0), d.get("descricao", ""), "aberta"))
    get_db().commit()
    return jsonify({"sucesso": True}), 201


@app.route("/api/vagas/<int:vid>/status", methods=["PUT"])
@nivel_required("gerente")
def api_vaga_status(vid):
    d = request.get_json(silent=True) or {}
    if d.get("status") not in {"aberta", "fechada"}:
        return jsonify({"erro": "Status inválido."}), 400
    get_db().execute("UPDATE vagas SET status=? WHERE id=?", (d["status"], vid))
    get_db().commit()
    return jsonify({"sucesso": True})


@app.route("/api/candidatos", methods=["GET"])
@login_required
def api_candidatos():
    rows = get_db().execute("""
        SELECT c.*, v.titulo AS vaga FROM candidatos c
        JOIN vagas v ON v.id = c.vaga_id ORDER BY c.criado_em DESC""").fetchall()
    return jsonify(dict_rows(rows))


@app.route("/api/candidatos", methods=["POST"])
@nivel_required("gerente")
def api_candidato_criar():
    d = request.get_json(silent=True) or {}
    if not all(d.get(c) for c in ["nome", "vaga_id"]):
        return jsonify({"erro": "Nome e vaga são obrigatórios."}), 400
    get_db().execute("INSERT INTO candidatos (nome, email, telefone, vaga_id, status, observacao) VALUES (?,?,?,?,?,?)",
                     (d["nome"], d.get("email"), d.get("telefone"), d["vaga_id"], "em analise", d.get("observacao", "")))
    get_db().commit()
    return jsonify({"sucesso": True}), 201


@app.route("/api/candidatos/<int:cid>/status", methods=["PUT"])
@nivel_required("gerente")
def api_candidato_status(cid):
    d = request.get_json(silent=True) or {}
    if d.get("status") not in {"em analise", "entrevista", "aprovado", "reprovado"}:
        return jsonify({"erro": "Status inválido."}), 400
    get_db().execute("UPDATE candidatos SET status=? WHERE id=?", (d["status"], cid))
    get_db().commit()
    return jsonify({"sucesso": True})


@app.route("/api/ponto", methods=["POST"])
@login_required
def api_ponto_registrar():
    d = request.get_json(silent=True) or {}
    fid = d.get("funcionario_id") or session.get("funcionario_id")
    if not fid:
        return jsonify({"erro": "Funcionário é obrigatório."}), 400
    tipo = d.get("tipo")
    if tipo not in {"entrada", "saida_almoco", "retorno_almoco", "saida"}:
        return jsonify({"erro": "Tipo de registro inválido."}), 400
    hoje = date.today().isoformat()
    hora = datetime.now().strftime("%H:%M")
    db = get_db()
    row = db.execute("SELECT * FROM ponto WHERE funcionario_id=? AND data=?", (fid, hoje)).fetchone()
    if row:
        if row[tipo]:
            return jsonify({"erro": f"{tipo.replace('_', ' ').title()} já registrada hoje às {row[tipo]}."}), 409
        db.execute(f"UPDATE ponto SET {tipo}=? WHERE id=?", (hora, row["id"]))
    else:
        if tipo != "entrada":
            return jsonify({"erro": "Registre a entrada primeiro."}), 400
        db.execute("INSERT INTO ponto (funcionario_id, data, entrada) VALUES (?,?,?)", (fid, hoje, hora))
    db.commit()
    return jsonify({"sucesso": True, "hora": hora}), 201


@app.route("/api/ferias", methods=["POST"])
@login_required
def api_ferias_solicitar():
    d = request.get_json(silent=True) or {}
    fid = d.get("funcionario_id") or session.get("funcionario_id")
    if not all([fid, d.get("data_inicio"), d.get("data_fim")]):
        return jsonify({"erro": "Funcionário, início e fim são obrigatórios."}), 400
    try:
        inicio = date.fromisoformat(d["data_inicio"])
        fim = date.fromisoformat(d["data_fim"])
    except ValueError:
        return jsonify({"erro": "Datas inválidas (use AAAA-MM-DD)."}), 400
    if fim < inicio:
        return jsonify({"erro": "A data de fim não pode ser antes do início."}), 400
    dias = (fim - inicio).days + 1
    get_db().execute("INSERT INTO ferias (funcionario_id, data_inicio, data_fim, dias, status, motivo) VALUES (?,?,?,?,?,?)",
                     (fid, d["data_inicio"], d["data_fim"], dias, "pendente", d.get("motivo", "")))
    get_db().commit()
    return jsonify({"sucesso": True, "dias": dias}), 201


@app.route("/api/ferias/<int:ferias_id>/status", methods=["PUT"])
@nivel_required("gerente")
def api_ferias_status(ferias_id):
    d = request.get_json(silent=True) or {}
    if d.get("status") not in {"aprovada", "rejeitada"}:
        return jsonify({"erro": "Status inválido."}), 400
    get_db().execute("UPDATE ferias SET status=? WHERE id=?", (d["status"], ferias_id))
    get_db().commit()
    return jsonify({"sucesso": True})


@app.route("/api/folha", methods=["GET"])
@login_required
def api_folha():
    rows = get_db().execute("""
        SELECT f.nome, c.nome AS cargo, d.nome AS departamento, f.salario
        FROM funcionarios f
        LEFT JOIN cargos c ON c.id = f.cargo_id
        LEFT JOIN departamentos d ON d.id = f.departamento_id
        WHERE f.status = 'ativo' ORDER BY f.nome""").fetchall()
    folha = []
    for r in rows:
        bruto = r["salario"] or 0
        desconto = round(bruto * 0.11, 2)
        folha.append({**dict(r), "desconto": desconto, "liquido": round(bruto - desconto, 2)})
    total_bruto = round(sum(x["salario"] for x in folha), 2)
    return jsonify({"folha": folha, "total_bruto": total_bruto,
                    "total_liquido": round(sum(x["liquido"] for x in folha), 2),
                    "custo_total": round(total_bruto * 1.28, 2)})


@app.route("/health")
def health():
    return jsonify({"status": "ok", "servico": "rh-vision"})


init_db()

if __name__ == "__main__":
    init_db()
    app.run(debug=os.environ.get("FLASK_ENV") != "production", port=int(os.environ.get("PORT", 5000)))
