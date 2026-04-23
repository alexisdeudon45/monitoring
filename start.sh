#!/usr/bin/env bash
# ─────────────────────────────────────────────────────────────────────────────
#  start.sh — Démarrage du Multi-Agent Monitoring Platform
#  Vérifie : venv · requirements · .env · API Anthropic · tests · serveur
# ─────────────────────────────────────────────────────────────────────────────
set -euo pipefail

VENV_DIR=".venv"
PYTHON="$VENV_DIR/bin/python"
PIP="$VENV_DIR/bin/pip"
REQUIREMENTS="requirements.txt"
ENV_FILE=".env"

# Couleurs
RED='\033[0;31m'; GREEN='\033[0;32m'; YELLOW='\033[1;33m'
BLUE='\033[1;34m'; BOLD='\033[1m'; RESET='\033[0m'

ok()   { echo -e "  ${GREEN}✓${RESET}  $*"; }
warn() { echo -e "  ${YELLOW}⚠${RESET}  $*"; }
fail() { echo -e "  ${RED}✗${RESET}  $*"; }
info() { echo -e "  ${BLUE}→${RESET}  $*"; }
header() { echo -e "\n${BOLD}${BLUE}══ $* ══${RESET}"; }

# ─── Répertoire de travail ────────────────────────────────────────────────────
cd "$(dirname "$0")"

header "ENVIRONNEMENT"

# ── 1. Python système ─────────────────────────────────────────────────────────
PY_BIN=$(command -v python3 || true)
if [ -z "$PY_BIN" ]; then
    fail "python3 introuvable — installe Python 3.10+"
    exit 1
fi
PY_VER=$("$PY_BIN" --version 2>&1 | awk '{print $2}')
ok "Python système : $PY_VER ($PY_BIN)"

# ── 2. Venv ───────────────────────────────────────────────────────────────────
if [ ! -d "$VENV_DIR" ]; then
    info "Création du venv ($VENV_DIR)…"
    "$PY_BIN" -m venv "$VENV_DIR"
    ok "Venv créé"
else
    ok "Venv trouvé : $VENV_DIR"
fi

VENV_VER=$("$PYTHON" --version 2>&1 | awk '{print $2}')
ok "Python venv   : $VENV_VER"

# ── 3. Requirements ───────────────────────────────────────────────────────────
header "DÉPENDANCES"

if [ ! -f "$REQUIREMENTS" ]; then
    fail "$REQUIREMENTS introuvable"
    exit 1
fi

info "Vérification des packages…"
OUTDATED=$("$PIP" install -r "$REQUIREMENTS" --dry-run --quiet 2>&1 | grep "^Would install" || true)

if [ -n "$OUTDATED" ]; then
    warn "Packages à installer/mettre à jour détectés — installation en cours…"
    "$PIP" install -r "$REQUIREMENTS" --quiet
    ok "Requirements installés/mis à jour"
else
    ok "Tous les requirements sont satisfaits"
fi

# Vérifie les SDKs critiques
"$PYTHON" -c "
import anthropic, langchain_anthropic, crewai, langgraph, fastapi, sqlalchemy
print(f'  \033[0;32m✓\033[0m  anthropic          {anthropic.__version__}')
print(f'  \033[0;32m✓\033[0m  langchain-anthropic {langchain_anthropic.__version__}')
print(f'  \033[0;32m✓\033[0m  crewai             {crewai.__version__}')
print(f'  \033[0;32m✓\033[0m  fastapi            {fastapi.__version__}')
print(f'  \033[0;32m✓\033[0m  sqlalchemy         {sqlalchemy.__version__}')
"

# ── 4. Fichier .env ───────────────────────────────────────────────────────────
header "CONFIGURATION"

if [ ! -f "$ENV_FILE" ]; then
    warn ".env absent — copie depuis .env.example"
    cp .env.example "$ENV_FILE"
    fail "Remplis ANTHROPIC_API_KEY dans .env puis relance start.sh"
    exit 1
fi
ok ".env présent"

# Vérifie que la clé Anthropic est définie
ANTHROPIC_KEY=$(grep "^ANTHROPIC_API_KEY=" "$ENV_FILE" | cut -d= -f2- | tr -d '"' | tr -d "'" | xargs)
if [ -z "$ANTHROPIC_KEY" ]; then
    fail "ANTHROPIC_API_KEY vide dans .env"
    echo -e "     Obtiens ta clé sur : https://console.anthropic.com/settings/keys"
    exit 1
fi
ok "ANTHROPIC_API_KEY définie (${ANTHROPIC_KEY:0:12}…)"

ANTHROPIC_MODEL=$(grep "^ANTHROPIC_MODEL=" "$ENV_FILE" | cut -d= -f2- | tr -d '"' | tr -d "'" | xargs || echo "claude-sonnet-4-6")
ok "Modèle configuré  : $ANTHROPIC_MODEL"

# ── 5. Connectivité API Anthropic ─────────────────────────────────────────────
header "CONNECTIVITÉ ANTHROPIC"

CONN_RESULT=$("$PYTHON" -c "
import sys; sys.path.insert(0,'.')
from skills.llm_factory import check_connectivity
import json
r = check_connectivity()
print(json.dumps(r))
" 2>/dev/null)

CONN_STATUS=$(echo "$CONN_RESULT" | python3 -c "import sys,json; d=json.load(sys.stdin); print(d.get('status','error'))")

if [ "$CONN_STATUS" = "ok" ]; then
    SDK_VER=$(echo "$CONN_RESULT" | python3 -c "import sys,json; d=json.load(sys.stdin); print(d.get('sdk_version','?'))")
    MODEL_COUNT=$(echo "$CONN_RESULT" | python3 -c "import sys,json; d=json.load(sys.stdin); print(len(d.get('models',[])))")
    ok "API Anthropic accessible (SDK $SDK_VER)"
    ok "$MODEL_COUNT modèles disponibles"
    echo ""
    echo "$CONN_RESULT" | python3 -c "
import sys,json,os
d=json.load(sys.stdin)
default = d.get('default_model','')
for m in d.get('models',[]):
    marker = '  ◀ actif' if m == default else ''
    print(f'       {m}{marker}')
"
else
    ERR=$(echo "$CONN_RESULT" | python3 -c "import sys,json; d=json.load(sys.stdin); print(d.get('error','?'))")
    fail "API Anthropic inaccessible : $ERR"
    exit 1
fi

# ── 6. Tests ──────────────────────────────────────────────────────────────────
header "TESTS"

TEST_OUTPUT=$("$VENV_DIR/bin/pytest" tests/ -v --tb=short 2>&1)
TEST_RESULT=$?

if [ $TEST_RESULT -eq 0 ]; then
    PASSED=$(echo "$TEST_OUTPUT" | grep -c "PASSED" || true)
    ok "$PASSED tests passés"
else
    fail "Des tests ont échoué :"
    echo "$TEST_OUTPUT" | grep -E "FAILED|ERROR|assert" | head -10
    echo ""
    warn "Le serveur va démarrer malgré les échecs de tests"
fi

# ── 7. Base de données ────────────────────────────────────────────────────────
header "BASE DE DONNÉES"

DB_URL=$(grep "^DATABASE_URL=" "$ENV_FILE" | cut -d= -f2- | xargs || echo "sqlite+aiosqlite:///./monitoring.db")
ok "URL : $DB_URL"

# Init DB
"$PYTHON" -c "
import sys, asyncio
sys.path.insert(0,'.')
from backend.database import init_db
asyncio.run(init_db())
print('  \033[0;32m✓\033[0m  Tables initialisées')
"

# ── 8. Scripts bash ───────────────────────────────────────────────────────────
header "SCRIPTS DE COLLECTE"

SCRIPT_ERRORS=0
for script in scripts/collect_*.sh; do
    NAME=$(basename "$script")
    if bash "$script" > /dev/null 2>&1; then
        ok "$NAME"
    else
        warn "$NAME — erreur (vérifier les dépendances système)"
        SCRIPT_ERRORS=$((SCRIPT_ERRORS + 1))
    fi
done
[ $SCRIPT_ERRORS -gt 0 ] && warn "$SCRIPT_ERRORS script(s) en erreur (non bloquant)"

# ── 9. Démarrage du serveur ───────────────────────────────────────────────────
API_HOST=$(grep "^API_HOST=" "$ENV_FILE" | cut -d= -f2- | xargs || echo "0.0.0.0")
API_PORT=$(grep "^API_PORT=" "$ENV_FILE" | cut -d= -f2- | xargs || echo "8000")

header "DÉMARRAGE"
echo ""
echo -e "  ${BOLD}URL     :${RESET} http://${API_HOST}:${API_PORT}"
echo -e "  ${BOLD}Docs    :${RESET} http://${API_HOST}:${API_PORT}/docs"
echo -e "  ${BOLD}Modèle  :${RESET} $ANTHROPIC_MODEL"
echo -e "  ${BOLD}Arrêt   :${RESET} Ctrl+C"
echo ""

exec "$VENV_DIR/bin/uvicorn" backend.api:app \
    --host "$API_HOST" \
    --port "$API_PORT" \
    --reload \
    --log-level info
