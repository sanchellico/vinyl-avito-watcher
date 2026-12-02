from __future__ import annotations

import sqlite3
import time
from pathlib import Path


class Store:
    def __init__(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        self._init()

    def _conn(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init(self) -> None:
        with self._conn() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS seen_items (
                    item_id TEXT PRIMARY KEY,
                    title TEXT,
                    price INTEGER,
                    url TEXT,
                    first_seen_ts REAL NOT NULL,
                    posted_ts REAL
                );
                CREATE TABLE IF NOT EXISTS watchlist (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    artist TEXT NOT NULL,
                    album TEXT NOT NULL,
                    max_price INTEGER,
                    keywords TEXT NOT NULL,
                    created_ts REAL NOT NULL,
                    discogs_id INTEGER,
                    source TEXT
                );
                CREATE TABLE IF NOT EXISTS meta (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS want_exclusions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    discogs_id INTEGER,
                    artist TEXT NOT NULL,
                    album TEXT NOT NULL,
                    created_ts REAL NOT NULL
                );
                CREATE TABLE IF NOT EXISTS blocked_sellers (
                    seller_id TEXT PRIMARY KEY,
                    seller_name TEXT,
                    reason TEXT,
                    created_ts REAL NOT NULL
                );
                CREATE TABLE IF NOT EXISTS posted_messages (
                    chat_id TEXT NOT NULL,
                    message_id INTEGER NOT NULL,
                    item_id TEXT,
                    seller_id TEXT,
                    seller_name TEXT,
                    watch_id INTEGER,
                    created_ts REAL NOT NULL,
                    PRIMARY KEY (chat_id, message_id)
                );
                CREATE TABLE IF NOT EXISTS discogs_tracks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    listing_id TEXT NOT NULL UNIQUE,
                    url TEXT NOT NULL,
                    title TEXT,
                    price_label TEXT,
                    seller TEXT,
                    status TEXT NOT NULL DEFAULT 'active',
                    added_by INTEGER,
                    created_ts REAL NOT NULL,
                    last_check_ts REAL,
                    sold_notified_ts REAL
                );
                """
            )
        self._migrate()

    def _migrate(self) -> None:
        with self._conn() as conn:
            cols = {r[1] for r in conn.execute("PRAGMA table_info(watchlist)").fetchall()}
            if "discogs_id" not in cols:
                conn.execute("ALTER TABLE watchlist ADD COLUMN discogs_id INTEGER")
            if "source" not in cols:
                conn.execute("ALTER TABLE watchlist ADD COLUMN source TEXT")
            pcols = {r[1] for r in conn.execute("PRAGMA table_info(posted_messages)").fetchall()}
            if "watch_id" not in pcols:
                conn.execute("ALTER TABLE posted_messages ADD COLUMN watch_id INTEGER")
            conn.execute(
                "CREATE UNIQUE INDEX IF NOT EXISTS idx_watchlist_discogs "
                "ON watchlist(discogs_id) WHERE discogs_id IS NOT NULL"
            )
            conn.execute(
                "CREATE UNIQUE INDEX IF NOT EXISTS idx_want_excl_discogs "
                "ON want_exclusions(discogs_id) WHERE discogs_id IS NOT NULL"
            )
            conn.execute(
                "CREATE UNIQUE INDEX IF NOT EXISTS idx_want_excl_art_alb "
                "ON want_exclusions(artist, album) WHERE discogs_id IS NULL"
            )

    def seen(self, item_id: str) -> bool:
        with self._conn() as conn:
            row = conn.execute(
                "SELECT 1 FROM seen_items WHERE item_id = ?", (item_id,)
            ).fetchone()
            return row is not None

    def mark_seen(
        self,
        item_id: str,
        title: str,
        price: int | None,
        url: str,
        posted: bool,
    ) -> None:
        now = time.time()
        with self._conn() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO seen_items
                (item_id, title, price, url, first_seen_ts, posted_ts)
                VALUES (?, ?, ?, ?, COALESCE(
                    (SELECT first_seen_ts FROM seen_items WHERE item_id = ?), ?
                ), ?)
                """,
                (
                    item_id,
                    title,
                    price,
                    url,
                    item_id,
                    now,
                    now if posted else None,
                ),
            )

    def list_watchlist(self) -> list[dict]:
        with self._conn() as conn:
            rows = conn.execute(
                """
                SELECT id, artist, album, max_price, keywords, discogs_id, source
                FROM watchlist ORDER BY id
                """
            ).fetchall()
        out = []
        for r in rows:
            out.append(
                {
                    "id": r["id"],
                    "artist": r["artist"],
                    "album": r["album"],
                    "max_price": r["max_price"],
                    "keywords": [k.strip() for k in (r["keywords"] or "").split("|") if k.strip()],
                    "discogs_id": r["discogs_id"],
                    "source": r["source"],
                }
            )
        return out

    def add_watch(
        self,
        artist: str,
        album: str,
        max_price: int | None,
        keywords: list[str],
        *,
        discogs_id: int | None = None,
        source: str | None = None,
    ) -> int:
        with self._conn() as conn:
            if discogs_id is not None:
                row = conn.execute(
                    "SELECT id FROM watchlist WHERE discogs_id = ?",
                    (int(discogs_id),),
                ).fetchone()
                if row:
                    return int(row["id"])
            cur = conn.execute(
                """
                INSERT INTO watchlist
                (artist, album, max_price, keywords, created_ts, discogs_id, source)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    artist.strip(),
                    album.strip(),
                    max_price,
                    "|".join(keywords),
                    time.time(),
                    int(discogs_id) if discogs_id is not None else None,
                    source,
                ),
            )
            return int(cur.lastrowid)

    def has_discogs_id(self, discogs_id: int) -> bool:
        with self._conn() as conn:
            row = conn.execute(
                "SELECT 1 FROM watchlist WHERE discogs_id = ?",
                (int(discogs_id),),
            ).fetchone()
        return row is not None

    def remove_discogs_missing(self, keep_ids: set[int]) -> int:
        """Remove watchlist rows sourced from discogs that are no longer in wantlist."""
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT id, discogs_id FROM watchlist WHERE source = 'discogs' AND discogs_id IS NOT NULL"
            ).fetchall()
            removed = 0
            for r in rows:
                if int(r["discogs_id"]) not in keep_ids:
                    conn.execute("DELETE FROM watchlist WHERE id = ?", (r["id"],))
                    removed += 1
            return removed

    def is_want_excluded(
        self,
        *,
        discogs_id: int | None = None,
        artist: str = "",
        album: str = "",
    ) -> bool:
        with self._conn() as conn:
            if discogs_id is not None:
                row = conn.execute(
                    "SELECT 1 FROM want_exclusions WHERE discogs_id = ?",
                    (int(discogs_id),),
                ).fetchone()
                if row:
                    return True
            a = (artist or "").strip()
            al = (album or "").strip()
            if a:
                row = conn.execute(
                    """
                    SELECT 1 FROM want_exclusions
                    WHERE lower(artist) = lower(?) AND lower(album) = lower(?)
                    """,
                    (a, al),
                ).fetchone()
                return row is not None
        return False

    def add_want_exclusion(
        self,
        artist: str,
        album: str,
        *,
        discogs_id: int | None = None,
    ) -> int:
        """Ignore this release in bot want list / Discogs sync. Does not touch Discogs."""
        if self.is_want_excluded(discogs_id=discogs_id, artist=artist, album=album):
            with self._conn() as conn:
                if discogs_id is not None:
                    row = conn.execute(
                        "SELECT id FROM want_exclusions WHERE discogs_id = ?",
                        (int(discogs_id),),
                    ).fetchone()
                else:
                    row = conn.execute(
                        """
                        SELECT id FROM want_exclusions
                        WHERE lower(artist)=lower(?) AND lower(album)=lower(?)
                        """,
                        (artist.strip(), (album or "").strip()),
                    ).fetchone()
            return int(row["id"]) if row else 0
        with self._conn() as conn:
            cur = conn.execute(
                """
                INSERT INTO want_exclusions (discogs_id, artist, album, created_ts)
                VALUES (?, ?, ?, ?)
                """,
                (
                    int(discogs_id) if discogs_id is not None else None,
                    artist.strip(),
                    (album or "").strip(),
                    time.time(),
                ),
            )
            return int(cur.lastrowid)

    def remove_want_exclusion(self, excl_id: int) -> bool:
        with self._conn() as conn:
            cur = conn.execute("DELETE FROM want_exclusions WHERE id = ?", (int(excl_id),))
            return cur.rowcount > 0

    def list_want_exclusions(self) -> list[dict]:
        with self._conn() as conn:
            rows = conn.execute(
                """
                SELECT id, discogs_id, artist, album, created_ts
                FROM want_exclusions ORDER BY id DESC
                """
            ).fetchall()
        return [
            {
                "id": r["id"],
                "discogs_id": r["discogs_id"],
                "artist": r["artist"],
                "album": r["album"],
                "created_ts": r["created_ts"],
            }
            for r in rows
        ]

    def get_watch(self, watch_id: int) -> dict | None:
        with self._conn() as conn:
            r = conn.execute(
                """
                SELECT id, artist, album, max_price, keywords, discogs_id, source
                FROM watchlist WHERE id = ?
                """,
                (int(watch_id),),
            ).fetchone()
        if not r:
            return None
        return {
            "id": r["id"],
            "artist": r["artist"],
            "album": r["album"],
            "max_price": r["max_price"],
            "keywords": [k.strip() for k in (r["keywords"] or "").split("|") if k.strip()],
            "discogs_id": r["discogs_id"],
            "source": r["source"],
        }

    def remove_watch(self, watch_id: int) -> dict | None:
        row = self.get_watch(watch_id)
        if not row:
            return None
        with self._conn() as conn:
            conn.execute("DELETE FROM watchlist WHERE id = ?", (int(watch_id),))
        return row

    def find_watches(self, query: str, limit: int = 30) -> list[dict]:
        q = (query or "").strip().lower()
        rows = self.list_watchlist()
        if not q:
            return rows[:limit]
        out = []
        for r in rows:
            hay = f"{r['artist']} {r.get('album') or ''} #{r['id']}".lower()
            if q in hay:
                out.append(r)
            if len(out) >= limit:
                break
        return out

    def remove_watches_matching(self, artist: str, album: str | None = None) -> list[dict]:
        """Remove by artist (and optional album). Case-insensitive exact artist."""
        a = artist.strip().lower()
        al = (album or "").strip().lower()
        removed: list[dict] = []
        for r in self.list_watchlist():
            if (r.get("artist") or "").strip().lower() != a:
                continue
            if al and (r.get("album") or "").strip().lower() != al:
                continue
            gone = self.remove_watch(int(r["id"]))
            if gone:
                removed.append(gone)
        return removed

    def import_watchlist_json(self, items: list[dict]) -> int:
        n = 0
        for it in items:
            artist = str(it.get("artist") or "").strip()
            album = str(it.get("album") or "").strip()
            if not artist:
                continue
            kws = it.get("keywords") or []
            if isinstance(kws, str):
                kws = [kws]
            if not kws:
                kws = [f"{artist} {album}".lower().strip() if album else artist.lower()]
            self.add_watch(artist, album, it.get("max_price"), [str(k).lower() for k in kws])
            n += 1
        return n

    def get_meta(self, key: str, default: str = "") -> str:
        with self._conn() as conn:
            row = conn.execute("SELECT value FROM meta WHERE key = ?", (key,)).fetchone()
        return row["value"] if row else default

    def set_meta(self, key: str, value: str) -> None:
        with self._conn() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO meta (key, value) VALUES (?, ?)",
                (key, value),
            )

    def is_seller_blocked(self, seller_id: str | None) -> bool:
        if not seller_id:
            return False
        with self._conn() as conn:
            row = conn.execute(
                "SELECT 1 FROM blocked_sellers WHERE seller_id = ?",
                (str(seller_id),),
            ).fetchone()
        return row is not None

    def block_seller(
        self,
        seller_id: str,
        seller_name: str | None = None,
        reason: str | None = None,
    ) -> bool:
        """Return True if newly blocked, False if already blocked."""
        sid = str(seller_id).strip()
        if not sid:
            return False
        with self._conn() as conn:
            exists = conn.execute(
                "SELECT 1 FROM blocked_sellers WHERE seller_id = ?", (sid,)
            ).fetchone()
            if exists:
                return False
            conn.execute(
                """
                INSERT INTO blocked_sellers (seller_id, seller_name, reason, created_ts)
                VALUES (?, ?, ?, ?)
                """,
                (sid, (seller_name or "").strip() or None, reason, time.time()),
            )
        return True

    def unblock_seller(self, seller_id: str) -> bool:
        with self._conn() as conn:
            cur = conn.execute(
                "DELETE FROM blocked_sellers WHERE seller_id = ?",
                (str(seller_id).strip(),),
            )
            return cur.rowcount > 0

    def list_blocked_sellers(self) -> list[dict]:
        with self._conn() as conn:
            rows = conn.execute(
                """
                SELECT seller_id, seller_name, reason, created_ts
                FROM blocked_sellers ORDER BY created_ts DESC
                """
            ).fetchall()
        return [
            {
                "seller_id": r["seller_id"],
                "seller_name": r["seller_name"],
                "reason": r["reason"],
                "created_ts": r["created_ts"],
            }
            for r in rows
        ]

    def save_posted_message(
        self,
        chat_id: str | int,
        message_id: int,
        *,
        item_id: str | None,
        seller_id: str | None,
        seller_name: str | None,
        watch_id: int | None = None,
    ) -> None:
        with self._conn() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO posted_messages
                (chat_id, message_id, item_id, seller_id, seller_name, watch_id, created_ts)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    str(chat_id),
                    int(message_id),
                    item_id,
                    seller_id,
                    seller_name,
                    int(watch_id) if watch_id is not None else None,
                    time.time(),
                ),
            )

    def get_posted_message(self, chat_id: str | int, message_id: int) -> dict | None:
        with self._conn() as conn:
            row = conn.execute(
                """
                SELECT chat_id, message_id, item_id, seller_id, seller_name, watch_id
                FROM posted_messages
                WHERE chat_id = ? AND message_id = ?
                """,
                (str(chat_id), int(message_id)),
            ).fetchone()
        if not row:
            return None
        return {
            "chat_id": row["chat_id"],
            "message_id": row["message_id"],
            "item_id": row["item_id"],
            "seller_id": row["seller_id"],
            "seller_name": row["seller_name"],
            "watch_id": row["watch_id"],
        }

    def add_discogs_track(
        self,
        listing_id: str,
        url: str,
        *,
        title: str | None = None,
        price_label: str | None = None,
        seller: str | None = None,
        added_by: int | None = None,
    ) -> tuple[int, bool]:
        """Returns (id, created)."""
        with self._conn() as conn:
            row = conn.execute(
                "SELECT id FROM discogs_tracks WHERE listing_id = ?",
                (str(listing_id),),
            ).fetchone()
            if row:
                return int(row["id"]), False
            cur = conn.execute(
                """
                INSERT INTO discogs_tracks
                (listing_id, url, title, price_label, seller, status, added_by, created_ts, last_check_ts)
                VALUES (?, ?, ?, ?, ?, 'active', ?, ?, ?)
                """,
                (
                    str(listing_id),
                    url,
                    title,
                    price_label,
                    seller,
                    added_by,
                    time.time(),
                    time.time(),
                ),
            )
            return int(cur.lastrowid), True

    def get_discogs_track(self, track_id: int) -> dict | None:
        with self._conn() as conn:
            r = conn.execute(
                "SELECT * FROM discogs_tracks WHERE id = ?", (int(track_id),)
            ).fetchone()
        return dict(r) if r else None

    def remove_discogs_track(self, track_id: int) -> bool:
        with self._conn() as conn:
            cur = conn.execute("DELETE FROM discogs_tracks WHERE id = ?", (int(track_id),))
            return cur.rowcount > 0

    def list_discogs_tracks(self, *, active_only: bool = False) -> list[dict]:
        q = "SELECT * FROM discogs_tracks"
        if active_only:
            q += " WHERE status = 'active'"
        q += " ORDER BY id DESC"
        with self._conn() as conn:
            rows = conn.execute(q).fetchall()
        return [dict(r) for r in rows]

    def update_discogs_track_check(
        self,
        track_id: int,
        *,
        status: str,
        title: str | None = None,
        price_label: str | None = None,
        seller: str | None = None,
        sold_notified: bool = False,
    ) -> None:
        with self._conn() as conn:
            conn.execute(
                """
                UPDATE discogs_tracks SET
                    status = ?,
                    last_check_ts = ?,
                    title = COALESCE(?, title),
                    price_label = COALESCE(?, price_label),
                    seller = COALESCE(?, seller),
                    sold_notified_ts = CASE
                        WHEN ? THEN ?
                        ELSE sold_notified_ts
                    END
                WHERE id = ?
                """,
                (
                    status,
                    time.time(),
                    title,
                    price_label,
                    seller,
                    1 if sold_notified else 0,
                    time.time() if sold_notified else None,
                    int(track_id),
                ),
            )
