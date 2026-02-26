"""Constants for validation"""

DEFAULT_COLORS = [
    "Black", "Charcoal", "Warm Grey", "Light Grey", "Cool Grey", "Grey",
    "White", "Off White", "Khaki", "Camel", "Brown",
    "Burgundy", "Red", "Dusty Pink", "Light Pink", "Hot Pink",
    "Neon Pink", "Coral", "Neon Orange", "Orange", "Burnt Orange",
    "Mustard", "Yellow", "Light Yellow", "Neon Yellow", "Neon Green",
    "Mint", "Olive Green", "Forest Green", "Green", "Neon Blue",
    "Teal", "Slate", "Light Blue", "Royal Blue", "Navy",
    "Deep Purple", "Lavender"
]

OUTERWEAR_COLORS = ["Chalk", "Charcoal-white"]
FOOTWEAR_COLORS = [
    "Black", "White", "Off White", "Sand", "Veg Tan", "Tan", "Brown",
    "Oxblood", "Burgundy", "Olive Green", "Navy", "Nickelgrey",
    "Charcoal", "Tobacco", "Light Grey"
]
BAGS_COLORS = [
    "Black", "White", "Off White", "Sand", "Veg Tan", "Tan", "Brown",
    "Oxblood", "Burgundy", "Olive Green", "Navy", "Nickelgrey",
    "Charcoal", "Tobacco", "Light Grey"
]

VALID_COLORS = {c.lower() for c in DEFAULT_COLORS + OUTERWEAR_COLORS + FOOTWEAR_COLORS + BAGS_COLORS}
VALID_PATTERNS = {
    "solid", "polkadots", "polka dot", "camo", "camouflage", "plaid",
    "tartan", "denim", "leopard", "gingham", "stripe", "striped", "stripes",
    "herringbone", "houndstooth", "geometric", "leather texture", "canvas texture"
}
