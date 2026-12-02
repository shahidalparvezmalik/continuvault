# Synthetic continuity workflow

The following commands illustrate isolated use with a synthetic record. Use a fresh, private directory and replace the example paths with your own; do not use production or personal content in a demo.

```bash
export CONTINUVAULT_HOME="$HOME/.local/share/continuvault-demo"
continuvault init
continuvault memory add "Synthetic task: document the backup runbook." \
  --category task --source example --trust unverified
continuvault memory search "backup runbook"
continuvault status
continuvault maintenance
continuvault backup --destination-dir "$HOME/continuvault-demo-backups" --retention-days 7
```

Use explicit worklog/project/task/checkpoint commands for operational continuity. A checkpoint may be marked verified only with supporting evidence. The demo does not configure an agent provider or automatically capture conversations.
