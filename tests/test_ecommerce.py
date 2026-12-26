"""E-commerce family: three storefronts, separate from challenge difficulty."""

from __future__ import annotations

import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import check_lab  # noqa: E402
import new_lab  # noqa: E402

FAMILIES = json.loads((ROOT / "assets" / "chassis" / "families.json").read_text(encoding="utf-8"))
VARIANTS = ("lumen", "keel", "folio")


class EcommerceRegistryTests(unittest.TestCase):
    def test_ecommerce_is_implemented_with_three_variants(self) -> None:
        ecommerce = next(item for item in FAMILIES["families"] if item["id"] == "ecommerce")
        self.assertTrue(ecommerce["implemented"])
        self.assertEqual(ecommerce["variants"], ["lumen", "keel", "folio"])
        self.assertGreaterEqual(len(ecommerce["layouts"]), 3)
        self.assertTrue((ROOT / "assets" / "chassis" / "kit" / "families" / "ecommerce.css").is_file())
        implemented = [item["id"] for item in FAMILIES["families"] if item["implemented"]]
        self.assertEqual(implemented, ["banking", "ecommerce"])


class EcommerceSpecTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def test_default_ecommerce_lab_is_lumen_and_keeps_the_order_contract(self) -> None:
        lab = self.tmp / "lumen-v04-easy"
        new_lab.generate(lab, "V04", "ecommerce", "easy")
        spec = json.loads((lab / "artifacts" / "app-spec.json").read_text(encoding="utf-8"))
        meta = json.loads((lab / "artifacts" / "lab.json").read_text(encoding="utf-8"))
        self.assertEqual(spec["family"], "ecommerce")
        self.assertEqual(spec["variant"], "lumen")
        self.assertEqual(spec["challenge"]["difficulty"], "easy")
        self.assertNotIn("difficulty", spec["fidelity"])
        self.assertGreaterEqual(spec["fidelity"]["min_products"], 36)
        self.assertEqual(meta["route"], "/orders")
        self.assertEqual(meta["reserved_id"], 1000)
        app = (lab / "src" / "app.js").read_text(encoding="utf-8")
        self.assertIn("family: 'ecommerce'", app)
        self.assertIn("/dashboard", app)
        self.assertIn("/orders", app)
        self.assertIn("/shop", app)
        report = check_lab.run(lab, "src/slots")
        self.assertEqual(report.warnings, [])
        self.assertEqual(len(report.errors), 2, report.errors)

    def test_three_variants_differ_in_layout_home_and_workflow(self) -> None:
        seen = []
        homes = {"lumen": "/shop", "keel": "/catalog", "folio": "/discover"}
        markers = {
            "lumen": ("/wishlist", "variant"),
            "keel": ("/purchase-orders", "moq"),
            "folio": ("/library", "license"),
        }
        for variant in VARIANTS:
            lab = self.tmp / f"{variant}-v04-easy"
            new_lab.generate(lab, "V04", "ecommerce", "easy", variant=variant)
            spec = json.loads((lab / "artifacts" / "app-spec.json").read_text(encoding="utf-8"))
            app = (lab / "src" / "app.js").read_text(encoding="utf-8")
            catalog = (lab / "src" / "catalog.js").read_text(encoding="utf-8")
            seen.append((spec["branding"]["layout"], spec["branding"]["nav"], spec["fidelity"]["home"]))
            self.assertEqual(spec["variant"], variant)
            self.assertEqual(spec["fidelity"]["home"], homes[variant])
            self.assertIn("/reports", spec["fidelity"]["pages"])
            self.assertIn(markers[variant][0], spec["fidelity"]["pages"])
            self.assertIn(markers[variant][1], app.lower() + catalog.lower())
            self.assertIn("barChart", app)
            reports = (lab / "src" / "views" / "reports.ejs").read_text(encoding="utf-8")
            self.assertIn("bar-chart", reports)
            images = list((lab / "public" / "media").glob("*.svg"))
            self.assertGreaterEqual(len(images), 36, variant)
            self.assertTrue((lab / "public" / "media" / "logo.svg").is_file())
        self.assertEqual(len(set(seen)), 3)

    def test_procurement_and_healthcare_stay_on_the_scaffold(self) -> None:
        for industry, route in (("procurement", "/purchase-requests"), ("healthcare", "/visit-notes")):
            lab = self.tmp / f"{industry}-v04-easy"
            new_lab.generate(lab, "V04", industry, "easy")
            self.assertFalse((lab / "artifacts" / "app-spec.json").exists())
            app = (lab / "src" / "app.js").read_text(encoding="utf-8")
            self.assertNotIn("family: 'ecommerce'", app)
            meta = json.loads((lab / "artifacts" / "lab.json").read_text(encoding="utf-8"))
            self.assertEqual(meta["route"], route)

    def test_unknown_ecommerce_variant_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            new_lab.generate(self.tmp / "bad-v04-easy", "V04", "ecommerce", "easy", variant="northgate")

    def test_ecommerce_prompt_keeps_the_generated_storefront(self) -> None:
        lab = self.tmp / "keel-v04-medium"
        new_lab.generate(lab, "V04", "ecommerce", "medium", variant="keel")
        prompt = new_lab.agent_prompt(lab)
        self.assertIn("already a complete ecommerce product", prompt)
        self.assertIn("Do not edit Dockerfile", prompt)
        self.assertIn("check_fidelity.py", prompt)
        self.assertNotIn("Rewrite the landing copy", prompt)

    def test_catalog_copy_and_stock_stay_consistent(self) -> None:
        import subprocess

        script = r"""
const { catalogFor } = require(process.argv[1]);
for (const variant of ["lumen", "keel", "folio"]) {
  const catalog = catalogFor(variant);
  if (catalog.products.length < 36) throw new Error(variant + " catalog is too small");
  const categories = new Set(catalog.categories.map((row) => row.slug));
  for (const product of catalog.products) {
    if (!categories.has(product.category)) throw new Error(product.slug + " has an unknown category");
    if (/warehouse record used at checkout/.test(product.description)) {
      throw new Error(product.slug + " still uses the placeholder description");
    }
    if (!product.description.includes(product.name)) throw new Error(product.slug + " description omits the name");
    if (variant === "lumen") {
      const stock = product.variants.reduce((sum, row) => sum + row.stock, 0);
      if (stock !== product.stock) throw new Error(product.slug + " variant stock does not match");
      if ((product.stock > 0) !== Boolean(product.available)) throw new Error(product.slug + " availability disagrees with stock");
    }
    if (variant === "keel") {
      if (product.tiers.length < 2 || product.moq < 1 || product.stock < product.moq) {
        throw new Error(product.slug + " is missing wholesale terms");
      }
    }
    if (variant === "folio") {
      if (product.available && product.stock < 1) throw new Error(product.slug + " is licensable with no stock");
      if (!product.available && product.stock !== 0) throw new Error(product.slug + " is unavailable but stocked");
    }
  }
}
"""
        catalog = ROOT / "assets" / "chassis" / "ecommerce" / "src" / "catalog.js"
        result = subprocess.run(["node", "-e", script, str(catalog)], text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_landings_and_overviews_are_not_the_same_page(self) -> None:
        landing = (ROOT / "assets" / "chassis" / "ecommerce" / "src" / "views" / "landing.ejs").read_text(encoding="utf-8")
        dashboard = (ROOT / "assets" / "chassis" / "ecommerce" / "src" / "views" / "dashboard.ejs").read_text(encoding="utf-8")
        self.assertIn("The collection", landing)
        self.assertIn("Trade desk", landing)
        self.assertIn("Your shelf", landing)
        self.assertIn("Saved pieces", dashboard)
        self.assertIn("Open purchase orders", dashboard)
        self.assertIn("Licenses", dashboard)


if __name__ == "__main__":
    unittest.main()
