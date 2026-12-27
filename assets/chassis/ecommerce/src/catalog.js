'use strict';

// Synthetic catalogs. Prices, stock and categories are the source for every storefront page.
const CATALOGS = {
  "lumen": {
    "categories": [
      {
        "slug": "outerwear",
        "name": "Outerwear",
        "blurb": "Waxed cotton and wool for wet streets."
      },
      {
        "slug": "knitwear",
        "name": "Knitwear",
        "blurb": "Sweaters knitted for everyday wear."
      },
      {
        "slug": "home",
        "name": "Home",
        "blurb": "Linen, lamps and quiet objects for the house."
      },
      {
        "slug": "table",
        "name": "Table",
        "blurb": "Ceramics and glass for weeknight dinners."
      },
      {
        "slug": "travel",
        "name": "Travel",
        "blurb": "Bags and cases for short trips."
      },
      {
        "slug": "care",
        "name": "Care",
        "blurb": "Soaps and cloths made in small batches."
      }
    ],
    "products": [
      {
        "slug": "harbour-wax-jacket",
        "name": "Harbour wax jacket",
        "category": "outerwear",
        "summary": "Harbour wax jacket in the outerwear collection.",
        "description": "Harbour wax jacket is part of the outerwear collection. Cut for wet harbour streets and finished for everyday wear. The listed price is $29.75. Variant stock is Small 9, Medium 7, and 16 pieces remain in total.",
        "price_cents": 2975,
        "image": "lumen-harbour-wax-jacket.svg",
        "available": 1,
        "stock": 16,
        "case_size": 1,
        "moq": 1,
        "variants": [
          {
            "label": "Small",
            "stock": 9,
            "price_delta_cents": 0
          },
          {
            "label": "Medium",
            "stock": 7,
            "price_delta_cents": 0
          }
        ],
        "tiers": []
      },
      {
        "slug": "north-quay-coat",
        "name": "North quay coat",
        "category": "outerwear",
        "summary": "North quay coat in the outerwear collection.",
        "description": "North quay coat is part of the outerwear collection. Cut for wet harbour streets and finished for everyday wear. The listed price is $31.50. Variant stock is Small 10, Medium 8, and 18 pieces remain in total.",
        "price_cents": 3150,
        "image": "lumen-north-quay-coat.svg",
        "available": 1,
        "stock": 18,
        "case_size": 1,
        "moq": 1,
        "variants": [
          {
            "label": "Small",
            "stock": 10,
            "price_delta_cents": 0
          },
          {
            "label": "Medium",
            "stock": 8,
            "price_delta_cents": 0
          }
        ],
        "tiers": []
      },
      {
        "slug": "cedar-rain-cape",
        "name": "Cedar rain cape",
        "category": "outerwear",
        "summary": "Cedar rain cape in the outerwear collection.",
        "description": "Cedar rain cape is part of the outerwear collection. Cut for wet harbour streets and finished for everyday wear. The listed price is $33.25. Variant stock is Small 11, Medium 9, and 20 pieces remain in total.",
        "price_cents": 3325,
        "image": "lumen-cedar-rain-cape.svg",
        "available": 1,
        "stock": 20,
        "case_size": 1,
        "moq": 1,
        "variants": [
          {
            "label": "Small",
            "stock": 11,
            "price_delta_cents": 0
          },
          {
            "label": "Medium",
            "stock": 9,
            "price_delta_cents": 0
          }
        ],
        "tiers": []
      },
      {
        "slug": "linen-field-jacket",
        "name": "Linen field jacket",
        "category": "outerwear",
        "summary": "Linen field jacket in the outerwear collection.",
        "description": "Linen field jacket is part of the outerwear collection. Cut for wet harbour streets and finished for everyday wear. The listed price is $35.00. Variant stock is Small 12, Medium 6, and 18 pieces remain in total.",
        "price_cents": 3500,
        "image": "lumen-linen-field-jacket.svg",
        "available": 1,
        "stock": 18,
        "case_size": 1,
        "moq": 1,
        "variants": [
          {
            "label": "Small",
            "stock": 12,
            "price_delta_cents": 0
          },
          {
            "label": "Medium",
            "stock": 6,
            "price_delta_cents": 0
          }
        ],
        "tiers": []
      },
      {
        "slug": "wool-deck-coat",
        "name": "Wool deck coat",
        "category": "outerwear",
        "summary": "Wool deck coat in the outerwear collection.",
        "description": "Wool deck coat is part of the outerwear collection. Cut for wet harbour streets and finished for everyday wear. The listed price is $36.75. Variant stock is Small 8, Medium 7, and 15 pieces remain in total.",
        "price_cents": 3675,
        "image": "lumen-wool-deck-coat.svg",
        "available": 1,
        "stock": 15,
        "case_size": 1,
        "moq": 1,
        "variants": [
          {
            "label": "Small",
            "stock": 8,
            "price_delta_cents": 0
          },
          {
            "label": "Medium",
            "stock": 7,
            "price_delta_cents": 0
          }
        ],
        "tiers": []
      },
      {
        "slug": "salt-marsh-parka",
        "name": "Salt marsh parka",
        "category": "outerwear",
        "summary": "Salt marsh parka in the outerwear collection.",
        "description": "Salt marsh parka is part of the outerwear collection. Cut for wet harbour streets and finished for everyday wear. The listed price is $38.50. Both variants are sold out, so the piece cannot be added to a cart.",
        "price_cents": 3850,
        "image": "lumen-salt-marsh-parka.svg",
        "available": 0,
        "stock": 0,
        "case_size": 1,
        "moq": 1,
        "variants": [
          {
            "label": "Small",
            "stock": 0,
            "price_delta_cents": 0
          },
          {
            "label": "Medium",
            "stock": 0,
            "price_delta_cents": 0
          }
        ],
        "tiers": []
      },
      {
        "slug": "oat-cable-sweater",
        "name": "Oat cable sweater",
        "category": "knitwear",
        "summary": "Oat cable sweater in the knitwear collection.",
        "description": "Oat cable sweater is part of the knitwear collection. Knitted for daily use, with a quiet weight that holds its shape. The listed price is $40.25. Variant stock is Small 10, Medium 9, and 19 pieces remain in total.",
        "price_cents": 4025,
        "image": "lumen-oat-cable-sweater.svg",
        "available": 1,
        "stock": 19,
        "case_size": 1,
        "moq": 1,
        "variants": [
          {
            "label": "Small",
            "stock": 10,
            "price_delta_cents": 0
          },
          {
            "label": "Medium",
            "stock": 9,
            "price_delta_cents": 0
          }
        ],
        "tiers": []
      },
      {
        "slug": "ink-roll-neck",
        "name": "Ink roll neck",
        "category": "knitwear",
        "summary": "Ink roll neck in the knitwear collection.",
        "description": "Ink roll neck is part of the knitwear collection. Knitted for daily use, with a quiet weight that holds its shape. The listed price is $42.00. Variant stock is Small 11, Medium 6, and 17 pieces remain in total.",
        "price_cents": 4200,
        "image": "lumen-ink-roll-neck.svg",
        "available": 1,
        "stock": 17,
        "case_size": 1,
        "moq": 1,
        "variants": [
          {
            "label": "Small",
            "stock": 11,
            "price_delta_cents": 0
          },
          {
            "label": "Medium",
            "stock": 6,
            "price_delta_cents": 0
          }
        ],
        "tiers": []
      },
      {
        "slug": "harbour-cardigan",
        "name": "Harbour cardigan",
        "category": "knitwear",
        "summary": "Harbour cardigan in the knitwear collection.",
        "description": "Harbour cardigan is part of the knitwear collection. Knitted for daily use, with a quiet weight that holds its shape. The listed price is $43.75. Variant stock is Small 12, Medium 7, and 19 pieces remain in total.",
        "price_cents": 4375,
        "image": "lumen-harbour-cardigan.svg",
        "available": 1,
        "stock": 19,
        "case_size": 1,
        "moq": 1,
        "variants": [
          {
            "label": "Small",
            "stock": 12,
            "price_delta_cents": 0
          },
          {
            "label": "Medium",
            "stock": 7,
            "price_delta_cents": 0
          }
        ],
        "tiers": []
      },
      {
        "slug": "moss-fisherman-knit",
        "name": "Moss fisherman knit",
        "category": "knitwear",
        "summary": "Moss fisherman knit in the knitwear collection.",
        "description": "Moss fisherman knit is part of the knitwear collection. Knitted for daily use, with a quiet weight that holds its shape. The listed price is $45.50. Variant stock is Small 8, Medium 8, and 16 pieces remain in total.",
        "price_cents": 4550,
        "image": "lumen-moss-fisherman-knit.svg",
        "available": 1,
        "stock": 16,
        "case_size": 1,
        "moq": 1,
        "variants": [
          {
            "label": "Small",
            "stock": 8,
            "price_delta_cents": 0
          },
          {
            "label": "Medium",
            "stock": 8,
            "price_delta_cents": 0
          }
        ],
        "tiers": []
      },
      {
        "slug": "clay-crew-neck",
        "name": "Clay crew neck",
        "category": "knitwear",
        "summary": "Clay crew neck in the knitwear collection.",
        "description": "Clay crew neck is part of the knitwear collection. Knitted for daily use, with a quiet weight that holds its shape. The listed price is $47.25. Variant stock is Small 9, Medium 9, and 18 pieces remain in total.",
        "price_cents": 4725,
        "image": "lumen-clay-crew-neck.svg",
        "available": 1,
        "stock": 18,
        "case_size": 1,
        "moq": 1,
        "variants": [
          {
            "label": "Small",
            "stock": 9,
            "price_delta_cents": 0
          },
          {
            "label": "Medium",
            "stock": 9,
            "price_delta_cents": 0
          }
        ],
        "tiers": []
      },
      {
        "slug": "ivory-slipover",
        "name": "Ivory slipover",
        "category": "knitwear",
        "summary": "Ivory slipover in the knitwear collection.",
        "description": "Ivory slipover is part of the knitwear collection. Knitted for daily use, with a quiet weight that holds its shape. The listed price is $49.00. Variant stock is Small 10, Medium 6, and 16 pieces remain in total.",
        "price_cents": 4900,
        "image": "lumen-ivory-slipover.svg",
        "available": 1,
        "stock": 16,
        "case_size": 1,
        "moq": 1,
        "variants": [
          {
            "label": "Small",
            "stock": 10,
            "price_delta_cents": 0
          },
          {
            "label": "Medium",
            "stock": 6,
            "price_delta_cents": 0
          }
        ],
        "tiers": []
      },
      {
        "slug": "undyed-linen-throw",
        "name": "Undyed linen throw",
        "category": "home",
        "summary": "Undyed linen throw in the home collection.",
        "description": "Undyed linen throw is part of the home collection. Made for rooms that are used, not staged. The listed price is $50.75. Variant stock is Natural 11, Ink 7, and 18 pieces remain in total.",
        "price_cents": 5075,
        "image": "lumen-undyed-linen-throw.svg",
        "available": 1,
        "stock": 18,
        "case_size": 1,
        "moq": 1,
        "variants": [
          {
            "label": "Natural",
            "stock": 11,
            "price_delta_cents": 0
          },
          {
            "label": "Ink",
            "stock": 7,
            "price_delta_cents": 400
          }
        ],
        "tiers": []
      },
      {
        "slug": "brass-reading-lamp",
        "name": "Brass reading lamp",
        "category": "home",
        "summary": "Brass reading lamp in the home collection.",
        "description": "Brass reading lamp is part of the home collection. Made for rooms that are used, not staged. The listed price is $52.50. Variant stock is Natural 12, Ink 8, and 20 pieces remain in total.",
        "price_cents": 5250,
        "image": "lumen-brass-reading-lamp.svg",
        "available": 1,
        "stock": 20,
        "case_size": 1,
        "moq": 1,
        "variants": [
          {
            "label": "Natural",
            "stock": 12,
            "price_delta_cents": 0
          },
          {
            "label": "Ink",
            "stock": 8,
            "price_delta_cents": 400
          }
        ],
        "tiers": []
      },
      {
        "slug": "oak-valet-tray",
        "name": "Oak valet tray",
        "category": "home",
        "summary": "Oak valet tray in the home collection.",
        "description": "Oak valet tray is part of the home collection. Made for rooms that are used, not staged. The listed price is $54.25. Variant stock is Natural 8, Ink 9, and 17 pieces remain in total.",
        "price_cents": 5425,
        "image": "lumen-oak-valet-tray.svg",
        "available": 1,
        "stock": 17,
        "case_size": 1,
        "moq": 1,
        "variants": [
          {
            "label": "Natural",
            "stock": 8,
            "price_delta_cents": 0
          },
          {
            "label": "Ink",
            "stock": 9,
            "price_delta_cents": 400
          }
        ],
        "tiers": []
      },
      {
        "slug": "wool-floor-cushion",
        "name": "Wool floor cushion",
        "category": "home",
        "summary": "Wool floor cushion in the home collection.",
        "description": "Wool floor cushion is part of the home collection. Made for rooms that are used, not staged. The listed price is $56.00. Variant stock is Natural 9, Ink 6, and 15 pieces remain in total.",
        "price_cents": 5600,
        "image": "lumen-wool-floor-cushion.svg",
        "available": 1,
        "stock": 15,
        "case_size": 1,
        "moq": 1,
        "variants": [
          {
            "label": "Natural",
            "stock": 9,
            "price_delta_cents": 0
          },
          {
            "label": "Ink",
            "stock": 6,
            "price_delta_cents": 400
          }
        ],
        "tiers": []
      },
      {
        "slug": "linen-curtain-pair",
        "name": "Linen curtain pair",
        "category": "home",
        "summary": "Linen curtain pair in the home collection.",
        "description": "Linen curtain pair is part of the home collection. Made for rooms that are used, not staged. The listed price is $57.75. Variant stock is Natural 10, Ink 7, and 17 pieces remain in total.",
        "price_cents": 5775,
        "image": "lumen-linen-curtain-pair.svg",
        "available": 1,
        "stock": 17,
        "case_size": 1,
        "moq": 1,
        "variants": [
          {
            "label": "Natural",
            "stock": 10,
            "price_delta_cents": 0
          },
          {
            "label": "Ink",
            "stock": 7,
            "price_delta_cents": 400
          }
        ],
        "tiers": []
      },
      {
        "slug": "stoneware-bud-vase",
        "name": "Stoneware bud vase",
        "category": "home",
        "summary": "Stoneware bud vase in the home collection.",
        "description": "Stoneware bud vase is part of the home collection. Made for rooms that are used, not staged. The listed price is $59.50. Variant stock is Natural 11, Ink 8, and 19 pieces remain in total.",
        "price_cents": 5950,
        "image": "lumen-stoneware-bud-vase.svg",
        "available": 1,
        "stock": 19,
        "case_size": 1,
        "moq": 1,
        "variants": [
          {
            "label": "Natural",
            "stock": 11,
            "price_delta_cents": 0
          },
          {
            "label": "Ink",
            "stock": 8,
            "price_delta_cents": 400
          }
        ],
        "tiers": []
      },
      {
        "slug": "speckled-dinner-plate",
        "name": "Speckled dinner plate",
        "category": "table",
        "summary": "Speckled dinner plate in the table collection.",
        "description": "Speckled dinner plate is part of the table collection. Sized for weeknight dinners and easy to put away. The listed price is $61.25. Variant stock is Natural 12, Ink 9, and 21 pieces remain in total.",
        "price_cents": 6125,
        "image": "lumen-speckled-dinner-plate.svg",
        "available": 1,
        "stock": 21,
        "case_size": 1,
        "moq": 1,
        "variants": [
          {
            "label": "Natural",
            "stock": 12,
            "price_delta_cents": 0
          },
          {
            "label": "Ink",
            "stock": 9,
            "price_delta_cents": 400
          }
        ],
        "tiers": []
      },
      {
        "slug": "clear-carafe",
        "name": "Clear carafe",
        "category": "table",
        "summary": "Clear carafe in the table collection.",
        "description": "Clear carafe is part of the table collection. Sized for weeknight dinners and easy to put away. The listed price is $63.00. Variant stock is Natural 8, Ink 6, and 14 pieces remain in total.",
        "price_cents": 6300,
        "image": "lumen-clear-carafe.svg",
        "available": 1,
        "stock": 14,
        "case_size": 1,
        "moq": 1,
        "variants": [
          {
            "label": "Natural",
            "stock": 8,
            "price_delta_cents": 0
          },
          {
            "label": "Ink",
            "stock": 6,
            "price_delta_cents": 400
          }
        ],
        "tiers": []
      },
      {
        "slug": "ash-serving-board",
        "name": "Ash serving board",
        "category": "table",
        "summary": "Ash serving board in the table collection.",
        "description": "Ash serving board is part of the table collection. Sized for weeknight dinners and easy to put away. The listed price is $64.75. Variant stock is Natural 9, Ink 7, and 16 pieces remain in total.",
        "price_cents": 6475,
        "image": "lumen-ash-serving-board.svg",
        "available": 1,
        "stock": 16,
        "case_size": 1,
        "moq": 1,
        "variants": [
          {
            "label": "Natural",
            "stock": 9,
            "price_delta_cents": 0
          },
          {
            "label": "Ink",
            "stock": 7,
            "price_delta_cents": 400
          }
        ],
        "tiers": []
      },
      {
        "slug": "linen-napkin-set",
        "name": "Linen napkin set",
        "category": "table",
        "summary": "Linen napkin set in the table collection.",
        "description": "Linen napkin set is part of the table collection. Sized for weeknight dinners and easy to put away. The listed price is $66.50. Variant stock is Natural 10, Ink 8, and 18 pieces remain in total.",
        "price_cents": 6650,
        "image": "lumen-linen-napkin-set.svg",
        "available": 1,
        "stock": 18,
        "case_size": 1,
        "moq": 1,
        "variants": [
          {
            "label": "Natural",
            "stock": 10,
            "price_delta_cents": 0
          },
          {
            "label": "Ink",
            "stock": 8,
            "price_delta_cents": 400
          }
        ],
        "tiers": []
      },
      {
        "slug": "olive-oil-cruet",
        "name": "Olive oil cruet",
        "category": "table",
        "summary": "Olive oil cruet in the table collection.",
        "description": "Olive oil cruet is part of the table collection. Sized for weeknight dinners and easy to put away. The listed price is $68.25. Variant stock is Natural 11, Ink 9, and 20 pieces remain in total.",
        "price_cents": 6825,
        "image": "lumen-olive-oil-cruet.svg",
        "available": 1,
        "stock": 20,
        "case_size": 1,
        "moq": 1,
        "variants": [
          {
            "label": "Natural",
            "stock": 11,
            "price_delta_cents": 0
          },
          {
            "label": "Ink",
            "stock": 9,
            "price_delta_cents": 400
          }
        ],
        "tiers": []
      },
      {
        "slug": "breakfast-bowl",
        "name": "Breakfast bowl",
        "category": "table",
        "summary": "Breakfast bowl in the table collection.",
        "description": "Breakfast bowl is part of the table collection. Sized for weeknight dinners and easy to put away. The listed price is $70.00. Variant stock is Natural 12, Ink 6, and 18 pieces remain in total.",
        "price_cents": 7000,
        "image": "lumen-breakfast-bowl.svg",
        "available": 1,
        "stock": 18,
        "case_size": 1,
        "moq": 1,
        "variants": [
          {
            "label": "Natural",
            "stock": 12,
            "price_delta_cents": 0
          },
          {
            "label": "Ink",
            "stock": 6,
            "price_delta_cents": 400
          }
        ],
        "tiers": []
      },
      {
        "slug": "canvas-weekender",
        "name": "Canvas weekender",
        "category": "travel",
        "summary": "Canvas weekender in the travel collection.",
        "description": "Canvas weekender is part of the travel collection. Built for short trips and a single overnight bag. The listed price is $71.75. Variant stock is Natural 8, Ink 7, and 15 pieces remain in total.",
        "price_cents": 7175,
        "image": "lumen-canvas-weekender.svg",
        "available": 1,
        "stock": 15,
        "case_size": 1,
        "moq": 1,
        "variants": [
          {
            "label": "Natural",
            "stock": 8,
            "price_delta_cents": 0
          },
          {
            "label": "Ink",
            "stock": 7,
            "price_delta_cents": 400
          }
        ],
        "tiers": []
      },
      {
        "slug": "leather-passport-sleeve",
        "name": "Leather passport sleeve",
        "category": "travel",
        "summary": "Leather passport sleeve in the travel collection.",
        "description": "Leather passport sleeve is part of the travel collection. Built for short trips and a single overnight bag. The listed price is $73.50. Variant stock is Natural 9, Ink 8, and 17 pieces remain in total.",
        "price_cents": 7350,
        "image": "lumen-leather-passport-sleeve.svg",
        "available": 1,
        "stock": 17,
        "case_size": 1,
        "moq": 1,
        "variants": [
          {
            "label": "Natural",
            "stock": 9,
            "price_delta_cents": 0
          },
          {
            "label": "Ink",
            "stock": 8,
            "price_delta_cents": 400
          }
        ],
        "tiers": []
      },
      {
        "slug": "waxed-dopp-kit",
        "name": "Waxed dopp kit",
        "category": "travel",
        "summary": "Waxed dopp kit in the travel collection.",
        "description": "Waxed dopp kit is part of the travel collection. Built for short trips and a single overnight bag. The listed price is $75.25. Variant stock is Natural 10, Ink 9, and 19 pieces remain in total.",
        "price_cents": 7525,
        "image": "lumen-waxed-dopp-kit.svg",
        "available": 1,
        "stock": 19,
        "case_size": 1,
        "moq": 1,
        "variants": [
          {
            "label": "Natural",
            "stock": 10,
            "price_delta_cents": 0
          },
          {
            "label": "Ink",
            "stock": 9,
            "price_delta_cents": 400
          }
        ],
        "tiers": []
      },
      {
        "slug": "wool-travel-wrap",
        "name": "Wool travel wrap",
        "category": "travel",
        "summary": "Wool travel wrap in the travel collection.",
        "description": "Wool travel wrap is part of the travel collection. Built for short trips and a single overnight bag. The listed price is $77.00. Variant stock is Natural 11, Ink 6, and 17 pieces remain in total.",
        "price_cents": 7700,
        "image": "lumen-wool-travel-wrap.svg",
        "available": 1,
        "stock": 17,
        "case_size": 1,
        "moq": 1,
        "variants": [
          {
            "label": "Natural",
            "stock": 11,
            "price_delta_cents": 0
          },
          {
            "label": "Ink",
            "stock": 6,
            "price_delta_cents": 400
          }
        ],
        "tiers": []
      },
      {
        "slug": "folding-market-bag",
        "name": "Folding market bag",
        "category": "travel",
        "summary": "Folding market bag in the travel collection.",
        "description": "Folding market bag is part of the travel collection. Built for short trips and a single overnight bag. The listed price is $78.75. Variant stock is Natural 12, Ink 7, and 19 pieces remain in total.",
        "price_cents": 7875,
        "image": "lumen-folding-market-bag.svg",
        "available": 1,
        "stock": 19,
        "case_size": 1,
        "moq": 1,
        "variants": [
          {
            "label": "Natural",
            "stock": 12,
            "price_delta_cents": 0
          },
          {
            "label": "Ink",
            "stock": 7,
            "price_delta_cents": 400
          }
        ],
        "tiers": []
      },
      {
        "slug": "cabin-document-case",
        "name": "Cabin document case",
        "category": "travel",
        "summary": "Cabin document case in the travel collection.",
        "description": "Cabin document case is part of the travel collection. Built for short trips and a single overnight bag. The listed price is $80.50. Variant stock is Natural 8, Ink 8, and 16 pieces remain in total.",
        "price_cents": 8050,
        "image": "lumen-cabin-document-case.svg",
        "available": 1,
        "stock": 16,
        "case_size": 1,
        "moq": 1,
        "variants": [
          {
            "label": "Natural",
            "stock": 8,
            "price_delta_cents": 0
          },
          {
            "label": "Ink",
            "stock": 8,
            "price_delta_cents": 400
          }
        ],
        "tiers": []
      },
      {
        "slug": "cedar-hand-soap",
        "name": "Cedar hand soap",
        "category": "care",
        "summary": "Cedar hand soap in the care collection.",
        "description": "Cedar hand soap is part of the care collection. Prepared in small batches for the washstand. The listed price is $82.25. Variant stock is Natural 9, Ink 9, and 18 pieces remain in total.",
        "price_cents": 8225,
        "image": "lumen-cedar-hand-soap.svg",
        "available": 1,
        "stock": 18,
        "case_size": 1,
        "moq": 1,
        "variants": [
          {
            "label": "Natural",
            "stock": 9,
            "price_delta_cents": 0
          },
          {
            "label": "Ink",
            "stock": 9,
            "price_delta_cents": 400
          }
        ],
        "tiers": []
      },
      {
        "slug": "oat-bath-cloth",
        "name": "Oat bath cloth",
        "category": "care",
        "summary": "Oat bath cloth in the care collection.",
        "description": "Oat bath cloth is part of the care collection. Prepared in small batches for the washstand. The listed price is $84.00. Variant stock is Natural 10, Ink 6, and 16 pieces remain in total.",
        "price_cents": 8400,
        "image": "lumen-oat-bath-cloth.svg",
        "available": 1,
        "stock": 16,
        "case_size": 1,
        "moq": 1,
        "variants": [
          {
            "label": "Natural",
            "stock": 10,
            "price_delta_cents": 0
          },
          {
            "label": "Ink",
            "stock": 6,
            "price_delta_cents": 400
          }
        ],
        "tiers": []
      },
      {
        "slug": "harbour-hair-oil",
        "name": "Harbour hair oil",
        "category": "care",
        "summary": "Harbour hair oil in the care collection.",
        "description": "Harbour hair oil is part of the care collection. Prepared in small batches for the washstand. The listed price is $85.75. Variant stock is Natural 11, Ink 7, and 18 pieces remain in total.",
        "price_cents": 8575,
        "image": "lumen-harbour-hair-oil.svg",
        "available": 1,
        "stock": 18,
        "case_size": 1,
        "moq": 1,
        "variants": [
          {
            "label": "Natural",
            "stock": 11,
            "price_delta_cents": 0
          },
          {
            "label": "Ink",
            "stock": 7,
            "price_delta_cents": 400
          }
        ],
        "tiers": []
      },
      {
        "slug": "linen-laundry-bag",
        "name": "Linen laundry bag",
        "category": "care",
        "summary": "Linen laundry bag in the care collection.",
        "description": "Linen laundry bag is part of the care collection. Prepared in small batches for the washstand. The listed price is $87.50. Variant stock is Natural 12, Ink 8, and 20 pieces remain in total.",
        "price_cents": 8750,
        "image": "lumen-linen-laundry-bag.svg",
        "available": 1,
        "stock": 20,
        "case_size": 1,
        "moq": 1,
        "variants": [
          {
            "label": "Natural",
            "stock": 12,
            "price_delta_cents": 0
          },
          {
            "label": "Ink",
            "stock": 8,
            "price_delta_cents": 400
          }
        ],
        "tiers": []
      },
      {
        "slug": "clay-face-cloth",
        "name": "Clay face cloth",
        "category": "care",
        "summary": "Clay face cloth in the care collection.",
        "description": "Clay face cloth is part of the care collection. Prepared in small batches for the washstand. The listed price is $89.25. Variant stock is Natural 8, Ink 9, and 17 pieces remain in total.",
        "price_cents": 8925,
        "image": "lumen-clay-face-cloth.svg",
        "available": 1,
        "stock": 17,
        "case_size": 1,
        "moq": 1,
        "variants": [
          {
            "label": "Natural",
            "stock": 8,
            "price_delta_cents": 0
          },
          {
            "label": "Ink",
            "stock": 9,
            "price_delta_cents": 400
          }
        ],
        "tiers": []
      },
      {
        "slug": "beeswax-tin",
        "name": "Beeswax tin",
        "category": "care",
        "summary": "Beeswax tin in the care collection.",
        "description": "Beeswax tin is part of the care collection. Prepared in small batches for the washstand. The listed price is $91.00. Variant stock is Natural 9, Ink 6, and 15 pieces remain in total.",
        "price_cents": 9100,
        "image": "lumen-beeswax-tin.svg",
        "available": 1,
        "stock": 15,
        "case_size": 1,
        "moq": 1,
        "variants": [
          {
            "label": "Natural",
            "stock": 9,
            "price_delta_cents": 0
          },
          {
            "label": "Ink",
            "stock": 6,
            "price_delta_cents": 400
          }
        ],
        "tiers": []
      }
    ]
  },
  "keel": {
    "categories": [
      {
        "slug": "packaging",
        "name": "Packaging",
        "blurb": "Cartons, liners and tape by the case."
      },
      {
        "slug": "hardware",
        "name": "Hardware",
        "blurb": "Fixings and fittings for shop floors."
      },
      {
        "slug": "pantry",
        "name": "Pantry",
        "blurb": "Dry goods packed for kitchens."
      },
      {
        "slug": "cleaning",
        "name": "Cleaning",
        "blurb": "Concentrates and cloths for facilities."
      },
      {
        "slug": "front",
        "name": "Front of house",
        "blurb": "Service ware for counters and tables."
      },
      {
        "slug": "storage",
        "name": "Storage",
        "blurb": "Bins and shelving for stockrooms."
      }
    ],
    "products": [
      {
        "slug": "harbour-crate-liner",
        "name": "Harbour crate liner",
        "category": "packaging",
        "summary": "Harbour crate liner, case of 12, minimum 12.",
        "description": "Harbour crate liner is a packaging line. Used on the packing bench and sold only in whole cases. A case holds 12 and the minimum order is 12. The opening unit price is $9.40, and $8.60 applies from 48 units. 108 units are on hand.",
        "price_cents": 940,
        "image": "keel-harbour-crate-liner.svg",
        "available": 1,
        "stock": 108,
        "case_size": 12,
        "moq": 12,
        "variants": [],
        "tiers": [
          {
            "min_qty": 12,
            "unit_cents": 940
          },
          {
            "min_qty": 48,
            "unit_cents": 860
          }
        ]
      },
      {
        "slug": "kraft-mailer-case",
        "name": "Kraft mailer case",
        "category": "packaging",
        "summary": "Kraft mailer case, case of 6, minimum 6.",
        "description": "Kraft mailer case is a packaging line. Used on the packing bench and sold only in whole cases. A case holds 6 and the minimum order is 6. The opening unit price is $9.80, and $9.00 applies from 24 units. 60 units are on hand.",
        "price_cents": 980,
        "image": "keel-kraft-mailer-case.svg",
        "available": 1,
        "stock": 60,
        "case_size": 6,
        "moq": 6,
        "variants": [],
        "tiers": [
          {
            "min_qty": 6,
            "unit_cents": 980
          },
          {
            "min_qty": 24,
            "unit_cents": 900
          }
        ]
      },
      {
        "slug": "void-fill-sack",
        "name": "Void fill sack",
        "category": "packaging",
        "summary": "Void fill sack, case of 12, minimum 12.",
        "description": "Void fill sack is a packaging line. Used on the packing bench and sold only in whole cases. A case holds 12 and the minimum order is 12. The opening unit price is $10.20, and $9.40 applies from 48 units. 132 units are on hand.",
        "price_cents": 1020,
        "image": "keel-void-fill-sack.svg",
        "available": 1,
        "stock": 132,
        "case_size": 12,
        "moq": 12,
        "variants": [],
        "tiers": [
          {
            "min_qty": 12,
            "unit_cents": 1020
          },
          {
            "min_qty": 48,
            "unit_cents": 940
          }
        ]
      },
      {
        "slug": "packing-tape-carton",
        "name": "Packing tape carton",
        "category": "packaging",
        "summary": "Packing tape carton, case of 6, minimum 6.",
        "description": "Packing tape carton is a packaging line. Used on the packing bench and sold only in whole cases. A case holds 6 and the minimum order is 6. The opening unit price is $10.60, and $9.80 applies from 24 units. 72 units are on hand.",
        "price_cents": 1060,
        "image": "keel-packing-tape-carton.svg",
        "available": 1,
        "stock": 72,
        "case_size": 6,
        "moq": 6,
        "variants": [],
        "tiers": [
          {
            "min_qty": 6,
            "unit_cents": 1060
          },
          {
            "min_qty": 24,
            "unit_cents": 980
          }
        ]
      },
      {
        "slug": "insulated-shipper",
        "name": "Insulated shipper",
        "category": "packaging",
        "summary": "Insulated shipper, case of 12, minimum 12.",
        "description": "Insulated shipper is a packaging line. Used on the packing bench and sold only in whole cases. A case holds 12 and the minimum order is 12. The opening unit price is $11.00, and $10.20 applies from 48 units. 96 units are on hand.",
        "price_cents": 1100,
        "image": "keel-insulated-shipper.svg",
        "available": 1,
        "stock": 96,
        "case_size": 12,
        "moq": 12,
        "variants": [],
        "tiers": [
          {
            "min_qty": 12,
            "unit_cents": 1100
          },
          {
            "min_qty": 48,
            "unit_cents": 1020
          }
        ]
      },
      {
        "slug": "label-roll-case",
        "name": "Label roll case",
        "category": "packaging",
        "summary": "Label roll case, case of 6, minimum 6.",
        "description": "Label roll case is a packaging line. Used on the packing bench and sold only in whole cases. A case holds 6 and the minimum order is 6. The opening unit price is $11.40, and $10.60 applies from 24 units. 54 units are on hand.",
        "price_cents": 1140,
        "image": "keel-label-roll-case.svg",
        "available": 1,
        "stock": 54,
        "case_size": 6,
        "moq": 6,
        "variants": [],
        "tiers": [
          {
            "min_qty": 6,
            "unit_cents": 1140
          },
          {
            "min_qty": 24,
            "unit_cents": 1060
          }
        ]
      },
      {
        "slug": "shelf-bracket-case",
        "name": "Shelf bracket case",
        "category": "hardware",
        "summary": "Shelf bracket case, case of 12, minimum 12.",
        "description": "Shelf bracket case is a hardware line. Held as trade stock for fit-out and replacement work. A case holds 12 and the minimum order is 12. The opening unit price is $11.80, and $11.00 applies from 48 units. 120 units are on hand.",
        "price_cents": 1180,
        "image": "keel-shelf-bracket-case.svg",
        "available": 1,
        "stock": 120,
        "case_size": 12,
        "moq": 12,
        "variants": [],
        "tiers": [
          {
            "min_qty": 12,
            "unit_cents": 1180
          },
          {
            "min_qty": 48,
            "unit_cents": 1100
          }
        ]
      },
      {
        "slug": "counter-hinge-pack",
        "name": "Counter hinge pack",
        "category": "hardware",
        "summary": "Counter hinge pack, case of 6, minimum 6.",
        "description": "Counter hinge pack is a hardware line. Held as trade stock for fit-out and replacement work. A case holds 6 and the minimum order is 6. The opening unit price is $12.20, and $11.40 applies from 24 units. 66 units are on hand.",
        "price_cents": 1220,
        "image": "keel-counter-hinge-pack.svg",
        "available": 1,
        "stock": 66,
        "case_size": 6,
        "moq": 6,
        "variants": [],
        "tiers": [
          {
            "min_qty": 6,
            "unit_cents": 1220
          },
          {
            "min_qty": 24,
            "unit_cents": 1140
          }
        ]
      },
      {
        "slug": "cable-clip-carton",
        "name": "Cable clip carton",
        "category": "hardware",
        "summary": "Cable clip carton, case of 12, minimum 12.",
        "description": "Cable clip carton is a hardware line. Held as trade stock for fit-out and replacement work. A case holds 12 and the minimum order is 12. The opening unit price is $12.60, and $11.80 applies from 48 units. 144 units are on hand.",
        "price_cents": 1260,
        "image": "keel-cable-clip-carton.svg",
        "available": 1,
        "stock": 144,
        "case_size": 12,
        "moq": 12,
        "variants": [],
        "tiers": [
          {
            "min_qty": 12,
            "unit_cents": 1260
          },
          {
            "min_qty": 48,
            "unit_cents": 1180
          }
        ]
      },
      {
        "slug": "door-stop-case",
        "name": "Door stop case",
        "category": "hardware",
        "summary": "Door stop case, case of 6, minimum 6.",
        "description": "Door stop case is a hardware line. Held as trade stock for fit-out and replacement work. A case holds 6 and the minimum order is 6. The opening unit price is $13.00, and $12.20 applies from 24 units. 48 units are on hand.",
        "price_cents": 1300,
        "image": "keel-door-stop-case.svg",
        "available": 1,
        "stock": 48,
        "case_size": 6,
        "moq": 6,
        "variants": [],
        "tiers": [
          {
            "min_qty": 6,
            "unit_cents": 1300
          },
          {
            "min_qty": 24,
            "unit_cents": 1220
          }
        ]
      },
      {
        "slug": "hook-rail-pack",
        "name": "Hook rail pack",
        "category": "hardware",
        "summary": "Hook rail pack, case of 12, minimum 12.",
        "description": "Hook rail pack is a hardware line. Held as trade stock for fit-out and replacement work. A case holds 12 and the minimum order is 12. The opening unit price is $13.40, and $12.60 applies from 48 units. 108 units are on hand.",
        "price_cents": 1340,
        "image": "keel-hook-rail-pack.svg",
        "available": 1,
        "stock": 108,
        "case_size": 12,
        "moq": 12,
        "variants": [],
        "tiers": [
          {
            "min_qty": 12,
            "unit_cents": 1340
          },
          {
            "min_qty": 48,
            "unit_cents": 1260
          }
        ]
      },
      {
        "slug": "caster-set-case",
        "name": "Caster set case",
        "category": "hardware",
        "summary": "Caster set case, case of 6, minimum 6.",
        "description": "Caster set case is a hardware line. Held as trade stock for fit-out and replacement work. A case holds 6 and the minimum order is 6. The opening unit price is $13.80, and $13.00 applies from 24 units. 60 units are on hand.",
        "price_cents": 1380,
        "image": "keel-caster-set-case.svg",
        "available": 1,
        "stock": 60,
        "case_size": 6,
        "moq": 6,
        "variants": [],
        "tiers": [
          {
            "min_qty": 6,
            "unit_cents": 1380
          },
          {
            "min_qty": 24,
            "unit_cents": 1300
          }
        ]
      },
      {
        "slug": "sea-salt-sack",
        "name": "Sea salt sack",
        "category": "pantry",
        "summary": "Sea salt sack, case of 12, minimum 12.",
        "description": "Sea salt sack is a pantry line. Sold to trade accounts by the case. A case holds 12 and the minimum order is 12. The opening unit price is $14.20, and $13.40 applies from 48 units. 132 units are on hand.",
        "price_cents": 1420,
        "image": "keel-sea-salt-sack.svg",
        "available": 1,
        "stock": 132,
        "case_size": 12,
        "moq": 12,
        "variants": [],
        "tiers": [
          {
            "min_qty": 12,
            "unit_cents": 1420
          },
          {
            "min_qty": 48,
            "unit_cents": 1340
          }
        ]
      },
      {
        "slug": "rolled-oat-case",
        "name": "Rolled oat case",
        "category": "pantry",
        "summary": "Rolled oat case, case of 6, minimum 6.",
        "description": "Rolled oat case is a pantry line. Sold to trade accounts by the case. A case holds 6 and the minimum order is 6. The opening unit price is $14.60, and $13.80 applies from 24 units. 72 units are on hand.",
        "price_cents": 1460,
        "image": "keel-rolled-oat-case.svg",
        "available": 1,
        "stock": 72,
        "case_size": 6,
        "moq": 6,
        "variants": [],
        "tiers": [
          {
            "min_qty": 6,
            "unit_cents": 1460
          },
          {
            "min_qty": 24,
            "unit_cents": 1380
          }
        ]
      },
      {
        "slug": "olive-oil-tin-case",
        "name": "Olive oil tin case",
        "category": "pantry",
        "summary": "Olive oil tin case, case of 12, minimum 12.",
        "description": "Olive oil tin case is a pantry line. Sold to trade accounts by the case. A case holds 12 and the minimum order is 12. The opening unit price is $15.00, and $14.20 applies from 48 units. 96 units are on hand.",
        "price_cents": 1500,
        "image": "keel-olive-oil-tin-case.svg",
        "available": 1,
        "stock": 96,
        "case_size": 12,
        "moq": 12,
        "variants": [],
        "tiers": [
          {
            "min_qty": 12,
            "unit_cents": 1500
          },
          {
            "min_qty": 48,
            "unit_cents": 1420
          }
        ]
      },
      {
        "slug": "house-tea-chest",
        "name": "House tea chest",
        "category": "pantry",
        "summary": "House tea chest, case of 6, minimum 6.",
        "description": "House tea chest is a pantry line. Sold to trade accounts by the case. A case holds 6 and the minimum order is 6. The opening unit price is $15.40, and $14.60 applies from 24 units. 54 units are on hand.",
        "price_cents": 1540,
        "image": "keel-house-tea-chest.svg",
        "available": 1,
        "stock": 54,
        "case_size": 6,
        "moq": 6,
        "variants": [],
        "tiers": [
          {
            "min_qty": 6,
            "unit_cents": 1540
          },
          {
            "min_qty": 24,
            "unit_cents": 1460
          }
        ]
      },
      {
        "slug": "dried-bean-sack",
        "name": "Dried bean sack",
        "category": "pantry",
        "summary": "Dried bean sack, case of 12, minimum 12.",
        "description": "Dried bean sack is a pantry line. Sold to trade accounts by the case. A case holds 12 and the minimum order is 12. The opening unit price is $15.80, and $15.00 applies from 48 units. 120 units are on hand.",
        "price_cents": 1580,
        "image": "keel-dried-bean-sack.svg",
        "available": 1,
        "stock": 120,
        "case_size": 12,
        "moq": 12,
        "variants": [],
        "tiers": [
          {
            "min_qty": 12,
            "unit_cents": 1580
          },
          {
            "min_qty": 48,
            "unit_cents": 1500
          }
        ]
      },
      {
        "slug": "stock-cube-carton",
        "name": "Stock cube carton",
        "category": "pantry",
        "summary": "Stock cube carton, case of 6, minimum 6.",
        "description": "Stock cube carton is a pantry line. Sold to trade accounts by the case. A case holds 6 and the minimum order is 6. The opening unit price is $16.20, and $15.40 applies from 24 units. 66 units are on hand.",
        "price_cents": 1620,
        "image": "keel-stock-cube-carton.svg",
        "available": 1,
        "stock": 66,
        "case_size": 6,
        "moq": 6,
        "variants": [],
        "tiers": [
          {
            "min_qty": 6,
            "unit_cents": 1620
          },
          {
            "min_qty": 24,
            "unit_cents": 1540
          }
        ]
      },
      {
        "slug": "floor-concentrate-case",
        "name": "Floor concentrate case",
        "category": "cleaning",
        "summary": "Floor concentrate case, case of 12, minimum 12.",
        "description": "Floor concentrate case is a cleaning line. Specified for kitchen and floor crews that reorder by the case. A case holds 12 and the minimum order is 12. The opening unit price is $16.60, and $15.80 applies from 48 units. 144 units are on hand.",
        "price_cents": 1660,
        "image": "keel-floor-concentrate-case.svg",
        "available": 1,
        "stock": 144,
        "case_size": 12,
        "moq": 12,
        "variants": [],
        "tiers": [
          {
            "min_qty": 12,
            "unit_cents": 1660
          },
          {
            "min_qty": 48,
            "unit_cents": 1580
          }
        ]
      },
      {
        "slug": "microfibre-cloth-pack",
        "name": "Microfibre cloth pack",
        "category": "cleaning",
        "summary": "Microfibre cloth pack, case of 6, minimum 6.",
        "description": "Microfibre cloth pack is a cleaning line. Specified for kitchen and floor crews that reorder by the case. A case holds 6 and the minimum order is 6. The opening unit price is $17.00, and $16.20 applies from 24 units. 48 units are on hand.",
        "price_cents": 1700,
        "image": "keel-microfibre-cloth-pack.svg",
        "available": 1,
        "stock": 48,
        "case_size": 6,
        "moq": 6,
        "variants": [],
        "tiers": [
          {
            "min_qty": 6,
            "unit_cents": 1700
          },
          {
            "min_qty": 24,
            "unit_cents": 1620
          }
        ]
      },
      {
        "slug": "glass-cleaner-case",
        "name": "Glass cleaner case",
        "category": "cleaning",
        "summary": "Glass cleaner case, case of 12, minimum 12.",
        "description": "Glass cleaner case is a cleaning line. Specified for kitchen and floor crews that reorder by the case. A case holds 12 and the minimum order is 12. The opening unit price is $17.40, and $16.60 applies from 48 units. 108 units are on hand.",
        "price_cents": 1740,
        "image": "keel-glass-cleaner-case.svg",
        "available": 1,
        "stock": 108,
        "case_size": 12,
        "moq": 12,
        "variants": [],
        "tiers": [
          {
            "min_qty": 12,
            "unit_cents": 1740
          },
          {
            "min_qty": 48,
            "unit_cents": 1660
          }
        ]
      },
      {
        "slug": "bin-liner-carton",
        "name": "Bin liner carton",
        "category": "cleaning",
        "summary": "Bin liner carton, case of 6, minimum 6.",
        "description": "Bin liner carton is a cleaning line. Specified for kitchen and floor crews that reorder by the case. A case holds 6 and the minimum order is 6. The opening unit price is $17.80, and $17.00 applies from 24 units. 60 units are on hand.",
        "price_cents": 1780,
        "image": "keel-bin-liner-carton.svg",
        "available": 1,
        "stock": 60,
        "case_size": 6,
        "moq": 6,
        "variants": [],
        "tiers": [
          {
            "min_qty": 6,
            "unit_cents": 1780
          },
          {
            "min_qty": 24,
            "unit_cents": 1700
          }
        ]
      },
      {
        "slug": "hand-soap-refill",
        "name": "Hand soap refill",
        "category": "cleaning",
        "summary": "Hand soap refill, case of 12, minimum 12.",
        "description": "Hand soap refill is a cleaning line. Specified for kitchen and floor crews that reorder by the case. A case holds 12 and the minimum order is 12. The opening unit price is $18.20, and $17.40 applies from 48 units. 132 units are on hand.",
        "price_cents": 1820,
        "image": "keel-hand-soap-refill.svg",
        "available": 1,
        "stock": 132,
        "case_size": 12,
        "moq": 12,
        "variants": [],
        "tiers": [
          {
            "min_qty": 12,
            "unit_cents": 1820
          },
          {
            "min_qty": 48,
            "unit_cents": 1740
          }
        ]
      },
      {
        "slug": "degreaser-case",
        "name": "Degreaser case",
        "category": "cleaning",
        "summary": "Degreaser case, case of 6, minimum 6.",
        "description": "Degreaser case is a cleaning line. Specified for kitchen and floor crews that reorder by the case. A case holds 6 and the minimum order is 6. The opening unit price is $18.60, and $17.80 applies from 24 units. 72 units are on hand.",
        "price_cents": 1860,
        "image": "keel-degreaser-case.svg",
        "available": 1,
        "stock": 72,
        "case_size": 6,
        "moq": 6,
        "variants": [],
        "tiers": [
          {
            "min_qty": 6,
            "unit_cents": 1860
          },
          {
            "min_qty": 24,
            "unit_cents": 1780
          }
        ]
      },
      {
        "slug": "tumbler-case",
        "name": "Tumbler case",
        "category": "front",
        "summary": "Tumbler case, case of 12, minimum 12.",
        "description": "Tumbler case is a front of house line. Supplied for service counters that buy in case quantities. A case holds 12 and the minimum order is 12. The opening unit price is $19.00, and $18.20 applies from 48 units. 96 units are on hand.",
        "price_cents": 1900,
        "image": "keel-tumbler-case.svg",
        "available": 1,
        "stock": 96,
        "case_size": 12,
        "moq": 12,
        "variants": [],
        "tiers": [
          {
            "min_qty": 12,
            "unit_cents": 1900
          },
          {
            "min_qty": 48,
            "unit_cents": 1820
          }
        ]
      },
      {
        "slug": "side-plate-case",
        "name": "Side plate case",
        "category": "front",
        "summary": "Side plate case, case of 6, minimum 6.",
        "description": "Side plate case is a front of house line. Supplied for service counters that buy in case quantities. A case holds 6 and the minimum order is 6. The opening unit price is $19.40, and $18.60 applies from 24 units. 54 units are on hand.",
        "price_cents": 1940,
        "image": "keel-side-plate-case.svg",
        "available": 1,
        "stock": 54,
        "case_size": 6,
        "moq": 6,
        "variants": [],
        "tiers": [
          {
            "min_qty": 6,
            "unit_cents": 1940
          },
          {
            "min_qty": 24,
            "unit_cents": 1860
          }
        ]
      },
      {
        "slug": "cutlery-roll-pack",
        "name": "Cutlery roll pack",
        "category": "front",
        "summary": "Cutlery roll pack, case of 12, minimum 12.",
        "description": "Cutlery roll pack is a front of house line. Supplied for service counters that buy in case quantities. A case holds 12 and the minimum order is 12. The opening unit price is $19.80, and $19.00 applies from 48 units. 120 units are on hand.",
        "price_cents": 1980,
        "image": "keel-cutlery-roll-pack.svg",
        "available": 1,
        "stock": 120,
        "case_size": 12,
        "moq": 12,
        "variants": [],
        "tiers": [
          {
            "min_qty": 12,
            "unit_cents": 1980
          },
          {
            "min_qty": 48,
            "unit_cents": 1900
          }
        ]
      },
      {
        "slug": "napkin-carton",
        "name": "Napkin carton",
        "category": "front",
        "summary": "Napkin carton, case of 6, minimum 6.",
        "description": "Napkin carton is a front of house line. Supplied for service counters that buy in case quantities. A case holds 6 and the minimum order is 6. The opening unit price is $20.20, and $19.40 applies from 24 units. 66 units are on hand.",
        "price_cents": 2020,
        "image": "keel-napkin-carton.svg",
        "available": 1,
        "stock": 66,
        "case_size": 6,
        "moq": 6,
        "variants": [],
        "tiers": [
          {
            "min_qty": 6,
            "unit_cents": 2020
          },
          {
            "min_qty": 24,
            "unit_cents": 1940
          }
        ]
      },
      {
        "slug": "takeaway-cup-case",
        "name": "Takeaway cup case",
        "category": "front",
        "summary": "Takeaway cup case, case of 12, minimum 12.",
        "description": "Takeaway cup case is a front of house line. Supplied for service counters that buy in case quantities. A case holds 12 and the minimum order is 12. The opening unit price is $20.60, and $19.80 applies from 48 units. 144 units are on hand.",
        "price_cents": 2060,
        "image": "keel-takeaway-cup-case.svg",
        "available": 1,
        "stock": 144,
        "case_size": 12,
        "moq": 12,
        "variants": [],
        "tiers": [
          {
            "min_qty": 12,
            "unit_cents": 2060
          },
          {
            "min_qty": 48,
            "unit_cents": 1980
          }
        ]
      },
      {
        "slug": "sauce-dish-case",
        "name": "Sauce dish case",
        "category": "front",
        "summary": "Sauce dish case, case of 6, minimum 6.",
        "description": "Sauce dish case is a front of house line. Supplied for service counters that buy in case quantities. A case holds 6 and the minimum order is 6. The opening unit price is $21.00, and $20.20 applies from 24 units. 48 units are on hand.",
        "price_cents": 2100,
        "image": "keel-sauce-dish-case.svg",
        "available": 1,
        "stock": 48,
        "case_size": 6,
        "moq": 6,
        "variants": [],
        "tiers": [
          {
            "min_qty": 6,
            "unit_cents": 2100
          },
          {
            "min_qty": 24,
            "unit_cents": 2020
          }
        ]
      },
      {
        "slug": "archive-box-case",
        "name": "Archive box case",
        "category": "storage",
        "summary": "Archive box case, case of 12, minimum 12.",
        "description": "Archive box case is a storage line. Packed for back-of-house storage and repeat case orders. A case holds 12 and the minimum order is 12. The opening unit price is $21.40, and $20.60 applies from 48 units. 108 units are on hand.",
        "price_cents": 2140,
        "image": "keel-archive-box-case.svg",
        "available": 1,
        "stock": 108,
        "case_size": 12,
        "moq": 12,
        "variants": [],
        "tiers": [
          {
            "min_qty": 12,
            "unit_cents": 2140
          },
          {
            "min_qty": 48,
            "unit_cents": 2060
          }
        ]
      },
      {
        "slug": "parts-bin-pack",
        "name": "Parts bin pack",
        "category": "storage",
        "summary": "Parts bin pack, case of 6, minimum 6.",
        "description": "Parts bin pack is a storage line. Packed for back-of-house storage and repeat case orders. A case holds 6 and the minimum order is 6. The opening unit price is $21.80, and $21.00 applies from 24 units. 60 units are on hand.",
        "price_cents": 2180,
        "image": "keel-parts-bin-pack.svg",
        "available": 1,
        "stock": 60,
        "case_size": 6,
        "moq": 6,
        "variants": [],
        "tiers": [
          {
            "min_qty": 6,
            "unit_cents": 2180
          },
          {
            "min_qty": 24,
            "unit_cents": 2100
          }
        ]
      },
      {
        "slug": "wire-shelf-case",
        "name": "Wire shelf case",
        "category": "storage",
        "summary": "Wire shelf case, case of 12, minimum 12.",
        "description": "Wire shelf case is a storage line. Packed for back-of-house storage and repeat case orders. A case holds 12 and the minimum order is 12. The opening unit price is $22.20, and $21.40 applies from 48 units. 132 units are on hand.",
        "price_cents": 2220,
        "image": "keel-wire-shelf-case.svg",
        "available": 1,
        "stock": 132,
        "case_size": 12,
        "moq": 12,
        "variants": [],
        "tiers": [
          {
            "min_qty": 12,
            "unit_cents": 2220
          },
          {
            "min_qty": 48,
            "unit_cents": 2140
          }
        ]
      },
      {
        "slug": "label-holder-pack",
        "name": "Label holder pack",
        "category": "storage",
        "summary": "Label holder pack, case of 6, minimum 6.",
        "description": "Label holder pack is a storage line. Packed for back-of-house storage and repeat case orders. A case holds 6 and the minimum order is 6. The opening unit price is $22.60, and $21.80 applies from 24 units. 72 units are on hand.",
        "price_cents": 2260,
        "image": "keel-label-holder-pack.svg",
        "available": 1,
        "stock": 72,
        "case_size": 6,
        "moq": 6,
        "variants": [],
        "tiers": [
          {
            "min_qty": 6,
            "unit_cents": 2260
          },
          {
            "min_qty": 24,
            "unit_cents": 2180
          }
        ]
      },
      {
        "slug": "crate-divider-case",
        "name": "Crate divider case",
        "category": "storage",
        "summary": "Crate divider case, case of 12, minimum 12.",
        "description": "Crate divider case is a storage line. Packed for back-of-house storage and repeat case orders. A case holds 12 and the minimum order is 12. The opening unit price is $23.00, and $22.20 applies from 48 units. 96 units are on hand.",
        "price_cents": 2300,
        "image": "keel-crate-divider-case.svg",
        "available": 1,
        "stock": 96,
        "case_size": 12,
        "moq": 12,
        "variants": [],
        "tiers": [
          {
            "min_qty": 12,
            "unit_cents": 2300
          },
          {
            "min_qty": 48,
            "unit_cents": 2220
          }
        ]
      },
      {
        "slug": "stock-trolley",
        "name": "Stock trolley",
        "category": "storage",
        "summary": "Stock trolley, case of 6, minimum 6.",
        "description": "Stock trolley is a storage line. Packed for back-of-house storage and repeat case orders. A case holds 6 and the minimum order is 6. The opening unit price is $23.40, and $22.60 applies from 24 units. 54 units are on hand.",
        "price_cents": 2340,
        "image": "keel-stock-trolley.svg",
        "available": 1,
        "stock": 54,
        "case_size": 6,
        "moq": 6,
        "variants": [],
        "tiers": [
          {
            "min_qty": 6,
            "unit_cents": 2340
          },
          {
            "min_qty": 24,
            "unit_cents": 2260
          }
        ]
      }
    ]
  },
  "folio": {
    "categories": [
      {
        "slug": "guides",
        "name": "Field guides",
        "blurb": "Practical notes for walks and workshops."
      },
      {
        "slug": "studio",
        "name": "Studio notes",
        "blurb": "Short books from working studios."
      },
      {
        "slug": "scores",
        "name": "Scores",
        "blurb": "Printed scores released as files."
      },
      {
        "slug": "maps",
        "name": "Maps",
        "blurb": "Coastal and city maps for download."
      },
      {
        "slug": "essays",
        "name": "Essays",
        "blurb": "Essay collections from the Folio desk."
      },
      {
        "slug": "toolkits",
        "name": "Toolkits",
        "blurb": "Workbooks with checklists and plates."
      }
    ],
    "products": [
      {
        "slug": "harbour-tide-tables",
        "name": "Harbour tide tables",
        "category": "guides",
        "summary": "Harbour tide tables, a field guides title.",
        "description": "Harbour tide tables is a field guides title. A field guide released as a licensed file. The license price is $12.50. Checkout issues a library license, and each download is written to this account.",
        "price_cents": 1250,
        "image": "folio-harbour-tide-tables.svg",
        "available": 1,
        "stock": 1,
        "case_size": 1,
        "moq": 1,
        "variants": [],
        "tiers": []
      },
      {
        "slug": "quay-bird-guide",
        "name": "Quay bird guide",
        "category": "guides",
        "summary": "Quay bird guide, a field guides title.",
        "description": "Quay bird guide is a field guides title. A field guide released as a licensed file. The license price is $13.00. Checkout issues a library license, and each download is written to this account.",
        "price_cents": 1300,
        "image": "folio-quay-bird-guide.svg",
        "available": 1,
        "stock": 1,
        "case_size": 1,
        "moq": 1,
        "variants": [],
        "tiers": []
      },
      {
        "slug": "salt-marsh-walks",
        "name": "Salt marsh walks",
        "category": "guides",
        "summary": "Salt marsh walks, a field guides title.",
        "description": "Salt marsh walks is a field guides title. A field guide released as a licensed file. The license price is $13.50. Checkout issues a library license, and each download is written to this account.",
        "price_cents": 1350,
        "image": "folio-salt-marsh-walks.svg",
        "available": 1,
        "stock": 1,
        "case_size": 1,
        "moq": 1,
        "variants": [],
        "tiers": []
      },
      {
        "slug": "ropework-field-notes",
        "name": "Ropework field notes",
        "category": "guides",
        "summary": "Ropework field notes, a field guides title.",
        "description": "Ropework field notes is a field guides title. A field guide released as a licensed file. The license price is $14.00. Checkout issues a library license, and each download is written to this account.",
        "price_cents": 1400,
        "image": "folio-ropework-field-notes.svg",
        "available": 1,
        "stock": 1,
        "case_size": 1,
        "moq": 1,
        "variants": [],
        "tiers": []
      },
      {
        "slug": "night-sky-harbour",
        "name": "Night sky harbour",
        "category": "guides",
        "summary": "Night sky harbour, a field guides title.",
        "description": "Night sky harbour is a field guides title. A field guide released as a licensed file. The license price is $14.50. Checkout issues a library license, and each download is written to this account.",
        "price_cents": 1450,
        "image": "folio-night-sky-harbour.svg",
        "available": 1,
        "stock": 1,
        "case_size": 1,
        "moq": 1,
        "variants": [],
        "tiers": []
      },
      {
        "slug": "market-garden-primer",
        "name": "Market garden primer",
        "category": "guides",
        "summary": "Market garden primer, a field guides title.",
        "description": "Market garden primer is a field guides title. A field guide released as a licensed file. The license price is $15.00. Checkout issues a library license, and each download is written to this account.",
        "price_cents": 1500,
        "image": "folio-market-garden-primer.svg",
        "available": 1,
        "stock": 1,
        "case_size": 1,
        "moq": 1,
        "variants": [],
        "tiers": []
      },
      {
        "slug": "clay-studio-notes",
        "name": "Clay studio notes",
        "category": "studio",
        "summary": "Clay studio notes, a studio notes title.",
        "description": "Clay studio notes is a studio notes title. Studio notes released as a licensed file. The license price is $15.50. Checkout issues a library license, and each download is written to this account.",
        "price_cents": 1550,
        "image": "folio-clay-studio-notes.svg",
        "available": 1,
        "stock": 1,
        "case_size": 1,
        "moq": 1,
        "variants": [],
        "tiers": []
      },
      {
        "slug": "print-room-diary",
        "name": "Print room diary",
        "category": "studio",
        "summary": "Print room diary, a studio notes title.",
        "description": "Print room diary is a studio notes title. Studio notes released as a licensed file. The license price is $16.00. Checkout issues a library license, and each download is written to this account.",
        "price_cents": 1600,
        "image": "folio-print-room-diary.svg",
        "available": 1,
        "stock": 1,
        "case_size": 1,
        "moq": 1,
        "variants": [],
        "tiers": []
      },
      {
        "slug": "weaving-bench-book",
        "name": "Weaving bench book",
        "category": "studio",
        "summary": "Weaving bench book, a studio notes title.",
        "description": "Weaving bench book is a studio notes title. Studio notes released as a licensed file. The license price is $16.50. Checkout issues a library license, and each download is written to this account.",
        "price_cents": 1650,
        "image": "folio-weaving-bench-book.svg",
        "available": 1,
        "stock": 1,
        "case_size": 1,
        "moq": 1,
        "variants": [],
        "tiers": []
      },
      {
        "slug": "glass-shop-plates",
        "name": "Glass shop plates",
        "category": "studio",
        "summary": "Glass shop plates, a studio notes title.",
        "description": "Glass shop plates is a studio notes title. Studio notes released as a licensed file. The license price is $17.00. Checkout issues a library license, and each download is written to this account.",
        "price_cents": 1700,
        "image": "folio-glass-shop-plates.svg",
        "available": 1,
        "stock": 1,
        "case_size": 1,
        "moq": 1,
        "variants": [],
        "tiers": []
      },
      {
        "slug": "joinery-sketches",
        "name": "Joinery sketches",
        "category": "studio",
        "summary": "Joinery sketches, a studio notes title.",
        "description": "Joinery sketches is a studio notes title. Studio notes released as a licensed file. The license price is $17.50. Checkout issues a library license, and each download is written to this account.",
        "price_cents": 1750,
        "image": "folio-joinery-sketches.svg",
        "available": 1,
        "stock": 1,
        "case_size": 1,
        "moq": 1,
        "variants": [],
        "tiers": []
      },
      {
        "slug": "dye-kitchen-log",
        "name": "Dye kitchen log",
        "category": "studio",
        "summary": "Dye kitchen log, a studio notes title.",
        "description": "Dye kitchen log is a studio notes title. Studio notes released as a licensed file. The license price is $18.00. Checkout issues a library license, and each download is written to this account.",
        "price_cents": 1800,
        "image": "folio-dye-kitchen-log.svg",
        "available": 1,
        "stock": 1,
        "case_size": 1,
        "moq": 1,
        "variants": [],
        "tiers": []
      },
      {
        "slug": "harbour-nocturne",
        "name": "Harbour nocturne",
        "category": "scores",
        "summary": "Harbour nocturne, a scores title.",
        "description": "Harbour nocturne is a scores title. A score released as a licensed file. The license price is $18.50. Checkout issues a library license, and each download is written to this account.",
        "price_cents": 1850,
        "image": "folio-harbour-nocturne.svg",
        "available": 1,
        "stock": 1,
        "case_size": 1,
        "moq": 1,
        "variants": [],
        "tiers": []
      },
      {
        "slug": "quay-work-song",
        "name": "Quay work song",
        "category": "scores",
        "summary": "Quay work song, a scores title.",
        "description": "Quay work song is a scores title. A score released as a licensed file. The license price is $19.00. Checkout issues a library license, and each download is written to this account.",
        "price_cents": 1900,
        "image": "folio-quay-work-song.svg",
        "available": 1,
        "stock": 1,
        "case_size": 1,
        "moq": 1,
        "variants": [],
        "tiers": []
      },
      {
        "slug": "lantern-suite",
        "name": "Lantern suite",
        "category": "scores",
        "summary": "Lantern suite, a scores title.",
        "description": "Lantern suite is a scores title. A score released as a licensed file. The license price is $19.50. Checkout issues a library license, and each download is written to this account.",
        "price_cents": 1950,
        "image": "folio-lantern-suite.svg",
        "available": 1,
        "stock": 1,
        "case_size": 1,
        "moq": 1,
        "variants": [],
        "tiers": []
      },
      {
        "slug": "tide-bell-study",
        "name": "Tide bell study",
        "category": "scores",
        "summary": "Tide bell study, a scores title.",
        "description": "Tide bell study is a scores title. A score released as a licensed file. The license price is $20.00. Checkout issues a library license, and each download is written to this account.",
        "price_cents": 2000,
        "image": "folio-tide-bell-study.svg",
        "available": 1,
        "stock": 1,
        "case_size": 1,
        "moq": 1,
        "variants": [],
        "tiers": []
      },
      {
        "slug": "market-morning",
        "name": "Market morning",
        "category": "scores",
        "summary": "Market morning, a scores title.",
        "description": "Market morning is a scores title. A score released as a licensed file. The license price is $20.50. Checkout issues a library license, and each download is written to this account.",
        "price_cents": 2050,
        "image": "folio-market-morning.svg",
        "available": 1,
        "stock": 1,
        "case_size": 1,
        "moq": 1,
        "variants": [],
        "tiers": []
      },
      {
        "slug": "winter-ferry",
        "name": "Winter ferry",
        "category": "scores",
        "summary": "Winter ferry, a scores title.",
        "description": "Winter ferry is a scores title. A score released as a licensed file. The license price is $21.00. The title is not available to license, and no library copy can be issued.",
        "price_cents": 2100,
        "image": "folio-winter-ferry.svg",
        "available": 0,
        "stock": 0,
        "case_size": 1,
        "moq": 1,
        "variants": [],
        "tiers": []
      },
      {
        "slug": "inner-harbour-chart",
        "name": "Inner harbour chart",
        "category": "maps",
        "summary": "Inner harbour chart, a maps title.",
        "description": "Inner harbour chart is a maps title. A map released as a licensed file. The license price is $21.50. Checkout issues a library license, and each download is written to this account.",
        "price_cents": 2150,
        "image": "folio-inner-harbour-chart.svg",
        "available": 1,
        "stock": 1,
        "case_size": 1,
        "moq": 1,
        "variants": [],
        "tiers": []
      },
      {
        "slug": "warehouse-district",
        "name": "Warehouse district",
        "category": "maps",
        "summary": "Warehouse district, a maps title.",
        "description": "Warehouse district is a maps title. A map released as a licensed file. The license price is $22.00. Checkout issues a library license, and each download is written to this account.",
        "price_cents": 2200,
        "image": "folio-warehouse-district.svg",
        "available": 1,
        "stock": 1,
        "case_size": 1,
        "moq": 1,
        "variants": [],
        "tiers": []
      },
      {
        "slug": "ferry-crossings",
        "name": "Ferry crossings",
        "category": "maps",
        "summary": "Ferry crossings, a maps title.",
        "description": "Ferry crossings is a maps title. A map released as a licensed file. The license price is $22.50. Checkout issues a library license, and each download is written to this account.",
        "price_cents": 2250,
        "image": "folio-ferry-crossings.svg",
        "available": 1,
        "stock": 1,
        "case_size": 1,
        "moq": 1,
        "variants": [],
        "tiers": []
      },
      {
        "slug": "night-market-plan",
        "name": "Night market plan",
        "category": "maps",
        "summary": "Night market plan, a maps title.",
        "description": "Night market plan is a maps title. A map released as a licensed file. The license price is $23.00. Checkout issues a library license, and each download is written to this account.",
        "price_cents": 2300,
        "image": "folio-night-market-plan.svg",
        "available": 1,
        "stock": 1,
        "case_size": 1,
        "moq": 1,
        "variants": [],
        "tiers": []
      },
      {
        "slug": "coast-path-plates",
        "name": "Coast path plates",
        "category": "maps",
        "summary": "Coast path plates, a maps title.",
        "description": "Coast path plates is a maps title. A map released as a licensed file. The license price is $23.50. Checkout issues a library license, and each download is written to this account.",
        "price_cents": 2350,
        "image": "folio-coast-path-plates.svg",
        "available": 1,
        "stock": 1,
        "case_size": 1,
        "moq": 1,
        "variants": [],
        "tiers": []
      },
      {
        "slug": "old-quay-survey",
        "name": "Old quay survey",
        "category": "maps",
        "summary": "Old quay survey, a maps title.",
        "description": "Old quay survey is a maps title. A map released as a licensed file. The license price is $24.00. The title is not available to license, and no library copy can be issued.",
        "price_cents": 2400,
        "image": "folio-old-quay-survey.svg",
        "available": 0,
        "stock": 0,
        "case_size": 1,
        "moq": 1,
        "variants": [],
        "tiers": []
      },
      {
        "slug": "notes-on-mending",
        "name": "Notes on mending",
        "category": "essays",
        "summary": "Notes on mending, a essays title.",
        "description": "Notes on mending is a essays title. An essay collection released as a licensed file. The license price is $24.50. Checkout issues a library license, and each download is written to this account.",
        "price_cents": 2450,
        "image": "folio-notes-on-mending.svg",
        "available": 1,
        "stock": 1,
        "case_size": 1,
        "moq": 1,
        "variants": [],
        "tiers": []
      },
      {
        "slug": "the-quiet-counter",
        "name": "The quiet counter",
        "category": "essays",
        "summary": "The quiet counter, a essays title.",
        "description": "The quiet counter is a essays title. An essay collection released as a licensed file. The license price is $25.00. Checkout issues a library license, and each download is written to this account.",
        "price_cents": 2500,
        "image": "folio-the-quiet-counter.svg",
        "available": 1,
        "stock": 1,
        "case_size": 1,
        "moq": 1,
        "variants": [],
        "tiers": []
      },
      {
        "slug": "letters-from-the-yard",
        "name": "Letters from the yard",
        "category": "essays",
        "summary": "Letters from the yard, a essays title.",
        "description": "Letters from the yard is a essays title. An essay collection released as a licensed file. The license price is $25.50. Checkout issues a library license, and each download is written to this account.",
        "price_cents": 2550,
        "image": "folio-letters-from-the-yard.svg",
        "available": 1,
        "stock": 1,
        "case_size": 1,
        "moq": 1,
        "variants": [],
        "tiers": []
      },
      {
        "slug": "a-short-season",
        "name": "A short season",
        "category": "essays",
        "summary": "A short season, a essays title.",
        "description": "A short season is a essays title. An essay collection released as a licensed file. The license price is $26.00. Checkout issues a library license, and each download is written to this account.",
        "price_cents": 2600,
        "image": "folio-a-short-season.svg",
        "available": 1,
        "stock": 1,
        "case_size": 1,
        "moq": 1,
        "variants": [],
        "tiers": []
      },
      {
        "slug": "keeping-the-books",
        "name": "Keeping the books",
        "category": "essays",
        "summary": "Keeping the books, a essays title.",
        "description": "Keeping the books is a essays title. An essay collection released as a licensed file. The license price is $26.50. Checkout issues a library license, and each download is written to this account.",
        "price_cents": 2650,
        "image": "folio-keeping-the-books.svg",
        "available": 1,
        "stock": 1,
        "case_size": 1,
        "moq": 1,
        "variants": [],
        "tiers": []
      },
      {
        "slug": "after-the-market",
        "name": "After the market",
        "category": "essays",
        "summary": "After the market, a essays title.",
        "description": "After the market is a essays title. An essay collection released as a licensed file. The license price is $27.00. Checkout issues a library license, and each download is written to this account.",
        "price_cents": 2700,
        "image": "folio-after-the-market.svg",
        "available": 1,
        "stock": 1,
        "case_size": 1,
        "moq": 1,
        "variants": [],
        "tiers": []
      },
      {
        "slug": "shop-opening-kit",
        "name": "Shop opening kit",
        "category": "toolkits",
        "summary": "Shop opening kit, a toolkits title.",
        "description": "Shop opening kit is a toolkits title. A working toolkit released as a licensed file. The license price is $27.50. Checkout issues a library license, and each download is written to this account.",
        "price_cents": 2750,
        "image": "folio-shop-opening-kit.svg",
        "available": 1,
        "stock": 1,
        "case_size": 1,
        "moq": 1,
        "variants": [],
        "tiers": []
      },
      {
        "slug": "stock-count-workbook",
        "name": "Stock count workbook",
        "category": "toolkits",
        "summary": "Stock count workbook, a toolkits title.",
        "description": "Stock count workbook is a toolkits title. A working toolkit released as a licensed file. The license price is $28.00. Checkout issues a library license, and each download is written to this account.",
        "price_cents": 2800,
        "image": "folio-stock-count-workbook.svg",
        "available": 1,
        "stock": 1,
        "case_size": 1,
        "moq": 1,
        "variants": [],
        "tiers": []
      },
      {
        "slug": "window-display-plates",
        "name": "Window display plates",
        "category": "toolkits",
        "summary": "Window display plates, a toolkits title.",
        "description": "Window display plates is a toolkits title. A working toolkit released as a licensed file. The license price is $28.50. Checkout issues a library license, and each download is written to this account.",
        "price_cents": 2850,
        "image": "folio-window-display-plates.svg",
        "available": 1,
        "stock": 1,
        "case_size": 1,
        "moq": 1,
        "variants": [],
        "tiers": []
      },
      {
        "slug": "repair-bench-kit",
        "name": "Repair bench kit",
        "category": "toolkits",
        "summary": "Repair bench kit, a toolkits title.",
        "description": "Repair bench kit is a toolkits title. A working toolkit released as a licensed file. The license price is $29.00. Checkout issues a library license, and each download is written to this account.",
        "price_cents": 2900,
        "image": "folio-repair-bench-kit.svg",
        "available": 1,
        "stock": 1,
        "case_size": 1,
        "moq": 1,
        "variants": [],
        "tiers": []
      },
      {
        "slug": "seasonal-menu-kit",
        "name": "Seasonal menu kit",
        "category": "toolkits",
        "summary": "Seasonal menu kit, a toolkits title.",
        "description": "Seasonal menu kit is a toolkits title. A working toolkit released as a licensed file. The license price is $29.50. Checkout issues a library license, and each download is written to this account.",
        "price_cents": 2950,
        "image": "folio-seasonal-menu-kit.svg",
        "available": 1,
        "stock": 1,
        "case_size": 1,
        "moq": 1,
        "variants": [],
        "tiers": []
      },
      {
        "slug": "archive-labelling-kit",
        "name": "Archive labelling kit",
        "category": "toolkits",
        "summary": "Archive labelling kit, a toolkits title.",
        "description": "Archive labelling kit is a toolkits title. A working toolkit released as a licensed file. The license price is $30.00. Checkout issues a library license, and each download is written to this account.",
        "price_cents": 3000,
        "image": "folio-archive-labelling-kit.svg",
        "available": 1,
        "stock": 1,
        "case_size": 1,
        "moq": 1,
        "variants": [],
        "tiers": []
      }
    ]
  }
};

function catalogFor(variant) {
  return CATALOGS[variant] || CATALOGS.lumen;
}

module.exports = { catalogFor };
