"""
Bulk CSV Upload — Parse, Validate, and CREATE invoices.
Fixes: frontend calls /bulk/upload-csv but old endpoint was at /invoices/upload/csv (stateless).
This endpoint actually persists invoices to the database.
"""
from decimal import Decimal
from fastapi import APIRouter, Depends, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.auth import AuthContext, require_auth
from app.models import Invoice, InvoiceLine, InvoiceStateHistory
from app.services.csv_upload import parse_csv

router = APIRouter(prefix="/bulk", tags=["Bulk Upload"])


@router.post("/upload-csv")
async def bulk_upload_csv(
    file: UploadFile = File(...),
    auth: AuthContext = Depends(require_auth),
    db: AsyncSession = Depends(get_db),
):
    """
    Upload CSV → parse → validate → CREATE invoices in database.
    Returns results in the shape the frontend expects.
    """
    content = (await file.read()).decode("utf-8")
    delimiter = "\t" if "\t" in content.split("\n")[0] else ","
    result = parse_csv(content, delimiter=delimiter)

    created_invoices = []
    parse_errors = []

    # Collect parse-level errors
    for err in result.row_errors:
        parse_errors.append({"row": err.row_number, "error": f"{err.message}"})

    for inv_parsed in result.invoices:
        # Skip rows with parse errors
        if not inv_parsed.is_valid:
            for e in inv_parsed.errors:
                parse_errors.append({"row": inv_parsed.row_number, "error": e.message})
            continue

        d = inv_parsed.data
        try:
            # Build line items
            lines = []
            subtotal = Decimal("0")
            total_vat = Decimal("0")

            # CSV parser may put lines in a 'lines' list or as flat fields
            raw_lines = d.get("lines", [])
            if not raw_lines:
                # Flat format: single line from the row
                qty = Decimal(str(d.get("quantity", 1)))
                price = Decimal(str(d.get("unit_price", 0)))
                vat_rate = Decimal(str(d.get("vat_rate", 5)))
                lt = qty * price
                va = (lt * vat_rate / Decimal("100")).quantize(Decimal("0.01"))
                subtotal += lt
                total_vat += va
                lines.append(InvoiceLine(
                    line_number=1,
                    description=d.get("item_description", d.get("description", d.get("item_name", ""))),
                    item_code=d.get("item_code", ""),
                    unit_code=d.get("unit_code", "EA"),
                    quantity=qty,
                    unit_price=price,
                    line_total=lt,
                    vat_category=d.get("vat_category", "S"),
                    vat_rate=vat_rate,
                    vat_amount=va,
                ))
            else:
                for i, ln in enumerate(raw_lines, 1):
                    # parse_csv returns nested PINT-AE structure:
                    #   ln["quantity"], ln["price"]["net_price"], ln["item"]["name"],
                    #   ln["quantity_uom"], ln["vat_info"]["vat_rate"], ln["vat_info"]["vat_category_code"]
                    qty = Decimal(str(ln.get("quantity", 1)))
                    price_obj = ln.get("price", {})
                    price = Decimal(str(price_obj.get("net_price", ln.get("unit_price", 0))))
                    vat_obj = ln.get("vat_info", {})
                    vat_rate = Decimal(str(vat_obj.get("vat_rate", ln.get("vat_rate", 5))))
                    vat_cat = vat_obj.get("vat_category_code", ln.get("vat_category", "S"))
                    item_obj = ln.get("item", {})
                    desc = item_obj.get("name", "") or item_obj.get("description", "") or ln.get("description", "")
                    uom = ln.get("quantity_uom", ln.get("unit_code", "EA"))
                    lt = qty * price
                    va = (lt * vat_rate / Decimal("100")).quantize(Decimal("0.01"))
                    subtotal += lt
                    total_vat += va
                    lines.append(InvoiceLine(
                        line_number=i,
                        description=desc,
                        item_code=ln.get("item_code", ""),
                        unit_code=uom,
                        quantity=qty,
                        unit_price=price,
                        line_total=lt,
                        vat_category=vat_cat,
                        vat_rate=vat_rate,
                        vat_amount=va,
                    ))

            # Normalize date (handle DD/MM/YYYY)
            inv_date = d.get("invoice_date", d.get("issue_date", "2026-01-01"))
            if isinstance(inv_date, str) and "/" in inv_date:
                parts = inv_date.split("/")
                if len(parts) == 3 and len(parts[2]) == 4:
                    inv_date = f"{parts[2]}-{parts[1]}-{parts[0]}"

            due_date = d.get("due_date")
            if isinstance(due_date, str) and "/" in due_date:
                parts = due_date.split("/")
                if len(parts) == 3 and len(parts[2]) == 4:
                    due_date = f"{parts[2]}-{parts[1]}-{parts[0]}"
            if not due_date:
                due_date = None

            inv = Invoice(
                tenant_id=auth.tenant_id,
                invoice_number=d.get("invoice_number", f"CSV-{inv_parsed.row_number}"),
                document_type_code=d.get("type_code", d.get("document_type_code", "380")),
                invoice_date=inv_date,
                due_date=due_date,
                currency_code=d.get("currency_code", "AED"),
                buyer_name=d.get("buyer_name", ""),
                buyer_trn=d.get("buyer_trn", d.get("buyer_vat_id", "")),
                source_type="csv_upload",
                subtotal=subtotal,
                total_vat=total_vat,
                total_amount=subtotal + total_vat,
                state="RECEIVED",
                lines=lines,
            )
            db.add(inv)
            db.add(InvoiceStateHistory(
                invoice_id=inv.id, from_state=None, to_state="RECEIVED",
                trigger="csv_bulk_upload", actor_type="user",
            ))

            created_invoices.append({
                "invoice_number": inv.invoice_number,
                "buyer_name": inv.buyer_name,
                "total_amount": f"{float(inv.total_amount):,.2f}",
                "status": "VALID",
            })

        except Exception as e:
            parse_errors.append({
                "row": inv_parsed.row_number,
                "error": f"Creation failed: {str(e)[:200]}",
            })
            created_invoices.append({
                "invoice_number": d.get("invoice_number", f"Row {inv_parsed.row_number}"),
                "buyer_name": d.get("buyer_name", ""),
                "total_amount": "0.00",
                "status": "INVALID",
            })

    await db.commit()

    total_valid = sum(1 for i in created_invoices if i["status"] == "VALID")
    total_all = len(created_invoices)

    return {
        "total_rows": result.total_rows,
        "parsed": total_all,
        "pass_rate": round(total_valid / total_all * 100, 1) if total_all else 0,
        "parse_errors": parse_errors,
        "invoices": created_invoices,
    }
