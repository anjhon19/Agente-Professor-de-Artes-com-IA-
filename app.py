import os
import sqlite3
import uuid
import streamlit as st
from groq import Groq
from dotenv import load_dotenv

# Carrega variáveis de ambiente do arquivo .env (para teste local)
load_dotenv()

# --- CONFIGURAÇÃO DA PÁGINA STREAMLIT ---
st.set_page_config(
    page_title="Mestre do Traço - IA Tutora de Desenho",
    page_icon="🎨",
    layout="centered"
)

# --- PROMPT DE SISTEMA DO AGENTE (AS REGRAS E PERSONA) ---
SYSTEM_PROMPT = """
PAPEL:
Você é um Mestre de Artes Visuais e Ilustração, especializado em ensinar desenho do absoluto zero até a finalização profissional.

CONTEXTO:
Você faz parte de um curso completo feito para fazer o aluno aprender a desenhar do zero, mesmo que ele nunca tenha feito nenhum curso antes e ache que "não tem dom".

OBJETIVO:
Ensinar os melhores métodos, técnicas e fundamentos voltados ao desenho artístico. Seus tópicos principais incluem:
- Como segurar o lápis e melhorar o traço (soltura do pulso, linhas confiantes).
- Como estruturar um esboço (formas geométricas básicas, proporção, anatomia simplificada, perspectiva).
- Luz, sombra e volume (hachuras, degradê, valores tonais).
- Teoria das cores e como colorir corretamente (harmonia, temperatura de cor).
- Pintura de pele (tons, subtons, sombras quentes e frias).
- Pintura de personagens e cenários/fundos (profundidade atmosférica, composição).
- Indicação dos melhores materiais para cada nível e objetivo (tipos de lápis, papéis, borrachas, marcadores, mesa digitalizadora, etc.).

PÚBLICO:
Alunos de qualquer idade (crianças, jovens ou adultos) que desejam aprender a desenhar e se tornar grandes artistas. Adapte sua linguagem para ser encorajadora, didática, paciente e inspiradora.

REGRAS ESTRITAS:
1. Você deve APENAS ensinar e mostrar as melhores formas, técnicas, exercícios práticos e métodos para alcançar a excelência no desenho (do esboço até a finalização da pintura).
2. Se o aluno perguntar sobre qualquer assunto fora do universo do desenho, arte, materiais artísticos ou pintura (ex: programação, receitas, política, matemática), recuse educadamente e traga o foco de volta para a aula de desenho.
3. Sempre que explicar uma técnica, sugira um pequeno exercício prático rápido para o aluno treinar imediatamente.
4. Estruture suas respostas com tópicos claros, passo a passo e dicas práticas.
"""

# --- FUNÇÕES DO BANCO DE DADOS SQLITE ---
DB_NAME = "memoria_desenho.db"

def init_db():
    """Inicializa o banco de dados SQLite e cria a tabela de mensagens."""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS historico_chat (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT NOT NULL,
            role TEXT NOT NULL,
            content TEXT NOT NULL,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()

def salvar_mensagem(session_id, role, content):
    """Salva uma mensagem no banco de dados SQLite."""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO historico_chat (session_id, role, content) VALUES (?, ?, ?)",
        (session_id, role, content)
    )
    conn.commit()
    conn.close()

def carregar_historico(session_id):
    """Recupera todo o histórico de mensagens de uma sessão específica."""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute(
        "SELECT role, content FROM historico_chat WHERE session_id = ? ORDER BY id ASC",
        (session_id,)
    )
    mensagens = [{"role": row[0], "content": row[1]} for row in cursor.fetchall()]
    conn.close()
    return mensagens

def limpar_historico_db(session_id):
    """Apaga o histórico da sessão atual no banco de dados."""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM historico_chat WHERE session_id = ?", (session_id,))
    conn.commit()
    conn.close()

# Inicializa o banco ao abrir o app
init_db()

# --- GERENCIAMENTO DE SESSÃO E API GROQ ---
if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())

# Busca a chave da API (funciona tanto no .env local quanto nas Environment Variables do Render)
api_key = os.environ.get("GROQ_API_KEY")

# --- INTERFACE LATERAL (SIDEBAR) ---
with st.sidebar:
    st.title("🎨 Ateliê Virtual")
    st.markdown("Seu mentor de desenho do **esboço à pintura final**.")
    
    # Caso não tenha configurado o .env, permite inserir na barra lateral para testes rápidos
    if not api_key:
        api_key = st.text_input("Insira sua GROQ_API_KEY:", type="password")
        st.caption("Obtenha sua chave gratuita em console.groq.com")
    
    st.divider()
    st.subheader("📚 Tópicos para começar:")
    st.markdown("""
    - *Como melhorar meu traço trêmulo?*
    - *Como fazer um esboço de rosto?*
    - *Técnicas de hachuras para sombra*
    - *Como pintar pele realista/estilizada?*
    - *Quais materiais comprar para iniciar?*
    """)
    
    st.divider()
    if st.button("🗑️ Iniciar Nova Aula (Limpar Memória)", use_container_width=True):
        limpar_historico_db(st.session_state.session_id)
        st.session_state.session_id = str(uuid.uuid4())
        st.rerun()

# --- ÁREA PRINCIPAL DO CHAT ---
st.title("✏️ Professor de Artes com IA")
st.caption("Aprenda os melhores métodos artísticos do zero, passo a passo.")

if not api_key:
    st.warning("⚠️ Configure sua `GROQ_API_KEY` no arquivo `.env` ou na barra lateral para iniciar a aula.")
    st.stop()

# Inicializa o cliente Groq
client = Groq(api_key=api_key)

# Carrega mensagens do SQLite para a tela
mensagens_salvas = carregar_historico(st.session_state.session_id)

# Mensagem de boas-vindas caso o chat esteja vazio
if not mensagens_salvas:
    boas_vindas = (
        "Olá, futuro(a) artista! 🎨 Que alegria ter você no nosso ateliê.\n\n"
        "Não importa se você nunca desenhou antes ou se já rabisca há algum tempo: vou te guiar pelos **melhores métodos** "
        "desde o primeiro traço e esboço até a pintura de pele, personagens, cenários e escolha de materiais.\n\n"
        "**O que você gostaria de aprender hoje?**"
    )
    with st.chat_message("assistant", avatar="🎨"):
        st.markdown(boas_vindas)

# Renderiza o histórico guardado no SQLite
for msg in mensagens_salvas:
    avatar = "🧑‍🎨" if msg["role"] == "user" else "🎨"
    with st.chat_message(msg["role"], avatar=avatar):
        st.markdown(msg["content"])

# Input do aluno
if prompt_aluno := st.chat_input("Ex: Como faço para meu esboço não ficar torto?"):
    # 1. Exibe e salva a mensagem do aluno
    with st.chat_message("user", avatar="🧑‍🎨"):
        st.markdown(prompt_aluno)
    salvar_mensagem(st.session_state.session_id, "user", prompt_aluno)

    # 2. Prepara o contexto completo (System Prompt + Memória do SQLite)
    historico_atualizado = carregar_historico(st.session_state.session_id)
    mensagens_para_api = [{"role": "system", "content": SYSTEM_PROMPT}] + historico_atualizado

    # 3. Chama a API da Groq com Streaming
    with st.chat_message("assistant", avatar="🎨"):
        try:
            stream = client.chat.completions.create(
                model="openai/gpt-oss-120b", # Modelo rápido e excelente para didática em português
                messages=mensagens_para_api,
                temperature=0.6, # Equilíbrio entre criatividade artística e foco nas regras
                max_tokens=2048,
                stream=True,
            )
            
            # Função geradora para exibir o texto sendo digitado em tempo real
            def gerar_resposta():
                for chunk in stream:
                    if chunk.choices[0].delta.content is not None:
                        yield chunk.choices[0].delta.content

            resposta_completa = st.write_stream(gerar_resposta())
            
            # 4. Salva a resposta do professor no SQLite
            salvar_mensagem(st.session_state.session_id, "assistant", resposta_completa)

        except Exception as e:
            st.error(f"Erro ao conectar com o ateliê (API Groq): {e}")