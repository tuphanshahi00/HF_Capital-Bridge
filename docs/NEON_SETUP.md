# Neon database setup and migration safety

Capital Bridge uses two PostgreSQL connection URLs when Neon is enabled:

- `DATABASE_URL` is the application runtime connection. In pooled mode it must use the Neon hostname containing `-pooler`.
- `DATABASE_MIGRATION_URL` is the direct (non-pooler) connection used for schema inspection and migrations. Django migrations must not run through PgBouncer.

For local development, leave both URLs empty. The development settings then use the local SQLite database. The isolated test settings always use an in-memory SQLite database and do not contact Neon.

## Configure a development branch

1. Create or select a **non-production** branch in the Neon console.
2. Put the pooled connection URL in `DATABASE_URL`.
3. Put the matching direct connection URL in `DATABASE_MIGRATION_URL`.
4. Set `NEON_CONNECTION_MODE=pooled` when the runtime URL uses the pooled endpoint. Use `direct` only when the runtime URL is direct.
5. Set `NEON_TARGET_ENV=development` and `NEON_TARGET_BRANCH` to the exact development branch name.
6. Keep `NEON_BACKUP_CONFIRMED=false` until you have checked that a restore point or branch backup exists. Only then set it to `true` for a migration apply session.

Never put credentials in source control, screenshots, issue trackers, or shared ZIP archives. The root `.env` is ignored by Git and must be created locally from `.env.example`.

## Safe verification sequence

From the repository root on Windows:

```powershell
.\scripts\setup-windows.ps1
.\scripts\prepare-database-foundation-windows.ps1
.\scripts\check-neon-windows.ps1
```

The preparation script uses `config.settings.test` and an in-memory SQLite database to check Django configuration, preview migration changes, and run tests. It does not connect to Neon.

The Neon check script validates both connection URLs, checks the runtime and direct migration connections, and prints a migration plan. Without `-ApplyMigrations`, it does not change the schema.

Only after reviewing the project, confirming the exact development project/branch/database in the Neon console, and verifying a restore point should a developer run:

```powershell
.\scripts\check-neon-windows.ps1 -ApplyMigrations
```

That command additionally requires `NEON_TARGET_ENV=development`, an exact non-production `NEON_TARGET_BRANCH`, `NEON_BACKUP_CONFIRMED=true`, and the interactive confirmation phrase. Do not use this workflow against production.

## Important distinctions

- `makemigrations` creates migration source files; it does not apply them to a database.
- `migrate --plan` displays pending operations without applying them.
- `migrate` applies schema changes and must be treated as a deliberate deployment operation.
- Do not use the pooled runtime URL for migration execution.
