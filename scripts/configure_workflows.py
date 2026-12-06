#!/usr/bin/env python3
"""Fill in the placeholders of the sanitized n8n workflows.

The exported workflows in ../workflows contain placeholders instead of real IDs.
This script writes ready-to-import copies to an output folder (default: ./build).

Example:
    python scripts/configure_workflows.py \
        --sheet-id 1AbC...yourSheetId \
        --template-id 1XyZ...yourTemplateDocId \
        --owner-email owner@yourstore.com \
        --store-name "Your Store Name" \
        --store-address "Your Street, Your City" \
        --email-suppliers

Credentials are not stored in the files. After importing into n8n, open each
Google Sheets, Drive, Docs and Gmail node and select your own credential.
"""
import argparse, json, pathlib, sys

PLACEHOLDER_SHEET = "YOUR_GOOGLE_SHEET_ID"
PLACEHOLDER_TEMPLATE = "YOUR_PO_TEMPLATE_GOOGLE_DOC_ID"
PLACEHOLDER_EMAIL = "YOUR_OWNER_EMAIL"
PLACEHOLDER_STORE_NAME = "YOUR_STORE_NAME"
PLACEHOLDER_STORE_ADDRESS = "YOUR_STORE_ADDRESS"
PLACEHOLDER_STORE_EMAIL = "YOUR_STORE_EMAIL"
SUPPLIER_EMAIL_EXPR = "={{ $('Code in JavaScript').first().json.supplier_email }}"


def js_text(value):
    """Make a value safe inside a single-quoted JavaScript string that lives in a JSON string."""
    return json.dumps(value.replace("\\", "\\\\").replace("'", "\\'"), ensure_ascii=False)[1:-1]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sheet-id", required=True, help="ID of your Google Sheet (the long code in its URL)")
    ap.add_argument("--template-id", required=True, help="ID of your PO template Google Doc")
    ap.add_argument("--owner-email", required=True, help="Email that receives approvals and reports")
    ap.add_argument("--store-name", required=True, help="Your store name, printed on the purchase order")
    ap.add_argument("--store-address", required=True, help="Your store address, printed on the purchase order")
    ap.add_argument("--store-email", help="Contact email printed on the purchase order (default: the owner email)")
    ap.add_argument("--email-suppliers", action="store_true",
                    help="WF4 sends the PO email to the supplier email from the Suppliers tab "
                         "(default: to the owner, which is safer while testing)")
    ap.add_argument("--src", default=str(pathlib.Path(__file__).resolve().parent.parent / "workflows"))
    ap.add_argument("--out", default="build")
    args = ap.parse_args()

    src, out = pathlib.Path(args.src), pathlib.Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    files = sorted(src.glob("WF*.json"))
    if not files:
        sys.exit(f"No workflow files found in {src}")

    for f in files:
        text = f.read_text(encoding="utf-8")
        text = (text.replace(PLACEHOLDER_SHEET, args.sheet_id)
                    .replace(PLACEHOLDER_TEMPLATE, args.template_id)
                    .replace(PLACEHOLDER_EMAIL, args.owner_email)
                    .replace(PLACEHOLDER_STORE_NAME, js_text(args.store_name))
                    .replace(PLACEHOLDER_STORE_ADDRESS, js_text(args.store_address))
                    .replace(PLACEHOLDER_STORE_EMAIL, js_text(args.store_email or args.owner_email)))
        data = json.loads(text)
        if args.email_suppliers and data.get("name", "").startswith("WF4"):
            for node in data["nodes"]:
                if node["type"].endswith("gmail") and node["name"] == "Send a message":
                    node["parameters"]["sendTo"] = SUPPLIER_EMAIL_EXPR
        (out / f.name).write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"wrote {out / f.name}")
    print("\nDone. Import the files from the output folder into n8n, then assign your credentials.")


if __name__ == "__main__":
    main()
