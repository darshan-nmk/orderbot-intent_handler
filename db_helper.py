import logging
import mysql.connector

logger = logging.getLogger("uvicorn.error")

class Connection:
    def __init__(self, project_id: str, host='localhost', user='root', password='Dnmk@001'):
        auth = mysql.connector.connect(host=host, user=user, password=password, database='auth_and_agents')
        cur = auth.cursor()
        cur.execute("SELECT database_name FROM users WHERE agent_name = %s", (project_id,))
        row = cur.fetchone()
        cur.close()
        auth.close()
        if not row:
            raise ValueError(f"Unknown project_id: {project_id}")
        self.db_name = row[0]
        self.cnx = mysql.connector.connect(
            host=host, user=user, password=password,
            database=self.db_name, autocommit=True
        )

    def refresh(self):
        try:
            if not self.cnx.is_connected():
                self.cnx.reconnect(attempts=3, delay=5)
            else:
                self.cnx.ping(reconnect=True)
        except Exception:
            self.cnx = mysql.connector.connect(
                host=self.cnx.server_host, user=self.cnx.user,
                password=self.cnx.password, database=self.db_name,
                autocommit=True
            )

    def get_item_by_name(self, name: str):
        """Fetch item_id and price for a given food name."""
        self.refresh()
        cur = self.cnx.cursor()
        cur.execute("SELECT item_id, price FROM food_items WHERE name = %s", (name,))
        row = cur.fetchone()
        # Ensure all results are consumed to avoid 'Unread result found'
        cur.fetchall()
        cur.close()
        return (row[0], float(row[1])) if row else None

    def insert_order_item(self, order_id: int, item_id: int, qty: int, price: float) -> bool:
        self.refresh()
        cur = self.cnx.cursor()
        try:
            total = price * qty
            cur.execute(
                "INSERT INTO orders (order_id, item_id, quantity, total_price) VALUES (%s,%s,%s,%s)",
                (order_id, item_id, qty, total)
            )
            return True
        except Exception as e:
            logger.error(f"Error inserting order item: {e}")
            return False
        finally:
            cur.close()

    def insert_order_tracking(self, order_id: int, status: str):
        self.refresh()
        cur = self.cnx.cursor()
        cur.execute("INSERT INTO order_tracking (order_id, status) VALUES (%s,%s)", (order_id, status))
        cur.close()

    def get_next_order_id(self) -> int:
        self.refresh()
        cur = self.cnx.cursor()
        cur.execute("SELECT COALESCE(MAX(order_id),0)+1 FROM orders")
        nxt = cur.fetchone()[0]
        cur.close()
        return nxt

    def get_order_status(self, order_id: int):
        self.refresh()
        cur = self.cnx.cursor()
        cur.execute("SELECT status FROM order_tracking WHERE order_id=%s", (order_id,))
        row = cur.fetchone()
        cur.close()
        return row[0] if row else None

    def insert_customer(self, order_id: int, name: str, phone: str, addr: str):
        self.refresh()
        cur = self.cnx.cursor()
        cur.execute(
            "INSERT INTO customers (order_id, customer_name, phone_number, address) VALUES (%s,%s,%s,%s)",
            (order_id, name, phone, addr)
        )
        cur.close()

    def get_total_order_price(self, order_id: int) -> float:
        self.refresh()
        cur = self.cnx.cursor()
        cur.execute(
            "SELECT SUM(total_price) FROM orders WHERE order_id=%s", (order_id,)
        )
        total = cur.fetchone()[0] or 0.0
        cur.close()
        return float(total)

    def get_food_items(self):
        """Return list of tuples (item_id, name, price)."""
        self.refresh()
        cur = self.cnx.cursor()
        cur.execute("SELECT item_id, name, price FROM food_items")
        items = cur.fetchall()
        cur.close()
        return [(row[0], row[1], float(row[2])) for row in items]
