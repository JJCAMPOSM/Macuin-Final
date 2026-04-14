import html
import os
import uuid
from datetime import datetime

import pandas as pd
from docx import Document
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import FileResponse
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy.orm import Session, joinedload
from starlette.background import BackgroundTask

from database import get_db
import models
from utils import get_current_user

router = APIRouter()

REPORTS_DIR = "/tmp/reports"
os.makedirs(REPORTS_DIR, exist_ok=True)

_DEJAVU = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
if os.path.isfile(_DEJAVU):
    pdfmetrics.registerFont(TTFont("DejaVuSans", _DEJAVU))
    PDF_FONT = "DejaVuSans"
else:
    PDF_FONT = "Helvetica"


def _unlink_safe(path: str) -> None:
    try:
        if os.path.isfile(path):
            os.remove(path)
    except OSError:
        pass


def _fmt_dt(v) -> str:
    if v is None:
        return ""
    if isinstance(v, datetime):
        return v.strftime("%Y-%m-%d %H:%M")
    return str(v)


def _xml_escape(s: str) -> str:
    return html.escape(str(s), quote=False)


def _temp_path(prefix: str, formato: str) -> str:
    return os.path.join(REPORTS_DIR, f"{prefix}_{uuid.uuid4().hex}.{formato}")


def _render_pdf_table(filepath: str, title: str, columns: list[str], rows: list[list]) -> None:
    doc = SimpleDocTemplate(
        filepath,
        pagesize=letter,
        rightMargin=0.6 * inch,
        leftMargin=0.6 * inch,
        topMargin=0.6 * inch,
        bottomMargin=0.6 * inch,
    )
    styles = getSampleStyleSheet()
    for name in ("Normal", "Heading1", "BodyText"):
        if name in styles:
            styles[name].fontName = PDF_FONT

    story = [
        Paragraph(_xml_escape(title), styles["Heading1"]),
        Spacer(1, 14),
    ]

    if not rows:
        story.append(Paragraph(_xml_escape("Sin registros para este reporte."), styles["Normal"]))
        doc.build(story)
        return

    table_data = [[Paragraph(_xml_escape(str(c)), styles["Normal"]) for c in columns]]
    for row in rows:
        table_data.append([Paragraph(_xml_escape(str(cell)), styles["Normal"]) for cell in row])

    col_w = (letter[0] - 1.2 * inch) / max(len(columns), 1)
    t = Table(table_data, colWidths=[col_w] * len(columns), repeatRows=1)
    t.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#b91c1c")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
                ("ALIGN", (0, 0), (-1, -1), "LEFT"),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f9fafb")]),
            ]
        )
    )
    story.append(t)
    doc.build(story)


def _render_pdf_pedido(filepath: str, order: models.Orden) -> None:
    doc = SimpleDocTemplate(
        filepath,
        pagesize=letter,
        rightMargin=0.6 * inch,
        leftMargin=0.6 * inch,
        topMargin=0.6 * inch,
        bottomMargin=0.6 * inch,
    )
    styles = getSampleStyleSheet()
    for name in ("Normal", "Heading1", "BodyText"):
        if name in styles:
            styles[name].fontName = PDF_FONT

    cliente = (
        f"{order.usuario.nombre} {order.usuario.apellidos}".strip()
        if order.usuario
        else f"Usuario #{order.usuario_id}"
    )
    email = order.usuario.email if order.usuario else ""

    story = [
        Paragraph(_xml_escape("MACUIN Autopartes — Detalle de pedido"), styles["Heading1"]),
        Spacer(1, 10),
        Paragraph(
            f"<b>Pedido No.</b> {_xml_escape(str(order.id))} &nbsp;|&nbsp; <b>Estado:</b> {_xml_escape(order.estado)} "
            f"&nbsp;|&nbsp; <b>Fecha:</b> {_xml_escape(_fmt_dt(order.creado_en))}",
            styles["Normal"],
        ),
        Spacer(1, 6),
        Paragraph(f"<b>Cliente:</b> {_xml_escape(cliente)}", styles["Normal"]),
        Paragraph(f"<b>Correo:</b> {_xml_escape(email)}", styles["Normal"]),
        Paragraph(f"<b>Tipo de cliente:</b> {_xml_escape(order.tipo_cliente)}", styles["Normal"]),
        Spacer(1, 4),
        Paragraph(f"<b>Envío:</b> {_xml_escape(order.direccion_envio or '—')}", styles["Normal"]),
        Paragraph(f"<b>Notas:</b> {_xml_escape(order.notas or '—')}", styles["Normal"]),
        Spacer(1, 16),
        Paragraph("Productos", styles["Heading1"]),
        Spacer(1, 8),
    ]

    cols = ["Producto", "Cantidad", "Precio unit.", "Subtotal"]
    lines = []
    for d in order.detalles:
        nombre = d.producto.nombre if d.producto else f"Producto #{d.producto_id}"
        lines.append(
            [
                nombre,
                str(d.cantidad),
                f"${float(d.precio_unitario):,.2f}",
                f"${float(d.subtotal):,.2f}",
            ]
        )

    if not lines:
        story.append(Paragraph(_xml_escape("Este pedido no tiene líneas de detalle."), styles["Normal"]))
    else:
        table_data = [[Paragraph(_xml_escape(c), styles["Normal"]) for c in cols]]
        for row in lines:
            table_data.append([Paragraph(_xml_escape(str(cell)), styles["Normal"]) for cell in row])

        w = (letter[0] - 1.2 * inch)
        t = Table(table_data, colWidths=[w * 0.42, w * 0.14, w * 0.22, w * 0.22], repeatRows=1)
        t.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#b91c1c")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
                    ("ALIGN", (1, 1), (-1, -1), "RIGHT"),
                    ("ALIGN", (0, 0), (0, -1), "LEFT"),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f9fafb")]),
                ]
            )
        )
        story.append(t)

    total_txt = f"${float(order.total):,.2f} MXN"
    story.extend(
        [
            Spacer(1, 18),
            Paragraph(f"<b>Total del pedido:</b> {_xml_escape(total_txt)}", styles["Heading1"]),
        ]
    )
    doc.build(story)


def _collect_report_rows(tipo: str, db: Session) -> tuple[str, list[str], list[list]]:
    """Retorna título, columnas y filas para tablas (PDF / export)."""
    if tipo == "ventas_globales":
        ordenes = (
            db.query(models.Orden)
            .options(joinedload(models.Orden.usuario))
            .order_by(models.Orden.creado_en.desc())
            .all()
        )
        cols = ["ID", "Cliente", "Correo", "Tipo", "Total", "Estado", "Fecha"]
        rows = []
        for o in ordenes:
            u = o.usuario
            rows.append(
                [
                    o.id,
                    f"{u.nombre} {u.apellidos}".strip() if u else "—",
                    u.email if u else "—",
                    o.tipo_cliente,
                    f"${float(o.total):,.2f}",
                    o.estado,
                    _fmt_dt(o.creado_en),
                ]
            )
        return "Reporte de ventas globales", cols, rows

    if tipo == "stock_bajo":
        inv = (
            db.query(models.Inventario)
            .options(joinedload(models.Inventario.producto).joinedload(models.Producto.categoria))
            .filter(models.Inventario.stock_actual <= models.Inventario.stock_minimo)
            .all()
        )
        cols = ["SKU", "Producto", "Categoría", "Stock", "Mínimo"]
        rows = []
        for i in inv:
            p = i.producto
            rows.append(
                [
                    p.sku if p else "—",
                    p.nombre if p else f"#{i.producto_id}",
                    p.categoria.nombre if p and p.categoria else "—",
                    i.stock_actual,
                    i.stock_minimo,
                ]
            )
        return "Reporte de stock bajo", cols, rows

    if tipo == "ordenes_pendientes":
        ordenes = (
            db.query(models.Orden)
            .options(joinedload(models.Orden.usuario))
            .filter(models.Orden.estado == "Pendiente")
            .order_by(models.Orden.creado_en.desc())
            .all()
        )
        cols = ["ID", "Cliente", "Correo", "Total", "Fecha", "Tipo"]
        rows = []
        for o in ordenes:
            u = o.usuario
            rows.append(
                [
                    o.id,
                    f"{u.nombre} {u.apellidos}".strip() if u else "—",
                    u.email if u else "—",
                    f"${float(o.total):,.2f}",
                    _fmt_dt(o.creado_en),
                    o.tipo_cliente,
                ]
            )
        return "Órdenes pendientes de envío", cols, rows

    if tipo == "logs_empleados":
        logs = (
            db.query(models.LogMovimiento)
            .options(joinedload(models.LogMovimiento.usuario))
            .order_by(models.LogMovimiento.fecha.desc())
            .all()
        )
        cols = ["ID", "Usuario", "Correo", "Acción", "Descripción", "Fecha"]
        rows = []
        for l in logs:
            u = l.usuario
            rows.append(
                [
                    l.id,
                    f"{u.nombre} {u.apellidos}".strip() if u else "—",
                    u.email if u else "—",
                    l.accion,
                    (l.descripcion or "—")[:200],
                    _fmt_dt(l.fecha),
                ]
            )
        return "Registro de actividades", cols, rows

    raise HTTPException(status_code=400, detail="Invalid report type")


def _rows_to_records(columns: list[str], rows: list[list]) -> list[dict]:
    return [dict(zip(columns, row)) for row in rows]


@router.get("/{formato}/pedido/{order_id}")
def generar_reporte_pedido(
    formato: str,
    order_id: int,
    usuario_id: int = Query(..., description="ID del usuario dueño del pedido (validación)"),
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    if formato not in ("pdf", "xlsx", "docx"):
        raise HTTPException(status_code=400, detail="Invalid format. Use pdf, xlsx or docx")

    order = (
        db.query(models.Orden)
        .options(
            joinedload(models.Orden.usuario),
            joinedload(models.Orden.detalles).joinedload(models.OrdenDetalle.producto),
        )
        .filter(models.Orden.id == order_id)
        .first()
    )
    if not order or order.usuario_id != usuario_id:
        raise HTTPException(status_code=404, detail="Pedido no encontrado")

    filepath = _temp_path(f"pedido_{order_id}", formato)

    if formato == "pdf":
        _render_pdf_pedido(filepath, order)
    elif formato == "xlsx":
        records = []
        for d in order.detalles:
            nombre = d.producto.nombre if d.producto else f"Producto #{d.producto_id}"
            records.append(
                {
                    "Pedido": order.id,
                    "Cliente": f"{order.usuario.nombre} {order.usuario.apellidos}".strip()
                    if order.usuario
                    else "",
                    "Estado": order.estado,
                    "Fecha": _fmt_dt(order.creado_en),
                    "Producto": nombre,
                    "Cantidad": d.cantidad,
                    "Precio unitario": float(d.precio_unitario),
                    "Subtotal": float(d.subtotal),
                    "Total pedido": float(order.total),
                }
            )
        if not records:
            records = [
                {
                    "Pedido": order.id,
                    "Cliente": f"{order.usuario.nombre} {order.usuario.apellidos}".strip()
                    if order.usuario
                    else "",
                    "Estado": order.estado,
                    "Fecha": _fmt_dt(order.creado_en),
                    "Producto": "—",
                    "Cantidad": 0,
                    "Precio unitario": 0,
                    "Subtotal": 0,
                    "Total pedido": float(order.total),
                }
            ]
        pd.DataFrame(records).to_excel(filepath, index=False)
    else:
        doc = Document()
        doc.add_heading("MACUIN — Detalle de pedido", 0)
        u = order.usuario
        doc.add_paragraph(f"Pedido No. {order_id}")
        doc.add_paragraph(f"Cliente: {f'{u.nombre} {u.apellidos}' if u else order.usuario_id}")
        doc.add_paragraph(f"Estado: {order.estado} | Fecha: {_fmt_dt(order.creado_en)}")
        doc.add_paragraph(f"Total: ${float(order.total):,.2f} MXN")
        doc.add_paragraph("")
        table = doc.add_table(rows=1, cols=4)
        hdr = table.rows[0].cells
        hdr[0].text = "Producto"
        hdr[1].text = "Cantidad"
        hdr[2].text = "P. unit."
        hdr[3].text = "Subtotal"
        for d in order.detalles:
            nombre = d.producto.nombre if d.producto else f"#{d.producto_id}"
            cells = table.add_row().cells
            cells[0].text = nombre
            cells[1].text = str(d.cantidad)
            cells[2].text = f"${float(d.precio_unitario):,.2f}"
            cells[3].text = f"${float(d.subtotal):,.2f}"
        doc.save(filepath)

    return FileResponse(
        path=filepath,
        filename=f"pedido_{order_id}.{formato}",
        background=BackgroundTask(_unlink_safe, filepath),
    )


@router.get("/{formato}/{tipo}")
def generar_reporte(formato: str, tipo: str, db: Session = Depends(get_db), current_user: dict = Depends(get_current_user)):
    if formato not in ("pdf", "xlsx", "docx"):
        raise HTTPException(status_code=400, detail="Invalid format. Use pdf, xlsx or docx")

    if tipo == "pedido":
        raise HTTPException(
            status_code=400,
            detail="Use /api/reports/{formato}/pedido/{order_id}?usuario_id=...",
        )

    titulo, columns, rows = _collect_report_rows(tipo, db)
    filepath = _temp_path(tipo, formato)

    if formato == "xlsx":
        if not rows:
            pd.DataFrame([{"Mensaje": "Sin registros"}]).to_excel(filepath, index=False)
        else:
            pd.DataFrame(_rows_to_records(columns, rows)).to_excel(filepath, index=False)
    elif formato == "docx":
        doc = Document()
        doc.add_heading(titulo, 0)
        if not rows:
            doc.add_paragraph("Sin registros para este reporte.")
        else:
            table = doc.add_table(rows=1, cols=len(columns))
            for i, col in enumerate(columns):
                table.rows[0].cells[i].text = str(col)
            for row in rows:
                cells = table.add_row().cells
                for i, val in enumerate(row):
                    cells[i].text = str(val)
        doc.save(filepath)
    elif formato == "pdf":
        _render_pdf_table(filepath, titulo, columns, rows)

    return FileResponse(
        path=filepath,
        filename=f"Reporte_{tipo}.{formato}",
        background=BackgroundTask(_unlink_safe, filepath),
    )
