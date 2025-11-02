#!/bin/bash
# Export database tables to CSVs without overwriting your existing seed files by default.
# Defaults: writes to data/exports/<timestamp>/*.csv. Use --out-dir DIR to choose a folder,
# or --in-place to overwrite data/*.csv (not recommended unless you really want to update seeds).

set -euo pipefail

mypath="`realpath "$0"`"
mybase="`dirname "$mypath"`"
cd "$mybase"

timestamp="$(date +%Y%m%d_%H%M%S)"
OUT_DIR="data/exports/${timestamp}"
IN_PLACE=0

usage() {
  echo "Usage: $0 [--out-dir DIR] [--in-place]" >&2
  echo "  --out-dir DIR  Write CSVs under DIR (created if needed)." >&2
  echo "  --in-place     Overwrite data/*.csv instead of writing to exports." >&2
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --out-dir)
      shift
      OUT_DIR=${1:-}
      if [[ -z "$OUT_DIR" ]]; then echo "--out-dir requires a path" >&2; exit 2; fi
      ;;
    --in-place)
      IN_PLACE=1
      ;;
    -h|--help)
      usage; exit 0;
      ;;
    *)
      echo "Unknown arg: $1" >&2; usage; exit 2;
      ;;
  esac
  shift
done

echo "[export] working directory: $PWD"

# Load connection info if available
if [ -f ../.flaskenv ]; then
  # shellcheck disable=SC1091
  source ../.flaskenv
fi

DBNAME=${DB_NAME:-amazon}

ensure_dir() {
  local dir="$1"
  if [[ ! -d "$dir" ]]; then
    mkdir -p "$dir"
  fi
}

target_path() {
  local name="$1"
  if [[ "$IN_PLACE" -eq 1 ]]; then
    echo "data/$name"
  else
    ensure_dir "$OUT_DIR"
    echo "$OUT_DIR/$name"
  fi
}

export_one() {
  local query="$1"
  local name="$2"
  local out
  out=$(target_path "$name")
  echo "[export] -> $out"
  # If not in-place and file already exists (rare with timestamped dir), refuse to overwrite
  if [[ "$IN_PLACE" -eq 0 && -f "$out" ]]; then
    echo "[export] refusing to overwrite existing $out" >&2
    exit 3
  fi
  psql "$DBNAME" -v ON_ERROR_STOP=1 -c "\\COPY ($query) TO '$out' WITH CSV"
}

# Users: include hashed password
export_one "SELECT id,email,password,firstname,lastname FROM Users ORDER BY id" "Users.csv"

# Products
export_one "SELECT id,name,price,available FROM Products ORDER BY id" "Products.csv"

# Inventory
export_one "SELECT sid,pid,quantity FROM Inventory ORDER BY sid,pid" "Inventory.csv"

# Purchases (legacy demo)
export_one "SELECT id,uid,pid,time_purchased,shipping_status,delivery_date FROM Purchases ORDER BY id" "Purchases.csv"

# Carts
export_one "SELECT uid,pid,quantity FROM Carts ORDER BY uid,pid" "Carts.csv"

# Feedback
export_one "SELECT id,uid,pid,rating,review_text,time_submitted FROM Feedback ORDER BY id" "Feedback.csv"

# Orders / OrderItems (seller feature)
export_one "SELECT id,buyer_id,created_at,ship_name,ship_addr1,ship_addr2,ship_city,ship_state,ship_postal,ship_country,status FROM Orders ORDER BY id" "Orders.csv"
export_one "SELECT order_id,line_no,seller_id,product_id,quantity,unit_price,status,fulfilled_at FROM OrderItems ORDER BY order_id,line_no" "OrderItems.csv"

echo "[export] done"
