"""
Text-to-SQL AI Agent — JK Data Lab
Plain English → SQL → Results using Ollama LLM on LAN Network
Supports: PostgreSQL, MySQL, SQLite, MSSQL, Oracle
Author: Kinjal Jayswal | JK Data Lab
Website: https://www.jkdatalab.com
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import requests
import json
import re
import time
from datetime import datetime

# Database connectors
try:
    import psycopg2
    POSTGRES_AVAILABLE = True
except ImportError:
    POSTGRES_AVAILABLE = False

try:
    import mysql.connector
    MYSQL_AVAILABLE = True
except ImportError:
    MYSQL_AVAILABLE = False

try:
    import pyodbc
    MSSQL_AVAILABLE = True
except ImportError:
    MSSQL_AVAILABLE = False

import sqlite3

# ─── Page Config ─────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Text-to-SQL Agent | JK Data Lab",
    page_icon="🗄️",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
    .stApp { background-color: #0A1628; color: #ffffff; }
    h1, h2, h3 { color: #00FFD4; }
    .stButton>button {
        background: linear-gradient(135deg, #00FFD4, #00aa88);
        color: #0A1628; font-weight: bold; border-radius: 8px; border: none;
    }
    .sql-box {
        background-color: #0d1f0d;
        border: 1px solid #00FFD4;
        border-radius: 8px;
        padding: 15px;
        font-family: 'Courier New', monospace;
        font-size: 0.9rem;
        color: #00FFD4;
        white-space: pre-wrap;
    }
    .result-box {
        background: linear-gradient(135deg, #0d2040, #1a3060);
        border: 1px solid #4d9fff;
        border-radius: 10px;
        padding: 15px;
        margin: 8px 0;
    }
    .schema-box {
        background-color: #0d1525;
        border: 1px solid #4d9fff;
        border-radius: 8px;
        padding: 12px;
        font-family: monospace;
        font-size: 0.82rem;
        color: #a0cfff;
    }
    .thinking {
        background-color: #1a1a0d;
        border-left: 3px solid #ffd93d;
        border-radius: 6px;
        padding: 8px 14px;
        font-family: monospace;
        font-size: 0.82rem;
        color: #ffd93d;
        margin: 3px 0;
    }
    .success-badge {
        background: linear-gradient(135deg, #00FFD4, #00aa88);
        color: #0A1628; padding: 3px 12px;
        border-radius: 20px; font-weight: bold; font-size: 0.8rem;
    }
    .error-badge {
        background: linear-gradient(135deg, #ff6b6b, #cc3333);
        color: white; padding: 3px 12px;
        border-radius: 20px; font-weight: bold; font-size: 0.8rem;
    }
    div[data-testid="stMetricValue"] { color: #00FFD4; }
    .stTextInput input, .stTextArea textarea {
        background-color: #0d1f3a; color: white;
        border: 1px solid #4d9fff; border-radius: 6px;
    }
    section[data-testid="stSidebar"] { background-color: #080f20; }
    .stTabs [data-baseweb="tab"] { color: #00FFD4; }
</style>
""", unsafe_allow_html=True)

# ─── Session State Init ───────────────────────────────────────────────────────
if "db_connection" not in st.session_state:
    st.session_state.db_connection = None
if "db_schema" not in st.session_state:
    st.session_state.db_schema = {}
if "query_history" not in st.session_state:
    st.session_state.query_history = []
if "db_type" not in st.session_state:
    st.session_state.db_type = None
if "messages" not in st.session_state:
    st.session_state.messages = []

# ─── Ollama LLM Client ────────────────────────────────────────────────────────
def get_ollama_models(host, port):
    """Fetch available models from Ollama server."""
    try:
        url = f"http://{host}:{port}/api/tags"
        resp = requests.get(url, timeout=5)
        if resp.status_code == 200:
            models = resp.json().get("models", [])
            return [m["name"] for m in models], None
        return [], f"Status {resp.status_code}"
    except requests.exceptions.ConnectionError:
        return [], f"Cannot connect to {host}:{port}"
    except Exception as e:
        return [], str(e)


def query_ollama(host, port, model, prompt, system_prompt=""):
    """Send prompt to Ollama LLM and get response."""
    try:
        url = f"http://{host}:{port}/api/generate"
        payload = {
            "model": model,
            "prompt": prompt,
            "system": system_prompt,
            "stream": False,
            "options": {
                "temperature": 0.1,
                "top_p": 0.9,
                "num_predict": 1024,
            }
        }
        resp = requests.post(url, json=payload, timeout=120)
        if resp.status_code == 200:
            return resp.json().get("response", ""), None
        return "", f"Error {resp.status_code}: {resp.text}"
    except requests.exceptions.Timeout:
        return "", "Request timed out. Try a smaller/faster model."
    except Exception as e:
        return "", str(e)


# ─── Database Connectors ──────────────────────────────────────────────────────
def connect_database(db_type, **kwargs):
    """Connect to various database types."""
    try:
        if db_type == "SQLite":
            db_path = kwargs.get("db_path", ":memory:")
            conn = sqlite3.connect(db_path, check_same_thread=False)
            return conn, None

        elif db_type == "PostgreSQL":
            if not POSTGRES_AVAILABLE:
                return None, "psycopg2 not installed. Run: pip install psycopg2-binary"
            conn = psycopg2.connect(
                host=kwargs["host"], port=kwargs["port"],
                database=kwargs["database"],
                user=kwargs["username"], password=kwargs["password"]
            )
            return conn, None

        elif db_type == "MySQL":
            if not MYSQL_AVAILABLE:
                return None, "mysql-connector-python not installed."
            conn = mysql.connector.connect(
                host=kwargs["host"], port=kwargs["port"],
                database=kwargs["database"],
                user=kwargs["username"], password=kwargs["password"]
            )
            return conn, None

        elif db_type == "MSSQL":
            if not MSSQL_AVAILABLE:
                return None, "pyodbc not installed. Run: pip install pyodbc"
            conn_str = (
                f"DRIVER={{ODBC Driver 17 for SQL Server}};"
                f"SERVER={kwargs['host']},{kwargs['port']};"
                f"DATABASE={kwargs['database']};"
                f"UID={kwargs['username']};PWD={kwargs['password']}"
            )
            conn = pyodbc.connect(conn_str)
            return conn, None

    except Exception as e:
        return None, str(e)


def get_schema(conn, db_type):
    """Extract complete database schema."""
    schema = {}
    try:
        cursor = conn.cursor()

        if db_type == "SQLite":
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
            tables = [row[0] for row in cursor.fetchall()]
            for table in tables:
                cursor.execute(f"PRAGMA table_info({table})")
                columns = cursor.fetchall()
                cursor.execute(f"SELECT COUNT(*) FROM {table}")
                row_count = cursor.fetchone()[0]
                schema[table] = {
                    "columns": [{"name": c[1], "type": c[2], "notnull": c[3],
                                 "pk": c[5]} for c in columns],
                    "row_count": row_count
                }

        elif db_type == "PostgreSQL":
            cursor.execute("""
                SELECT table_name FROM information_schema.tables
                WHERE table_schema = 'public' AND table_type = 'BASE TABLE'
                ORDER BY table_name
            """)
            tables = [row[0] for row in cursor.fetchall()]
            for table in tables:
                cursor.execute(f"""
                    SELECT column_name, data_type, is_nullable, column_default
                    FROM information_schema.columns
                    WHERE table_name = '{table}' AND table_schema = 'public'
                    ORDER BY ordinal_position
                """)
                columns = cursor.fetchall()
                cursor.execute(f"SELECT COUNT(*) FROM {table}")
                row_count = cursor.fetchone()[0]
                schema[table] = {
                    "columns": [{"name": c[0], "type": c[1],
                                 "nullable": c[2], "default": c[3]} for c in columns],
                    "row_count": row_count
                }

        elif db_type == "MySQL":
            cursor.execute("SHOW TABLES")
            tables = [row[0] for row in cursor.fetchall()]
            for table in tables:
                cursor.execute(f"DESCRIBE {table}")
                columns = cursor.fetchall()
                cursor.execute(f"SELECT COUNT(*) FROM {table}")
                row_count = cursor.fetchone()[0]
                schema[table] = {
                    "columns": [{"name": c[0], "type": c[1], "null": c[2],
                                 "key": c[3], "default": c[4]} for c in columns],
                    "row_count": row_count
                }

        elif db_type == "MSSQL":
            cursor.execute("""
                SELECT TABLE_NAME FROM INFORMATION_SCHEMA.TABLES
                WHERE TABLE_TYPE = 'BASE TABLE'
            """)
            tables = [row[0] for row in cursor.fetchall()]
            for table in tables:
                cursor.execute(f"""
                    SELECT COLUMN_NAME, DATA_TYPE, IS_NULLABLE
                    FROM INFORMATION_SCHEMA.COLUMNS
                    WHERE TABLE_NAME = '{table}'
                    ORDER BY ORDINAL_POSITION
                """)
                columns = cursor.fetchall()
                schema[table] = {
                    "columns": [{"name": c[0], "type": c[1],
                                 "nullable": c[2]} for c in columns],
                    "row_count": "N/A"
                }

        cursor.close()
    except Exception as e:
        schema["_error"] = str(e)
    return schema


def execute_query(conn, sql, db_type):
    """Execute SQL query and return DataFrame."""
    try:
        df = pd.read_sql_query(sql, conn)
        return df, None
    except Exception as e:
        return None, str(e)


def schema_to_text(schema):
    """Convert schema dict to readable text for LLM."""
    lines = []
    for table, info in schema.items():
        if table == "_error":
            continue
        cols = ", ".join([f"{c['name']} ({c['type']})"
                         for c in info.get("columns", [])])
        row_count = info.get("row_count", "?")
        lines.append(f"Table: {table} ({row_count} rows)\n  Columns: {cols}")
    return "\n\n".join(lines)


def build_sql_prompt(question, schema_text, db_type):
    """Build the prompt for SQL generation."""
    system = f"""You are an expert {db_type} SQL query generator.
Your job is to convert natural language questions into accurate SQL queries.

Rules:
1. Return ONLY the SQL query — no explanation, no markdown, no backticks
2. Use proper {db_type} syntax
3. Always use table and column names exactly as shown in the schema
4. For aggregations, always use aliases (e.g., COUNT(*) as total)
5. Limit results to 100 rows unless user asks for more (use LIMIT 100)
6. For date comparisons use proper {db_type} date functions
7. Never use DROP, DELETE, UPDATE, INSERT, ALTER — read-only queries only

Database Schema:
{schema_text}

Return only the SQL query, nothing else."""

    prompt = f"Question: {question}\nSQL Query:"
    return system, prompt


def extract_sql(text):
    """Extract clean SQL from LLM response."""
    text = text.strip()
    # Remove markdown code blocks
    text = re.sub(r'```sql\s*', '', text, flags=re.IGNORECASE)
    text = re.sub(r'```\s*', '', text)
    # Remove "SQL:" prefix
    text = re.sub(r'^SQL\s*Query\s*:\s*', '', text, flags=re.IGNORECASE)
    text = re.sub(r'^SQL\s*:\s*', '', text, flags=re.IGNORECASE)
    # Get first statement only
    lines = [l for l in text.strip().split('\n') if l.strip()]
    sql_lines = []
    for line in lines:
        if line.strip().startswith('--'):
            continue
        sql_lines.append(line)
        if ';' in line:
            break
    return '\n'.join(sql_lines).rstrip(';').strip()


def auto_visualize(df):
    """Automatically choose best chart type for data."""
    if df is None or df.empty or len(df.columns) < 2:
        return None

    numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    text_cols = df.select_dtypes(include=['object']).columns.tolist()
    date_cols = df.select_dtypes(include=['datetime']).columns.tolist()

    if not numeric_cols:
        return None

    fig = None
    try:
        if len(df) <= 2 and len(numeric_cols) >= 1:
            # Single row — metric cards, no chart needed
            return None

        elif date_cols and numeric_cols:
            # Time series
            fig = px.line(df, x=date_cols[0], y=numeric_cols[0],
                         title=f"{numeric_cols[0]} over {date_cols[0]}",
                         color_discrete_sequence=["#00FFD4"])

        elif text_cols and numeric_cols and len(df) <= 30:
            if len(df) <= 8:
                # Pie chart for small categories
                fig = px.pie(df, values=numeric_cols[0], names=text_cols[0],
                            color_discrete_sequence=px.colors.sequential.Teal,
                            hole=0.4)
            else:
                # Bar chart for more categories
                fig = px.bar(df.head(20), x=text_cols[0], y=numeric_cols[0],
                            color=numeric_cols[0], color_continuous_scale="teal",
                            text=numeric_cols[0])
                fig.update_traces(texttemplate="%{text:,.0f}", textposition="outside")
                fig.update_coloraxes(showscale=False)

        elif len(numeric_cols) >= 2 and len(df) > 5:
            # Scatter plot
            fig = px.scatter(df, x=numeric_cols[0], y=numeric_cols[1],
                           color_discrete_sequence=["#00FFD4"],
                           trendline="ols" if len(df) > 10 else None)

        elif numeric_cols and len(df) > 5:
            # Distribution histogram
            fig = px.histogram(df, x=numeric_cols[0],
                             color_discrete_sequence=["#00FFD4"])

        if fig:
            fig.update_layout(
                paper_bgcolor="#0A1628", plot_bgcolor="#0d1f3a",
                font=dict(color="white", size=11),
                margin=dict(l=15, r=15, t=45, b=15),
                height=380
            )
    except Exception:
        return None

    return fig


# ─── Demo SQLite Database ─────────────────────────────────────────────────────
def create_demo_db():
    """Create a rich demo SQLite database."""
    conn = sqlite3.connect(":memory:", check_same_thread=False)
    cursor = conn.cursor()

    np.random.seed(42)

    # Clients table
    cursor.execute("""
        CREATE TABLE clients (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            email TEXT UNIQUE,
            country TEXT,
            industry TEXT,
            created_date DATE,
            is_active INTEGER DEFAULT 1
        )
    """)

    clients_data = [
        (1,"TechCorp USA","tech@techcorp.com","USA","Technology","2024-01-15",1),
        (2,"FinTech London","info@fintech.co.uk","UK","Finance","2024-02-20",1),
        (3,"StartupBerlin","hello@startup.de","Germany","Technology","2024-03-10",1),
        (4,"RetailChain Dubai","contact@retail.ae","UAE","Retail","2024-04-05",1),
        (5,"HealthAI Singapore","health@ai.sg","Singapore","Healthcare","2024-05-12",1),
        (6,"EduTech Canada","edu@tech.ca","Canada","Education","2024-06-18",1),
        (7,"LogisticsCo Australia","ops@logistics.au","Australia","Logistics","2024-07-22",0),
        (8,"BankingGroup NYC","bank@group.com","USA","Finance","2024-08-30",1),
    ]
    cursor.executemany("INSERT INTO clients VALUES (?,?,?,?,?,?,?)", clients_data)

    # Projects table
    cursor.execute("""
        CREATE TABLE projects (
            id INTEGER PRIMARY KEY,
            client_id INTEGER,
            title TEXT,
            service_type TEXT,
            start_date DATE,
            end_date DATE,
            status TEXT,
            budget REAL,
            actual_cost REAL,
            hours INTEGER,
            rating REAL,
            FOREIGN KEY (client_id) REFERENCES clients(id)
        )
    """)

    services = ["RAG Chatbot", "ML Model", "NLP Solution",
                "Dashboard", "Data Pipeline", "AI Agent", "Automation"]
    statuses = ["Completed", "Completed", "Completed", "In Progress", "Cancelled"]
    projects = []
    for i in range(1, 81):
        client_id = np.random.randint(1, 9)
        service = np.random.choice(services)
        days_ago = np.random.randint(10, 500)
        start = datetime(2024, 1, 1) + pd.Timedelta(days=int(np.random.randint(0, 500)))
        duration = np.random.randint(7, 90)
        end = start + pd.Timedelta(days=duration)
        status = np.random.choice(statuses, p=[0.65, 0.10, 0.05, 0.15, 0.05])
        budget = round(float(np.random.lognormal(7.5, 0.6)), 2)
        cost = round(budget * float(np.random.uniform(0.6, 1.1)), 2)
        hours = int(np.random.randint(20, 300))
        rating = round(float(np.random.choice([3,4,4,5,5,5])), 1)
        projects.append((i, int(client_id), f"{service} Project #{i}",
                        service, str(start.date()), str(end.date()),
                        status, budget, cost, hours, rating))
    cursor.executemany("INSERT INTO projects VALUES (?,?,?,?,?,?,?,?,?,?,?)", projects)

    # Invoices table
    cursor.execute("""
        CREATE TABLE invoices (
            id INTEGER PRIMARY KEY,
            project_id INTEGER,
            client_id INTEGER,
            invoice_date DATE,
            due_date DATE,
            amount REAL,
            paid_amount REAL,
            status TEXT,
            payment_method TEXT,
            FOREIGN KEY (project_id) REFERENCES projects(id),
            FOREIGN KEY (client_id) REFERENCES clients(id)
        )
    """)

    pay_methods = ["Bank Transfer", "Wise", "Payoneer", "Credit Card", "Crypto"]
    inv_statuses = ["Paid", "Paid", "Paid", "Pending", "Overdue"]
    invoices = []
    for i in range(1, 101):
        proj_id = np.random.randint(1, 81)
        client_id = np.random.randint(1, 9)
        inv_date = datetime(2024, 1, 1) + pd.Timedelta(days=int(np.random.randint(0, 600)))
        due_date = inv_date + pd.Timedelta(days=30)
        amount = round(float(np.random.lognormal(7.2, 0.7)), 2)
        status = np.random.choice(inv_statuses, p=[0.65, 0.10, 0.05, 0.15, 0.05])
        paid = amount if status == "Paid" else round(amount * float(np.random.uniform(0, 0.5)), 2)
        invoices.append((i, int(proj_id), int(client_id),
                        str(inv_date.date()), str(due_date.date()),
                        amount, paid, status,
                        np.random.choice(pay_methods)))
    cursor.executemany("INSERT INTO invoices VALUES (?,?,?,?,?,?,?,?,?)", invoices)

    # Team table
    cursor.execute("""
        CREATE TABLE team_members (
            id INTEGER PRIMARY KEY,
            name TEXT,
            role TEXT,
            hourly_rate REAL,
            skills TEXT,
            joined_date DATE,
            is_active INTEGER
        )
    """)
    cursor.executemany("INSERT INTO team_members VALUES (?,?,?,?,?,?,?)", [
        (1,"Kinjal Jayswal","Lead Data Scientist",75,"Python,ML,NLP,RAG","2024-01-01",1),
        (2,"Jayantkumar Jayswal","Technical Advisor",80,"Python,Cloud,Architecture","2024-01-01",1),
        (3,"Alice Dev","ML Engineer",55,"TensorFlow,PyTorch,Python","2024-03-15",1),
        (4,"Bob Analytics","Data Analyst",40,"SQL,PowerBI,Excel","2024-04-01",1),
        (5,"Carol NLP","NLP Specialist",60,"BERT,spaCy,LangChain","2024-06-01",0),
    ])

    conn.commit()
    return conn


# ─── Sidebar ─────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## 🗄️ Database Connection")
    st.markdown("---")

    db_type = st.selectbox("Database Type", [
        "SQLite (Demo)", "PostgreSQL", "MySQL", "MSSQL (SQL Server)"
    ])

    if db_type == "SQLite (Demo)":
        st.info("📦 Uses built-in demo database with sample business data.")
        sqlite_option = st.radio("SQLite Source", ["Demo Database", "Upload .db file"])
        if sqlite_option == "Upload .db file":
            db_file = st.file_uploader("Upload SQLite file", type=["db", "sqlite", "sqlite3"])

    else:
        st.markdown("### 🔗 Connection Details")
        db_host = st.text_input("Host / IP", value="192.168.1.100",
                               help="Master PC IP on LAN network")
        db_port = st.number_input("Port", value=5432 if "PostgreSQL" in db_type
                                  else 3306 if "MySQL" in db_type else 1433,
                                  min_value=1, max_value=65535)
        db_name = st.text_input("Database Name", value="mydb")
        db_user = st.text_input("Username", value="admin")
        db_pass = st.text_input("Password", type="password")

    if st.button("🔌 Connect to Database", type="primary"):
        with st.spinner("Connecting..."):
            if db_type == "SQLite (Demo)":
                conn = create_demo_db()
                st.session_state.db_connection = conn
                st.session_state.db_type = "SQLite"
            else:
                dtype = db_type.split()[0]
                conn, err = connect_database(
                    dtype, host=db_host, port=db_port,
                    database=db_name, username=db_user, password=db_pass
                )
                if err:
                    st.error(f"❌ {err}")
                    conn = None
                else:
                    st.session_state.db_connection = conn
                    st.session_state.db_type = dtype

            if st.session_state.db_connection:
                schema = get_schema(st.session_state.db_connection,
                                   st.session_state.db_type)
                st.session_state.db_schema = schema
                st.success(f"✅ Connected! Found {len(schema)} tables.")

    st.markdown("---")
    st.markdown("## 🤖 Ollama LLM (LAN)")
    ollama_host = st.text_input("Master PC IP", value="192.168.1.100",
                               help="IP of PC running Ollama server")
    ollama_port = st.number_input("Ollama Port", value=11434, min_value=1000)

    if st.button("🔍 Fetch Models"):
        with st.spinner("Connecting to Ollama..."):
            models, err = get_ollama_models(ollama_host, ollama_port)
            if err:
                st.error(f"❌ {err}")
                st.info("💡 Start Ollama: `ollama serve`\nThen pull a model: `ollama pull llama3`")
            else:
                st.session_state.ollama_models = models
                st.success(f"✅ Found {len(models)} models!")

    available_models = st.session_state.get("ollama_models", [
        "llama3", "llama3.1", "mistral", "codellama",
        "deepseek-coder", "qwen2.5-coder", "phi3", "gemma2"
    ])
    selected_model = st.selectbox("LLM Model", available_models)

    if not st.session_state.get("ollama_models"):
        st.caption("⚠️ Models shown are common options. Click 'Fetch Models' to load actual models from your Ollama server.")

    use_demo_llm = st.checkbox("Use Demo Mode (no Ollama needed)", value=True,
                              help="Generates SQL using pattern matching — no LLM required")

    st.markdown("---")
    if st.session_state.db_connection:
        st.markdown(f"**🟢 DB Connected:** {st.session_state.db_type}")
        st.markdown(f"**📊 Tables:** {len(st.session_state.db_schema)}")
    else:
        st.markdown("**🔴 DB:** Not connected")

    st.markdown("**🤖 LLM:** Ollama LAN")
    st.markdown("---")
    st.markdown("**🌐 [JK Data Lab](https://www.jkdatalab.com)**")

# ─── Demo SQL Generator (no LLM needed) ──────────────────────────────────────
def demo_sql_generator(question, schema):
    """Rule-based SQL for demo mode."""
    q = question.lower()
    tables = list(schema.keys())

    # Common patterns
    if "client" in q and ("top" in q or "best" in q or "most" in q):
        return """SELECT c.name, COUNT(p.id) as total_projects,
       ROUND(SUM(p.budget), 2) as total_revenue,
       ROUND(AVG(p.rating), 2) as avg_rating
FROM clients c
JOIN projects p ON c.id = p.client_id
WHERE p.status = 'Completed'
GROUP BY c.id, c.name
ORDER BY total_revenue DESC
LIMIT 10"""

    elif "revenue" in q and ("month" in q or "monthly" in q):
        return """SELECT strftime('%Y-%m', invoice_date) as month,
       COUNT(*) as invoices,
       ROUND(SUM(amount), 2) as total_revenue,
       ROUND(SUM(paid_amount), 2) as paid_amount
FROM invoices
WHERE status = 'Paid'
GROUP BY strftime('%Y-%m', invoice_date)
ORDER BY month"""

    elif "invoice" in q and ("pending" in q or "unpaid" in q or "overdue" in q):
        return """SELECT i.id, c.name as client, i.amount,
       i.paid_amount,
       ROUND(i.amount - i.paid_amount, 2) as outstanding,
       i.due_date, i.status
FROM invoices i
JOIN clients c ON i.client_id = c.id
WHERE i.status IN ('Pending', 'Overdue')
ORDER BY i.due_date ASC"""

    elif "project" in q and ("service" in q or "type" in q):
        return """SELECT service_type,
       COUNT(*) as total_projects,
       ROUND(AVG(budget), 2) as avg_budget,
       ROUND(SUM(budget), 2) as total_revenue,
       ROUND(AVG(rating), 2) as avg_rating,
       ROUND(AVG(hours), 1) as avg_hours
FROM projects
WHERE status = 'Completed'
GROUP BY service_type
ORDER BY total_revenue DESC"""

    elif "team" in q or "member" in q or "employee" in q:
        return """SELECT name, role, hourly_rate, skills,
       joined_date,
       CASE WHEN is_active = 1 THEN 'Active' ELSE 'Inactive' END as status
FROM team_members
ORDER BY hourly_rate DESC"""

    elif "total revenue" in q or "overall revenue" in q:
        return """SELECT
    ROUND(SUM(CASE WHEN status='Paid' THEN amount ELSE 0 END), 2) as total_revenue,
    ROUND(SUM(CASE WHEN status='Pending' THEN amount ELSE 0 END), 2) as pending_revenue,
    ROUND(SUM(CASE WHEN status='Overdue' THEN amount ELSE 0 END), 2) as overdue_revenue,
    COUNT(*) as total_invoices,
    ROUND(AVG(amount), 2) as avg_invoice_value
FROM invoices"""

    elif "client" in q and ("count" in q or "total" in q or "how many" in q):
        return """SELECT
    COUNT(*) as total_clients,
    SUM(CASE WHEN is_active = 1 THEN 1 ELSE 0 END) as active_clients,
    SUM(CASE WHEN is_active = 0 THEN 1 ELSE 0 END) as inactive_clients,
    COUNT(DISTINCT country) as countries
FROM clients"""

    elif "rating" in q or "review" in q or "score" in q:
        return """SELECT service_type,
       COUNT(*) as projects,
       ROUND(AVG(rating), 2) as avg_rating,
       SUM(CASE WHEN rating = 5 THEN 1 ELSE 0 END) as five_star,
       MIN(rating) as min_rating,
       MAX(rating) as max_rating
FROM projects
WHERE status = 'Completed' AND rating IS NOT NULL
GROUP BY service_type
ORDER BY avg_rating DESC"""

    elif "country" in q or "region" in q or "geography" in q:
        return """SELECT c.country,
       COUNT(DISTINCT c.id) as clients,
       COUNT(p.id) as projects,
       ROUND(SUM(p.budget), 2) as total_revenue
FROM clients c
LEFT JOIN projects p ON c.id = p.client_id
GROUP BY c.country
ORDER BY total_revenue DESC"""

    elif "in progress" in q or "active project" in q or "ongoing" in q:
        return """SELECT p.title, c.name as client,
       p.service_type, p.start_date,
       p.budget, p.hours
FROM projects p
JOIN clients c ON p.client_id = c.id
WHERE p.status = 'In Progress'
ORDER BY p.start_date DESC"""

    elif "payment" in q or "method" in q:
        return """SELECT payment_method,
       COUNT(*) as transactions,
       ROUND(SUM(amount), 2) as total_amount,
       ROUND(AVG(amount), 2) as avg_amount
FROM invoices
WHERE status = 'Paid'
GROUP BY payment_method
ORDER BY total_amount DESC"""

    else:
        # Generic overview
        return """SELECT
    (SELECT COUNT(*) FROM clients WHERE is_active=1) as active_clients,
    (SELECT COUNT(*) FROM projects WHERE status='Completed') as completed_projects,
    (SELECT COUNT(*) FROM projects WHERE status='In Progress') as ongoing_projects,
    (SELECT ROUND(SUM(amount),2) FROM invoices WHERE status='Paid') as total_revenue,
    (SELECT ROUND(AVG(rating),2) FROM projects WHERE status='Completed') as avg_rating"""


# ─── Main UI ─────────────────────────────────────────────────────────────────
st.title("🗄️ Text-to-SQL AI Agent")
st.markdown("**Plain English → SQL → Results** | Supports PostgreSQL · MySQL · SQLite · MSSQL | Ollama LAN LLM")
st.markdown("---")

# Auto-connect demo on first load
if st.session_state.db_connection is None:
    with st.spinner("Loading demo database..."):
        conn = create_demo_db()
        st.session_state.db_connection = conn
        st.session_state.db_type = "SQLite"
        st.session_state.db_schema = get_schema(conn, "SQLite")

# ─── Tabs ─────────────────────────────────────────────────────────────────────
tab1, tab2, tab3, tab4 = st.tabs([
    "💬 Ask Anything", "📋 Schema Explorer",
    "📜 Query History", "⚙️ Setup Guide"
])

# ══════════════════════════════════════════════
# TAB 1 — MAIN CHAT INTERFACE
# ══════════════════════════════════════════════
with tab1:
    # Sample questions
    st.markdown("### 💡 Quick Questions")
    sample_qs = [
        "Show top clients by revenue",
        "Monthly revenue trend",
        "List pending and overdue invoices",
        "Revenue by service type",
        "Show all team members",
        "Which country has most clients?",
        "Projects in progress",
        "Total revenue summary",
        "Best rated services",
        "Payment methods breakdown",
    ]
    cols = st.columns(5)
    selected_sample = None
    for i, q in enumerate(sample_qs):
        if cols[i % 5].button(q, key=f"sq_{i}", use_container_width=True):
            selected_sample = q

    st.markdown("---")

    # Chat history
    for msg in st.session_state.messages:
        if msg["role"] == "user":
            st.markdown(f"""
            <div style="background:linear-gradient(135deg,#0d1f3a,#1a3060);
                        border-left:3px solid #4d9fff;border-radius:10px;
                        padding:12px 16px;margin:6px 0">
                <span style="color:#4d9fff;font-weight:bold">👤 You:</span><br>
                {msg['content']}
            </div>""", unsafe_allow_html=True)

        else:
            st.markdown(f"""
            <div style="background:linear-gradient(135deg,#0d2020,#1a3030);
                        border-left:3px solid #00FFD4;border-radius:10px;
                        padding:12px 16px;margin:6px 0">
                <span style="color:#00FFD4;font-weight:bold">🤖 AI Agent:</span>
            </div>""", unsafe_allow_html=True)

            if msg.get("sql"):
                st.markdown("**📝 Generated SQL:**")
                st.markdown(f'<div class="sql-box">{msg["sql"]}</div>',
                           unsafe_allow_html=True)
                st.markdown(f"<small>⏱️ Executed in {msg.get('exec_time','?')}ms | "
                           f"📊 {msg.get('row_count','?')} rows returned</small>",
                           unsafe_allow_html=True)

            if msg.get("dataframe") is not None and not msg["dataframe"].empty:
                st.dataframe(msg["dataframe"], use_container_width=True,
                           height=min(300, 50 + len(msg["dataframe"]) * 35))

                # Download buttons
                col1, col2 = st.columns(2)
                with col1:
                    csv = msg["dataframe"].to_csv(index=False)
                    st.download_button("📥 CSV", csv,
                                      f"query_{msg.get('id','')}.csv",
                                      key=f"csv_{msg.get('id','')}")
                with col2:
                    import io
                    buf = io.BytesIO()
                    msg["dataframe"].to_excel(buf, index=False)
                    st.download_button("📥 Excel", buf.getvalue(),
                                      f"query_{msg.get('id','')}.xlsx",
                                      key=f"xl_{msg.get('id','')}")

            if msg.get("chart"):
                st.plotly_chart(msg["chart"], use_container_width=True,
                               key=f"chart_{msg.get('id','')}")

            if msg.get("error"):
                st.error(f"❌ {msg['error']}")

    # Input
    st.markdown("---")
    col1, col2 = st.columns([5, 1])
    with col1:
        user_q = st.text_input(
            "Ask your database:",
            value=selected_sample or "",
            placeholder="e.g. Show top 5 clients by total revenue",
            label_visibility="collapsed",
            key="main_input"
        )
    with col2:
        ask_btn = st.button("🚀 Ask", type="primary", use_container_width=True)

    if (ask_btn or selected_sample) and (user_q or selected_sample):
        question = user_q or selected_sample

        # Add user message
        st.session_state.messages.append({
            "role": "user", "content": question
        })

        with st.spinner("🧠 Generating SQL..."):
            schema_text = schema_to_text(st.session_state.db_schema)

            # Generate SQL
            thinking_steps = [
                "🔍 Understanding your question...",
                "📋 Analyzing database schema...",
                "🧠 Generating SQL query...",
                "✅ Executing query...",
            ]

            placeholder = st.empty()
            sql = ""
            llm_error = None

            for step in thinking_steps[:3]:
                placeholder.markdown(f'<div class="thinking">{step}</div>',
                                   unsafe_allow_html=True)
                time.sleep(0.2)

            if use_demo_llm:
                sql = demo_sql_generator(question, st.session_state.db_schema)
            else:
                system_p, prompt = build_sql_prompt(
                    question, schema_text, st.session_state.db_type)
                raw_sql, llm_error = query_ollama(
                    ollama_host, ollama_port, selected_model,
                    prompt, system_p)
                if raw_sql:
                    sql = extract_sql(raw_sql)
                else:
                    sql = demo_sql_generator(question, st.session_state.db_schema)

            placeholder.markdown(f'<div class="thinking">✅ Executing query...</div>',
                                unsafe_allow_html=True)
            time.sleep(0.15)
            placeholder.empty()

            # Execute SQL
            result_df = None
            exec_error = None
            exec_time = 0
            chart = None

            if sql and st.session_state.db_connection:
                start_t = time.time()
                result_df, exec_error = execute_query(
                    st.session_state.db_connection, sql,
                    st.session_state.db_type)
                exec_time = int((time.time() - start_t) * 1000)

                if result_df is not None and not result_df.empty:
                    chart = auto_visualize(result_df)

                # Add to history
                st.session_state.query_history.append({
                    "time": datetime.now().strftime("%H:%M:%S"),
                    "question": question,
                    "sql": sql,
                    "rows": len(result_df) if result_df is not None else 0,
                    "status": "✅" if exec_error is None else "❌"
                })

            msg_id = len(st.session_state.messages)
            st.session_state.messages.append({
                "role": "agent",
                "id": msg_id,
                "sql": sql,
                "dataframe": result_df,
                "chart": chart,
                "error": exec_error or llm_error,
                "exec_time": exec_time,
                "row_count": len(result_df) if result_df is not None else 0
            })

            st.rerun()

# ══════════════════════════════════════════════
# TAB 2 — SCHEMA EXPLORER
# ══════════════════════════════════════════════
with tab2:
    st.subheader("📋 Database Schema Explorer")

    if st.session_state.db_schema:
        schema = st.session_state.db_schema
        st.metric("Total Tables", len(schema))
        st.markdown("---")

        for table, info in schema.items():
            if table == "_error":
                st.error(info)
                continue

            with st.expander(f"📊 **{table}** — {info.get('row_count', '?')} rows"):
                cols_data = []
                for col in info.get("columns", []):
                    cols_data.append({
                        "Column": col.get("name", ""),
                        "Type": col.get("type", ""),
                        "Nullable": col.get("nullable", col.get("null", "?")),
                        "PK": "🔑" if col.get("pk") else ""
                    })
                if cols_data:
                    st.dataframe(pd.DataFrame(cols_data), use_container_width=True)

        # Schema as text
        st.markdown("---")
        st.markdown("**📄 Schema as Text (for LLM context):**")
        schema_text = schema_to_text(schema)
        st.markdown(f'<div class="schema-box">{schema_text}</div>',
                   unsafe_allow_html=True)
    else:
        st.info("Connect to a database first to see the schema.")

# ══════════════════════════════════════════════
# TAB 3 — QUERY HISTORY
# ══════════════════════════════════════════════
with tab3:
    st.subheader("📜 Query History")

    if st.session_state.query_history:
        hist_df = pd.DataFrame(st.session_state.query_history)
        st.dataframe(hist_df, use_container_width=True)

        csv = hist_df.to_csv(index=False)
        st.download_button("📥 Export History", csv, "query_history.csv")
    else:
        st.info("No queries yet. Ask something in the 'Ask Anything' tab!")

# ══════════════════════════════════════════════
# TAB 4 — SETUP GUIDE
# ══════════════════════════════════════════════
with tab4:
    st.subheader("⚙️ Setup Guide — Ollama LAN Network")

    st.markdown("""
    ## 🖥️ Master PC Setup (Ollama Server)

    ### Step 1 — Install Ollama
    ```bash
    # Windows
    winget install Ollama.Ollama

    # Linux/Mac
    curl -fsSL https://ollama.ai/install.sh | sh
    ```

    ### Step 2 — Pull Best Models for SQL
    ```bash
    # Best for SQL generation (recommended)
    ollama pull codellama          # Meta CodeLlama — great for SQL
    ollama pull deepseek-coder     # DeepSeek Coder — excellent SQL
    ollama pull qwen2.5-coder      # Qwen Coder — fast and accurate
    ollama pull llama3.1           # General purpose — good SQL
    ollama pull mistral            # Fast and capable
    ollama pull phi3               # Small but smart
    ```

    ### Step 3 — Allow LAN Access
    ```bash
    # Set Ollama to listen on all network interfaces
    # Windows — set environment variable:
    setx OLLAMA_HOST "0.0.0.0:11434"

    # Linux — edit systemd service or:
    OLLAMA_HOST=0.0.0.0:11434 ollama serve

    # Mac:
    launchctl setenv OLLAMA_HOST "0.0.0.0:11434"
    ```

    ### Step 4 — Check Firewall
    ```bash
    # Windows — allow port 11434
    netsh advfirewall firewall add rule name="Ollama" ^
          dir=in action=allow protocol=TCP localport=11434

    # Linux
    sudo ufw allow 11434
    ```

    ### Step 5 — Verify from another PC
    ```bash
    # From any PC on same network:
    curl http://192.168.1.100:11434/api/tags
    # Replace 192.168.1.100 with your master PC IP
    ```

    ---

    ## 💾 Database Setup

    ### PostgreSQL
    ```bash
    pip install psycopg2-binary
    # Connection: host=192.168.1.100 port=5432
    ```

    ### MySQL
    ```bash
    pip install mysql-connector-python
    # Connection: host=192.168.1.100 port=3306
    ```

    ### MSSQL
    ```bash
    pip install pyodbc
    # Install ODBC Driver 17 for SQL Server first
    ```

    ---

    ## 🚀 Run This App
    ```bash
    pip install -r requirements.txt
    streamlit run app.py
    # Access from any PC on LAN: http://192.168.1.X:8501
    ```

    ---

    ## 🌐 Access from LAN PC
    ```bash
    # On server PC, run:
    streamlit run app.py --server.address 0.0.0.0 --server.port 8501

    # From any LAN PC open browser:
    http://192.168.1.100:8501
    ```
    """)

# ─── Footer ──────────────────────────────────────────────────────────────────
st.markdown("---")
st.markdown(
    "🗄️ **Text-to-SQL AI Agent** | Built by "
    "**[JK Data Lab](https://www.jkdatalab.com)** | "
    "kinjal@jkdatalab.com | Ahmedabad, India"
)
