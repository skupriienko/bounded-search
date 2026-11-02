#!/usr/bin/env bash
# ==============================================================================
# Bounded Search / SearchKit — Universal Installer & AI Tool Integrator
# ==============================================================================
# Installs searchkit and immediately injects the Mandatory Search Funnel Invariant
# into all major AI tools:
# - Claude Code (CLAUDE.md)
# - Gemini CLI & Antigravity (GEMINI.md, AGENTS.md)
# - Cursor (.cursorrules, .cursor/rules/bounded-search.mdc)
# - Windsurf (.windsurfrules)
# - Kilo / KiloCode (.kilo/kilo.jsonc, .kilo/rules/bounded-search.md, .kilocoderules)
# - GitHub Copilot (.github/copilot-instructions.md)
# - Aider / OpenCode (CONVENTIONS.md)
#
# Zero dependencies: Pure POSIX shell & Python Standard Library.
# ==============================================================================

set -euo pipefail

# ANSI Colors
BOLD="\033[1m"
GREEN="\033[32m"
BLUE="\033[34m"
YELLOW="\033[33m"
CYAN="\033[36m"
RED="\033[31m"
RESET="\033[0m"

log_info() { echo -e "${CYAN}ℹ [INFO]${RESET} $*"; }
log_ok()   { echo -e "${GREEN}✔ [OK]${RESET} $*"; }
log_warn() { echo -e "${YELLOW}⚠ [WARN]${RESET} $*"; }
log_err()  { echo -e "${RED}✖ [ERR]${RESET} $*" >&2; }

echo -e "${BOLD}${BLUE}"
echo "================================================================================"
echo "    SEARCHKIT / BOUNDED SEARCH — MANDATORY SEARCH FUNNEL INSTALLER              "
echo "================================================================================"
echo -e "${RESET}"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TARGET_DIR="${1:-${PWD}}"

log_info "Target project directory: ${TARGET_DIR}"

# 1. Install CLI binary
mkdir -p "${TARGET_DIR}/bin"
cp "${SCRIPT_DIR}/bin/searchkit" "${TARGET_DIR}/bin/searchkit"
chmod +x "${TARGET_DIR}/bin/searchkit"
log_ok "CLI installed -> ${TARGET_DIR}/bin/searchkit"

# 2. Install Agent Skill & Module integration
SKILLS_DIR="${TARGET_DIR}/.agents/skills/bounded-search"
mkdir -p "${SKILLS_DIR}/src"
cp "${SCRIPT_DIR}/SKILL.md" "${SKILLS_DIR}/SKILL.md"
cp -r "${SCRIPT_DIR}/src/bounded_search" "${SKILLS_DIR}/src/"
log_ok "Agent Skill & library installed -> ${SKILLS_DIR}"

# 3. Inject Bounded Search Invariant into ALL AI Tools
INSTRUCTION_SNIPPET=$(cat <<'EOF'

<!-- MANDATORY BOUNDED SEARCH INVARIANT -->
### 🎯 Mandatory Bounded Search Protocol (Anti-Wandering)
To eliminate context pollution and save 98% of tokens during code investigation:
Never dump raw unconstrained grep/find outputs into context. Execute the 4-step funnel:
1. `searchkit exists --query "<pattern>" --path "<dir>"` (Exit 0 or 1, 0 tokens)
2. `searchkit count --query "<pattern>" --path "<dir>"` (If count > 50, HALT and narrow with glob)
3. `searchkit locate --query "<pattern>" --path "<dir>"` (File paths only, capped at 50)
4. `searchkit window --path "<file>" --start <N> --lines <M>` (Max 100 lines, 250 bytes width cap)
<!-- END MANDATORY BOUNDED SEARCH INVARIANT -->
EOF
)

append_rule() {
    local file="$1"
    local tool_name="$2"
    mkdir -p "$(dirname "${file}")"
    if [[ ! -f "${file}" ]]; then
        echo "# Project AI Instructions" > "${file}"
    fi
    if ! grep -q "MANDATORY BOUNDED SEARCH INVARIANT" "${file}"; then
        echo "${INSTRUCTION_SNIPPET}" >> "${file}"
        log_ok "[${tool_name}] Injected search funnel rule -> ${file}"
    else
        log_ok "[${tool_name}] Search funnel rule already present -> ${file}"
    fi
}

append_rule "${TARGET_DIR}/CLAUDE.md" "Claude Code"
append_rule "${TARGET_DIR}/GEMINI.md" "Gemini CLI / Antigravity"
append_rule "${TARGET_DIR}/AGENTS.md" "Universal Agents"
append_rule "${TARGET_DIR}/.cursorrules" "Cursor Legacy"
append_rule "${TARGET_DIR}/.windsurfrules" "Windsurf Cascade"
append_rule "${TARGET_DIR}/.github/copilot-instructions.md" "GitHub Copilot"
append_rule "${TARGET_DIR}/CONVENTIONS.md" "Aider / OpenCode"

# Cursor MDC modern rule
CURSOR_MDC="${TARGET_DIR}/.cursor/rules/bounded-search.mdc"
mkdir -p "$(dirname "${CURSOR_MDC}")"
cat <<'EOF' > "${CURSOR_MDC}"
---
description: Mandatory 4-Step Bounded Search Funnel and Context Conservation
globs: "**/*"
alwaysApply: true
---
When locating code symbols or files, never run unbounded full-tree grep dumps.
Always use `searchkit` (`exists` -> `count` -> `locate` -> `window`).
EOF
log_ok "[Cursor MDC] Rule created -> ${CURSOR_MDC}"

# Kilo / KiloCode integration (.kilo/kilo.jsonc and .kilo/rules/bounded-search.md)
KILO_DIR="${TARGET_DIR}/.kilo"
mkdir -p "${KILO_DIR}/rules"
KILO_CONFIG="${KILO_DIR}/kilo.jsonc"
if [[ ! -f "${KILO_CONFIG}" ]]; then
    cat <<'EOF' > "${KILO_CONFIG}"
{
  "$schema": "https://app.kilo.ai/config.json",
  "instructions": [
    ".kilo/rules/*.md"
  ]
}
EOF
fi

cat <<'EOF' > "${KILO_DIR}/rules/bounded-search.md"
# Bounded Search Protocol (Kilo Code)

When searching code, enforce the token-capped 4-step search funnel:
1. `searchkit exists` (exit 0/1, 0 tokens)
2. `searchkit count` (if >50, narrow with glob)
3. `searchkit locate` (capped at 50 file paths)
4. `searchkit window` (bounded slices <=100 lines, 250 bytes/line cap)
EOF
log_ok "[Kilo / KiloCode] Rule created -> ${KILO_DIR}/rules/bounded-search.md"

# KiloCode legacy compatibility (.kilocoderules)
append_rule "${TARGET_DIR}/.kilocoderules" "KiloCode Legacy"

# 4. Output receipt
cat <<RECEIPT

================================================================================
                    INSTALLATION COMPLETED SUCCESSFULLY                         
================================================================================

[RECEIPT]
- Status: INSTALLED & INTEGRATED
- Target Directory: ${TARGET_DIR}
- CLI Executable: ${TARGET_DIR}/bin/searchkit
- Agent Skill: ${SKILLS_DIR}/SKILL.md
- Configured AI Endpoints:
    • Claude Code      : ${TARGET_DIR}/CLAUDE.md
    • Gemini / AGY     : ${TARGET_DIR}/GEMINI.md & AGENTS.md
    • Cursor           : ${TARGET_DIR}/.cursorrules & ${CURSOR_MDC}
    • Windsurf         : ${TARGET_DIR}/.windsurfrules
    • Kilo / KiloCode  : ${KILO_DIR}/kilo.jsonc & ${KILO_DIR}/rules/bounded-search.md
    • GitHub Copilot   : ${TARGET_DIR}/.github/copilot-instructions.md
    • Aider / OpenCode : ${TARGET_DIR}/CONVENTIONS.md

Every AI tool will now automatically enforce the token-capped bounded search funnel!
RECEIPT
