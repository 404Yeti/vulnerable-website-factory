"""Reusable business modules. Family routes, layouts and slot reads stay in the overlays."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import new_lab  # noqa: E402

LIB = ROOT / "assets" / "chassis" / "lib"
NINE = (
    ("banking", "northgate"),
    ("banking", "harbourline"),
    ("banking", "marrow"),
    ("ecommerce", "lumen"),
    ("ecommerce", "keel"),
    ("ecommerce", "folio"),
    ("healthcare", "meridian"),
    ("healthcare", "aster"),
    ("healthcare", "helix"),
)


def _node(script: str, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["node", "--disable-warning=ExperimentalWarning", "-e", script, *args],
        text=True,
        capture_output=True,
        check=False,
    )


OPEN_DB = r"""
function openDb() {
  try {
    const { DatabaseSync } = require("node:sqlite");
    return new DatabaseSync(":memory:");
  } catch (error) {
    const Database = require("better-sqlite3");
    return new Database(":memory:");
  }
}
"""


class BusinessModuleTests(unittest.TestCase):
    def test_pricing_uses_variant_deltas_and_quantity_tiers(self) -> None:
        result = _node(
            r"""
const pricing = require(process.argv[1]);
const product = { price_cents: 2975 };
if (pricing.unitPrice(product, 1, { price_delta_cents: 250 }, [], "variant") !== 3225) {
  throw new Error("variant delta");
}
if (pricing.unitPrice(product, 1, null, [], "variant") !== 2975) throw new Error("base price");
const tiers = [{ min_qty: 6, unit_cents: 2700 }, { min_qty: 12, unit_cents: 2400 }];
if (pricing.unitPrice(product, 1, { price_delta_cents: 250 }, tiers, "tier") !== 2975) {
  throw new Error("tier base");
}
if (pricing.unitPrice(product, 6, null, tiers, "tier") !== 2700) throw new Error("first tier");
if (pricing.unitPrice(product, 12, null, tiers, "tier") !== 2400) throw new Error("second tier");
if (pricing.lineCents(2700, 6) !== 16200) throw new Error("line");
if (pricing.cartTotal([{ line_cents: 100 }, { line_cents: 40 }]) !== 140) throw new Error("total");
""",
            str(LIB / "pricing.js"),
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_inventory_and_cart_reject_invalid_quantities(self) -> None:
        result = _node(
            r"""
const inventory = require(process.argv[1]);
const cart = require(process.argv[2]);
const product = { stock: 8, available: 1, moq: 4, case_size: 4 };
if (inventory.available(product, { stock: 3 }, "variant") !== 3) throw new Error("variant stock");
if (inventory.available(product, null, "product") !== 8) throw new Error("product stock");
if (inventory.available({ available: 0, stock: 5 }, null, "license") !== 0) throw new Error("license");
if (inventory.available({ available: 1, stock: 0 }, null, "license") !== 1) throw new Error("available title");
const badQty = cart.acceptQuantity({ qty: 0, stock: 8, mode: "variant" });
if (badQty.ok || badQty.reason !== "quantity") throw new Error("zero quantity");
const short = cart.acceptQuantity({ qty: 9, stock: 8, mode: "product" });
if (short.ok || short.reason !== "stock") throw new Error("stock");
const moq = cart.acceptQuantity({ qty: 2, stock: 20, moq: 4, caseSize: 4, mode: "case" });
if (moq.ok || moq.reason !== "case") throw new Error("case minimum");
const ok = cart.acceptQuantity({ qty: 8, stock: 20, moq: 4, caseSize: 4, mode: "case" });
if (!ok.ok) throw new Error("valid case quantity");
const missing = cart.acceptQuantity({ qty: 1, stock: 3, mode: "variant", variantRequired: true, variant: null });
if (missing.ok || missing.reason !== "variant") throw new Error("variant required");
""",
            str(LIB / "inventory.js"),
            str(LIB / "cart.js"),
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_checkout_persists_orders_and_keeps_stock_consistent(self) -> None:
        result = _node(
            OPEN_DB
            + r"""
const checkout = require(process.argv[1]);
const db = openDb();
db.exec(`
  CREATE TABLE products (id INTEGER PRIMARY KEY, stock INTEGER NOT NULL, available INTEGER NOT NULL, moq INTEGER NOT NULL, case_size INTEGER NOT NULL, price_cents INTEGER NOT NULL, name TEXT NOT NULL);
  CREATE TABLE variants (id INTEGER PRIMARY KEY, product_id INTEGER NOT NULL, label TEXT NOT NULL, stock INTEGER NOT NULL, price_delta_cents INTEGER NOT NULL);
  CREATE TABLE carts (id INTEGER PRIMARY KEY, org_id INTEGER NOT NULL, product_id INTEGER NOT NULL, variant_id INTEGER, qty INTEGER NOT NULL);
  CREATE TABLE orders (id INTEGER PRIMARY KEY AUTOINCREMENT, org_id INTEGER NOT NULL, title TEXT NOT NULL, amount_cents INTEGER NOT NULL, status TEXT NOT NULL, notes TEXT NOT NULL, reference TEXT NOT NULL, placed_at TEXT NOT NULL);
  CREATE TABLE order_lines (id INTEGER PRIMARY KEY AUTOINCREMENT, order_id INTEGER NOT NULL, org_id INTEGER NOT NULL, product_id INTEGER, name TEXT NOT NULL, variant_label TEXT NOT NULL, qty INTEGER NOT NULL, unit_cents INTEGER NOT NULL);
  CREATE TABLE licenses (id INTEGER PRIMARY KEY AUTOINCREMENT, org_id INTEGER NOT NULL, order_id INTEGER NOT NULL, product_id INTEGER NOT NULL, title TEXT NOT NULL, license_key TEXT NOT NULL, issued_at TEXT NOT NULL);
  CREATE TABLE purchase_orders (id INTEGER PRIMARY KEY AUTOINCREMENT, org_id INTEGER NOT NULL, order_id INTEGER NOT NULL, po_number TEXT NOT NULL, status TEXT NOT NULL, submitted_at TEXT NOT NULL);
`);
db.prepare("INSERT INTO products VALUES (1, 5, 1, 1, 1, 1000, 'Coat')").run();
db.prepare("INSERT INTO variants VALUES (1, 1, 'Small', 5, 0)").run();
db.prepare("INSERT INTO carts (org_id, product_id, variant_id, qty) VALUES (7, 1, 1, 2)").run();
db.prepare("INSERT INTO carts (org_id, product_id, variant_id, qty) VALUES (8, 1, 1, 1)").run();
const placed = checkout.place(db, {
  orgId: 7,
  stockMode: "variant",
  pricingMode: "variant",
  title: "Store order",
  notes: "Recipient: Ada",
  reference: "SO-7",
  placedAt: "2026-04-08 09:00",
  lines: [{ product_id: 1, variant_id: 1, name: "Coat", variant_label: "Small", qty: 2, unit_cents: 1000 }],
});
if (!placed.ok) throw new Error("place " + placed.reason);
const order = db.prepare("SELECT * FROM orders WHERE id = ? AND org_id = 7").get(placed.orderId);
if (!order || order.amount_cents !== 2000 || order.status !== "placed") throw new Error("order row");
if (db.prepare("SELECT stock FROM variants WHERE id = 1").get().stock !== 3) throw new Error("variant stock");
if (db.prepare("SELECT stock FROM products WHERE id = 1").get().stock !== 3) throw new Error("product stock");
if (db.prepare("SELECT COUNT(*) AS n FROM carts WHERE org_id = 7").get().n !== 0) throw new Error("cart cleared");
if (db.prepare("SELECT COUNT(*) AS n FROM carts WHERE org_id = 8").get().n !== 1) throw new Error("other cart kept");
if (db.prepare("SELECT COUNT(*) AS n FROM orders WHERE org_id = 8").get().n !== 0) throw new Error("other orders");
const empty = checkout.place(db, { orgId: 7, stockMode: "variant", pricingMode: "variant", title: "Store order", notes: "", reference: "SO-7", placedAt: "2026-04-08 09:01", lines: [] });
if (empty.ok || empty.reason !== "empty") throw new Error("empty cart");
db.prepare("UPDATE variants SET stock = 1 WHERE id = 1").run();
db.prepare("UPDATE products SET stock = 1 WHERE id = 1").run();
const stale = checkout.place(db, {
  orgId: 7, stockMode: "variant", pricingMode: "variant", title: "Store order", notes: "", reference: "SO-7", placedAt: "2026-04-08 09:02",
  lines: [{ product_id: 1, variant_id: 1, name: "Coat", variant_label: "Small", qty: 2, unit_cents: 1000 }],
});
if (stale.ok || stale.reason !== "stock") throw new Error("stale stock");
if (db.prepare("SELECT COUNT(*) AS n FROM orders WHERE org_id = 7").get().n !== 1) throw new Error("failed checkout wrote an order");
if (db.prepare("SELECT stock FROM variants WHERE id = 1").get().stock !== 1) throw new Error("failed checkout changed stock");
""",
            str(LIB / "checkout.js"),
        )
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)

    def test_activity_and_notifications_stay_inside_one_workspace(self) -> None:
        result = _node(
            OPEN_DB
            + r"""
const activity = require(process.argv[1]);
const inbox = require(process.argv[2]);
const bank = openDb();
bank.exec(`
  CREATE TABLE activity (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    org_id INTEGER NOT NULL,
    happened_at TEXT NOT NULL,
    actor TEXT NOT NULL,
    summary TEXT NOT NULL,
    unread INTEGER NOT NULL
  );
`);
activity.recordBanking(bank, 1, "Ada", "Added payee North", "2026-04-08 09:00");
activity.recordBanking(bank, 2, "Bea", "Added payee South", "2026-04-08 09:01");
const banking = inbox.bankingInbox(bank, 1);
if (banking.length !== 1 || banking[0].summary !== "Added payee North") throw new Error("banking inbox");
inbox.markBankingRead(bank, 1);
if (bank.prepare("SELECT unread FROM activity WHERE org_id = 1").get().unread !== 0) throw new Error("mark read");
if (bank.prepare("SELECT unread FROM activity WHERE org_id = 2").get().unread !== 1) throw new Error("other inbox changed");
const clinic = openDb();
clinic.exec(`
  CREATE TABLE activity (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    org_id INTEGER NOT NULL,
    kind TEXT NOT NULL,
    summary TEXT NOT NULL,
    created_at TEXT NOT NULL
  );
  CREATE TABLE notifications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    org_id INTEGER NOT NULL,
    body TEXT NOT NULL,
    created_at TEXT NOT NULL,
    read_at TEXT NOT NULL
  );
`);
activity.recordHealthcare(clinic, 1, "appointment", "Booked a visit", "2026-04-08 09:02");
activity.recordHealthcare(clinic, 2, "appointment", "Other visit", "2026-04-08 09:03");
inbox.notifyHealthcare(clinic, 1, "Visit booked", "2026-04-08 09:02");
inbox.notifyHealthcare(clinic, 2, "Other visit", "2026-04-08 09:03");
const notes = inbox.healthcareInbox(clinic, 1);
if (notes.length !== 1 || notes[0].body !== "Visit booked") throw new Error("healthcare inbox");
const history = activity.healthcareHistory(clinic, 1);
if (history.length !== 1 || history[0].kind !== "appointment") throw new Error("healthcare history");
""",
            str(LIB / "activity.js"),
            str(LIB / "notifications.js"),
        )
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)

    def test_family_overlays_call_the_business_modules(self) -> None:
        ecommerce = (ROOT / "assets" / "chassis" / "ecommerce" / "src" / "app.js").read_text(encoding="utf-8")
        banking = (ROOT / "assets" / "chassis" / "banking" / "src" / "app.js").read_text(encoding="utf-8")
        healthcare = (ROOT / "assets" / "chassis" / "healthcare" / "src" / "app.js").read_text(encoding="utf-8")
        for name in ("pricing", "inventory", "cart", "checkout", "catalog"):
            self.assertIn(f"shared('{name}.js')", ecommerce, name)
        self.assertNotIn("function unitPrice(", ecommerce)
        self.assertNotIn("function stockFor(", ecommerce)
        self.assertIn("shared('activity.js')", banking)
        self.assertIn("shared('notifications.js')", banking)
        self.assertIn("shared('activity.js')", healthcare)
        self.assertIn("shared('notifications.js')", healthcare)
        self.assertIn("{{statement_read}}", ecommerce)
        self.assertIn("cart.rows", ecommerce)
        cart_source = (LIB / "cart.js").read_text(encoding="utf-8")
        self.assertIn("FROM carts", cart_source)
        self.assertIn("WHERE carts.org_id = ?", cart_source)

    def test_nine_generated_apps_keep_family_workflows(self) -> None:
        for industry, variant in NINE:
            with self.subTest(variant=variant), tempfile.TemporaryDirectory() as tmp:
                lab = Path(tmp) / variant
                new_lab.generate(lab, "V04", industry, "easy", variant=variant)
                app = (lab / "src" / "app.js").read_text(encoding="utf-8")
                spec = json.loads((lab / "artifacts" / "app-spec.json").read_text(encoding="utf-8"))
                self.assertEqual(spec["variant"], variant)
                self.assertTrue((lab / "src" / "shared.js").is_file())
                if industry == "ecommerce":
                    self.assertIn("checkout.place", app)
                    self.assertIn("FROM products", app)
                if industry == "banking":
                    self.assertIn("activity.recordBanking", app)
                if industry == "healthcare":
                    self.assertIn("activity.recordHealthcare", app)


if __name__ == "__main__":
    unittest.main()
