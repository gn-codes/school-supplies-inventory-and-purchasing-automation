# School Supplies Inventory & Purchasing Automation

An n8n automation for a small neighborhood school supplies store. It tracks stock, flags items that are running low, asks the owner to approve each purchase, generates a purchase order (PDF) for the supplier, and records deliveries, including partial and damaged ones.

The owner stays in control: **nothing is ordered without approval, and stock only goes up after a delivery is confirmed.**

> All business names, products, suppliers and emails in this repository are fictional sample data.

## Features

- Stock movement form for sales, received stock and manual adjustments, with a full history
- Daily low-stock check that creates reorder suggestions up to a fixed target stock
- One approval email per supplier with Approve and Decline buttons
- Automatic PO numbers (`PO-YYYY-NNNN`), PO items, and a PDF generated from a Google Docs template
- Delivery confirmation form that supports partial deliveries and damaged items
- Duplicate protection: no new suggestion or PO while an order for the same item is still open
- Daily stock report by email

## How it works

```mermaid
flowchart LR
    A[WF1 Stock form<br/>sales, receipts, adjustments] --> S[(Google Sheet)]
    S --> B[WF2 Low-stock check<br/>daily 8:00 am]
    B -->|Pending suggestion| C[WF3 Owner approval<br/>daily 9:00 am]
    C -->|Approve| D[PO created: Approved]
    C -->|Decline| X[Suggestion Declined]
    D --> E[WF4 PO generation<br/>hourly]
    E -->|PDF emailed, PO Sent| F[Supplier delivers]
    F --> G[WF5 Delivery form]
    G -->|stock updated| S
    G --> H[PO Partially Received or Closed]
    S --> R[WF6 Daily report<br/>6:00 pm]
```

| Workflow | Trigger | What it does |
|---|---|---|
| **WF1** Stock Movement Intake | n8n form | Validates and records a sale, receipt or adjustment, then updates current stock |
| **WF2** Low-Stock Check | Schedule, daily 8:00 am | Creates a Pending suggestion for low items that have no open order |
| **WF3** Owner Approval | Schedule, daily 9:00 am | Emails the owner an Approve/Decline request per supplier and creates the PO on Approve |
| **WF4** PO Generation | Schedule, hourly | Builds the PO from the template, converts it to PDF, emails it, marks the PO Sent |
| **WF5** Delivery Confirmation | n8n form | Records the actual delivery, updates stock and sets the PO to Partially Received or Closed |
| **WF6** Reports | Schedule, daily 6:00 pm | Emails low-stock items, open POs and today's receipts |

## Tech stack

- [n8n](https://n8n.io) (cloud or self-hosted): workflows, forms, schedules, approvals
- Google Sheets: database
- Google Drive and Google Docs: PO template and generated PDFs
- Gmail: approval requests, PO emails, reports
- JavaScript (n8n Code nodes): validation and calculations

## Repository structure

```
.
├── workflows/            Sanitized n8n workflow exports (WF1 to WF6)
├── sample-data/
│   ├── Sample_Data_School_Supplies.xlsx       Starter spreadsheet with sample data
│   ├── PO_Template_with_placeholders.docx     PO template (convert to Google Docs)
│   └── sample-documents/                      Example PO, delivery receipt and invoice PDFs
├── scripts/
│   └── configure_workflows.py                 Fills in your IDs, emails and store details
└── docs/
    └── School_Supplies_Automation_Documentation.pdf   Full project documentation
```

## Data model

The spreadsheet has seven tabs. Header names must match exactly.

| Tab | Columns |
|---|---|
| `Products` | product_id, name, category, unit, current_qty, min_threshold, target_stock, unit_cost, supplier_id, status, suggested_qty |
| `Suppliers` | supplier_id, supplier_name, contact_person, email, address, payment_terms |
| `Stock_Movements` | movement_id, date, product_id, type, qty, reference, recorded_by, notes |
| `Reorder_Suggestions` | suggestion_id, date, product_id, current_qty, target_stock, suggested_qty, supplier_id, status |
| `Purchase_Orders` | po_number, po_date, supplier_id, status, total_amount, approved_by, expected_delivery, pdf_link |
| `PO_Items` | po_number, product_id, ordered_qty, unit_cost, received_qty, outstanding_qty |
| `Receipts` | receipt_id, date, po_number, product_id, delivered_qty, damaged_qty, accepted_qty, dr_number, notes |

`status` and `suggested_qty` in `Products` are spreadsheet formulas. The workflows never write to them.

Statuses: suggestions are `Pending`, `Ordered` or `Declined` (`Hold` can be set by hand). Purchase orders move through `Approved`, `Sent`, `Partially Received` and `Closed`.

## Getting started

**Prerequisites:** an n8n instance and a Google account.

1. **Create the spreadsheet.** Upload `sample-data/Sample_Data_School_Supplies.xlsx` to Google Drive, open it with Google Sheets and choose **File > Save as Google Sheets**. It must be a native Google Sheet, not an `.xlsx` file. Copy its ID from the URL (the long code between `/d/` and `/edit`).
2. **Create the PO template.** Upload `sample-data/PO_Template_with_placeholders.docx`, open it with Google Docs and choose **File > Save as Google Docs**. Copy the new document's ID. Delete the instruction line at the bottom of the template.
3. **Fill in the placeholders.** The workflow files contain placeholders instead of real IDs. Run:
   ```bash
   python scripts/configure_workflows.py \
     --sheet-id YOUR_SHEET_ID \
     --template-id YOUR_TEMPLATE_DOC_ID \
     --owner-email you@yourstore.com \
     --store-name "Your Store Name" \
     --store-address "Your Street, Your City"
   ```
   This writes ready-to-import files to `./build`. By default WF4 emails the PO to the owner, which is safer while testing. Add `--email-suppliers` to send it to the supplier email on the `Suppliers` tab.
4. **Import the workflows.** In n8n, import the six files from `build/`.
5. **Add credentials.** Credentials are never stored in the files. Create OAuth2 credentials for Google Sheets, Google Drive, Google Docs and Gmail, then open each of those nodes and select them.
6. **Test before publishing.** Run each workflow once manually. Use the form's Test URL for WF1 and WF5.
7. **Publish all six workflows.** Use the **Production URL** of the two form triggers (the URL without `form-test`) and share those links with staff.

## Daily use

1. Staff record every sale or received stock in the **WF1 form**.
2. When an item reaches its minimum, WF2 suggests a reorder the next morning and WF3 emails the owner.
3. The owner clicks **Approve** or **Decline**. After Approve, WF4 sends the PO PDF to the supplier within the hour.
4. When goods arrive, the owner enters the delivered and damaged quantities in the **WF5 form**, one product per submission. Stock increases by the accepted quantity only.

## Important n8n settings

Whether a workflow continues when a sheet returns no rows depends on **Always Output Data**. These settings are already in the exported files, but check them if you rebuild the workflows.

| Workflow / node | Setting | Why |
|---|---|---|
| WF2: Purchase_Orders, PO_Items, Reorder_Suggestions | Always Output Data **on**, Execute Once on | Empty sheets must not stop the low-stock check |
| WF3: first node (Pending suggestions) | Always Output Data **off** | No Pending suggestion means no approval email |
| WF3: Gmail send and wait | Limit Wait Time 20 hours | Prevents duplicate approval emails and double POs |
| WF4: first node (Approved POs) | Always Output Data **off** | With it on, a blank PO is generated every hour |
| WF1 and WF5: lookup nodes | Always Output Data **on** | Lets the validation show a clear error for an unknown product or PO |

## Sample scenarios

The sample spreadsheet already contains one open purchase order, `PO-2026-0001` (status `Sent`), for `SS-001`, `SS-003` and `SS-005`. It is set up to try the main cases:

- **Duplicate protection:** those three items are low on stock, but WF2 creates no suggestion for them because they are already on an open order.
- **New suggestion:** set `PO-2026-0001` to `Closed` (or lower the stock of another product below its minimum) and run WF2. For `SS-001` (stock 8, minimum 10, target 28) it suggests 20.
- **Partial delivery:** confirm 15 of the 20 ordered `SS-001` in WF5. The remaining 5 stay outstanding and the PO becomes `Partially Received`.
- **Damaged items:** confirm 18 of `SS-005` with 2 damaged. Only 16 are added to stock.
- **Over-delivery:** entering more than the outstanding quantity is blocked with a clear message.
- **Two suppliers:** with suggestions for both suppliers, approve one request and decline the other in the same run.

Example documents are in `sample-data/sample-documents/`.

## Known limitations

- WF5 handles one product per submission.
- WF4 generates one Approved PO per hourly run, so several approved POs are produced in later runs.
- The PO template has five line items. Larger orders need a longer template.
- A suggested quantity is calculated when the suggestion is created and is not refreshed afterward.
- A Declined suggestion is created again the next morning if the item is still low.
- Dates are written in UTC. Entries made between midnight and 8:00 am in Manila time carry the previous date. Adjust the date expressions in the Code nodes if this matters to you.
- Stock is only as accurate as the movements staff record. Use an `ADJUST` entry after a physical count.

## Roadmap

Optional items from the original brief, left out of the first version: invoice OCR and AI extraction, supplier price comparison, barcode scanning, and demand forecasting.

## Documentation

See [`docs/School_Supplies_Automation_Documentation.pdf`](docs/School_Supplies_Automation_Documentation.pdf) for the design decisions, workflow details, test results and go-live checklist.
