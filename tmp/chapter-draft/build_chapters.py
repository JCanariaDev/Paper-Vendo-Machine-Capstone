from pathlib import Path
from statistics import mean

from docx import Document
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt
from openpyxl import load_workbook


ROOT = Path(r"C:/Users/jaece/Paper-Vendo-Machine-Capstone")
SOURCE_XLSX = Path(r"C:/Users/jaece/Downloads/pper and bolpen responses.xlsx")
OUTPUT = ROOT / "outputs" / "Chapter_4_SOP4_and_Chapter_5_Draft.docx"

wb = load_workbook(SOURCE_XLSX, data_only=True, read_only=True)
ws = wb["Form Responses 1"]
records = [row for row in ws.iter_rows(min_row=3, min_col=1, max_col=21, values_only=True) if row[0] is not None]
if not records:
    raise ValueError("No timestamped response records found from row 3 onward.")
if any(any(not isinstance(value, (int, float)) for value in row[1:21]) for row in records):
    raise ValueError("At least one response is incomplete or has a non-numeric answer among the 20 TAM items.")

prompts = [str(ws.cell(1, col).value or "").strip() for col in range(2, 22)]
if len(prompts) != 20 or any(not p for p in prompts):
    raise ValueError("Expected 20 populated TAM question headers in columns B:U.")
prompts = [p.replace("�, � lengthwise, � crosswise, or whole", "quarter sheet, half-sheet lengthwise, half-sheet crosswise, or whole sheet") for p in prompts]
item_means = [mean(float(row[i + 1]) for row in records) for i in range(20)]
pu_mean = mean(item_means[:10])
peou_mean = mean(item_means[10:])
overall_mean = mean(item_means)


def verbal(score):
    if score >= 4.50:
        return "Strongly Agree / Outstanding"
    if score >= 3.50:
        return "Agree / Very Satisfactory"
    if score >= 2.50:
        return "Neutral / Satisfactory"
    if score >= 1.50:
        return "Disagree / Fair"
    return "Strongly Disagree / Poor"


doc = Document()
sec = doc.sections[0]
sec.page_width = Inches(8.268)
sec.page_height = Inches(11.693)
sec.top_margin = Inches(1)
sec.bottom_margin = Inches(1)
sec.left_margin = Inches(1.5)
sec.right_margin = Inches(1)

normal = doc.styles["Normal"]
normal.font.name = "Courier New"
normal.font.size = Pt(12)
normal._element.rPr.rFonts.set(qn("w:eastAsia"), "Courier New")
normal.paragraph_format.line_spacing = 2
normal.paragraph_format.space_before = Pt(0)
normal.paragraph_format.space_after = Pt(0)


def set_run(run, bold=None, size=12):
    run.font.name = "Courier New"
    run._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), "Courier New")
    run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold


def add_center(text, bold=False, double=True):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.line_spacing = 2 if double else 1
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    r = p.add_run(text)
    set_run(r, bold=bold)
    return p


def add_body(text, numbered=False):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.line_spacing = 2
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    if numbered:
        p.paragraph_format.left_indent = Inches(0.45)
        p.paragraph_format.first_line_indent = Inches(-0.3)
    else:
        p.paragraph_format.first_line_indent = Inches(0.5)
    r = p.add_run(text)
    set_run(r)
    return p


def add_section_label(text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.line_spacing = 2
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    set_run(r, bold=True)
    return p


def set_cell_border(cell):
    tc_pr = cell._tc.get_or_add_tcPr()
    borders = tc_pr.first_child_found_in("w:tcBorders")
    if borders is None:
        borders = OxmlElement("w:tcBorders")
        tc_pr.append(borders)
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        tag = "w:" + edge
        element = borders.find(qn(tag))
        if element is None:
            element = OxmlElement(tag)
            borders.append(element)
        element.set(qn("w:val"), "single")
        element.set(qn("w:sz"), "4")
        element.set(qn("w:space"), "0")
        element.set(qn("w:color"), "808080")


def set_cell_width(cell, inches):
    cell.width = Inches(inches)
    tc_pr = cell._tc.get_or_add_tcPr()
    width = tc_pr.find(qn("w:tcW"))
    if width is None:
        width = OxmlElement("w:tcW")
        tc_pr.append(width)
    width.set(qn("w:w"), str(int(inches * 1440)))
    width.set(qn("w:type"), "dxa")


def add_results_table(caption_no, caption, rows):
    add_center(f"Table {caption_no}", double=False)
    add_center(caption, double=False)
    table = doc.add_table(rows=1, cols=3)
    table.autofit = False
    widths = [2.55, 1.55, 1.65]
    headers = ["Indicators", "Weighted Mean", "Interpretation"]
    for j, label in enumerate(headers):
        cell = table.rows[0].cells[j]
        set_cell_width(cell, widths[j])
        cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER if j else WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.line_spacing = 1
        p.paragraph_format.space_before = Pt(2)
        p.paragraph_format.space_after = Pt(2)
        r = p.add_run(label)
        set_run(r, bold=True, size=11)
        set_cell_border(cell)
    for indicator, score, interpretation in rows:
        cells = table.add_row().cells
        for j, value in enumerate((indicator, f"{score:.2f}", interpretation)):
            cell = cells[j]
            set_cell_width(cell, widths[j])
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT if j == 0 else WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.line_spacing = 1
            p.paragraph_format.space_before = Pt(2)
            p.paragraph_format.space_after = Pt(2)
            r = p.add_run(value)
            set_run(r, size=10.5)
            set_cell_border(cell)
    doc.add_paragraph().paragraph_format.space_after = Pt(3)
    return table


add_center("Chapter 4", bold=True)
add_center("RESULTS AND DISCUSSION", bold=True)
add_body(
    "This section presents the results for Statement of the Problem No. 4 concerning user acceptability of the Paper and Ballpen Vending Machine System based on the Technology Acceptance Model (TAM), specifically perceived usefulness and perceived ease of use. The analysis uses 30 completed responses to the 20-item, five-point Likert-scale questionnaire. Item means were computed from the recorded ratings and interpreted using the scale stated in the study: 4.50-5.00, Strongly Agree / Outstanding; 3.50-4.49, Agree / Very Satisfactory; 2.50-3.49, Neutral / Satisfactory; 1.50-2.49, Disagree / Fair; and 1.00-1.49, Strongly Disagree / Poor."
)
add_section_label("Statement of the Problem No. 4")
add_body(
    "What is the level of user acceptability of the Paper and Ballpen Vending Machine based on the Technology Acceptance Model (TAM), in terms of: (a) ease of use; and (b) usefulness?"
)

pu_rows = [(f"{i + 1}. {prompts[i]}", item_means[i], verbal(item_means[i])) for i in range(10)]
pu_rows.append(("Overall Mean for Perceived Usefulness", pu_mean, verbal(pu_mean)))
add_results_table(2, "Perceived Usefulness", pu_rows)
add_body(
    f"As shown in Table 2, the perceived usefulness items produced a mean of {pu_mean:.2f}, interpreted as {verbal(pu_mean)}. The highest item mean was {item_means[9]:.2f} for the statement that the vending machine is useful in providing paper and ballpens to students. The lowest was {item_means[6]:.2f} for the statement about the accuracy and convenience of coin payment and dispensing. Although this was the lowest usefulness rating, it remained within the {verbal(item_means[6])} band. Overall, the ratings indicate favorable perceived usefulness among the respondents; they represent user perceptions and do not, by themselves, verify technical dispensing or payment accuracy."
)

peou_rows = [(f"{i + 11}. {prompts[i]}", item_means[i], verbal(item_means[i])) for i in range(10, 20)]
peou_rows.append(("Overall Mean for Perceived Ease of Use", peou_mean, verbal(peou_mean)))
add_results_table(3, "Perceived Ease of Use", peou_rows)
add_body(
    f"As shown in Table 3, perceived ease of use obtained an overall mean of {peou_mean:.2f}, interpreted as {verbal(peou_mean)}. The highest item mean was {item_means[11]:.2f} for the simplicity of the buying steps. The statements about quick dispensing after selection and payment and overall ease of use each received {item_means[18]:.2f}. The lowest item mean was {item_means[12]:.2f} for clarity of the display, interpreted as {verbal(item_means[12])}. These results suggest that respondents generally viewed the machine as easy to operate, while display clarity is a useful area for further review."
)

add_results_table(
    4,
    "Overall Level of User Acceptability",
    [
        ("Perceived Usefulness", pu_mean, verbal(pu_mean)),
        ("Perceived Ease of Use", peou_mean, verbal(peou_mean)),
        ("Overall Mean", overall_mean, verbal(overall_mean)),
    ],
)
add_body(
    f"Table 4 summarizes the two TAM constructs. The overall mean across the 20 items was {overall_mean:.2f}, interpreted as {verbal(overall_mean)}. Perceived ease of use ({peou_mean:.2f}) was higher than perceived usefulness ({pu_mean:.2f}). Taken together, the responses indicate a favorable level of user acceptability among the 30 respondents who completed the questionnaire. The findings describe this respondent group and should not be generalized beyond the study participants without additional evidence."
)

doc.add_page_break()
add_center("Chapter 5", bold=True)
add_center("CONCLUSIONS AND RECOMMENDATIONS", bold=True, double=False)
add_body(
    "This chapter presents the conclusions and recommendations drawn from the study findings on the Paper and Ballpen Vending Machine System for Jose Panganiban National High School. The conclusions correspond to the four statements of the problem addressed in the manuscript."
)
add_section_label("Conclusion")
add_body("Based on the findings presented in Chapter 4, the following conclusions are drawn:")
conclusions = [
    "The acquisition of paper and ballpens described in the study relies on manual sources, including the school canteen, nearby stores, and borrowing from classmates or teachers when supplies are unavailable or students are unprepared. This process does not provide a dedicated, automated point of access within the school, which establishes the need addressed by the proposed vending system.",
    "The system requirements center on maintaining a product catalog with prices and stock levels; accepting and validating payment; checking stock before dispensing; releasing the selected item and quantity; recording transactions and usage; updating inventory; and notifying authorized personnel when restocking is needed. Reliability, ease of use, and protection of inventory and transaction records are also important non-functional requirements.",
    "The developed system combines Arduino-based control of payment and dispensing hardware with ESP32 connectivity and a web-based management platform. Its documented features include paper and ballpen dispensing, a touchscreen transaction interface, product and inventory management, transaction history, usage analytics, and low-stock monitoring. These features distinguish the proposed system from the manual acquisition process described in the study.",
    f"The TAM questionnaire results show favorable user perceptions among 30 respondents. Perceived usefulness obtained a mean of {pu_mean:.2f} ({verbal(pu_mean)}), perceived ease of use obtained {peou_mean:.2f} ({verbal(peou_mean)}), and the overall mean was {overall_mean:.2f} ({verbal(overall_mean)}). Within this group, perceived ease of use received the higher construct mean. These results support a conclusion of favorable user acceptability, but they do not independently establish objective technical reliability or performance."
]
for i, text in enumerate(conclusions, 1):
    add_body(f"{i}. {text}", numbered=True)

add_section_label("Recommendations")
add_body("Based on the findings and conclusions of the study, the following recommendations are proposed:")
recommendations = [
    "Review the items with comparatively lower means, particularly coin-payment and dispensing convenience, perceived availability of supplies, and display clarity. Use this review to prioritize practical improvements to payment guidance, stock visibility, and on-screen instructions rather than treating the survey ratings as proof of a specific technical fault.",
    "Conduct and document repeated technical trials for each paper size and the ballpen bay. Record the number of successful and unsuccessful dispenses, coin-validation outcomes, transaction completion times, and inventory updates so that reliability and performance claims can be supported by objective measurements.",
    "Maintain a routine inspection and calibration schedule for the coin acceptor, motors, sensors, touchscreen, power converters, wiring, and network connection. Record maintenance actions and observed faults, and verify that inventory counts remain synchronized after successful and failed transactions.",
    "Provide clear, concise instructions on the touchscreen and make the purchase sequence easy to follow. In particular, ensure that displayed prices, available stock, payment status, dispense progress, and recovery or error messages are understandable to first-time users.",
    "Keep the web-based inventory and transaction records current through regular checks of network connectivity, stock quantities, product prices, and low-stock notifications. Assign a responsible school staff member to review refill alerts and update the catalog after restocking.",
    "For subsequent evaluations, include a broader and clearly described respondent group and retain the raw evidence for each evaluation instrument. If the final manuscript continues to claim evaluation using all ISO 9126 characteristics and technical performance measures, report those results separately from the TAM findings and document the pilot-test reliability analysis stated in the methodology."
]
for i, text in enumerate(recommendations, 1):
    add_body(f"{i}. {text}", numbered=True)

doc.core_properties.title = "Draft Chapter 4 SOP 4 and Chapter 5"
doc.core_properties.subject = "Paper and Ballpen Vending Machine System"
doc.core_properties.author = ""
OUTPUT.parent.mkdir(parents=True, exist_ok=True)
doc.save(OUTPUT)
print(f"Saved {OUTPUT}")
print(f"Responses={len(records)} PU={pu_mean:.6f} PEOU={peou_mean:.6f} Overall={overall_mean:.6f}")
