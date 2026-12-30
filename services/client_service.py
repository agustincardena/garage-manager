import sqlite3

from database.connection import get_connection, transaction
from database.text import fold_text
from services import clock


class ClientService:

    def create_client(
        self,
        name,
        phone=None,
        email=None,
        notes=None,
        *,
        conn: sqlite3.Connection | None = None,
    ):
        name = (name or "").strip()
        if not name:
            raise ValueError("errors.client.name_required")
        with transaction(conn) as c:
            cursor = c.execute(
                """
                INSERT INTO clients (name, phone, email, notes, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (name, phone, email, notes, clock.today_iso()),
            )
            return cursor.lastrowid


    def save_profile(
        self,
        client_id: int,
        *,
        name: str,
        phone: str | None,
        email: str | None,
        notes: str | None,
        vehicles: list[dict] | None = None,
    ) -> None:
        """F5: save a client's details and their vehicles' details in one go.

        Fields are set to exactly the given values (empty clears them; the name
        is required). Each item of ``vehicles`` has ``id``, ``brand``,
        ``model``, ``plate`` and ``notes`` and must belong to this client.
        If anything is invalid (e.g. a duplicate plate) nothing is saved.
        """
        from services.vehicle_service import VehicleService

        name = (name or "").strip()
        if not name:
            raise ValueError("errors.client.name_required")
        vehicle_service = VehicleService()
        with transaction() as conn:
            cursor = conn.execute(
                "UPDATE clients SET name = ?, phone = ?, email = ?, notes = ? WHERE id = ?",
                (
                    name,
                    (phone or "").strip() or None,
                    (email or "").strip() or None,
                    (notes or "").strip() or None,
                    client_id,
                ),
            )
            if cursor.rowcount == 0:
                raise ValueError("errors.client.not_found")
            for v in vehicles or []:
                owner = conn.execute(
                    "SELECT client_id FROM vehicles WHERE id = ?", (v["id"],)
                ).fetchone()
                if owner is None or int(owner[0]) != int(client_id):
                    raise ValueError("errors.vehicle.not_found")
                vehicle_service.save_details(
                    v["id"],
                    brand=v.get("brand"),
                    model=v.get("model"),
                    plate=v.get("plate"),
                    notes=v.get("notes"),
                    conn=conn,
                )

    def get_client_by_id(self, client_id):
        with get_connection() as conn:
            cursor = conn.cursor()

            cursor.execute("""
                SELECT *
                FROM clients
                WHERE id = ?
            """, (client_id,))

            return cursor.fetchone()


    def search_clients(self, query: str, limit: int = 80):
        """Clients whose name, phone or email contains ``query``, ignoring case
        and accents ("alvaro" finds "Álvaro"). An empty query returns all."""
        q = fold_text((query or "").strip())
        with get_connection() as conn:
            return conn.execute(
                """
                SELECT * FROM clients
                WHERE instr(fold_text(name), :q)
                   OR instr(fold_text(phone), :q)
                   OR instr(fold_text(email), :q)
                ORDER BY fold_text(name)
                LIMIT :limit
                """,
                {"q": q, "limit": limit},
            ).fetchall()
