"""Applique les migrations à une copie et compare toutes les anciennes colonnes.

Aucun contenu d'enregistrement n'est affiché. La base originale reste intacte.
"""
from pathlib import Path
import os
import sqlite3
import subprocess
import sys
import tempfile
from contextlib import closing

root = Path(__file__).resolve().parent.parent

with tempfile.TemporaryDirectory(prefix='secours-migration-') as temporary:
    destination = Path(temporary) / 'copy.sqlite3'
    original = Path(sys.argv[1]) if len(sys.argv) > 1 else root / 'db.sqlite3'
    with closing(sqlite3.connect(original)) as source, closing(sqlite3.connect(destination)) as copy:
        source.backup(copy)
        tables = [r[0] for r in source.execute("SELECT name FROM sqlite_master WHERE type='table' AND name != 'django_migrations' AND name NOT LIKE 'sqlite_%'")]
        snapshot = {}
        for table in tables:
            info = source.execute(f'PRAGMA table_info("{table}")').fetchall()
            columns = [r[1] for r in info]
            pk_indices = [i for i, r in enumerate(info) if r[5]]
            quoted = ','.join(f'"{c}"' for c in columns)
            snapshot[table] = (quoted, pk_indices, source.execute(f'SELECT {quoted} FROM "{table}" ORDER BY rowid').fetchall())
    env = dict(os.environ, SECOURS_DB_PATH=str(destination))
    subprocess.run([sys.executable, 'manage.py', 'migrate', '--noinput'], cwd=root, env=env, check=True)
    with closing(sqlite3.connect(destination)) as copy:
        for table, (columns, pk_indices, records) in snapshot.items():
            # post_migrate ajoute légitimement les permissions et content types
            # des nouveaux modèles. Comparer chaque ancienne ligne par sa clé,
            # tout en autorisant l'ajout de nouvelles lignes.
            cle = lambda row: tuple(row[i] for i in pk_indices)
            apres = {cle(row): row for row in copy.execute(f'SELECT {columns} FROM "{table}"')}
            assert all(apres.get(cle(row)) == row for row in records), f'Anciennes données modifiées : {table}'
    print(f'Migration sur copie : {len(tables)} tables comparées, anciennes données conservées.')
