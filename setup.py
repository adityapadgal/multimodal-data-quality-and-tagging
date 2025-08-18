from setuptools import setup, find_packages

setup(
    name="dataengine",
    version="1.0.0",
    description="Multimodal Data Quality & Tagging Service",
    author="DataEngine Team",
    author_email="team@dataengine.com",
    packages=find_packages(),
    python_requires=">=3.11",
    install_requires=[
        "fastapi==0.104.1",
        "uvicorn[standard]==0.24.0",
        "sqlalchemy==2.0.23",
        "psycopg2-binary==2.9.9",
        "alembic==1.12.1",
        "pydantic==2.5.0",
        "pydantic-settings==2.1.0",
        "typer==0.9.0",
        "rich==13.7.0",
        "httpx==0.25.2",
        "structlog==23.2.0",
    ],
    extras_require={
        "dev": [
            "pytest==7.4.3",
            "pytest-asyncio==0.21.1",
            "pytest-cov==4.1.0",
            "black==23.11.0",
            "isort==5.12.0",
            "flake8==6.1.0",
            "mypy==1.7.1",
        ]
    },
    entry_points={
        "console_scripts": [
            "dataengine=cli.main:app",
        ],
    },
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
    ],
)
