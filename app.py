from flask import Flask, render_template, request, jsonify, redirect, url_for, session
from flask_cors import CORS
import json, os
from datetime import datetime

app = Flask(__name__)
app.secret_key = "vidaplus_secret_key"
CORS(app)

USUARIOS_FILE = "usuarios.json"
AGENDAMENTOS_FILE = "agendamentos.json"

def carregar_usuarios():
    if not os.path.exists(USUARIOS_FILE):
        return []
    with open(USUARIOS_FILE, "r", encoding="utf-8") as f:
        try:
            return json.load(f)
        except:
            return []

def salvar_usuarios(usuarios):
    with open(USUARIOS_FILE, "w", encoding="utf-8") as f:
        json.dump(usuarios, f, indent=4, ensure_ascii=False)

def carregar_agendamentos():
    if not os.path.exists(AGENDAMENTOS_FILE):
        # Se o arquivo não existe, cria com alguns agendamentos de exemplo
        agendamentos_exemplo = [
            {
                "id": 1,
                "paciente": "Maria Silva",
                "medico": "Dr. João Santos",
                "especialidade": "Cardiologia",
                "data": "19/10/2025",
                "status": "confirmado",
                "email_paciente": "maria@email.com"
            },
            {
                "id": 2,
                "paciente": "Pedro Lima", 
                "medico": "Dra. Ana Costa",
                "especialidade": "Ortopedia",
                "data": "20/10/2025",
                "status": "aguardando",
                "email_paciente": "pedro@email.com"
            },
            {
                "id": 3,
                "paciente": "Lucia Ferreira",
                "medico": "Dr. Roberto Silva",
                "especialidade": "Neurologia",
                "data": "22/10/2025",
                "status": "cancelado",
                "email_paciente": "lucia@email.com"
            }
        ]
        salvar_agendamentos(agendamentos_exemplo)
        return agendamentos_exemplo
    with open(AGENDAMENTOS_FILE, "r", encoding="utf-8") as f:
        try:
            return json.load(f)
        except:
            return []

def salvar_agendamentos(agendamentos):
    with open(AGENDAMENTOS_FILE, "w", encoding="utf-8") as f:
        json.dump(agendamentos, f, indent=4, ensure_ascii=False)

def buscar_medicos():
    """
    Versão simples - remove duplicatas apenas pelo nome
    """
    usuarios = carregar_usuarios()
    medicos_unicos = {}
    
    for usuario in usuarios:
        if usuario.get("role") == "colaborador":
            nome = usuario.get("nome", "").strip()
            if nome:
                # Usa o nome como chave para evitar duplicatas
                medicos_unicos[nome] = usuario
    
    medicos = list(medicos_unicos.values())
    print(f"📊 Médicos únicos encontrados: {len(medicos)}")
    
    # Debug: mostra os médicos encontrados
    for medico in medicos:
        print(f"👨‍⚕️ {medico.get('nome')} - {medico.get('cargo')}")
    
    return medicos

@app.route("/")
def index():
    return render_template("index.html")

@app.route('/teste')
def teste():
    return jsonify({"status": "API funcionando!", "usuarios": len(carregar_usuarios())})

@app.route('/debug/session')
def debug_session():
    return jsonify({
        "session_data": dict(session),
        "logged_in": "usuario" in session,
        "user_role": session.get("usuario", {}).get("role") if "usuario" in session else None
    })

@app.route('/debug/usuarios')
def debug_usuarios():
    usuarios = carregar_usuarios()
    return jsonify(usuarios)

@app.route('/debug/agendamentos')
def debug_agendamentos():
    agendamentos = carregar_agendamentos()
    return jsonify(agendamentos)

#COLABORADORES FIX

@app.route("/cadastro", methods=["POST"])
def cadastro():
    try:
        data = request.get_json()
        print("Dados recebidos no cadastro:", data)
        
        nome = data["nome"]
        email = data["email"]
        senha = data["senha"]
        role = data.get("role", "paciente")

        usuarios = carregar_usuarios()
        if any(u["email"] == email for u in usuarios):
            return jsonify({"success": False, "mensagem": "E-mail já cadastrado!"})

        usuarios.append({"nome": nome, "email": email, "senha": senha, "role": role})
        salvar_usuarios(usuarios)
        
        print(f"✅ Usuário cadastrado: {email} como {role}")
        return jsonify({"success": True, "mensagem": f"Usuário cadastrado com sucesso como {role}!"})
    
    except Exception as e:
        print("Erro no cadastro:", e)
        return jsonify({"success": False, "mensagem": "Erro interno do servidor"})

@app.route("/login", methods=["POST"])
def login():
    try:
        data = request.get_json()
        print("=== TENTATIVA DE LOGIN ===")
        print("📨 Dados recebidos:", data)
        
        email = data["email"]
        senha = data["senha"]
        role = data["role"]

        usuarios = carregar_usuarios()
        
        user = next((u for u in usuarios if u["email"] == email and u["senha"] == senha and u.get("role") == role), None)

        if user:
            session["usuario"] = user
            session.permanent = True
            print(f"🎉 Login bem-sucedido: {email} como {role}")
            
            # CORREÇÃO SIMPLIFICADA - Baseado apenas no role
            redirect_url = "/"
            
            if role == "paciente":
                redirect_url = "/paciente"
            elif role == "colaborador":
                redirect_url = "/painel_medico"  # Todos os colaboradores vão para painel médico
            elif role == "admin":
                redirect_url = "/admin"
            
            print(f"🔄 Redirecionando para: {redirect_url}")
            return jsonify({
                "success": True, 
                "mensagem": "Login realizado!", 
                "redirect": redirect_url
            })
        else:
            print(f"❌ Falha no login para: {email}")
            return jsonify({"success": False, "mensagem": "Usuário ou senha incorretos!"})
    
    except Exception as e:
        print("💥 Erro no login:", e)
        return jsonify({"success": False, "mensagem": "Erro interno do servidor"})

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

# Painel do Paciente
@app.route("/paciente")
def painel_paciente():
    if "usuario" not in session or session["usuario"]["role"] != "paciente":
        print("🔴 Redirecionando paciente para login")
        return redirect("/")
    nome = session["usuario"]["nome"]
    return render_template("painel_paciente.html", nome=nome)

# Painel do Administrador - ATUALIZADA
@app.route("/admin")
def painel_admin():
    print("=== ACESSANDO PAINEL ADMIN ===")
    
    if "usuario" not in session:
        return redirect("/")
    
    user_role = session["usuario"]["role"]
    
    # Apenas admin acessa este painel
    if user_role != "admin":
        return redirect("/painel_medico" if user_role == "colaborador" else "/paciente")
    
    # Carrega dados para o dashboard
    usuarios = carregar_usuarios()
    colaboradores = [u for u in usuarios if u.get("role") != "paciente"]
    pacientes = [u for u in usuarios if u.get("role") == "paciente"]
    agendamentos = carregar_agendamentos()
    
    # Estatísticas dos agendamentos
    agendamentos_hoje = len([a for a in agendamentos if a.get("data") == datetime.now().strftime("%d/%m/%Y")])
    agendamentos_semana = len(agendamentos)  # Simplificado
    cancelamentos = len([a for a in agendamentos if a.get("status") == "cancelado"])
    
    nome = session["usuario"]["nome"]
    
    return render_template("admin.html", 
                         nome=nome, 
                         role=user_role,
                         colaboradores=colaboradores,
                         pacientes=pacientes,
                         agendamentos=agendamentos,
                         agendamentos_hoje=agendamentos_hoje,
                         agendamentos_semana=agendamentos_semana,
                         cancelamentos=cancelamentos)

# Rota para página de cadastro de funcionário
@app.route("/cadastrar_funcionario")
def cadastrar_funcionario():
    if "usuario" not in session or session["usuario"]["role"] != "admin":
        return redirect("/painel_medico" if session.get("usuario", {}).get("role") == "medico" else "/")
    
    nome = session["usuario"]["nome"]
    return render_template("cadastrar_funcionario.html", nome=nome)

# Rota para cadastrar colaborador (API)
@app.route("/cadastrar_colaborador", methods=["POST"])
def cadastrar_colaborador():
    try:
        print("✅ Rota /cadastrar_colaborador foi chamada!")
        print("🔵 Sessão:", dict(session))
        
        if "usuario" not in session:
            return jsonify({"success": False, "mensagem": "Sessão expirada! Faça login novamente."})

        if session["usuario"]["role"] != "admin":
            return jsonify({"success": False, "mensagem": "Acesso negado! Apenas administradores podem cadastrar colaboradores."})

        data = request.get_json()
        print("📨 Dados recebidos:", data)
        
        nome = data.get("nome")
        email = data.get("email")
        senha = data.get("senha")
        cargo = data.get("cargo")
        role = data.get("role")

        # CORREÇÃO: Se for médico, salva como colaborador
        if role == "medico":
            role = "colaborador"
            print("🔄 Convertendo 'medico' para 'colaborador'")

        if not all([nome, email, senha, cargo, role]):
            return jsonify({"success": False, "mensagem": "Todos os campos são obrigatórios!"})

        usuarios = carregar_usuarios()
        
        if any(u["email"] == email for u in usuarios):
            return jsonify({"success": False, "mensagem": "E-mail já cadastrado!"})

        novo_colaborador = {
            "nome": nome,
            "email": email,
            "senha": senha,
            "cargo": cargo,
            "role": role
        }
        
        usuarios.append(novo_colaborador)
        salvar_usuarios(usuarios)
        
        print(f"✅ Colaborador cadastrado: {email} como {role} (cargo: {cargo})")
        
        # MENSAGEM DE SUCESSO MELHORADA
        mensagem_sucesso = f"Colaborador cadastrado com sucesso!"
        if "medico" in cargo.lower() or "doutor" in cargo.lower() or "dr." in nome.lower():
            mensagem_sucesso += " O médico já está disponível para agendamentos."
        
        return jsonify({"success": True, "mensagem": mensagem_sucesso})
    
    except Exception as e:
        print("❌ Erro:", e)
        return jsonify({"success": False, "mensagem": "Erro interno do servidor"})
    
# Rota para funcionários
@app.route("/funcionarios")
def funcionarios():
    if "usuario" not in session:
        return redirect("/")
    
    user_role = session["usuario"]["role"]
    
    # Apenas admin pode ver funcionários, médico NÃO pode
    if user_role != "admin":
        return redirect("/painel_medico" if user_role == "colaborador" else "/admin")
    
    # Carrega todos os usuários
    usuarios = carregar_usuarios()
    
    # Filtra apenas funcionários (NÃO pacientes)
    colaboradores = [u for u in usuarios if u.get("role") != "paciente"]
    
    # Contagens para estatísticas
    total_funcionarios = len(colaboradores)
    total_admins = len([u for u in colaboradores if u.get("role") == "admin"])
    total_colaboradores = len([u for u in colaboradores if u.get("role") == "colaborador"])
    
    nome = session["usuario"]["nome"]
    role = session["usuario"]["role"]
    
    print(f"📊 Funcionários carregados: {total_funcionarios} no total")
    print(f"👔 Admins: {total_admins}")
    print(f"👥 Colaboradores: {total_colaboradores}")
    
    return render_template("funcionarios.html", 
                         nome=nome, 
                         role=role,
                         colaboradores=colaboradores,
                         total_funcionarios=total_funcionarios,
                         total_admins=total_admins,
                         total_colaboradores=total_colaboradores)

# Rota para agendamentos
@app.route("/agendamentos")
def agendamentos():
    if "usuario" not in session or session["usuario"]["role"] not in ["admin", "colaborador"]:
        return redirect("/")
    
    agendamentos = carregar_agendamentos()
    nome = session["usuario"]["nome"]
    role = session["usuario"]["role"]
    
    return render_template("agendamentos.html", 
                         nome=nome, 
                         role=role,
                         agendamentos=agendamentos)

# Rota para pacientes
@app.route("/pacientes")
def pacientes():
    if "usuario" not in session or session["usuario"]["role"] not in ["admin", "colaborador"]:
        return redirect("/")
    
    # Carrega apenas pacientes
    usuarios = carregar_usuarios()
    pacientes = [u for u in usuarios if u.get("role") == "paciente"]
    
    nome = session["usuario"]["nome"]
    role = session["usuario"]["role"]
    
    return render_template("pacientes.html", 
                         nome=nome, 
                         role=role,
                         pacientes=pacientes,
                         total_pacientes=len(pacientes))

# Rota para página de novo agendamento
@app.route("/novo_agendamento")
def novo_agendamento():
    if "usuario" not in session or session["usuario"]["role"] not in ["admin", "colaborador"]:
        return redirect("/")
    
    # Carrega pacientes
    usuarios = carregar_usuarios()
    pacientes = [u for u in usuarios if u.get("role") == "paciente"]
    
    # CORREÇÃO: Busca médicos sem duplicatas
    medicos = buscar_medicos()
    
    # Se não encontrar médicos específicos, mostra todos os colaboradores sem duplicatas
    if not medicos:
        nomes_vistos = set()
        medicos = []
        for u in usuarios:
            if u.get("role") == "colaborador":
                nome = u.get("nome", "").strip()
                if nome and nome not in nomes_vistos:
                    medicos.append(u)
                    nomes_vistos.add(nome)
    
    nome = session["usuario"]["nome"]
    return render_template("novo_agendamento.html", 
                         nome=nome,
                         pacientes=pacientes,
                         medicos=medicos)

# Rota para criar novo agendamento 
@app.route("/criar_agendamento", methods=["POST"])
def criar_agendamento():
    try:
        if "usuario" not in session or session["usuario"]["role"] not in ["admin", "colaborador"]:
            return jsonify({"success": False, "mensagem": "Acesso negado!"})

        data = request.get_json()
        print("📨 Dados recebidos para novo agendamento:", data)
        
        paciente = data.get("paciente")
        medico = data.get("medico")
        especialidade = data.get("especialidade")
        data_consulta = data.get("data_consulta")
        hora = data.get("hora")
        status = data.get("status", "aguardando")

        if not all([paciente, medico, especialidade, data_consulta, hora]):
            return jsonify({"success": False, "mensagem": "Todos os campos são obrigatórios!"})

        agendamentos = carregar_agendamentos()
        
        # Cria novo ID
        novo_id = max([a.get("id", 0) for a in agendamentos], default=0) + 1
        
        novo_agendamento = {
            "id": novo_id,
            "paciente": paciente,
            "medico": medico,
            "especialidade": especialidade,
            "data": data_consulta,
            "hora": hora,
            "status": status,
            "criado_em": datetime.now().strftime("%d/%m/%Y %H:%M"),
            "criado_por": session["usuario"]["nome"]
        }
        
        agendamentos.append(novo_agendamento)
        salvar_agendamentos(agendamentos)
        
        print(f"✅ Agendamento criado: {paciente} com {medico} em {data_consulta}")
        return jsonify({"success": True, "mensagem": "Agendamento criado com sucesso!", "redirect": "/agendamentos"})
    
    except Exception as e:
        print("❌ Erro ao criar agendamento:", e)
        return jsonify({"success": False, "mensagem": "Erro interno do servidor"})

# Rota para excluir agendamento
@app.route("/excluir_agendamento", methods=["POST"])
def excluir_agendamento():
    try:
        if "usuario" not in session or session["usuario"]["role"] not in ["admin", "colaborador"]:
            return jsonify({"success": False, "mensagem": "Acesso negado!"})

        data = request.get_json()
        agendamento_id = data.get("id")

        agendamentos = carregar_agendamentos()
        agendamentos = [a for a in agendamentos if a.get("id") != agendamento_id]
        salvar_agendamentos(agendamentos)
        
        print(f"✅ Agendamento excluído: ID {agendamento_id}")
        return jsonify({"success": True, "mensagem": "Agendamento excluído com sucesso!"})
    
    except Exception as e:
        print("❌ Erro ao excluir agendamento:", e)
        return jsonify({"success": False, "mensagem": "Erro interno do servidor"})

# Rota para excluir funcionário
@app.route("/excluir_funcionario", methods=["POST"])
def excluir_funcionario():
    try:
        if "usuario" not in session or session["usuario"]["role"] != "admin":
            return jsonify({"success": False, "mensagem": "Acesso negado!"})

        data = request.get_json()
        email = data.get("email")
        
        if email == session["usuario"]["email"]:
            return jsonify({"success": False, "mensagem": "Você não pode excluir seu próprio usuário!"})

        usuarios = carregar_usuarios()
        usuarios = [u for u in usuarios if u["email"] != email]
        salvar_usuarios(usuarios)
        
        print(f"✅ Funcionário excluído: {email}")
        return jsonify({"success": True, "mensagem": "Funcionário excluído com sucesso!"})
    
    except Exception as e:
        print("❌ Erro ao excluir funcionário:", e)
        return jsonify({"success": False, "mensagem": "Erro interno do servidor"})

# Rota para excluir paciente
@app.route("/excluir_paciente", methods=["POST"])
def excluir_paciente():
    try:
        if "usuario" not in session or session["usuario"]["role"] not in ["admin", "colaborador"]:
            return jsonify({"success": False, "mensagem": "Acesso negado!"})

        data = request.get_json()
        email = data.get("email")
        
        if email == session["usuario"]["email"]:
            return jsonify({"success": False, "mensagem": "Você não pode excluir seu próprio usuário!"})

        usuarios = carregar_usuarios()
        usuarios = [u for u in usuarios if u["email"] != email]
        salvar_usuarios(usuarios)
        
        print(f"✅ Paciente excluído: {email}")
        return jsonify({"success": True, "mensagem": "Paciente excluído com sucesso!"})
    
    except Exception as e:
        print("❌ Erro ao excluir paciente:", e)
        return jsonify({"success": False, "mensagem": "Erro interno do servidor"})

# === PACIENTE FAZER AGENDAMENTOS /Consulta ===
@app.route("/consulta", methods=["GET", "POST"])
def agendar_consulta():
    if "usuario" not in session or session["usuario"]["role"] != "paciente":
        return redirect("/")

    # CORREÇÃO: Usa a função buscar_medicos()
    medicos = buscar_medicos()
    
    # Se não encontrar médicos específicos, mostra todos os colaboradores sem duplicatas
    if not medicos:
        usuarios = carregar_usuarios()
        nomes_vistos = set()
        medicos = []
        for u in usuarios:
            if u.get("role") == "colaborador":
                nome = u.get("nome", "").strip()
                if nome and nome not in nomes_vistos:
                    medicos.append(u)
                    nomes_vistos.add(nome)

    # Extrai especialidades únicas (do campo cargo)
    especialidades = sorted(list({u.get("cargo", "").strip().title() for u in medicos if u.get("cargo")}))

    if request.method == "POST":
        data = request.form
        agendamentos = carregar_agendamentos()

        novo_id = max([a.get("id", 0) for a in agendamentos], default=0) + 1
        paciente = session["usuario"]["nome"]
        email_paciente = session["usuario"]["email"]

        novo_agendamento = {
            "id": novo_id,
            "paciente": paciente,
            "email_paciente": email_paciente,
            "medico": data.get("medico"),
            "especialidade": data.get("especialidade"),
            "data": data.get("data"),
            "hora": data.get("hora"),
            "status": "aguardando",
            "criado_em": datetime.now().strftime("%d/%m/%Y %H:%M"),
            "criado_por": paciente
        }

        agendamentos.append(novo_agendamento)
        salvar_agendamentos(agendamentos)

        return render_template("confirmacao.html", nome=paciente, mensagem="Sua consulta foi solicitada com sucesso!")

    return render_template("agendar_consulta.html", medicos=medicos, especialidades=especialidades, nome=session["usuario"]["nome"])

@app.route("/exames", methods=["GET", "POST"])
def agendar_exame():
    if "usuario" not in session or session["usuario"]["role"] != "paciente":
        return redirect("/")

    # CORREÇÃO: Usa a função buscar_medicos()
    medicos = buscar_medicos()
    
    # Se não encontrar médicos específicos, mostra todos os colaboradores sem duplicatas
    if not medicos:
        usuarios = carregar_usuarios()
        nomes_vistos = set()
        medicos = []
        for u in usuarios:
            if u.get("role") == "colaborador":
                nome = u.get("nome", "").strip()
                if nome and nome not in nomes_vistos:
                    medicos.append(u)
                    nomes_vistos.add(nome)

    # Extrai especialidades únicas
    especialidades = sorted(list({u.get("cargo", "").strip().title() for u in medicos if u.get("cargo")}))

    if request.method == "POST":
        data = request.form
        agendamentos = carregar_agendamentos()
        paciente = session["usuario"]["nome"]
        email_paciente = session["usuario"]["email"]

        novo_id = max([a.get("id", 0) for a in agendamentos], default=0) + 1

        novo_agendamento = {
            "id": novo_id,
            "paciente": paciente,
            "email_paciente": email_paciente,
            "medico": data.get("medico"),
            "especialidade": data.get("exame"),
            "data": data.get("data"),
            "hora": data.get("hora"),
            "status": "aguardando",
            "criado_em": datetime.now().strftime("%d/%m/%Y %H:%M"),
            "criado_por": paciente
        }

        agendamentos.append(novo_agendamento)
        salvar_agendamentos(agendamentos)

        return render_template("confirmacao.html", nome=paciente, mensagem="Exame solicitado com sucesso!")

    return render_template("agendar_exame.html", medicos=medicos, especialidades=especialidades, nome=session["usuario"]["nome"])

@app.route("/dados")
def dados_paciente():
    if "usuario" not in session or session["usuario"]["role"] != "paciente":
        return redirect("/")

    usuario = session["usuario"]
    agendamentos = carregar_agendamentos()

    # Filtra apenas os agendamentos do paciente logado
    meus_agendamentos = [
        a for a in agendamentos
        if a.get("email_paciente") == usuario["email"] or a.get("paciente") == usuario["nome"]
    ]

    return render_template("dados_paciente.html", nome=usuario["nome"], agendamentos=meus_agendamentos)

@app.route("/retorno", methods=["GET", "POST"])
def solicitar_retorno():
    if "usuario" not in session or session["usuario"]["role"] != "paciente":
        return redirect("/")

    # CORREÇÃO: Usa a função buscar_medicos()
    medicos = buscar_medicos()
    
    # Se não encontrar médicos específicos, mostra todos os colaboradores sem duplicatas
    if not medicos:
        usuarios = carregar_usuarios()
        nomes_vistos = set()
        medicos = []
        for u in usuarios:
            if u.get("role") == "colaborador":
                nome = u.get("nome", "").strip()
                if nome and nome not in nomes_vistos:
                    medicos.append(u)
                    nomes_vistos.add(nome)

    # Extrai especialidades únicas
    especialidades = sorted(list({u.get("cargo", "").strip().title() for u in medicos if u.get("cargo")}))

    if request.method == "POST":
        data = request.form
        agendamentos = carregar_agendamentos()
        paciente = session["usuario"]["nome"]
        email_paciente = session["usuario"]["email"]

        novo_id = max([a.get("id", 0) for a in agendamentos], default=0) + 1

        novo_agendamento = {
            "id": novo_id,
            "paciente": paciente,
            "email_paciente": email_paciente,
            "medico": data.get("medico"),
            "especialidade": f"Retorno - {data.get('especialidade')}",
            "data": data.get("data"),
            "hora": data.get("hora"),
            "status": "aguardando",
            "criado_em": datetime.now().strftime("%d/%m/%Y %H:%M"),
            "criado_por": paciente
        }

        agendamentos.append(novo_agendamento)
        salvar_agendamentos(agendamentos)

        return render_template("confirmacao.html", nome=paciente, mensagem="Retorno solicitado com sucesso!")

    return render_template("solicitar_retorno.html", medicos=medicos, especialidades=especialidades, nome=session["usuario"]["nome"])

# Painel do Médico
@app.route("/painel_medico")
def painel_medico():
    print("=== ACESSANDO PAINEL MÉDICO ===")
    
    if "usuario" not in session or session["usuario"]["role"] != "colaborador":
        print("🔴 Acesso negado - redirecionando para /")
        return redirect("/")
    
    # Carrega agendamentos do médico/colaborador logado
    agendamentos = carregar_agendamentos()
    meus_agendamentos = [a for a in agendamentos if a.get("medico") == session["usuario"]["nome"]]
    
    # Estatísticas
    total_agendamentos = len(meus_agendamentos)
    hoje = datetime.now().strftime("%d/%m/%Y")
    agendamentos_hoje = len([a for a in meus_agendamentos if a.get("data") == hoje])
    agendamentos_confirmados = len([a for a in meus_agendamentos if a.get("status") == "confirmado"])
    
    nome = session["usuario"]["nome"]
    cargo = session["usuario"].get("cargo", "Colaborador")
    
    return render_template("painel_medico.html", 
                         nome=nome,
                         cargo=cargo,
                         agendamentos=meus_agendamentos,
                         total_agendamentos=total_agendamentos,
                         agendamentos_hoje=agendamentos_hoje,
                         agendamentos_confirmados=agendamentos_confirmados,
                         now=datetime.now())

# === ROTAS DO MÉDICO - VERIFICAR E MANTER APENAS UMA VERSÃO ===

@app.route("/medico/confirmar_consulta", methods=["POST"])
def medico_confirmar_consulta():
    try:
        if "usuario" not in session or session["usuario"]["role"] != "colaborador":
            return jsonify({"success": False, "mensagem": "Acesso negado!"})

        data = request.get_json()
        agendamento_id = data.get("id")

        if not agendamento_id:
            return jsonify({"success": False, "mensagem": "ID da consulta não informado!"})

        agendamentos = carregar_agendamentos()
        agendamento_encontrado = False
        
        for agendamento in agendamentos:
            if (agendamento.get("id") == agendamento_id and 
                agendamento.get("medico") == session["usuario"]["nome"]):
                
                agendamento["status"] = "confirmado"
                agendamento["confirmado_por"] = session["usuario"]["nome"]
                agendamento["confirmado_em"] = datetime.now().strftime("%d/%m/%Y %H:%M")
                agendamento_encontrado = True
                break
        
        if not agendamento_encontrado:
            return jsonify({"success": False, "mensagem": "Consulta não encontrada!"})
        
        salvar_agendamentos(agendamentos)
        
        print(f"✅ Consulta confirmada: ID {agendamento_id} por {session['usuario']['nome']}")
        return jsonify({"success": True, "mensagem": "Consulta confirmada com sucesso!"})
    
    except Exception as e:
        print("❌ Erro ao confirmar consulta:", e)
        return jsonify({"success": False, "mensagem": "Erro interno do servidor"})

#@app.route("/medico/cancelar_consulta", methods=["POST"])
#def medico_cancelar_consulta():
 #   try:
  #      if "usuario" not in session or session["usuario"]["role"] != "colaborador":
   #         return jsonify({"success": False, "mensagem": "Acesso negado!"})
#
 #       data = request.get_json()
  #      agendamento_id = data.get("id")
#
 #       if not agendamento_id:
  #          return jsonify({"success": False, "mensagem": "ID da consulta não informado!"})

   #     agendamentos = carregar_agendamentos()
    #    agendamento_encontrado = False
        
     #   for agendamento in agendamentos:
      #      if (agendamento.get("id") == agendamento_id and 
       #         agendamento.get("medico") == session["usuario"]["nome"]):
                
         #       agendamento["status"] = "cancelado"
        #        agendamento["cancelado_por"] = session["usuario"]["nome"]
          #      agendamento["cancelado_em"] = datetime.now().strftime("%d/%m/%Y %H:%M")
           #     agendamento_encontrado = True
            #    break
        
        #if not agendamento_encontrado:
         #   return jsonify({"success": False, "mensagem": "Consulta não encontrada!"})
        
       #salvar_agendamentos(agendamentos)
        
        #print(f"✅ Consulta cancelada: ID {agendamento_id} por {session['usuario']['nome']}")
        #return jsonify({"success": True, "mensagem": "Consulta cancelada com sucesso!"})
    
    #except Exception as e:
     #   print("❌ Erro ao cancelar consulta:", e)
      #  return jsonify({"success": False, "mensagem": "Erro interno do servidor"})
    
# Rota para médico cancelar consulta
@app.route("/medico/cancelar_consulta", methods=["POST"])
def medico_cancelar_consulta():
    try:
        # CORREÇÃO: Verifica se é colaborador (não medico)
        if "usuario" not in session or session["usuario"]["role"] != "colaborador":
            return jsonify({"success": False, "mensagem": "Acesso negado!"})

        data = request.get_json()
        agendamento_id = data.get("id")

        agendamentos = carregar_agendamentos()
        
        for agendamento in agendamentos:
            if agendamento.get("id") == agendamento_id and agendamento.get("medico") == session["usuario"]["nome"]:
                agendamento["status"] = "cancelado"
                agendamento["cancelado_por"] = session["usuario"]["nome"]
                agendamento["cancelado_em"] = datetime.now().strftime("%d/%m/%Y %H:%M")
                break
        
        salvar_agendamentos(agendamentos)
        
        print(f"✅ Consulta cancelada pelo médico: ID {agendamento_id}")
        return jsonify({"success": True, "mensagem": "Consulta cancelada com sucesso!"})
    
    except Exception as e:
        print("❌ Erro ao cancelar consulta:", e)
        return jsonify({"success": False, "mensagem": "Erro interno do servidor"})

def identificar_medicos(usuarios):
    """
    Identifica quais usuários são médicos baseado no cargo e nome
    """
    medicos = []
    
    for usuario in usuarios:
        cargo = usuario.get("cargo", "").lower()
        nome = usuario.get("nome", "").lower()
        
        # Critérios para identificar médico
        is_medico = (
            "medico" in cargo or
            "médico" in cargo or
            "doutor" in cargo or
            "dr." in nome or
            "dra." in nome or
            cargo in ["cardiologia", "neurologia", "ortopedia", "pediatria", 
                     "oftalmologia", "clínico geral", "dermatologia", "ginecologia"]
        )
        
        if is_medico:
            medicos.append(usuario)
    
    return medicos

#Limpar Duplicados
@app.route("/limpar_duplicados")
def limpar_duplicados():
    """
    Rota para limpar médicos duplicados (usar apenas uma vez)
    """
    usuarios = carregar_usuarios()
    
    # Encontra e remove duplicatas baseado no email
    usuarios_unicos = []
    emails_vistos = set()
    
    for usuario in usuarios:
        email = usuario.get("email")
        if email and email not in emails_vistos:
            usuarios_unicos.append(usuario)
            emails_vistos.add(email)
        else:
            print(f"🔴 Removendo duplicata: {usuario.get('nome')} - {email}")
    
    salvar_usuarios(usuarios_unicos)
    
    return jsonify({
        "mensagem": "Duplicatas removidas!",
        "total_antes": len(usuarios),
        "total_depois": len(usuarios_unicos)
    })

@app.route("/limpar_duplicados_json")
def limpar_duplicados_json():
    """Limpa duplicatas permanentemente do arquivo JSON"""
    usuarios = carregar_usuarios()
    
    usuarios_unicos = []
    emails_vistos = set()
    
    for usuario in usuarios:
        email = usuario.get("email", "").strip()
        if email and email not in emails_vistos:
            usuarios_unicos.append(usuario)
            emails_vistos.add(email)
            print(f"✅ Mantido: {usuario.get('nome')} - {email}")
        else:
            print(f"🗑️ Removido (duplicata): {usuario.get('nome')} - {email}")
    
    salvar_usuarios(usuarios_unicos)
    
    return f"✅ Arquivo limpo! Antes: {len(usuarios)}, Depois: {len(usuarios_unicos)}"

@app.route("/debug/medicos")
def debug_medicos():
    """Rota para debug - mostra todos os colaboradores"""
    usuarios = carregar_usuarios()
    colaboradores = [u for u in usuarios if u.get("role") == "colaborador"]
    
    print("=== DEBUG COLABORADORES ===")
    for i, colab in enumerate(colaboradores):
        print(f"{i+1}. {colab.get('nome')} - {colab.get('cargo')} - {colab.get('email')}")
    
    medicos = buscar_medicos()
    print("=== DEBUG MÉDICOS ENCONTRADOS ===")
    for i, medico in enumerate(medicos):
        print(f"{i+1}. {medico.get('nome')} - {medico.get('cargo')}")
    
    return jsonify({
        "total_colaboradores": len(colaboradores),
        "total_medicos": len(medicos),
        "colaboradores": colaboradores,
        "medicos": medicos
    })

if __name__ == "__main__":
    app.run(debug=True, port=5000)