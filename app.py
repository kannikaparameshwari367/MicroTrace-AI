
from flask import Flask, render_template, request, jsonify, send_from_directory
import cv2
import numpy as np
import os
import uuid
from datetime import datetime
from werkzeug.utils import secure_filename
from xml.sax.saxutils import escape

from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    Image as ReportImage
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.enums import TA_CENTER, TA_LEFT


app = Flask(__name__)

UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg"}


def allowed_file(filename):
    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS
    )


def generate_pdf(report_path, filename, image, particle_count,
                 output_path):

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "ReportTitle",
        parent=styles["Title"],
        fontSize=21,
        leading=27,
        textColor=colors.HexColor("#123149"),
        alignment=TA_CENTER,
        spaceAfter=12
    )

    subtitle_style = ParagraphStyle(
        "Subtitle",
        parent=styles["Heading2"],
        fontSize=13,
        leading=18,
        textColor=colors.HexColor("#168AAD"),
        alignment=TA_CENTER
    )

    section_style = ParagraphStyle(
        "SectionHeading",
        parent=styles["Heading2"],
        fontSize=13,
        leading=18,
        textColor=colors.HexColor("#123149"),
        spaceBefore=10,
        spaceAfter=10
    )

    cell_style = ParagraphStyle(
        "CellText",
        parent=styles["BodyText"],
        fontSize=9,
        leading=13,
        wordWrap="CJK"
    )

    header_style = ParagraphStyle(
        "HeaderText",
        parent=cell_style,
        textColor=colors.white,
        fontName="Helvetica-Bold"
    )

    note_style = ParagraphStyle(
        "NoteText",
        parent=styles["BodyText"],
        fontSize=9,
        leading=14,
        textColor=colors.HexColor("#555555")
    )

    pdf = SimpleDocTemplate(
        report_path,
        pagesize=A4,
        rightMargin=45,
        leftMargin=45,
        topMargin=40,
        bottomMargin=40
    )

    content = []

    # REPORT TITLE
    content.append(Paragraph(
        "MicroTrace AI",
        title_style
    ))

    content.append(Paragraph(
        "MICROPLASTIC VISUAL ANALYSIS REPORT",
        subtitle_style
    ))

    content.append(Spacer(1, 12))

    content.append(Paragraph(
        "Analysis Summary",
        section_style
    ))

    # WRAPPED TABLE CONTENT
    safe_filename = escape(filename)

    report_data = [
        [
            Paragraph("Analysis Details", header_style),
            Paragraph("Result", header_style)
        ],
        [
            Paragraph("Image Name", cell_style),
            Paragraph(safe_filename, cell_style)
        ],
        [
            Paragraph("Image Width", cell_style),
            Paragraph(f"{image.shape[1]} pixels", cell_style)
        ],
        [
            Paragraph("Image Height", cell_style),
            Paragraph(f"{image.shape[0]} pixels", cell_style)
        ],
        [
            Paragraph("Detected Regions", cell_style),
            Paragraph(str(particle_count), cell_style)
        ],
        [
            Paragraph("Analysis Method", cell_style),
            Paragraph("OpenCV Image Segmentation", cell_style)
        ],
        [
            Paragraph("Date and Time", cell_style),
            Paragraph(datetime.now().strftime("%d-%m-%Y %H:%M"), cell_style)
        ]
    ]

    table = Table(
        report_data,
        colWidths=[145, 350],
        repeatRows=1
    )

    table.setStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#123149")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#B8C4CC")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 9),
        ("RIGHTPADDING", (0, 0), (-1, -1), 9),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [
            colors.white,
            colors.HexColor("#F1F6F9")
        ])
    ])

    content.append(table)
    content.append(Spacer(1, 18))

    # PROCESSED IMAGE IN PDF
    content.append(Paragraph(
        "Detected Particle Visualization",
        section_style
    ))

    height, width = image.shape[:2]

    max_width = 460
    max_height = 300

    scale = min(
        max_width / width,
        max_height / height
    )

    report_image = ReportImage(
        output_path,
        width=width * scale,
        height=height * scale
    )

    content.append(report_image)
    content.append(Spacer(1, 15))

    # SCIENTIFIC NOTE
    content.append(Paragraph(
        "<b>Important Note:</b> Detected regions are visual candidates "
        "identified through image segmentation. They are not scientifically "
        "confirmed microplastics. Laboratory verification is required.",
        note_style
    ))

    content.append(Spacer(1, 12))

    content.append(Paragraph(
        "Generated by MicroTrace AI | Microplastic Visual Analyzer",
        ParagraphStyle(
            "FooterText",
            parent=styles["Normal"],
            fontSize=8,
            textColor=colors.HexColor("#777777"),
            alignment=TA_CENTER
        )
    ))

    pdf.build(content)


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/analyze", methods=["POST"])
def analyze():

    if "image" not in request.files:
        return jsonify({"error": "No image uploaded"}), 400

    file = request.files["image"]

    if file.filename == "":
        return jsonify({"error": "Please select an image"}), 400

    if not allowed_file(file.filename):
        return jsonify({
            "error": "Only JPG, JPEG and PNG are allowed"
        }), 400

    try:
        image_bytes = file.read()

        image_array = np.frombuffer(image_bytes, np.uint8)
        image = cv2.imdecode(image_array, cv2.IMREAD_COLOR)

        if image is None:
            return jsonify({"error": "Invalid image file"}), 400

        # Resize large images
        height, width = image.shape[:2]

        if max(height, width) > 1600:
            scale = 1600 / max(height, width)
            image = cv2.resize(
                image,
                (int(width * scale), int(height * scale))
            )

        # Image preprocessing
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        blurred = cv2.GaussianBlur(gray, (5, 5), 0)

        # Threshold segmentation
        _, threshold = cv2.threshold(
            blurred,
            0,
            255,
            cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU
        )

        # Remove small noise
        kernel = np.ones((3, 3), np.uint8)

        cleaned = cv2.morphologyEx(
            threshold,
            cv2.MORPH_OPEN,
            kernel
        )

        # Find particle-like regions
        contours, _ = cv2.findContours(
            cleaned,
            cv2.RETR_EXTERNAL,
            cv2.CHAIN_APPROX_SIMPLE
        )

        particle_count = 0
        annotated = image.copy()

        for contour in contours:
            area = cv2.contourArea(contour)

            if 20 <= area <= 50000:
                x, y, w, h = cv2.boundingRect(contour)

                particle_count += 1

                cv2.rectangle(
                    annotated,
                    (x, y),
                    (x + w, y + h),
                    (0, 255, 255),
                    2
                )

                cv2.putText(
                    annotated,
                    str(particle_count),
                    (x, max(y - 5, 15)),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.5,
                    (0, 255, 255),
                    1
                )

        # Save processed image
        filename = secure_filename(file.filename)
        unique_id = uuid.uuid4().hex[:8]

        output_name = f"result_{unique_id}_{filename}"

        output_path = os.path.join(
            UPLOAD_FOLDER,
            output_name
        )

        success = cv2.imwrite(output_path, annotated)

        if not success:
            raise Exception("Could not save processed image")

        # Generate PDF report
        report_name = f"MicroTrace_Report_{unique_id}.pdf"

        report_path = os.path.join(
            UPLOAD_FOLDER,
            report_name
        )

        generate_pdf(
            report_path,
            filename,
            image,
            particle_count,
            output_path
        )

        return jsonify({
            "image_count": 1,
            "particle_count": particle_count,
            "method": "OpenCV Image Segmentation",
            "message": (
                "Visual screening completed. "
                "Regions are not confirmed microplastics."
            ),
            "result_image": f"/uploads/{output_name}",
            "report_url": f"/uploads/{report_name}"
        })

    except Exception as error:
        app.logger.exception("Analysis failed")
        return jsonify({"error": str(error)}), 500


@app.route("/uploads/<filename>")
def uploaded_file(filename):
    return send_from_directory(
        UPLOAD_FOLDER,
        filename
    )


@app.errorhandler(413)
def file_too_large(error):
    return jsonify({
        "error": "Image must be smaller than 10 MB"
    }), 413


if __name__ == "__main__":
    app.run(debug=True)
