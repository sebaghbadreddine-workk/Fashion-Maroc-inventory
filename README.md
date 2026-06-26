# 👕 fashion-maroc-inventory

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue?logo=python&logoColor=white)](https://www.python.org/)
[![Flask](https://img.shields.io/badge/Flask-3.1%2B-black?logo=flask&logoColor=white)](https://flask.palletsprojects.com/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-15%2B-316192?logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS-3.0%2B-06B6D4?logo=tailwind-css&logoColor=white)](https://tailwindcss.com/)
[![Pandas](https://img.shields.io/badge/Pandas-2.0%2B-150458?logo=pandas&logoColor=white)](https://pandas.pydata.org/)
[![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-2.0%2B-red?logo=sqlalchemy&logoColor=white)](https://www.sqlalchemy.org/)

A specialized, backend-driven Stock and Inventory Management System designed to handle the fast-paced logistics of the fashion retail industry in Morocco. This application is designed with database integrity, automation, and security best practices at its core.

Rather than a basic CRUD app, **fashion-maroc-inventory** functions as a production-ready system utilizing relational database constraints, dynamic reporting API endpoints, and a dedicated ETL data pipeline for inventory onboarding.

---

## 🛠️ Key Technical Architecture & Features

### 🔄 1. Automated ETL Data Pipeline (`seed_db.py`)
To solve the cold-start problem common in retail applications, a custom seeding pipeline was developed:
* **Integrity Enforcement**: Safely tears down existing database tables in reverse foreign key constraint order to prevent orphan records.
* **Excel Data Ingestion**: Parses, cleans, and standardizes multi-table inventory profiles (categories, products, suppliers, starting stock levels, and order history) using **Pandas** & **Openpyxl**.
* **Automatic DB Sync**: Hydrates tables with proper relationships and password-hashed system users.

### 🛡️ 2. Production-Grade Security & Secrets Isolation
Following security standards, this project isolates all critical data to ensure a clean git history:
* **Secrets Management**: Sensitive database connection strings, passwords, and Flask configuration keys are fully isolated inside an ignored `.env` file via `python-dotenv`.
* **Zero Leakage**: A robust `.gitignore` setup guarantees that local environment configurations, virtual environments (`.venv`), Python binary caches (`__pycache__`), and IDE artifacts are never committed.
* **Environment Blueprint**: A template file (`.env.example`) is provided to guide other developers on required settings without exposing real credentials.

### 📊 3. Relational Database Modeling (SQLAlchemy ORM)
The database structure is designed to reflect real-world logistics:
* **Strict Schema Integrity**: Includes relations for `Categorie`, `Produit`, `Stock`, `Fournisseur`, `Commande`, and `LigneCommande` with foreign keys, cascaded updates, and custom alert thresholds.
* **Real-time Alert Engine**: Computes low-stock alerts dynamically based on custom thresholds per item location.

### 🌐 4. Extensible API Design
Features RESTful JSON endpoints (e.g. `/api/v1/alertes`) built to easily decouple the backend and feed modern analytics dashboards or third-party client integrations.

---

## 💻 Tech Stack
* **Backend Framework:** Python Flask (with Blueprints for modular design)
* **Database & ORM:** PostgreSQL + Flask-SQLAlchemy (with connection pooling)
* **Security & Auth:** Flask-Login + Werkzeug (SHA-256 password hashing)
* **Data Processing:** Pandas + Openpyxl
* **Frontend:** Tailwind CSS (Modern, responsive grid & Glassmorphism elements)

---

## 🔧 Local Setup & Installation

### 🚀 Get Started
Follow these steps in your terminal to clone the project, set up environment variables, and run the server:

```bash
# Clone & Navigate
git clone git@github.com:sebaghbadreddine-workk/Fashion-Maroc-inventory.git
cd Fashion-Maroc-inventory

# Create virtual environment
python -m venv venv

# Activate on Windows:
venv\Scripts\activate
# Activate on Mac/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Create your local .env file manually from .env.example template
# Add your local connection setup inside it:
# SECRET_KEY=your_secret_key_here
# DATABASE_URL=postgresql://username:password@localhost:5432/fashion_maroc

# Clear old tables and seed database with Excel files
python seed_db.py

# Launch development server
python run.py
```
---