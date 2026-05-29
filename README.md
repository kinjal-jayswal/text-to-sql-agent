# 🗄️ Text-to-SQL AI Agent

[![Python](https://img.shields.io/badge/Python-3.9+-3776AB?style=flat&logo=python&logoColor=white)](https://python.org)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.32-FF4B4B?style=flat&logo=streamlit&logoColor=white)](https://streamlit.io)
[![Ollama](https://img.shields.io/badge/Ollama-LAN_LLM-00FFD4?style=flat)](https://ollama.ai)
[![Databases](https://img.shields.io/badge/DB-PostgreSQL%20%7C%20MySQL%20%7C%20SQLite%20%7C%20MSSQL-blue?style=flat)](https://github.com/kinjal-jayswal)
[![License](https://img.shields.io/badge/License-MIT-green?style=flat)](LICENSE)

> **Built by [JK Data Lab](https://www.jkdatalab.com) | AI & Data Science Consulting**

---

## 🎯 What Is This?

An **enterprise-grade Text-to-SQL AI Agent** that converts plain English questions into SQL queries and executes them on your database — powered by **Ollama LLM running locally on your LAN network**.

> *"Show top clients by revenue"* → generates SQL → executes → returns table + chart
> *"List all pending invoices"* → SQL → results → auto visualization
> *"Monthly revenue trend"* → SQL → line chart → insights

**100% private — your data never leaves your network!**

---

## ✨ Key Features

| Feature | Description |
|---------|-------------|
| 💬 **Plain English Input** | Ask in natural language — no SQL knowledge needed |
| 🗄️ **Multi-Database** | PostgreSQL, MySQL, SQLite, MSSQL (SQL Server) |
| 🤖 **Ollama LAN LLM** | Uses local LLM on your network — 100% private |
| 📋 **Schema Auto-Detection** | Reads tables, columns, types automatically |
| 📊 **Auto Visualization** | Generates charts based on query results |
| 📥 **Export Results** | Download as CSV or Excel |
| 📜 **Query History** | Track all queries with execution time |
| 🔒 **Read-Only Safety** | Blocks DELETE/DROP/UPDATE — query only |
| 🌐 **LAN Access** | Run on master PC, access from all LAN devices |

---

## 🏗️ Architecture

```
User (Any LAN PC)
      │ Plain English Question
      ▼
┌──────────────────────────────────────┐
│     Streamlit Web App                │
│     (runs on Master PC or Server)    │
└──────┬───────────────────┬───────────┘
       │                   │
       ▼                   ▼
┌─────────────┐   ┌─────────────────────┐
│  Ollama LLM │   │   Database Server   │
│  (LAN :11434)│  │  PostgreSQL/MySQL/  │
│  llama3,    │   │  MSSQL/SQLite       │
│  codellama, │   │  (LAN or local)     │
│  deepseek   │   └──────────┬──────────┘
└──────┬──────┘              │
       │ SQL Query           │ Execute SQL
       ▼                     ▼
   Generated SQL ──► Results + Auto Chart
```

---

## 🚀 Quick Start

### 1. Clone and Install
```bash
git clone https://github.com/kinjal-jayswal/text-to-sql-agent.git
cd text-to-sql-agent
pip install -r requirements.txt
```

### 2. Setup Ollama (Master PC)
```bash
# Install Ollama
curl -fsSL https://ollama.ai/install.sh | sh

# Pull best model for SQL
ollama pull codellama

# Allow LAN access
OLLAMA_HOST=0.0.0.0:11434 ollama serve
```

### 3. Run App
```bash
# Basic (localhost only)
streamlit run app.py

# LAN access (all devices on network can connect)
streamlit run app.py --server.address 0.0.0.0 --server.port 8501
```

### 4. Access from Any LAN PC
```
http://192.168.1.100:8501    ← replace with your master PC IP
```

---

## 🤖 Best Ollama Models for SQL

| Model | Size | SQL Quality | Speed |
|-------|------|-------------|-------|
| `codellama` | 7B | ⭐⭐⭐⭐⭐ | Fast |
| `deepseek-coder` | 6.7B | ⭐⭐⭐⭐⭐ | Fast |
| `qwen2.5-coder` | 7B | ⭐⭐⭐⭐⭐ | Very Fast |
| `llama3.1` | 8B | ⭐⭐⭐⭐ | Medium |
| `mistral` | 7B | ⭐⭐⭐⭐ | Fast |
| `phi3` | 3.8B | ⭐⭐⭐ | Very Fast |
| `llama3.1:70b` | 70B | ⭐⭐⭐⭐⭐ | Slow (needs 40GB+ RAM) |

---

## 🗄️ Supported Databases

| Database | Driver | Install |
|----------|--------|---------|
| **SQLite** | Built-in | No install needed |
| **PostgreSQL** | psycopg2 | `pip install psycopg2-binary` |
| **MySQL** | mysql-connector | `pip install mysql-connector-python` |
| **MSSQL** | pyodbc | `pip install pyodbc` + ODBC Driver 17 |
| **Oracle** | cx_Oracle | `pip install cx_Oracle` |

---

## 💬 Sample Questions

```sql
-- Revenue Analysis
"Show total revenue by month"
"Which service type earns most?"
"Top 5 clients by revenue"

-- Operations
"List all pending invoices"
"Show projects in progress"
"Which payment method is most popular?"

-- Analytics
"Average project rating by service type"
"How many clients per country?"
"Team members and their hourly rates"
```

---

## 🔒 Security Features

- ✅ **Read-only mode** — blocks DROP, DELETE, UPDATE, INSERT
- ✅ **Local LLM** — data never sent to cloud
- ✅ **Credentials not stored** — session-only
- ✅ **Query validation** — SQL sanitization
- ✅ **LAN-only access** — no public exposure

---

## 💼 Enterprise Use Cases

| Industry | Use Case |
|----------|----------|
| 🏦 **Finance** | CFO asks revenue questions without SQL |
| 🏥 **Healthcare** | Doctors query patient data naturally |
| 🛒 **Retail** | Managers analyze sales without IT |
| 🏭 **Manufacturing** | Operations queries production data |
| 📊 **Analytics** | Self-service BI for non-technical users |

---

## 🤝 Hire JK Data Lab

Need a custom Text-to-SQL system for your company?

We build:
- ✅ Custom enterprise Text-to-SQL agents
- ✅ Fine-tuned SQL models for your schema
- ✅ Integration with existing BI tools
- ✅ Multi-database support
- ✅ Role-based access control

**📧 kinjal@jkdatalab.com**
**🌐 [www.jkdatalab.com](https://www.jkdatalab.com)**
**📱 +91-9157938887**

---

<div align="center">
<b>Built with ❤️ by <a href="https://www.jkdatalab.com">JK Data Lab</a></b><br>
AI & Data Science Consulting | Ahmedabad, India<br>
<i>"Intelligent Solutions for Global Clients"</i>
</div>
