"""codigos automaticos

Revision ID: a1f3c9d2b7e4
Revises: cecb2bbbf55a
Create Date: 2026-11-29 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op


# revision identifiers, used by Alembic.
revision: str = 'a1f3c9d2b7e4'
down_revision: Union[str, Sequence[str], None] = 'cecb2bbbf55a'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


# (tabela, coluna, prefixo, digitos), cada tabela mantem o formato que ja usava
CODIGOS = [
    ("recursos",        "codigo", "R",    2),
    ("materiais",       "codigo", "M",    3),
    ("produtos",        "codigo", "P",    3),
    ("pedidos",         "numero", "PED-", 4),
    ("ordens_producao", "numero", "OP-",  4),
]


def upgrade() -> None:
    # Proximo codigo da sequencia; passando do limite de digitos o numero so cresce (PED-9999 -> PED-10000)
    op.execute("""
        CREATE FUNCTION gerar_codigo(prefixo text, sequencia regclass, digitos int) RETURNS text
        LANGUAGE plpgsql AS $$
        DECLARE
            n bigint := nextval(sequencia);
        BEGIN
            RETURN prefixo || lpad(n::text, greatest(digitos, length(n::text)), '0');
        END $$;
    """)

    # Insert com codigo informado usa o codigo dado e adianta a sequencia, pra nao gerar um repetido depois
    op.execute("""
        CREATE FUNCTION sincronizar_sequencia_codigo() RETURNS trigger
        LANGUAGE plpgsql AS $$
        DECLARE
            prefixo   text     := TG_ARGV[1];
            sequencia regclass := TG_ARGV[2]::regclass;
            codigo    text     := to_jsonb(NEW) ->> TG_ARGV[0];
            sufixo    text;
        BEGIN
            IF left(codigo, length(prefixo)) = prefixo THEN
                sufixo := substr(codigo, length(prefixo) + 1);
                IF sufixo ~ '^[0-9]{1,18}$'
                   AND sufixo::bigint > coalesce(pg_sequence_last_value(sequencia), 0) THEN
                    -- Lock ate o fim da transacao pra dois inserts com codigo nao baixarem a sequencia um do outro
                    PERFORM pg_advisory_xact_lock(sequencia::oid::bigint);
                    IF sufixo::bigint > coalesce(pg_sequence_last_value(sequencia), 0) THEN
                        PERFORM setval(sequencia, sufixo::bigint);
                    END IF;
                END IF;
            END IF;
            RETURN NEW;
        END $$;
    """)

    for tabela, coluna, prefixo, digitos in CODIGOS:
        sequencia = f"{tabela}_{coluna}_seq"
        op.execute(f"CREATE SEQUENCE {sequencia}")
        op.execute(f"""
            ALTER TABLE {tabela} ALTER COLUMN {coluna}
            SET DEFAULT gerar_codigo('{prefixo}', '{sequencia}', {digitos})
        """)
        op.execute(f"""
            CREATE TRIGGER {tabela}_{coluna}_sincronizar BEFORE INSERT ON {tabela}
            FOR EACH ROW EXECUTE FUNCTION sincronizar_sequencia_codigo('{coluna}', '{prefixo}', '{sequencia}')
        """)
        # Sequencia comeca depois do maior codigo que ja existe
        op.execute(f"""
            SELECT setval('{sequencia}', max(substr({coluna}, {len(prefixo) + 1})::bigint))
            FROM {tabela}
            WHERE left({coluna}, {len(prefixo)}) = '{prefixo}'
              AND substr({coluna}, {len(prefixo) + 1}) ~ '^[0-9]{{1,18}}$'
        """)


def downgrade() -> None:
    for tabela, coluna, _, _ in CODIGOS:
        op.execute(f"DROP TRIGGER {tabela}_{coluna}_sincronizar ON {tabela}")
        op.execute(f"ALTER TABLE {tabela} ALTER COLUMN {coluna} DROP DEFAULT")
        op.execute(f"DROP SEQUENCE {tabela}_{coluna}_seq")
    op.execute("DROP FUNCTION sincronizar_sequencia_codigo()")
    op.execute("DROP FUNCTION gerar_codigo(text, regclass, int)")
