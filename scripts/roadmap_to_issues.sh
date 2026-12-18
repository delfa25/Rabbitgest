#!/usr/bin/env bash
# Crée une issue GitHub par phase de docs/ROADMAP.md (nécessite `gh auth login`).
set -euo pipefail
awk '
  /^## Phase/ { if (title) print_issue(); title=substr($0,4); body=""; next }
  title { body = body $0 "\n" }
  END { if (title) print_issue() }
  function print_issue() {
    cmd = "gh issue create --title \"" title "\" --body-file -"
    printf "%s", body | cmd; close(cmd)
  }
' docs/ROADMAP.md
