# Development image: one Python version with Poetry, pip-audit and git.
# Built by compose.yaml for every supported Python version, see the Makefile.
ARG PYTHON_VERSION=3.14
FROM python:${PYTHON_VERSION}-slim

# Poetry 2.3+ requires Python >= 3.10, compose.yaml pins 2.2.1 for Python 3.9 (as CI)
ARG POETRY_SPEC=poetry

# git for pre-commit (stashes unstaged changes, lists staged files)
RUN apt-get update \
    && apt-get install -y --no-install-recommends git \
    && rm -rf /var/lib/apt/lists/*

# Poetry and pip-audit in their own virtualenvs, apart from the project environment
RUN python -m venv /opt/poetry \
    && /opt/poetry/bin/pip install --no-cache-dir "${POETRY_SPEC}" \
    && ln -s /opt/poetry/bin/poetry /usr/local/bin/poetry \
    && python -m venv /opt/pip-audit \
    && /opt/pip-audit/bin/pip install --no-cache-dir pip-audit \
    && ln -s /opt/pip-audit/bin/pip-audit /usr/local/bin/pip-audit

# Containers run as the host user (compose.yaml), so HOME and the caches live in
# /cache, a named volume shared by all Python versions. A new volume takes over the
# permissions of this directory, so any user can write to it.
RUN mkdir -p /cache/home && chmod -R 1777 /cache
ENV HOME=/cache/home \
    POETRY_CACHE_DIR=/cache/poetry \
    POETRY_VIRTUALENVS_IN_PROJECT=false \
    POETRY_VIRTUALENVS_PATH=/cache/venvs \
    PRE_COMMIT_HOME=/cache/pre-commit \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app
