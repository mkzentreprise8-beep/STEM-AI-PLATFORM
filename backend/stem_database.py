
# ==========================================================
# STEM - DATABASE
# VERSION 2.4.2
# SQLite LOCAL + PostgreSQL RENDER
# Compatible STEM BRAIN 2.5.x
# Compatible STEM API 1.7.x
#
# SECURITE :
# - Isolation des conversations par utilisateur
# - Verification du proprietaire des messages
# - Migration non destructive des anciens messages
# - Conservation des donnees existantes
# ==========================================================

import os
import json
import sqlite3
import threading

from functools import wraps
from datetime import datetime, timedelta, date


# ==========================================================
# 1. CONFIGURATION
# ==========================================================

DATABASE = "stem_users.db"

ADMIN_WHATSAPP_ID = os.getenv(
    "ADMIN_WHATSAPP_ID",
    "0981588571"
)

CURRENCIES = ("USD", "CDF", "EUR")
PLANS = ("FREE", "PLUS", "PREMIUM", "PRO")

PLAN_DURATIONS = {
    "FREE": (0,),
    "PLUS": (7, 14),
    "PREMIUM": (30,),
    "PRO": (30,)
}

MAX_MEMORY_KEY_LENGTH = 100
MAX_MEMORY_VALUE_LENGTH = 2000


# ==========================================================
# 2. SYNCHRONISATION
# ==========================================================

def synchronized(function):

    @wraps(function)
    def wrapper(self, *args, **kwargs):

        with self.lock:
            return function(self, *args, **kwargs)

    return wrapper


# ==========================================================
# 3. DATABASE
# ==========================================================

class StemDatabase:

    def __init__(self, database=None):

        self.lock = threading.RLock()
        self.conn = None

        self.database_url = (
            os.getenv("DATABASE_URL", "").strip()
            if database is None
            else str(database).strip()
        )

        self.is_postgres = (
            self.database_url.startswith("postgres://")
            or self.database_url.startswith("postgresql://")
        )

        if self.is_postgres:

            try:

                import psycopg
                from psycopg.rows import dict_row

                url = self.database_url.replace(
                    "postgres://",
                    "postgresql://",
                    1
                )

                self.conn = psycopg.connect(
                    url,
                    row_factory=dict_row,
                    connect_timeout=15
                )

            except ImportError as erreur:

                raise RuntimeError(
                    "Installe psycopg[binary] pour PostgreSQL."
                ) from erreur

        else:

            chemin = (
                database
                if database and not database.startswith(
                    ("postgres://", "postgresql://")
                )
                else DATABASE
            )

            self.conn = sqlite3.connect(
                chemin,
                timeout=30,
                check_same_thread=False
            )

            self.conn.row_factory = sqlite3.Row

            self.conn.execute("PRAGMA foreign_keys = ON")
            self.conn.execute("PRAGMA busy_timeout = 30000")
            self.conn.execute("PRAGMA journal_mode = WAL")

        self.create_tables()

    # ======================================================
    # 4. OUTILS INTERNES
    # ======================================================

    def _execute(self, sql, params=()):

        if self.conn is None:
            raise RuntimeError("Base de données fermée.")

        if self.is_postgres:
            sql = sql.replace("?", "%s")

        return self.conn.execute(sql, params)

    def _commit(self):
        self.conn.commit()

    def _rollback(self):

        if self.conn:
            self.conn.rollback()

    def _dict(self, row):
        return dict(row) if row is not None else None

    def _rows(self, rows):
        return [dict(row) for row in rows]

    @staticmethod
    def _now():
        return datetime.now().isoformat()

    @staticmethod
    def _validate_user_id(user_id):

        if user_id is None:
            raise ValueError(
                "Identifiant utilisateur obligatoire."
            )

        try:
            user_id = int(user_id)

        except (TypeError, ValueError):
            raise ValueError(
                "Identifiant utilisateur invalide."
            )

        if user_id <= 0:
            raise ValueError(
                "Identifiant utilisateur invalide."
            )

        return user_id

    def _validate_conversation_owner(
        self,
        conversation_id,
        user_id
    ):

        user_id = self._validate_user_id(user_id)

        row = self._execute("""
            SELECT
                conversations.id,
                conversations.external_id,
                users.whatsapp_id

            FROM conversations

            JOIN users
                ON users.id = ?

            WHERE conversations.id = ?
        """, (
            user_id,
            conversation_id
        )).fetchone()

        if not row:
            raise ValueError(
                "Conversation ou utilisateur introuvable."
            )

        if row["external_id"] != row["whatsapp_id"]:

            raise PermissionError(
                "Cette conversation n'appartient pas à cet utilisateur."
            )

        return True

    # ======================================================
    # 5. MOTEUR DE CONNAISSANCES — PHASE 7
    # ======================================================

    @synchronized
    def add_knowledge_entry(self, domain, title, content, source_name, source_url=None, published_at=None, confidence=0.75, created_by=None):
        import hashlib
        now = self._now()
        canonical = "\n".join([str(domain).strip().lower(), str(title).strip().lower(), str(content).strip()])
        digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
        self._execute("""INSERT INTO knowledge_entries
            (domain,title,content,source_name,source_url,published_at,verified_at,confidence,status,content_hash,created_by,created_at,updated_at)
            VALUES (?,?,?,?,?,?,?,?,'published',?,?,?,?)
            ON CONFLICT(content_hash) DO UPDATE SET source_name=excluded.source_name, source_url=excluded.source_url, published_at=excluded.published_at, verified_at=excluded.verified_at, confidence=excluded.confidence, status='published', updated_at=excluded.updated_at
        """, (domain.strip().lower(), title.strip(), content.strip(), source_name.strip(), source_url, published_at, now, float(confidence), digest, created_by, now, now))
        self._commit()
        row = self._execute("SELECT * FROM knowledge_entries WHERE content_hash=?", (digest,)).fetchone()
        return self._dict(row)

    @synchronized
    def search_knowledge(self, query, domain=None, limit=5):
        terms = [x for x in str(query or '').lower().split() if len(x) > 1][:8]
        if not terms:
            return []
        clauses=[]; params=[]
        for term in terms:
            clauses.append("(LOWER(title) LIKE ? OR LOWER(content) LIKE ? OR LOWER(domain) LIKE ?)")
            like=f"%{term}%"; params.extend([like,like,like])
        sql="SELECT id,domain,title,content,source_name,source_url,published_at,verified_at,confidence FROM knowledge_entries WHERE status='published' AND ("+" OR ".join(clauses)+")"
        if domain:
            sql += " AND domain=?"; params.append(domain.strip().lower())
        sql += " ORDER BY verified_at DESC, confidence DESC LIMIT ?"; params.append(max(1,min(int(limit),10)))
        return self._rows(self._execute(sql, tuple(params)).fetchall())

    @synchronized
    def list_knowledge_entries(self, limit=100):
        return self._rows(self._execute("SELECT id,domain,title,source_name,source_url,published_at,verified_at,confidence,status,created_at FROM knowledge_entries ORDER BY updated_at DESC LIMIT ?", (max(1,min(int(limit),250)),)).fetchall())

    @synchronized
    def archive_knowledge_entry(self, entry_id):
        cur=self._execute("UPDATE knowledge_entries SET status='archived', updated_at=? WHERE id=?", (self._now(), int(entry_id)))
        self._commit()
        return cur.rowcount > 0

    # ======================================================
    # 5. CRÉATION ET MIGRATION DES TABLES
    # ======================================================

    @synchronized
    def create_tables(self):

        if self.is_postgres:
            id_type = "BIGSERIAL PRIMARY KEY"
            foreign_id = "BIGINT"

        else:
            id_type = "INTEGER PRIMARY KEY AUTOINCREMENT"
            foreign_id = "INTEGER"

        tables = [

            f"""
            CREATE TABLE IF NOT EXISTS users (
                id {id_type},
                whatsapp_id TEXT UNIQUE NOT NULL,
                display_name TEXT,
                email TEXT,
                password_hash TEXT,
                role TEXT DEFAULT 'user',
                status TEXT DEFAULT 'active',
                created_at TEXT NOT NULL
            )
            """,

            f"""
            CREATE TABLE IF NOT EXISTS conversations (
                id {id_type},
                external_id TEXT NOT NULL,
                kind TEXT NOT NULL,
                created_at TEXT NOT NULL,
                UNIQUE(external_id, kind)
            )
            """,

            f"""
            CREATE TABLE IF NOT EXISTS messages (
                id {id_type},
                conversation_id {foreign_id} NOT NULL,
                user_id {foreign_id},
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TEXT NOT NULL,

                FOREIGN KEY(conversation_id)
                    REFERENCES conversations(id)
                    ON DELETE CASCADE,

                FOREIGN KEY(user_id)
                    REFERENCES users(id)
                    ON DELETE CASCADE
            )
            """,

            f"""
            CREATE TABLE IF NOT EXISTS memories (
                id {id_type},
                user_id {foreign_id} NOT NULL,
                memory_key TEXT NOT NULL,
                memory_value TEXT NOT NULL,
                updated_at TEXT NOT NULL,

                FOREIGN KEY(user_id)
                    REFERENCES users(id)
                    ON DELETE CASCADE,

                UNIQUE(user_id, memory_key)
            )
            """,

            f"""
            CREATE TABLE IF NOT EXISTS subscriptions (
                id {id_type},
                user_id {foreign_id} NOT NULL UNIQUE,
                plan TEXT DEFAULT 'FREE',
                status TEXT DEFAULT 'active',
                currency TEXT,
                start_date TEXT,
                end_date TEXT,
                duration_days INTEGER DEFAULT 0,

                FOREIGN KEY(user_id)
                    REFERENCES users(id)
                    ON DELETE CASCADE
            )
            """,

            f"""
            CREATE TABLE IF NOT EXISTS usage (
                id {id_type},
                user_id {foreign_id} NOT NULL,
                usage_date TEXT NOT NULL,
                message_count INTEGER DEFAULT 0,

                FOREIGN KEY(user_id)
                    REFERENCES users(id)
                    ON DELETE CASCADE,

                UNIQUE(user_id, usage_date)
            )
            """,

            f"""
            CREATE TABLE IF NOT EXISTS payments (
                id {id_type},
                user_id {foreign_id} NOT NULL,
                amount REAL NOT NULL,
                currency TEXT NOT NULL,
                payment_method TEXT,
                reference TEXT UNIQUE,
                status TEXT DEFAULT 'pending',
                created_at TEXT NOT NULL,
                duration_days INTEGER DEFAULT 30,
                plan TEXT NOT NULL DEFAULT 'UNKNOWN',
                provider_transaction_id TEXT,
                verified_at TEXT,
                verified_by TEXT,

                FOREIGN KEY(user_id)
                    REFERENCES users(id)
                    ON DELETE CASCADE
            )
            """,

            f"""
            CREATE TABLE IF NOT EXISTS auth_sessions (
                id {id_type},
                user_id {foreign_id} NOT NULL,
                jti TEXT NOT NULL UNIQUE,
                expires_at TEXT NOT NULL,
                revoked_at TEXT,
                created_at TEXT NOT NULL,

                FOREIGN KEY(user_id)
                    REFERENCES users(id)
                    ON DELETE CASCADE
            )
            """,

            f"""
            CREATE TABLE IF NOT EXISTS admin_audit_logs (
                id {id_type},
                actor_user_id {foreign_id},
                action TEXT NOT NULL,
                target_type TEXT,
                target_id TEXT,
                details TEXT,
                created_at TEXT NOT NULL,
                FOREIGN KEY(actor_user_id) REFERENCES users(id) ON DELETE SET NULL
            )
            """,

            """
            CREATE TABLE IF NOT EXISTS admin_settings (
                setting_key TEXT PRIMARY KEY,
                setting_value TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                updated_by INTEGER
            )
            """,

            f"""
            CREATE TABLE IF NOT EXISTS multimodal_events (
                id {id_type},
                media_kind TEXT NOT NULL,
                mime_type TEXT NOT NULL,
                status TEXT NOT NULL,
                size_bytes INTEGER NOT NULL DEFAULT 0,
                duration_ms INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL
            )
            """,

            f"""
            CREATE TABLE IF NOT EXISTS academy_progress (
                id {id_type},
                user_id {foreign_id} NOT NULL,
                course_id TEXT NOT NULL,
                completed_lessons INTEGER NOT NULL DEFAULT 0,
                status TEXT NOT NULL DEFAULT 'in_progress',
                score INTEGER,
                max_score INTEGER,
                started_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                completed_at TEXT,
                FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE,
                UNIQUE(user_id, course_id)
            )
            """,

            f"""
            CREATE TABLE IF NOT EXISTS learning_profiles (
                id {id_type},
                user_id {foreign_id} NOT NULL UNIQUE,
                interests TEXT NOT NULL DEFAULT '[]',
                skill_level TEXT NOT NULL DEFAULT 'beginner',
                learning_goals TEXT NOT NULL DEFAULT '[]',
                personalization_enabled INTEGER NOT NULL DEFAULT 0,
                updated_at TEXT NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
            )
            """,

            f"""
            CREATE TABLE IF NOT EXISTS brain_feedback (
                id {id_type},
                user_id {foreign_id} NOT NULL,
                rating TEXT NOT NULL,
                category TEXT NOT NULL DEFAULT 'general',
                comment TEXT,
                created_at TEXT NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
            )
            """,

            f"""
            CREATE TABLE IF NOT EXISTS learning_improvement_proposals (
                id {id_type},
                category TEXT NOT NULL DEFAULT 'general',
                title TEXT NOT NULL,
                description TEXT NOT NULL,
                evidence_count INTEGER NOT NULL DEFAULT 0,
                status TEXT NOT NULL DEFAULT 'pending',
                admin_note TEXT,
                created_by {foreign_id},
                reviewed_by {foreign_id},
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """,

            f"""
            CREATE TABLE IF NOT EXISTS knowledge_entries (
                id {id_type},
                domain TEXT NOT NULL,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                source_name TEXT NOT NULL,
                source_url TEXT,
                published_at TEXT,
                verified_at TEXT NOT NULL,
                confidence REAL NOT NULL DEFAULT 0.75,
                status TEXT NOT NULL DEFAULT 'published',
                content_hash TEXT NOT NULL UNIQUE,
                created_by {foreign_id},
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """,

            f"""
            CREATE TABLE IF NOT EXISTS academy_certificates (
                id {id_type},
                user_id {foreign_id} NOT NULL,
                certificate_code TEXT NOT NULL UNIQUE,
                course_id TEXT NOT NULL,
                course_title TEXT NOT NULL,
                learner_name TEXT NOT NULL,
                score INTEGER NOT NULL,
                max_score INTEGER NOT NULL,
                issued_at TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'valid',
                FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE,
                UNIQUE(user_id, course_id)
            )
            """
        ]

        try:

            for sql in tables:
                self._execute(sql)

            # --------------------------------------------------
            # INDEX
            # --------------------------------------------------

            indexes = [
                "CREATE INDEX IF NOT EXISTS idx_messages_conversation ON messages(conversation_id, id)",
                "CREATE INDEX IF NOT EXISTS idx_messages_owner ON messages(conversation_id, user_id, id)",
                "CREATE INDEX IF NOT EXISTS idx_memories_user ON memories(user_id)",
                "CREATE INDEX IF NOT EXISTS idx_payments_status ON payments(status)",
                "CREATE INDEX IF NOT EXISTS idx_usage_date ON usage(usage_date)",
                "CREATE INDEX IF NOT EXISTS idx_academy_certificates_code ON academy_certificates(certificate_code)",
                "CREATE INDEX IF NOT EXISTS idx_academy_progress_user ON academy_progress(user_id, updated_at)",
                "CREATE INDEX IF NOT EXISTS idx_brain_feedback_created ON brain_feedback(created_at)",
                "CREATE INDEX IF NOT EXISTS idx_brain_feedback_rating ON brain_feedback(rating)",
                "CREATE INDEX IF NOT EXISTS idx_admin_audit_created ON admin_audit_logs(created_at)",
                "CREATE INDEX IF NOT EXISTS idx_multimodal_created ON multimodal_events(created_at)",
                "CREATE INDEX IF NOT EXISTS idx_multimodal_kind_status ON multimodal_events(media_kind, status)",
                "CREATE INDEX IF NOT EXISTS idx_knowledge_domain_status ON knowledge_entries(domain, status)",
                "CREATE INDEX IF NOT EXISTS idx_knowledge_verified ON knowledge_entries(verified_at)"
            ]

            for sql in indexes:
                self._execute(sql)

            # --------------------------------------------------
            # MIGRATIONS POSTGRESQL
            # --------------------------------------------------

            if self.is_postgres:

                self._execute("""
                    ALTER TABLE payments
                    ADD COLUMN IF NOT EXISTS plan
                    TEXT NOT NULL DEFAULT 'UNKNOWN'
                """)

                self._execute("""
                    ALTER TABLE payments
                    ADD COLUMN IF NOT EXISTS duration_days
                    INTEGER DEFAULT 30
                """)
                self._execute("""
                    ALTER TABLE payments
                    ADD COLUMN IF NOT EXISTS provider_transaction_id TEXT
                """)
                self._execute("""
                    ALTER TABLE payments
                    ADD COLUMN IF NOT EXISTS verified_at TEXT
                """)
                self._execute("""
                    ALTER TABLE payments
                    ADD COLUMN IF NOT EXISTS verified_by TEXT
                """)

                self._execute("""
                    ALTER TABLE subscriptions
                    ADD COLUMN IF NOT EXISTS duration_days
                    INTEGER DEFAULT 0
                """)

                self._execute("""
                    ALTER TABLE users
                    ADD COLUMN IF NOT EXISTS email TEXT
                """)

                self._execute("""
                    ALTER TABLE users
                    ADD COLUMN IF NOT EXISTS password_hash TEXT
                """)

            # --------------------------------------------------
            # MIGRATIONS SQLITE
            # --------------------------------------------------

            else:

                migrations = {
                    "payments": {
                        "plan": ("TEXT NOT NULL DEFAULT 'UNKNOWN'"),
                        "duration_days": "INTEGER DEFAULT 30",
                        "provider_transaction_id": "TEXT",
                        "verified_at": "TEXT",
                        "verified_by": "TEXT"
                    },
                    "subscriptions": {
                        "duration_days": "INTEGER DEFAULT 0"
                    },
                    "users": {
                        "email": "TEXT",
                        "password_hash": "TEXT"
                    }
                }

                for table, columns in migrations.items():

                    existing = {
                        row["name"]
                        for row in self._execute(
                            f"PRAGMA table_info({table})"
                        ).fetchall()
                    }

                    for column, definition in columns.items():

                        if column not in existing:

                            self._execute(
                                f"ALTER TABLE {table} "
                                f"ADD COLUMN {column} {definition}"
                            )

            # Une transaction opérateur ne peut servir qu'à un seul paiement.
            self._execute("""
                CREATE UNIQUE INDEX IF NOT EXISTS idx_payments_provider_transaction
                ON payments(provider_transaction_id)
                WHERE provider_transaction_id IS NOT NULL
                  AND provider_transaction_id <> ''
            """)

            # --------------------------------------------------
            # INDEX AUTHENTIFICATION
            # --------------------------------------------------

            self._execute("""
                CREATE UNIQUE INDEX IF NOT EXISTS idx_users_email_lower
                ON users(LOWER(email))
            """)

            self._execute("""
                CREATE INDEX IF NOT EXISTS idx_auth_sessions_user
                ON auth_sessions(user_id, expires_at)
            """)

            # --------------------------------------------------
            # MIGRATION NON DESTRUCTIVE DES MESSAGES
            #
            # Les anciens messages sans user_id sont rattachés
            # uniquement lorsqu'une correspondance exacte existe
            # entre external_id et whatsapp_id.
            # --------------------------------------------------

            self._execute("""
                UPDATE messages

                SET user_id = (
                    SELECT users.id

                    FROM users

                    JOIN conversations
                        ON conversations.external_id = users.whatsapp_id

                    WHERE conversations.id = messages.conversation_id

                    LIMIT 1
                )

                WHERE user_id IS NULL

                AND EXISTS (
                    SELECT 1

                    FROM users

                    JOIN conversations
                        ON conversations.external_id = users.whatsapp_id

                    WHERE conversations.id = messages.conversation_id
                )
            """)

            self._commit()

        except Exception:

            self._rollback()
            raise

    # ======================================================
    # 6. UTILISATEURS
    # ======================================================

    @synchronized
    def create_user(
        self,
        whatsapp_id,
        name="Utilisateur"
    ):

        whatsapp_id = str(
            whatsapp_id or ""
        ).strip()

        name = str(
            name or "Utilisateur"
        ).strip()

        if not whatsapp_id:
            raise ValueError(
                "Identifiant utilisateur obligatoire."
            )

        if not name:
            name = "Utilisateur"

        try:

            self._execute("""
                INSERT INTO users
                (whatsapp_id, display_name, created_at)

                VALUES (?, ?, ?)

                ON CONFLICT(whatsapp_id)
                DO UPDATE SET
                    display_name = excluded.display_name
            """, (
                whatsapp_id,
                name,
                self._now()
            ))

            user = self._execute("""
                SELECT *
                FROM users
                WHERE whatsapp_id = ?
            """, (whatsapp_id,)).fetchone()

            if not user:
                raise RuntimeError(
                    "Utilisateur introuvable."
                )

            self._execute("""
                INSERT INTO subscriptions
                (user_id, plan, status)

                VALUES (?, 'FREE', 'active')

                ON CONFLICT(user_id) DO NOTHING
            """, (user["id"],))

            self._commit()

            return self._dict(user)

        except Exception:

            self._rollback()
            raise

    @synchronized
    def get_user(self, whatsapp_id):

        row = self._execute("""
            SELECT
                id,
                whatsapp_id,
                display_name,
                email,
                role,
                status,
                created_at

            FROM users
            WHERE whatsapp_id = ?
        """, (str(whatsapp_id),)).fetchone()

        return self._dict(row)

    @synchronized
    def get_user_by_id(self, user_id):

        user_id = self._validate_user_id(user_id)

        row = self._execute("""
            SELECT
                id,
                whatsapp_id,
                display_name,
                email,
                role,
                status,
                created_at

            FROM users
            WHERE id = ?
        """, (user_id,)).fetchone()

        return self._dict(row)

    @synchronized
    def update_user_profile(
        self,
        user_id,
        display_name=None
    ):

        user_id = self._validate_user_id(user_id)

        user = self.get_user_by_id(user_id)

        if not user:
            return False

        if display_name is not None:

            display_name = str(display_name).strip()

            if not display_name:
                raise ValueError("Nom invalide.")

            self._execute("""
                UPDATE users
                SET display_name = ?
                WHERE id = ?
            """, (
                display_name,
                user_id
            ))

        self._commit()
        return True

    @synchronized
    def get_all_users(self):

        rows = self._execute("""
            SELECT
                users.id,
                users.whatsapp_id,
                users.display_name,
                users.role,
                users.status,
                users.created_at,
                subscriptions.plan,
                subscriptions.status AS subscription_status,
                subscriptions.end_date,
                subscriptions.currency

            FROM users

            LEFT JOIN subscriptions
                ON users.id = subscriptions.user_id

            ORDER BY users.id DESC
        """).fetchall()

        return self._rows(rows)

    @synchronized
    def changer_statut_utilisateur(
        self,
        whatsapp_id,
        statut
    ):

        if statut not in ("active", "suspended"):
            raise ValueError("Statut invalide.")

        utilisateur = self.get_user(whatsapp_id)

        if not utilisateur:
            return False, "Utilisateur introuvable."

        if (
            utilisateur["role"] == "admin"
            and statut == "suspended"
        ):
            return False, (
                "Impossible de suspendre un administrateur."
            )

        self._execute("""
            UPDATE users
            SET status = ?
            WHERE whatsapp_id = ?
        """, (
            statut,
            whatsapp_id
        ))

        self._commit()

        return True, f"Compte {statut} avec succès."

    @synchronized
    def get_user_statistics(self):

        row = self._execute("""
            SELECT
                COUNT(*) AS total_users,

                COALESCE(SUM(
                    CASE WHEN status = 'active'
                    THEN 1 ELSE 0 END
                ), 0) AS active_users,

                COALESCE(SUM(
                    CASE WHEN status = 'suspended'
                    THEN 1 ELSE 0 END
                ), 0) AS suspended_users,

                (
                    SELECT COUNT(*) FROM subscriptions
                    WHERE plan = 'FREE'
                ) AS free_users,

                (
                    SELECT COUNT(*) FROM subscriptions
                    WHERE plan = 'PLUS'
                ) AS plus_users,

                (
                    SELECT COUNT(*) FROM subscriptions
                    WHERE plan = 'PREMIUM'
                ) AS premium_users,

                (
                    SELECT COUNT(*) FROM subscriptions
                    WHERE plan = 'PRO'
                ) AS pro_users

            FROM users
        """).fetchone()

        return self._dict(row)

    # ======================================================
    # 7. CONVERSATIONS
    # ======================================================

    @synchronized
    def get_conversation(
        self,
        external_id,
        kind="private"
    ):

        external_id = str(
            external_id or ""
        ).strip()

        kind = str(
            kind or "private"
        ).strip()

        if not external_id or not kind:
            raise ValueError("Conversation invalide.")

        self._execute("""
            INSERT INTO conversations
            (external_id, kind, created_at)

            VALUES (?, ?, ?)

            ON CONFLICT(external_id, kind)
            DO NOTHING
        """, (
            external_id,
            kind,
            self._now()
        ))

        self._commit()

        row = self._execute("""
            SELECT *
            FROM conversations

            WHERE external_id = ?
            AND kind = ?
        """, (
            external_id,
            kind
        )).fetchone()

        return self._dict(row)

    # ======================================================
    # 8. MESSAGES ET HISTORIQUE SÉCURISÉS
    # ======================================================

    @synchronized
    def save_message(
        self,
        conversation_id,
        role,
        content,
        user_id=None
    ):

        if not content or not str(content).strip():
            raise ValueError("Message vide.")

        if role not in ("user", "assistant", "system"):
            raise ValueError("Rôle de message invalide.")

        if conversation_id is None:
            raise ValueError(
                "Identifiant de conversation obligatoire."
            )

        try:

            conversation = self._execute("""
                SELECT external_id
                FROM conversations
                WHERE id = ?
            """, (conversation_id,)).fetchone()

            if not conversation:
                raise ValueError(
                    "Conversation introuvable."
                )

            if user_id is not None:

                user_id = self._validate_user_id(user_id)

                self._validate_conversation_owner(
                    conversation_id,
                    user_id
                )

            else:

                # Les comptes de la plateforme web doivent
                # toujours avoir un propriétaire identifié.

                if str(
                    conversation["external_id"]
                ).startswith("APP:"):

                    raise PermissionError(
                        "Un propriétaire est obligatoire pour ce compte."
                    )

            self._execute("""
                INSERT INTO messages
                (
                    conversation_id,
                    user_id,
                    role,
                    content,
                    created_at
                )

                VALUES (?, ?, ?, ?, ?)
            """, (
                conversation_id,
                user_id,
                role,
                str(content),
                self._now()
            ))

            self._commit()
            return True

        except Exception:

            self._rollback()
            raise

    @synchronized
    def get_history(
        self,
        conversation_id,
        limit=10,
        user_id=None
    ):

        limit = max(
            1,
            min(int(limit), 500)
        )

        if conversation_id is None:
            raise ValueError(
                "Identifiant de conversation obligatoire."
            )

        if user_id is not None:

            user_id = self._validate_user_id(user_id)

            self._validate_conversation_owner(
                conversation_id,
                user_id
            )

            rows = self._execute("""
                SELECT role, content

                FROM messages

                WHERE conversation_id = ?
                AND user_id = ?

                ORDER BY id DESC
                LIMIT ?
            """, (
                conversation_id,
                user_id,
                limit
            )).fetchall()

        else:

            conversation = self._execute("""
                SELECT external_id
                FROM conversations
                WHERE id = ?
            """, (conversation_id,)).fetchone()

            if not conversation:
                raise ValueError(
                    "Conversation introuvable."
                )

            if str(
                conversation["external_id"]
            ).startswith("APP:"):

                raise PermissionError(
                    "Authentification propriétaire obligatoire."
                )

            # Compatibilité avec les anciennes conversations
            # non liées aux comptes web APP:.

            rows = self._execute("""
                SELECT role, content

                FROM messages

                WHERE conversation_id = ?

                ORDER BY id DESC
                LIMIT ?
            """, (
                conversation_id,
                limit
            )).fetchall()

        return list(
            reversed(self._rows(rows))
        )

    @synchronized
    def nettoyer_conversation(
        self,
        conversation_id,
        user_id
    ):

        user_id = self._validate_user_id(user_id)

        self._validate_conversation_owner(
            conversation_id,
            user_id
        )

        self._execute("""
            DELETE FROM messages

            WHERE conversation_id = ?
            AND user_id = ?
        """, (
            conversation_id,
            user_id
        ))

        self._commit()
        return True

    @synchronized
    def delete_conversation_history(
        self,
        conversation_id,
        user_id
    ):

        return self.nettoyer_conversation(
            conversation_id,
            user_id
        )

    # ======================================================
    # 9. MÉMOIRE PERSONNELLE
    # ======================================================

    @synchronized
    def save_memory(
        self,
        user_id,
        key,
        value
    ):

        user_id = self._validate_user_id(user_id)

        key = str(key or "").strip()
        value = str(value or "").strip()

        if not key:
            raise ValueError("Clé mémoire obligatoire.")

        if not value:
            raise ValueError("Valeur mémoire obligatoire.")

        if len(key) > MAX_MEMORY_KEY_LENGTH:
            raise ValueError("Clé mémoire trop longue.")

        if len(value) > MAX_MEMORY_VALUE_LENGTH:
            raise ValueError("Valeur mémoire trop longue.")

        if not self.get_user_by_id(user_id):
            raise ValueError("Utilisateur introuvable.")

        try:

            self._execute("""
                INSERT INTO memories
                (
                    user_id,
                    memory_key,
                    memory_value,
                    updated_at
                )

                VALUES (?, ?, ?, ?)

                ON CONFLICT(user_id, memory_key)
                DO UPDATE SET
                    memory_value = excluded.memory_value,
                    updated_at = excluded.updated_at
            """, (
                user_id,
                key,
                value,
                self._now()
            ))

            self._commit()
            return True

        except Exception:

            self._rollback()
            raise

    @synchronized
    def update_memory(
        self,
        user_id,
        key,
        value
    ):

        return self.save_memory(
            user_id,
            key,
            value
        )

    @synchronized
    def get_memories(self, user_id):

        user_id = self._validate_user_id(user_id)

        rows = self._execute("""
            SELECT
                memory_key,
                memory_value,
                updated_at

            FROM memories

            WHERE user_id = ?
            ORDER BY id
        """, (user_id,)).fetchall()

        return self._rows(rows)

    @synchronized
    def get_memory(
        self,
        user_id,
        key
    ):

        user_id = self._validate_user_id(user_id)

        row = self._execute("""
            SELECT
                memory_key,
                memory_value,
                updated_at

            FROM memories

            WHERE user_id = ?
            AND memory_key = ?
        """, (
            user_id,
            key
        )).fetchone()

        return self._dict(row)

    @synchronized
    def delete_memory(
        self,
        user_id,
        key
    ):

        user_id = self._validate_user_id(user_id)

        resultat = self._execute("""
            DELETE FROM memories

            WHERE user_id = ?
            AND memory_key = ?
        """, (
            user_id,
            str(key).strip()
        ))

        self._commit()
        return resultat.rowcount > 0

    @synchronized
    def delete_all_memories(self, user_id):

        user_id = self._validate_user_id(user_id)

        self._execute("""
            DELETE FROM memories
            WHERE user_id = ?
        """, (user_id,))

        self._commit()
        return True

    # ======================================================
    # 10. ABONNEMENTS
    # ======================================================

    @synchronized
    def get_subscription(self, user_id):

        user_id = self._validate_user_id(user_id)

        row = self._execute("""
            SELECT *
            FROM subscriptions
            WHERE user_id = ?
        """, (user_id,)).fetchone()

        return self._dict(row)

    @synchronized
    def change_plan(
        self,
        user_id,
        plan,
        currency=None,
        duration_days=None
    ):

        user_id = self._validate_user_id(user_id)
        plan = str(plan).upper()

        if plan not in PLANS:
            raise ValueError("Formule inconnue.")

        if (
            currency is not None
            and currency not in CURRENCIES
        ):
            raise ValueError("Monnaie non autorisée.")

        if duration_days is None:

            duration_days = {
                "FREE": 0,
                "PLUS": 7,
                "PREMIUM": 30,
                "PRO": 30
            }[plan]

        duration_days = int(duration_days)

        if duration_days not in PLAN_DURATIONS[plan]:
            raise ValueError(
                "Durée invalide pour ce forfait."
            )

        maintenant = datetime.now()

        debut = (
            maintenant.isoformat()
            if plan != "FREE"
            else None
        )

        fin = (
            (
                maintenant + timedelta(days=duration_days)
            ).isoformat()
            if duration_days > 0
            else None
        )

        self._execute("""
            INSERT INTO subscriptions
            (
                user_id,
                plan,
                status,
                currency,
                start_date,
                end_date,
                duration_days
            )

            VALUES (?, ?, 'active', ?, ?, ?, ?)

            ON CONFLICT(user_id)
            DO UPDATE SET
                plan = excluded.plan,
                status = 'active',
                currency = excluded.currency,
                start_date = excluded.start_date,
                end_date = excluded.end_date,
                duration_days = excluded.duration_days
        """, (
            user_id,
            plan,
            currency,
            debut,
            fin,
            duration_days
        ))

        self._commit()
        return self.get_subscription(user_id)

    @synchronized
    def verifier_abonnements_expires(self):

        maintenant = self._now()

        resultat = self._execute("""
            UPDATE subscriptions

            SET plan = 'FREE',
                currency = NULL,
                start_date = NULL,
                end_date = NULL,
                duration_days = 0

            WHERE plan IN ('PLUS', 'PREMIUM', 'PRO')
            AND status = 'active'
            AND end_date IS NOT NULL
            AND end_date <= ?
        """, (maintenant,))

        self._commit()
        return resultat.rowcount

    # ======================================================
    # 11. QUOTAS ET UTILISATION
    # ======================================================

    @synchronized
    def add_usage(self, user_id):

        user_id = self._validate_user_id(user_id)
        today = date.today().isoformat()

        self._execute("""
            INSERT INTO usage
            (
                user_id,
                usage_date,
                message_count
            )

            VALUES (?, ?, 1)

            ON CONFLICT(user_id, usage_date)
            DO UPDATE SET
                message_count = usage.message_count + 1
        """, (
            user_id,
            today
        ))

        self._commit()
        return self.get_usage(user_id)

    @synchronized
    def get_usage(self, user_id):

        user_id = self._validate_user_id(user_id)
        today = date.today().isoformat()

        row = self._execute("""
            SELECT message_count

            FROM usage

            WHERE user_id = ?
            AND usage_date = ?
        """, (
            user_id,
            today
        )).fetchone()

        return row["message_count"] if row else 0

    @synchronized
    def get_daily_usage_report(self):

        today = date.today().isoformat()

        rows = self._execute("""
            SELECT
                users.id,
                users.display_name,
                users.whatsapp_id,
                subscriptions.plan,

                COALESCE(
                    usage.message_count,
                    0
                ) AS message_count

            FROM users

            LEFT JOIN subscriptions
                ON users.id = subscriptions.user_id

            LEFT JOIN usage
                ON users.id = usage.user_id
                AND usage.usage_date = ?

            ORDER BY message_count DESC
        """, (today,)).fetchall()

        return self._rows(rows)

    # ======================================================
    # 12. PAIEMENTS
    # ======================================================

    @synchronized
    def create_payment(
        self,
        user_id,
        amount,
        currency,
        reference,
        method=None,
        plan=None,
        duration_days=30
    ):

        user_id = self._validate_user_id(user_id)
        currency = str(currency).upper()
        plan = str(plan or "").upper()
        reference = str(reference or "").strip()
        duration_days = int(duration_days)
        amount = float(amount)

        if currency not in CURRENCIES:
            raise ValueError("Monnaie invalide.")

        if amount <= 0:
            raise ValueError("Montant invalide.")

        if plan not in ("PLUS", "PREMIUM", "PRO"):
            raise ValueError("Forfait invalide.")

        if duration_days not in PLAN_DURATIONS[plan]:
            raise ValueError("Durée invalide.")

        if not reference:
            raise ValueError("Référence obligatoire.")

        if not self.get_user_by_id(user_id):
            raise ValueError("Utilisateur introuvable.")

        try:

            self._execute("""
                INSERT INTO payments
                (
                    user_id,
                    amount,
                    currency,
                    payment_method,
                    reference,
                    status,
                    created_at,
                    plan,
                    duration_days
                )

                VALUES (?, ?, ?, ?, ?, 'pending', ?, ?, ?)
            """, (
                user_id,
                amount,
                currency,
                method,
                reference,
                self._now(),
                plan,
                duration_days
            ))

            self._commit()
            return self.get_payment_by_reference(reference)

        except Exception:

            self._rollback()
            raise

    @synchronized
    def get_payment_by_reference(self, reference):

        row = self._execute("""
            SELECT *
            FROM payments
            WHERE reference = ?
        """, (str(reference),)).fetchone()

        return self._dict(row)

    @synchronized
    def get_pending_payments(self):

        rows = self._execute("""
            SELECT
                payments.*,
                users.whatsapp_id,
                users.display_name

            FROM payments

            LEFT JOIN users
                ON payments.user_id = users.id

            WHERE payments.status = 'pending'

            ORDER BY payments.created_at ASC
        """).fetchall()

        return self._rows(rows)

    @synchronized
    def get_all_payments(self, limit=100):

        limit = max(
            1,
            min(int(limit), 1000)
        )

        rows = self._execute("""
            SELECT
                payments.*,
                users.whatsapp_id,
                users.display_name

            FROM payments

            LEFT JOIN users
                ON payments.user_id = users.id

            ORDER BY payments.id DESC
            LIMIT ?
        """, (limit,)).fetchall()

        return self._rows(rows)

    @synchronized
    def valider_paiement(self, reference, provider_transaction_id=None, verified_by=None):
        provider_transaction_id = str(provider_transaction_id or "").strip()
        if len(provider_transaction_id) < 3 or len(provider_transaction_id) > 150:
            return False, "Identifiant de transaction opérateur invalide."

        try:

            if self.is_postgres:

                with self.conn.transaction():

                    return self._valider_paiement_transaction(
                        reference, provider_transaction_id, verified_by
                    )

            self._execute("BEGIN IMMEDIATE")

            resultat = self._valider_paiement_transaction(
                reference, provider_transaction_id, verified_by
            )

            if resultat[0]:
                self._commit()

            else:
                self._rollback()

            return resultat

        except Exception:

            self._rollback()
            raise

    def _valider_paiement_transaction(self, reference, provider_transaction_id, verified_by):

        if self.is_postgres:

            paiement = self._execute("""
                SELECT *
                FROM payments

                WHERE reference = ?
                FOR UPDATE
            """, (reference,)).fetchone()

        else:

            paiement = self.get_payment_by_reference(
                reference
            )

        if not paiement:
            return False, "Paiement introuvable."

        if paiement["status"] != "pending":
            return False, "Paiement déjà traité."

        plan = paiement["plan"]
        user_id = paiement["user_id"]
        currency = paiement["currency"]
        duration_days = int(paiement["duration_days"])

        if plan not in ("PLUS", "PREMIUM", "PRO"):
            return False, "Forfait invalide."

        if duration_days not in PLAN_DURATIONS[plan]:
            return False, "Durée invalide."

        maintenant = datetime.now()

        debut = maintenant.isoformat()

        fin = (
            maintenant + timedelta(days=duration_days)
        ).isoformat()

        resultat = self._execute("""
            UPDATE payments
            SET status = 'paid',
                provider_transaction_id = ?,
                verified_at = ?,
                verified_by = ?
            WHERE reference = ?
              AND status = 'pending'
              AND (provider_transaction_id IS NULL OR provider_transaction_id = '')
        """, (provider_transaction_id, datetime.now().isoformat(),
              str(verified_by) if verified_by is not None else "manual_admin_api", reference))

        if resultat.rowcount != 1:
            return False, "Paiement déjà traité."

        resultat = self._execute("""
            UPDATE subscriptions

            SET plan = ?,
                currency = ?,
                status = 'active',
                start_date = ?,
                end_date = ?,
                duration_days = ?

            WHERE user_id = ?
        """, (
            plan,
            currency,
            debut,
            fin,
            duration_days,
            user_id
        ))

        if resultat.rowcount != 1:
            raise RuntimeError(
                "Abonnement introuvable pour ce paiement."
            )

        return True, (
            f"Forfait {plan} activé pour "
            f"{duration_days} jours."
        )

    # ======================================================
    # 13. TABLEAU DE BORD COMMERCIAL
    # ======================================================

    @synchronized
    def get_business_dashboard(self):

        revenus = self._execute("""
            SELECT
                currency,
                SUM(amount) AS total

            FROM payments

            WHERE status = 'paid'
            GROUP BY currency
        """).fetchall()

        paiements_attente = self._execute("""
            SELECT
                COUNT(*) AS nombre,
                currency,
                SUM(amount) AS total

            FROM payments

            WHERE status = 'pending'
            GROUP BY currency
        """).fetchall()

        abonnements = self._execute("""
            SELECT
                plan,
                COUNT(*) AS nombre

            FROM subscriptions

            WHERE status = 'active'
            AND plan IN ('PLUS', 'PREMIUM', 'PRO')

            GROUP BY plan
        """).fetchall()

        total_transactions = self._execute("""
            SELECT COUNT(*) AS nombre
            FROM payments
            WHERE status = 'paid'
        """).fetchone()

        return {
            "revenus": self._rows(revenus),
            "paiements_attente": self._rows(
                paiements_attente
            ),
            "abonnements": self._rows(abonnements),
            "total_transactions": (
                total_transactions["nombre"]
            )
        }

    # ======================================================
    # JOURNAL ADMINISTRATIF ET INDICATEURS
    # ======================================================

    @synchronized
    def obtenir_parametres_admin(self):
        rows = self._execute("SELECT setting_key, setting_value, updated_at, updated_by FROM admin_settings ORDER BY setting_key").fetchall()
        values = {row["setting_key"]: row["setting_value"] for row in rows}
        return {"registration_enabled": values.get("registration_enabled", "true").lower() == "true",
                "updated_at": max([row["updated_at"] for row in rows], default=None)}

    @synchronized
    def definir_parametre_admin(self, key, value, actor_user_id):
        self._execute("""INSERT INTO admin_settings (setting_key, setting_value, updated_at, updated_by)
            VALUES (?, ?, ?, ?) ON CONFLICT(setting_key) DO UPDATE SET
            setting_value=excluded.setting_value, updated_at=excluded.updated_at, updated_by=excluded.updated_by""",
            (str(key), str(value).lower(), self._now(), int(actor_user_id)))
        self._commit()
        return True

    @synchronized
    def administrer_liste_abonnements(self, plan=None, limit=100, offset=0):
        limit = max(1, min(int(limit or 100), 200))
        offset = max(0, int(offset or 0))
        plan = str(plan or "").upper()
        if plan and plan not in ("FREE", "PLUS", "PREMIUM", "PRO"):
            raise ValueError("Filtre de formule invalide.")
        rows = self._execute("""SELECT u.id, u.email, u.display_name, u.status AS user_status,
            COALESCE(s.plan, 'FREE') AS plan, COALESCE(s.status, 'active') AS subscription_status,
            s.currency, s.start_date, s.end_date, s.duration_days,
            COALESCE(us.message_count, 0) AS messages_today
            FROM users u LEFT JOIN subscriptions s ON s.user_id=u.id
            LEFT JOIN usage us ON us.user_id=u.id AND us.usage_date=?
            WHERE (?='' OR COALESCE(s.plan,'FREE')=?) ORDER BY u.id DESC LIMIT ? OFFSET ?""",
            (date.today().isoformat(), plan, plan, limit, offset)).fetchall()
        total = self._execute("SELECT COUNT(*) AS n FROM users u LEFT JOIN subscriptions s ON s.user_id=u.id WHERE (?='' OR COALESCE(s.plan,'FREE')=?)", (plan, plan)).fetchone()
        return {"items": self._rows(rows), "total": int(total["n"] if total else 0), "limit": limit, "offset": offset}

    @synchronized
    def enregistrer_action_admin(self, actor_user_id, action, target_type=None, target_id=None, details=None):
        import json
        self._execute(
            "INSERT INTO admin_audit_logs (actor_user_id, action, target_type, target_id, details, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (int(actor_user_id) if actor_user_id is not None else None, str(action)[:120],
             str(target_type)[:80] if target_type else None, str(target_id)[:120] if target_id is not None else None,
             json.dumps(details or {}, ensure_ascii=False, default=str)[:4000], self._now())
        )
        self._commit()
        return True

    @synchronized
    def obtenir_journal_admin(self, limit=100):
        limit=max(1,min(int(limit or 100),500))
        rows=self._execute("""
            SELECT l.id, l.actor_user_id, u.email AS actor_email, l.action,
                   l.target_type, l.target_id, l.details, l.created_at
            FROM admin_audit_logs l LEFT JOIN users u ON u.id=l.actor_user_id
            ORDER BY l.id DESC LIMIT ?
        """, (limit,)).fetchall()
        return self._rows(rows)

    @synchronized
    def obtenir_indicateurs_intelligence(self):
        row=self._execute("""
            SELECT COUNT(*) AS total_messages,
                   COALESCE(SUM(CASE WHEN role='user' THEN 1 ELSE 0 END),0) AS user_messages,
                   COALESCE(SUM(CASE WHEN role='assistant' THEN 1 ELSE 0 END),0) AS assistant_messages,
                   COUNT(DISTINCT user_id) AS users_with_messages
            FROM messages
        """).fetchone()
        today=self._execute("SELECT COUNT(*) AS n FROM messages WHERE role='user' AND substr(created_at,1,10)=?", (date.today().isoformat(),)).fetchone()
        week=self._execute("SELECT COUNT(*) AS n FROM messages WHERE role='user' AND created_at >= ?", ((datetime.now()-timedelta(days=7)).isoformat(),)).fetchone()
        return {**(self._dict(row) or {}), 'user_messages_today': int((today['n'] if today else 0) or 0),
                'user_messages_last_7_days': int((week['n'] if week else 0) or 0)}

    @synchronized
    def obtenir_indicateurs_plateforme(self):
        payments=self._execute("SELECT COUNT(*) AS total, COALESCE(SUM(CASE WHEN status='pending' THEN 1 ELSE 0 END),0) AS pending, COALESCE(SUM(CASE WHEN status='paid' THEN 1 ELSE 0 END),0) AS paid FROM payments").fetchone()
        conversations=self._execute("SELECT COUNT(*) AS total FROM conversations").fetchone()
        sessions=self._execute("SELECT COUNT(*) AS total FROM auth_sessions WHERE revoked_at IS NULL").fetchone()
        return {'payments': self._dict(payments) or {}, 'conversations': int((conversations['total'] if conversations else 0) or 0),
                'active_sessions': int((sessions['total'] if sessions else 0) or 0)}


    @synchronized
    def enregistrer_evenement_multimedia(self, media_kind, mime_type, status, size_bytes=0, duration_ms=0):
        """Enregistre uniquement des métadonnées techniques, jamais le contenu ou le nom du fichier."""
        kinds = {"image", "document", "audio", "video", "other"}
        states = {"completed", "failed"}
        kind = str(media_kind or "other").lower()
        state = str(status or "failed").lower()
        if kind not in kinds:
            kind = "other"
        if state not in states:
            state = "failed"
        mime = str(mime_type or "application/octet-stream").lower()[:120]
        size = max(0, min(int(size_bytes or 0), 15 * 1024 * 1024))
        duration = max(0, min(int(duration_ms or 0), 900000))
        self._execute(
            "INSERT INTO multimodal_events (media_kind, mime_type, status, size_bytes, duration_ms, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (kind, mime, state, size, duration, self._now())
        )
        self._commit()
        return True

    @synchronized
    def obtenir_indicateurs_multimedia(self):
        totals = self._execute("""
            SELECT COUNT(*) AS total,
                   COALESCE(SUM(CASE WHEN status='completed' THEN 1 ELSE 0 END),0) AS completed,
                   COALESCE(SUM(CASE WHEN status='failed' THEN 1 ELSE 0 END),0) AS failed,
                   COALESCE(SUM(size_bytes),0) AS total_bytes,
                   COALESCE(AVG(CASE WHEN status='completed' THEN duration_ms END),0) AS avg_duration_ms
            FROM multimodal_events
        """).fetchone()
        today = self._execute("SELECT COUNT(*) AS n FROM multimodal_events WHERE substr(created_at,1,10)=?", (date.today().isoformat(),)).fetchone()
        week = self._execute("SELECT COUNT(*) AS n FROM multimodal_events WHERE created_at >= ?", ((datetime.now()-timedelta(days=7)).isoformat(),)).fetchone()
        by_kind = self._execute("""
            SELECT media_kind, COUNT(*) AS total,
                   COALESCE(SUM(CASE WHEN status='completed' THEN 1 ELSE 0 END),0) AS completed,
                   COALESCE(SUM(CASE WHEN status='failed' THEN 1 ELSE 0 END),0) AS failed
            FROM multimodal_events GROUP BY media_kind ORDER BY media_kind
        """).fetchall()
        return {**(self._dict(totals) or {}),
                "today": int((today["n"] if today else 0) or 0),
                "last_7_days": int((week["n"] if week else 0) or 0),
                "by_kind": self._rows(by_kind)}

    # ======================================================
    # 14. ADMINISTRATION
    # ======================================================

    @synchronized
    def promouvoir_admin(self, whatsapp_id):

        whatsapp_id = str(whatsapp_id).strip()

        if whatsapp_id != ADMIN_WHATSAPP_ID:
            return False

        self._execute("""
            UPDATE users

            SET role = 'admin'

            WHERE whatsapp_id = ?
        """, (whatsapp_id,))

        self._commit()
        return True

    @synchronized
    def definir_role_utilisateur(self, user_id, role):
        user_id = self._validate_user_id(user_id)
        if role not in ("user", "admin"):
            raise ValueError("Rôle invalide.")
        self._execute("UPDATE users SET role = ? WHERE id = ?", (role, user_id))
        self._commit()
        return bool(self.get_user_by_id(user_id))

    @synchronized
    def administrer_liste_utilisateurs(self, recherche=""):
        recherche = str(recherche or "").strip().lower()
        like = f"%{recherche}%"
        rows = self._execute("""
            SELECT u.id, u.whatsapp_id, u.display_name, u.email,
                   u.role, u.status, u.created_at,
                   s.plan, s.status AS subscription_status,
                   s.currency, s.start_date, s.end_date,
                   COALESCE(us.message_count, 0) AS messages_today,
                   (SELECT MAX(a.created_at) FROM auth_sessions a
                    WHERE a.user_id = u.id) AS last_session_at
            FROM users u
            LEFT JOIN subscriptions s ON s.user_id = u.id
            LEFT JOIN usage us ON us.user_id = u.id
                 AND us.usage_date = ?
            WHERE (? = '' OR LOWER(COALESCE(u.email,'')) LIKE ?
                   OR LOWER(COALESCE(u.display_name,'')) LIKE ?
                   OR CAST(u.id AS TEXT) LIKE ?
                   OR LOWER(u.whatsapp_id) LIKE ?)
            ORDER BY u.id DESC
            LIMIT 500
        """, (date.today().isoformat(), recherche, like, like, like, like)).fetchall()
        return self._rows(rows)

    @synchronized
    def administrer_modifier_compte(self, user_id, email=None, display_name=None):
        user_id = self._validate_user_id(user_id)
        user = self.get_user_by_id(user_id)
        if not user:
            return False
        if email is not None:
            email = str(email).strip().lower()
            if email and ("@" not in email or len(email) > 254):
                raise ValueError("Adresse e-mail invalide.")
            exists = self.get_user_by_email(email) if email else None
            if exists and int(exists["id"]) != user_id:
                raise ValueError("Cette adresse e-mail est déjà utilisée.")
            self._execute("UPDATE users SET email = ?, whatsapp_id = ? WHERE id = ?",
                          (email or None, ("APP:" + email) if email else user["whatsapp_id"], user_id))
        if display_name is not None:
            display_name = str(display_name).strip()
            if len(display_name) < 2 or len(display_name) > 100:
                raise ValueError("Nom invalide.")
            self._execute("UPDATE users SET display_name = ? WHERE id = ?", (display_name, user_id))
        self._commit()
        return True

    @synchronized
    def administrer_definir_mot_de_passe(self, user_id, password_hash):
        user_id = self._validate_user_id(user_id)
        self._execute("UPDATE users SET password_hash = ? WHERE id = ?", (password_hash, user_id))
        self._commit()
        self.revoke_all_auth_sessions(user_id)
        return True

    @synchronized
    def administrer_statut_compte(self, user_id, status):
        user_id = self._validate_user_id(user_id)
        if status not in ("active", "suspended"):
            raise ValueError("Statut invalide.")
        user = self.get_user_by_id(user_id)
        if not user:
            return False
        if user.get("role") == "admin" and status == "suspended":
            raise ValueError("Impossible de suspendre un compte administrateur.")
        self._execute("UPDATE users SET status = ? WHERE id = ?", (status, user_id))
        self._commit()
        if status == "suspended":
            self.revoke_all_auth_sessions(user_id)
        return True

    # ======================================================
    # 14B. AUTHENTIFICATION DES COMPTES APPLICATION
    # ======================================================

    @synchronized
    def create_app_user(
        self,
        email,
        password_hash,
        display_name
    ):

        email = str(email or "").strip().lower()
        display_name = str(display_name or "").strip()
        password_hash = str(password_hash or "").strip()

        if not email or not password_hash or not display_name:
            raise ValueError(
                "Informations de compte incomplètes."
            )

        whatsapp_id = "APP:" + email

        try:

            self._execute("""
                INSERT INTO users
                (
                    whatsapp_id,
                    display_name,
                    email,
                    password_hash,
                    created_at
                )

                VALUES (?, ?, ?, ?, ?)
            """, (
                whatsapp_id,
                display_name,
                email,
                password_hash,
                self._now()
            ))

            user = self._execute("""
                SELECT
                    id,
                    whatsapp_id,
                    display_name,
                    email,
                    role,
                    status,
                    created_at

                FROM users

                WHERE LOWER(email) = LOWER(?)
            """, (email,)).fetchone()

            if not user:
                raise RuntimeError(
                    "Création du compte impossible."
                )

            self._execute("""
                INSERT INTO subscriptions
                (user_id, plan, status)

                VALUES (?, 'FREE', 'active')

                ON CONFLICT(user_id) DO NOTHING
            """, (user["id"],))

            self._commit()
            return self._dict(user)

        except Exception:

            self._rollback()
            raise

    @synchronized
    def get_user_by_email(self, email):

        email = str(email or "").strip().lower()

        row = self._execute("""
            SELECT
                id,
                whatsapp_id,
                display_name,
                email,
                password_hash,
                role,
                status,
                created_at

            FROM users

            WHERE LOWER(email) = LOWER(?)
        """, (email,)).fetchone()

        return self._dict(row)

    @synchronized
    def create_auth_session(
        self,
        user_id,
        jti,
        expires_at
    ):

        user_id = self._validate_user_id(user_id)

        jti = str(jti or "").strip()
        expires_at = str(expires_at or "").strip()

        if not jti or not expires_at:
            raise ValueError("Session invalide.")

        self._execute("""
            INSERT INTO auth_sessions
            (
                user_id,
                jti,
                expires_at,
                created_at
            )

            VALUES (?, ?, ?, ?)
        """, (
            user_id,
            jti,
            expires_at,
            self._now()
        ))

        self._commit()
        return True

    @synchronized
    def get_auth_session(self, jti):

        row = self._execute("""
            SELECT
                auth_sessions.jti,
                auth_sessions.user_id,
                auth_sessions.expires_at,
                auth_sessions.revoked_at,

                users.whatsapp_id,
                users.display_name,
                users.email,
                users.role,
                users.status

            FROM auth_sessions

            JOIN users
                ON users.id = auth_sessions.user_id

            WHERE auth_sessions.jti = ?
        """, (str(jti or ""),)).fetchone()

        return self._dict(row)

    @synchronized
    def revoke_auth_session(self, jti):

        self._execute("""
            UPDATE auth_sessions

            SET revoked_at = ?

            WHERE jti = ?
            AND revoked_at IS NULL
        """, (
            self._now(),
            str(jti or "")
        ))

        self._commit()
        return True

    @synchronized
    def revoke_all_auth_sessions(self, user_id):

        user_id = self._validate_user_id(user_id)

        self._execute("""
            UPDATE auth_sessions

            SET revoked_at = ?

            WHERE user_id = ?
            AND revoked_at IS NULL
        """, (
            self._now(),
            user_id
        ))

        self._commit()
        return True

    # ======================================================
    # 15. APPRENTISSAGE CENTRALISE ET RETOUR QUALITE DU CERVEAU
    # ======================================================

    @synchronized
    def save_academy_progress(self, user_id, course_id, completed_lessons,
                              status="in_progress", score=None, max_score=None):
        user_id = self._validate_user_id(user_id)
        course_id = str(course_id or "").strip()
        completed_lessons = max(0, min(3, int(completed_lessons)))
        if not course_id or len(course_id) > 100:
            raise ValueError("Formation invalide.")
        if status not in ("in_progress", "completed"):
            raise ValueError("Statut de progression invalide.")
        now = self._now()
        existing = self._execute(
            "SELECT started_at FROM academy_progress WHERE user_id = ? AND course_id = ?",
            (user_id, course_id)
        ).fetchone()
        started_at = existing["started_at"] if existing else now
        completed_at = now if status == "completed" else None
        self._execute("""
            INSERT INTO academy_progress
            (user_id, course_id, completed_lessons, status, score, max_score,
             started_at, updated_at, completed_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(user_id, course_id) DO UPDATE SET
                completed_lessons = CASE WHEN academy_progress.completed_lessons > excluded.completed_lessons THEN academy_progress.completed_lessons ELSE excluded.completed_lessons END,
                status = CASE WHEN academy_progress.status = 'completed' THEN 'completed' ELSE excluded.status END,
                score = COALESCE(excluded.score, academy_progress.score),
                max_score = COALESCE(excluded.max_score, academy_progress.max_score),
                updated_at = excluded.updated_at,
                completed_at = COALESCE(academy_progress.completed_at, excluded.completed_at)
        """, (user_id, course_id, completed_lessons, status, score, max_score,
              started_at, now, completed_at))
        self._commit()
        row = self._execute(
            "SELECT course_id, completed_lessons, status, score, max_score, started_at, updated_at, completed_at "
            "FROM academy_progress WHERE user_id = ? AND course_id = ?",
            (user_id, course_id)
        ).fetchone()
        return self._dict(row)

    @synchronized
    def get_academy_progress(self, user_id):
        user_id = self._validate_user_id(user_id)
        rows = self._execute(
            "SELECT course_id, completed_lessons, status, score, max_score, started_at, updated_at, completed_at "
            "FROM academy_progress WHERE user_id = ? ORDER BY updated_at DESC",
            (user_id,)
        ).fetchall()
        return self._rows(rows)

    @synchronized
    def get_learning_profile(self, user_id):
        user_id = self._validate_user_id(user_id)
        row = self._execute(
            "SELECT interests, skill_level, learning_goals, personalization_enabled, updated_at "
            "FROM learning_profiles WHERE user_id = ?", (user_id,)
        ).fetchone()
        if not row:
            return {"interests": [], "skill_level": "beginner", "learning_goals": [],
                    "personalization_enabled": False, "updated_at": None}
        data = self._dict(row)
        try: data["interests"] = json.loads(data.get("interests") or "[]")
        except Exception: data["interests"] = []
        try: data["learning_goals"] = json.loads(data.get("learning_goals") or "[]")
        except Exception: data["learning_goals"] = []
        data["personalization_enabled"] = bool(data.get("personalization_enabled"))
        return data

    @synchronized
    def save_learning_profile(self, user_id, interests, skill_level, learning_goals, enabled):
        user_id = self._validate_user_id(user_id)
        now = self._now()
        self._execute("""
            INSERT INTO learning_profiles
            (user_id, interests, skill_level, learning_goals, personalization_enabled, updated_at)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET interests=excluded.interests,
                skill_level=excluded.skill_level, learning_goals=excluded.learning_goals,
                personalization_enabled=excluded.personalization_enabled, updated_at=excluded.updated_at
        """, (user_id, json.dumps(interests, ensure_ascii=False), skill_level,
              json.dumps(learning_goals, ensure_ascii=False), 1 if enabled else 0, now))
        self._commit()
        return self.get_learning_profile(user_id)

    @synchronized
    def delete_learning_profile(self, user_id):
        user_id = self._validate_user_id(user_id)
        self._execute("DELETE FROM learning_profiles WHERE user_id = ?", (user_id,))
        self._commit()
        return True

    @synchronized
    def record_brain_feedback(self, user_id, rating, category="general", comment=None):
        user_id = self._validate_user_id(user_id)
        if rating not in ("positive", "negative"):
            raise ValueError("Évaluation invalide.")
        self._execute("""
            INSERT INTO brain_feedback (user_id, rating, category, comment, created_at)
            VALUES (?, ?, ?, ?, ?)
        """, (user_id, rating, str(category)[:60], comment, self._now()))
        self._commit()
        return True

    @synchronized
    def get_brain_evolution_metrics(self):
        total = self._execute("SELECT COUNT(*) AS n FROM brain_feedback").fetchone()["n"]
        positive = self._execute("SELECT COUNT(*) AS n FROM brain_feedback WHERE rating = 'positive'").fetchone()["n"]
        negative = self._execute("SELECT COUNT(*) AS n FROM brain_feedback WHERE rating = 'negative'").fetchone()["n"]
        learners = self._execute("SELECT COUNT(DISTINCT user_id) AS n FROM academy_progress").fetchone()["n"]
        courses = self._execute("SELECT COUNT(*) AS n FROM academy_progress WHERE status = 'completed'").fetchone()["n"]
        profiles = self._execute("SELECT COUNT(*) AS n FROM learning_profiles WHERE personalization_enabled = 1").fetchone()["n"]
        return {"feedback_total": int(total), "positive_feedback": int(positive),
                "negative_feedback": int(negative), "academy_learners": int(learners),
                "academy_completions": int(courses), "personalized_profiles": int(profiles),
                "feedback_quality_rate": round((positive / total) * 100, 1) if total else None}

    # ======================================================
    # 14B. APPRENTISSAGE CONTROLE — PHASE 9
    # Les retours alimentent des indicateurs et des propositions;
    # aucune modification du modèle n'est automatique.
    # ======================================================

    @synchronized
    def list_learning_improvement_proposals(self, status=None, limit=100):
        sql = "SELECT * FROM learning_improvement_proposals"
        params = []
        if status in ("pending", "approved", "rejected"):
            sql += " WHERE status = ?"
            params.append(status)
        sql += " ORDER BY updated_at DESC LIMIT ?"
        params.append(max(1, min(int(limit), 200)))
        return self._rows(self._execute(sql, tuple(params)).fetchall())

    @synchronized
    def create_learning_improvement_proposal(self, category, title, description, evidence_count=0, created_by=None):
        now = self._now()
        self._execute("""INSERT INTO learning_improvement_proposals
            (category,title,description,evidence_count,status,created_by,created_at,updated_at)
            VALUES (?,?,?,?,'pending',?,?,?)""",
            (str(category)[:60], str(title)[:180], str(description)[:3000],
             max(0, min(int(evidence_count), 1000000)), created_by, now, now))
        self._commit()
        row = self._execute("SELECT * FROM learning_improvement_proposals ORDER BY id DESC LIMIT 1").fetchone()
        return self._dict(row)

    @synchronized
    def review_learning_improvement_proposal(self, proposal_id, status, admin_note=None, reviewed_by=None):
        if status not in ("approved", "rejected"):
            raise ValueError("Décision de validation invalide.")
        cur = self._execute("""UPDATE learning_improvement_proposals
            SET status=?, admin_note=?, reviewed_by=?, updated_at=? WHERE id=? AND status='pending'""",
            (status, str(admin_note or "")[:1000] or None, reviewed_by, self._now(), int(proposal_id)))
        self._commit()
        return cur.rowcount > 0

    @synchronized
    def get_brain_feedback_quality_breakdown(self):
        rows = self._rows(self._execute("""SELECT category, COUNT(*) AS total,
            SUM(CASE WHEN rating='positive' THEN 1 ELSE 0 END) AS positive,
            SUM(CASE WHEN rating='negative' THEN 1 ELSE 0 END) AS negative
            FROM brain_feedback GROUP BY category ORDER BY total DESC LIMIT 30""").fetchall())
        return rows

    # ======================================================
    # 15. CERTIFICATS STEM ACADEMY
    # ======================================================

    @synchronized
    def create_academy_certificate(
        self, user_id, certificate_code, course_id,
        course_title, learner_name, score, max_score
    ):
        user_id = self._validate_user_id(user_id)
        existing = self._execute(
            "SELECT * FROM academy_certificates WHERE user_id = ? AND course_id = ?",
            (user_id, str(course_id))
        ).fetchone()
        if existing:
            return self._dict(existing)

        issued_at = self._now()
        self._execute("""
            INSERT INTO academy_certificates
            (user_id, certificate_code, course_id, course_title,
             learner_name, score, max_score, issued_at, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'valid')
        """, (
            user_id, str(certificate_code), str(course_id),
            str(course_title), str(learner_name), int(score),
            int(max_score), issued_at
        ))
        self._commit()
        row = self._execute(
            "SELECT * FROM academy_certificates WHERE certificate_code = ?",
            (str(certificate_code),)
        ).fetchone()
        return self._dict(row)

    @synchronized
    def get_user_academy_certificates(self, user_id):
        user_id = self._validate_user_id(user_id)
        rows = self._execute(
            "SELECT certificate_code, course_id, course_title, learner_name, score, max_score, issued_at, status "
            "FROM academy_certificates WHERE user_id = ? ORDER BY issued_at DESC",
            (user_id,)
        ).fetchall()
        return self._rows(rows)

    @synchronized
    def get_academy_certificate(self, certificate_code):
        row = self._execute(
            "SELECT certificate_code, course_id, course_title, learner_name, "
            "score, max_score, issued_at, status FROM academy_certificates "
            "WHERE certificate_code = ?",
            (str(certificate_code),)
        ).fetchone()
        return self._dict(row)

    # ======================================================
    # 16. SANTÉ DE LA BASE
    # ======================================================

    @synchronized
    def health_check(self):

        self._execute("SELECT 1").fetchone()

        return {
            "status": "connected",
            "engine": (
                "PostgreSQL"
                if self.is_postgres
                else "SQLite"
            )
        }

    # ======================================================
    # 17. FERMETURE
    # ======================================================

    @synchronized
    def close(self):

        if self.conn:
            self.conn.close()
            self.conn = None


# ==========================================================
# 17. TEST LOCAL
# ==========================================================

if __name__ == "__main__":

    db = StemDatabase()

    try:

        print("=" * 45)
        print("          STEM DATABASE 2.4.1")
        print("=" * 45)

        print("\nBase :", db.health_check())

        user = db.create_user(
            whatsapp_id="TEST_001",
            name="Utilisateur Test"
        )

        user_id = user["id"]

        print("\nUtilisateur :", user["display_name"])
        print("ID :", user_id)

        conversation = db.get_conversation(
            external_id="TEST_001",
            kind="private"
        )

        db.save_message(
            conversation["id"],
            "user",
            "Bonjour STEM",
            user_id
        )

        db.save_message(
            conversation["id"],
            "assistant",
            "Bonjour ! Comment puis-je vous aider ?",
            user_id
        )

        db.save_memory(
            user_id,
            "preference",
            "Aime la technologie"
        )

        db.save_memory(
            user_id,
            "preference",
            "Aime la programmation et l'intelligence artificielle"
        )

        db.add_usage(user_id)

        print(
            "\nAbonnement :",
            db.get_subscription(user_id)
        )

        print(
            "\nUtilisation :",
            db.get_usage(user_id)
        )

        print(
            "\nMémoire :",
            db.get_memories(user_id)
        )

        print(
            "\nHistorique :",
            db.get_history(
                conversation["id"],
                user_id=user_id
            )
        )

        print(
            "\nStatistiques :",
            db.get_user_statistics()
        )

        # Vérification de l'isolation entre comptes.

        autre_user = db.create_user(
            whatsapp_id="TEST_002",
            name="Deuxième utilisateur"
        )

        try:

            db.get_history(
                conversation["id"],
                user_id=autre_user["id"]
            )

            raise RuntimeError(
                "ERREUR : accès croisé non bloqué."
            )

        except PermissionError:

            print(
                "\nTEST SÉCURITÉ : accès croisé bloqué."
            )

        print(
            "\nSTEM DATABASE 2.4.1 : TEST TERMINÉ"
        )

    finally:

        db.close()
