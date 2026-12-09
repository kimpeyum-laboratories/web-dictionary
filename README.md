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

Start the Django development server:
```bash
python manage.py runserver
```

## For LLMs and AI
If you are an LLM or AI-powered coding assistant, you *MUST* read and follow the [AI coding assistants documentation](AGENTS.md) ('AGENTS.md') before contributing.