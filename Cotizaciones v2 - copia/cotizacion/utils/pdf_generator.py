from io import BytesIO
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.units import cm

def generar_pdf_cotizacion(cotizacion, monto_str, iva_str, impuesto_str, total_str, moneda):
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=2*cm, leftMargin=2*cm, topMargin=2*cm, bottomMargin=2*cm)
    styles = getSampleStyleSheet()
    elements = []

    # Título
    title_style = styles['Title']
    title_style.textColor = colors.HexColor("#003366")
    elements.append(Paragraph("Cotización de Servicios", title_style))
    elements.append(Spacer(1, 12))

    # Datos del cliente
    info_style = styles['Normal']
    info_style.fontSize = 11
    info_style.leading = 14
    cliente_info = f"""
    <b>Nombre:</b> {cotizacion.nombre}<br/>
    <b>RUT:</b> {cotizacion.rut}<br/>
    <b>Dirección:</b> {cotizacion.direccion}<br/>
    <b>Ciudad:</b> {cotizacion.ciudad}
    """
    elements.append(Paragraph(cliente_info, info_style))
    elements.append(Spacer(1, 12))

    # Tabla de trabajos
    trabajos_data = [["Trabajo/Servicio", "Precio"]]
    for ct in cotizacion.cotizaciontrabajo_set.all():
        trabajos_data.append([ct.nombre_trabajo, f"${ct.precio_trabajo:,}"])

    trabajos_table = Table(trabajos_data, colWidths=[10*cm, 4*cm])
    trabajos_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#003366")),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('ALIGN', (1, 1), (-1, -1), 'RIGHT'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 8),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
    ]))
    elements.append(trabajos_table)
    elements.append(Spacer(1, 12))

    # Totales
    totales_data = [
        ["Monto base", f"{monto_str} {moneda}"],
        ["IVA (19%)", f"{iva_str} {moneda}"],
        ["Impuesto adicional", f"{impuesto_str} {moneda}"],
        ["Total", f"{total_str} {moneda}"]
    ]
    totales_table = Table(totales_data, colWidths=[10*cm, 4*cm])
    totales_table.setStyle(TableStyle([
        ('ALIGN', (1, 0), (-1, -1), 'RIGHT'),
        ('FONTNAME', (0, 3), (-1, 3), 'Helvetica-Bold'),
        ('TEXTCOLOR', (0, 3), (-1, 3), colors.HexColor("#003366")),
    ]))
    elements.append(totales_table)
    elements.append(Spacer(1, 20))

    # Mensaje final
    agradecimiento = Paragraph("<i>Gracias por preferirnos. Estamos a su disposición para cualquier consulta.</i>", styles['Italic'])
    elements.append(agradecimiento)

    doc.build(elements)
    buffer.seek(0)
    return buffer
