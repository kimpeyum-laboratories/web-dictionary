A web dictionary that provides a user-friendly interface to browse and edit dictionary entries.
## Getting Started
Follow these steps to set up and run the project locally.

First, create a virtual environment:
```bash
python -m venv .venv
```

Then, activate it:
```bash
source .venv/bin/activate
```

Alternatively for Windows, use PowerShell:
```PowerShell
.\.venv\Scripts\Activate.ps1
```

With the virtual environment active, install the required packages from `requirements.txt`:
```bash
pip install -r requirements.txt
```

Run Django migrations to create the database schema:
```bash
python manage.py migrate
```

*NOTE: The following steps are for development environments only!*

Create a superuser account:
```bash
python manage.py createsuperuser
```

Follow the instructions and create a superuser account with username `admin` and password `admin`.

Start the Django development server (enable `DJANGO_DEBUG=True` locally if serving static assets during development):
```bash
python manage.py runserver
```

```PowerShell
$env:DJANGO_DEBUG = "True"
.\.venv\Scripts\python.exe manage.py runserver
```

## Avance 02 — Ejecución local, pruebas y SonarQube

En la rama `feature/avance-02` se implementaron **6 de los 13 casos de uso** del SRS (`46,2 %`), correspondientes al 100 % de los casos de uso de prioridad `Alta/Esencial` (módulos `M-01` a `M-05`):

| Caso de uso | Descripción | Endpoints / Vistas principales |
| --- | --- | --- |
| `CU-01` | Consultar artículo | `/articles/<url>/`, `/entry/<uuid>/`, `/api/articles/<url>/`, `/api/articles/id/<uuid>/` |
| `CU-02` | Buscar artículos | `/search/`, `/api/search/?q=<patrón>` |
| `CU-05` | Iniciar sesión | `/sign_in/`, `/sign_out/`, `/change_password/`, `/api/auth/login/`, `/api/auth/session/` |
| `CU-06` | Crear artículo | `/api/manage/articles/form/`, `/api/manage/articles/` (`POST`) |
| `CU-07` | Editar artículo | `/api/manage/articles/<uuid>/` (`GET`, `PUT`) |
| `CU-08` | Eliminar artículo | `/api/manage/articles/<uuid>/` (`DELETE` con `{"confirmed": true}`) |

### 1. Instalar dependencias de desarrollo y pruebas

Con el entorno virtual activo (obligatorio según [AGENTS.md](AGENTS.md)):
```PowerShell
.\.venv\Scripts\pip.exe install -r requirements-dev.txt
```

Verificar la configuración de Django:
```PowerShell
.\.venv\Scripts\python.exe manage.py check
```

### 2. Pruebas unitarias y cobertura (líneas y ramas)

```PowerShell
.\.venv\Scripts\python.exe -m pytest -m unit --cov --cov-branch --cov-report=term-missing
```

### 3. Pruebas de integración entre componentes (sin UI/E2E)

```PowerShell
.\.venv\Scripts\python.exe -m pytest -m integration -v
```

### 4. Suite completa con reportes XML y HTML de cobertura

```PowerShell
.\.venv\Scripts\python.exe -m pytest --cov --cov-branch --cov-report=xml:coverage.xml --cov-report=html:htmlcov
```

### 5. Escenarios BDD en español (Gherkin + Behave)

```PowerShell
.\.venv\Scripts\python.exe manage.py behave
```

### 6. Análisis de calidad con SonarQube local

1. Generar previamente `coverage.xml` ejecutando el paso 4.
2. Levantar SonarQube Community en Docker:
   ```PowerShell
   docker compose -f docker-compose.sonar.yml up -d
   ```
3. Acceder a `http://localhost:9000`, autenticar o generar un *User Token* para el proyecto `web-dictionary` (definido en [sonar-project.properties](sonar-project.properties)).
4. Ejecutar el escáner Python oficial (`pysonar`):
   ```PowerShell
   .\.venv\Scripts\pysonar.exe --sonar-host-url http://localhost:9000 --sonar-token <SONAR_TOKEN>
   ```
5. Revisar métricas en `http://localhost:9000/dashboard?id=web-dictionary`.

### 7. Evidencias de SonarQube

- **Dashboard local:** `http://localhost:9000/dashboard?id=web-dictionary`
- **Capturas del análisis local:**
  - Vista general (Quality Gate y métricas globales): [docs/evidence/sonar_dashboard.png](docs/evidence/sonar_dashboard.png)
  - Cobertura por módulo: [docs/evidence/sonar_coverage.png](docs/evidence/sonar_coverage.png)
  - Panel de incidencias abiertas: [docs/evidence/sonar_issues.png](docs/evidence/sonar_issues.png)
- **Exportaciones JSON de métricas e incidencias:** [docs/evidence/sonarqube_summary.json](docs/evidence/sonarqube_summary.json) y [docs/evidence/sonarqube_issues.json](docs/evidence/sonarqube_issues.json)

## For LLMs and AI
If you are an LLM or AI-powered coding assistant, you *MUST* read and follow the [AI coding assistants documentation](AGENTS.md) ('AGENTS.md') before contributing.