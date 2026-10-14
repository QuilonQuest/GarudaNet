#!/usr/bin/env python3
"""Build the EPIC Knowledge Society hardware-concept and budget note for GarudaNet.

Layout, palette and typography follow the EPIC RSS document family
(ReportLab, Lato, teal #008F90 / orange #EF6F00). Run from this directory:

    python3 build_hardware_concept.py

Lato TTFs are taken from TeX Live; override with the LATO_DIR environment variable.
"""
import os
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor, white
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_JUSTIFY, TA_LEFT
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer,
                                Table, TableStyle, NextPageTemplate, PageBreak, KeepTogether,
                                Image, Flowable)

HERE = os.path.dirname(os.path.abspath(__file__))
LATO = os.environ.get("LATO_DIR", "/usr/local/texlive/2026/texmf-dist/fonts/truetype/typoland/lato")
for name, f in [("Lato-Regular", "Lato-Regular.ttf"), ("Lato-Bold", "Lato-Bold.ttf"),
                ("Lato-Italic", "Lato-Italic.ttf"), ("Lato-BoldItalic", "Lato-BoldItalic.ttf")]:
    pdfmetrics.registerFont(TTFont(name, os.path.join(LATO, f)))
pdfmetrics.registerFontFamily("Lato", normal="Lato-Regular", bold="Lato-Bold",
                              italic="Lato-Italic", boldItalic="Lato-BoldItalic")

TEAL = HexColor("#008F90"); TEAL_DARK = HexColor("#0A4F50"); TEAL_HEAD = HexColor("#0E6E70")
ORANGE = HexColor("#EF6F00"); TEAL_LIGHT = HexColor("#E6F4F4"); GRID = HexColor("#D5E4E4")
TEXT = HexColor("#1C2B2C"); MUTED = HexColor("#5E7273"); MUTED2 = HexColor("#3D4F50")

PAGE_W, PAGE_H = A4
LM = RM = 51; TOP_INNER = 100; BOTTOM = 30
CONTENT_W = PAGE_W - LM - RM

DOC_ID = "EKS-RSS-ENG-HWC-GARUDANET-2026-01"
VERSION = "v1.0"
DATE = "October 2026"
SHORT_TITLE = "GarudaNet hardware concept and budget"
TRACK = "Engineering recommendation"
OUT = os.path.join(HERE, f"{DOC_ID}_{VERSION}.pdf")

# ---------- styles ----------
def ps(name, **kw):
    base = dict(fontName="Lato-Regular", fontSize=9.7, leading=13.6, textColor=TEXT, alignment=TA_JUSTIFY,
                spaceAfter=6)
    base.update(kw); return ParagraphStyle(name, **base)

BODY = ps("body")
BODY_L = ps("bodyL", alignment=TA_LEFT)
H1 = ps("h1", fontName="Lato-Bold", fontSize=12.6, leading=16, textColor=TEAL_HEAD, spaceBefore=12, spaceAfter=2, alignment=TA_LEFT)
H2 = ps("h2", fontName="Lato-Bold", fontSize=9.5, leading=13, textColor=TEAL_HEAD, spaceBefore=6, spaceAfter=2, alignment=TA_LEFT)
CAPTION = ps("cap", fontName="Lato-Italic", fontSize=7.5, leading=10, textColor=MUTED, spaceBefore=2, spaceAfter=8, alignment=TA_LEFT)
CELL = ps("cell", fontSize=7.7, leading=10, alignment=TA_LEFT, spaceAfter=0)
CELL_B = ps("cellb", fontName="Lato-Bold", fontSize=7.7, leading=10, alignment=TA_LEFT, spaceAfter=0)
CELL_HEAD = ps("cellh", fontName="Lato-Bold", fontSize=7.7, leading=10, textColor=white, alignment=TA_LEFT, spaceAfter=0)
CELL_R = ps("cellr", fontSize=7.7, leading=10, alignment=2, spaceAfter=0)
CELL_RB = ps("cellrb", fontName="Lato-Bold", fontSize=7.7, leading=10, alignment=2, spaceAfter=0)
META_K = ps("metak", fontSize=7.7, leading=10, textColor=MUTED, alignment=TA_LEFT, spaceAfter=0)
META_V = ps("metav", fontSize=7.7, leading=10, alignment=TA_LEFT, spaceAfter=0)
NOTE = ps("note", fontName="Lato-Italic", fontSize=7.5, leading=10.5, textColor=TEAL_HEAD, alignment=TA_LEFT)
SMALL = ps("small", fontSize=7.0, leading=9.5, textColor=MUTED, alignment=TA_LEFT, spaceAfter=2)
BULLET = ps("bullet", leftIndent=10, bulletIndent=0, spaceAfter=3, alignment=TA_LEFT)
KICKER = ps("kicker", fontName="Lato-Bold", fontSize=7.7, leading=10, textColor=ORANGE, alignment=TA_LEFT, spaceAfter=0)
TITLE = ps("title", fontName="Lato-Bold", fontSize=20, leading=24, textColor=TEAL_DARK, alignment=TA_LEFT, spaceAfter=4)
SUBTITLE = ps("subtitle", fontSize=9.5, leading=13, textColor=TEAL_HEAD, alignment=TA_LEFT, spaceAfter=8)
CALLOUT = ps("callout", fontSize=9.1, leading=12.5, alignment=TA_LEFT, spaceAfter=0)

# ---------- page furniture ----------
def _footer(c, page):
    c.setFillColor(ORANGE); c.rect(0, 829 - 0, PAGE_W, 2, stroke=0, fill=1)
    c.setFillColor(TEAL); c.rect(0, 0, PAGE_W, 11, stroke=0, fill=1)
    c.setFillColor(white); c.setFont("Lato-Regular", 7)
    c.drawString(LM - 6, 3.2, f"{DOC_ID}  ·  {VERSION}")
    c.drawRightString(PAGE_W - RM + 6, 3.2, f"Page {page}")

def cover_page(c, doc):
    c.saveState()
    c.setFillColor(TEAL_DARK); c.rect(0, PAGE_H - 102, PAGE_W, 102, stroke=0, fill=1)
    c.setFillColor(ORANGE); c.rect(0, PAGE_H - 108, PAGE_W, 6, stroke=0, fill=1)
    c.setFillColor(white)
    c.setFont("Lato-Bold", 9); c.drawString(LM - 6, PAGE_H - 38, "EPIC KNOWLEDGE SOCIETY")
    c.setFont("Lato-Regular", 7.7); c.drawString(LM - 6, PAGE_H - 52, "Code  ·  Content  ·  Community  ·  Convergence")
    c.drawRightString(PAGE_W - RM + 6, PAGE_H - 38, "EPIC Research Support Services")
    c.drawRightString(PAGE_W - RM + 6, PAGE_H - 52, DATE)
    logo = os.path.join(HERE, "assets", "eks-logo.png")
    if os.path.exists(logo):
        c.drawImage(logo, LM, PAGE_H - 204, width=74, height=74, mask="auto")
    c.setFillColor(TEAL); c.rect(LM, PAGE_H - 231, 74, 4, stroke=0, fill=1)
    c.setFillColor(ORANGE); c.rect(LM + 74, PAGE_H - 231, 26, 4, stroke=0, fill=1)
    # footer band (cover variant: orange strip above teal band)
    c.setFillColor(ORANGE); c.rect(0, 11, PAGE_W, 2, stroke=0, fill=1)
    c.setFillColor(TEAL); c.rect(0, 0, PAGE_W, 11, stroke=0, fill=1)
    c.setFillColor(white); c.setFont("Lato-Regular", 7)
    c.drawString(LM - 6, 3.2, f"{DOC_ID}  ·  {VERSION}")
    c.drawRightString(PAGE_W - RM + 6, 3.2, "Page 1")
    c.restoreState()

def inner_page(c, doc):
    c.saveState()
    c.setFillColor(TEAL); c.rect(0, PAGE_H - 9, PAGE_W, 9, stroke=0, fill=1)
    c.setFillColor(ORANGE); c.rect(0, PAGE_H - 11, PAGE_W, 2, stroke=0, fill=1)
    c.setFillColor(MUTED); c.setFont("Lato-Regular", 7)
    c.drawString(LM - 6, PAGE_H - 21, f"EPIC RSS  ·  {SHORT_TITLE}")
    c.drawRightString(PAGE_W - RM + 6, PAGE_H - 21, f"{TRACK}  ·  {DATE}")
    c.setStrokeColor(GRID); c.setLineWidth(0.6); c.line(LM - 6, PAGE_H - 23, PAGE_W - RM + 6, PAGE_H - 23)
    c.setFillColor(ORANGE); c.rect(0, 11, PAGE_W, 2, stroke=0, fill=1)
    c.setFillColor(TEAL); c.rect(0, 0, PAGE_W, 11, stroke=0, fill=1)
    c.setFillColor(white); c.setFont("Lato-Regular", 7)
    c.drawString(LM - 6, 3.2, f"{DOC_ID}  ·  {VERSION}")
    c.drawRightString(PAGE_W - RM + 6, 3.2, f"Page {doc.page}")
    c.restoreState()

class Rule(Flowable):
    """Short teal/orange rule used under section headings."""
    def __init__(self, w1=74, w2=26, h=3):
        super().__init__(); self.w1, self.w2, self.h = w1, w2, h; self.height = h + 6
    def wrap(self, aw, ah): return (self.w1 + self.w2, self.height)
    def draw(self):
        self.canv.setFillColor(TEAL); self.canv.rect(0, 3, self.w1, self.h, stroke=0, fill=1)
        self.canv.setFillColor(ORANGE); self.canv.rect(self.w1, 3, self.w2, self.h, stroke=0, fill=1)

def section(num, title):
    return [Paragraph(f"{num} {title}", H1), Rule(), Spacer(1, 4)]

def callout(text):
    t = Table([[Paragraph(text, CALLOUT)]], colWidths=[CONTENT_W])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), TEAL_LIGHT),
                           ("LINEBEFORE", (0, 0), (0, -1), 3, ORANGE),
                           ("LEFTPADDING", (0, 0), (-1, -1), 10), ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                           ("TOPPADDING", (0, 0), (-1, -1), 8), ("BOTTOMPADDING", (0, 0), (-1, -1), 8)]))
    return [Spacer(1, 4), t, Spacer(1, 8)]

def table(head, rows, widths, caption=None, align_right=(), total_row=False):
    data = [[Paragraph(h, CELL_HEAD) for h in head]]
    for ri, r in enumerate(rows):
        last = total_row and ri == len(rows) - 1
        cells = []
        for ci, v in enumerate(r):
            st = (CELL_RB if last else CELL_R) if ci in align_right else (CELL_B if last else CELL)
            cells.append(Paragraph(v, st))
        data.append(cells)
    t = Table(data, colWidths=widths, repeatRows=1)
    style = [("BACKGROUND", (0, 0), (-1, 0), TEAL), ("VALIGN", (0, 0), (-1, -1), "TOP"),
             ("LINEBELOW", (0, 0), (-1, -1), 0.5, GRID), ("BOX", (0, 0), (-1, -1), 0.6, TEAL),
             ("LEFTPADDING", (0, 0), (-1, -1), 5), ("RIGHTPADDING", (0, 0), (-1, -1), 5),
             ("TOPPADDING", (0, 0), (-1, -1), 3.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5)]
    if total_row:
        style.append(("BACKGROUND", (0, -1), (-1, -1), TEAL_LIGHT))
    t.setStyle(TableStyle(style))
    out = [Spacer(1, 4), t]
    if caption: out.append(Paragraph(caption, CAPTION))
    else: out.append(Spacer(1, 8))
    return out

def bullets(items):
    return [Paragraph(i, BULLET, bulletText="•") for i in items]

def meta_table(pairs):
    rows = []
    for i in range(0, len(pairs), 2):
        row = [Paragraph(pairs[i][0], META_K), Paragraph(pairs[i][1], META_V)]
        if i + 1 < len(pairs): row += [Paragraph(pairs[i + 1][0], META_K), Paragraph(pairs[i + 1][1], META_V)]
        else: row += ["", ""]
        rows.append(row)
    t = Table(rows, colWidths=[62, 190, 62, CONTENT_W - 314])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), TEAL_LIGHT), ("BOX", (0, 0), (-1, -1), 0.6, TEAL),
                           ("LINEBELOW", (0, 0), (-1, -2), 0.5, GRID), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                           ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))
    return t

# ---------- content ----------
story = []
story += [Spacer(1, 150),
          Paragraph("HARDWARE CONCEPT AND BUDGET RECOMMENDATION", KICKER), Spacer(1, 6),
          Paragraph("GarudaNet on low-cost hardware", TITLE),
          Paragraph("A deployment concept and minimum-budget bill of materials for the EPIC-PQ-WSN-2026-DD01 "
                    "post-quantum sensor network.", SUBTITLE),
          Paragraph("An engineering recommendation under EPIC Research Support Services. It maps the roles of the "
                    "GarudaNet reference implementation onto boards that can be bought for tens of dollars, states what "
                    "the code must gain before any board runs it, and prices three tiers from a bare pilot to a "
                    "TrustZone-backed node. Every figure that depends on a microcontroller is marked as pending until the "
                    "pinned measurement harness produces it; nothing here is a quotation.", BODY),
          Spacer(1, 4),
          meta_table([("Document ID", DOC_ID), ("Status", f"Recommendation · {VERSION}"),
                      ("Programme", "EPIC RSS engineering track"), ("Fields", "PQC · WSN · embedded systems"),
                      ("Reference", "GarudaNet commit 1ca507f"), ("Companion", "Research article, GarudaNet-PQ-WSN-SecAgg.pdf")]),
          Spacer(1, 10),
          Paragraph("Prices are indicative single-unit street prices observed in October 2026, in US dollars, excluding "
                    "shipping, duty and tax. They are inputs to a budget and will move; confirm with a distributor before "
                    "ordering. Cycle, energy and side-channel figures are not claimed anywhere in this note.", NOTE),
          NextPageTemplate("inner"), PageBreak()]

story += section("00", "Summary")
story += [Paragraph(
    "GarudaNet is a Rust reference implementation of a post-quantum protected wireless sensor network: an ML-KEM-512 and "
    "ML-DSA authenticated join, Ascon-AEAD128 frames, pairwise-masked secure aggregation with Shamir recovery, a chained "
    "Merkle accumulator, and crash-consistent persistence. Its host-side evidence is complete; its hardware evidence is "
    "deliberately empty. This note answers the question that follows: what is the least expensive hardware on which the "
    "design can be deployed and measured honestly, and what must change in the code first.", BODY)]
story += callout(
    "<b>Recommendation.</b> Build the first pilot on nRF52840 boards for the sensors (about $11 each), an nRF52840 USB "
    "dongle as the gateway radio, and a Raspberry Pi Zero 2 W running the unchanged Axum gateway. Add one NUCLEO-L4R5ZI, "
    "the board the repository already pins for pqm4, so that cycle, stack and flash evidence can be produced. A "
    "three-sensor pilot with the measurement board costs about $125; adding a Nordic Power Profiler Kit II for calibrated "
    "energy brings it to about $220. Before buying anything, make the four code changes in Section 02, because the "
    "embedded core cannot today receive a join message at all.")
story += [Paragraph(
    "Three tiers are priced. The minimum tier uses ESP32-C6 boards and costs about $65 but gives up the Cortex-M4 "
    "measurement path and any TrustZone story. The recommended tier is the nRF52840 pilot above. The TrustZone tier adds "
    "an nRF5340 development kit, or a Raspberry Pi Pico 2 with an external IEEE 802.15.4 module, so that the protected "
    "key store and monotonic storage can be backed by Trusted Firmware-M rather than by the memory-protection unit alone.", BODY)]

story += section("01", "What is being deployed")
story += [Paragraph(
    "The reference implementation separates the protocol into a host crate and an allocation-free <font name='Lato-Bold'>no_std</font> "
    "core. The gateway, provisioning authority and operations console run the host crate; a sensor runs the core plus a "
    "platform adapter. Table 1 maps each role to the hardware it needs. The gateway is the only part that runs unchanged: it "
    "is plain Rust with Axum and Tokio and cross-compiles to a 64-bit Raspberry Pi.", BODY)]
story += table(["Role", "Software", "Hardware need", "Low-cost answer"], [
    ["Provisioning authority", "Host crate, ML-DSA-65 root key, certificate issue", "Offline machine; key never on the network", "Any laptop, used offline; key on a USB stick kept in a safe"],
    ["Sensor node", "<font name='Lato-Bold'>garudanet-core</font> + RTOS adapter + PQ bindings", "Cortex-M or RISC-V MCU with 802.15.4 radio, TRNG, flash, debug lock", "nRF52840 module board (XIAO nRF52840 or dongle)"],
    ["Gateway (AGN/ACC/GW)", "Host crate: join FSM, aggregator, accumulator, journal, Axum API", "Linux board with a network port and an 802.15.4 coprocessor", "Raspberry Pi Zero 2 W + nRF52840 dongle running the Zephyr 802.15.4 serial bridge"],
    ["Operations console", "React 19 + Vite, served by Axum", "Any browser on the same network", "Served from the Pi; no extra hardware"],
    ["Measurement rig", "scripts/run-pqm4.sh, TVLA analyser, TraceTrigger GPIO", "pqm4-supported Cortex-M4 board; power analyser; scope (optional)", "NUCLEO-L4R5ZI for pqm4; PPK2 or INA219 for energy; TVLA deferred"],
], [78, 130, 130, CONTENT_W - 338], caption="Table 1. Roles of the reference implementation and the cheapest hardware that honestly fulfils each.")

story += section("02", "What the code needs before any board")
story += [Paragraph(
    "The core crate is deliberately free of cryptography and hardware. It declares nine traits that a port must implement "
    "and fixes its buffers at compile time. Four gaps surfaced during the article study; the first is blocking.", BODY)]
story += bullets([
    "<b>Raise the reassembly budget.</b> The core allows 32 fragments of 64 bytes, so the largest object it can rebuild is "
    "2,048 bytes. The join request is 5,475 bytes and the join response is 9,374 bytes, so a sensor cannot receive M2 at all. "
    "Either raise the fragment count to about 160 (10 KB of RAM) or parse certificates incrementally with a streaming hash.",
    "<b>Send certificates by reference.</b> Provision the sensor with the gateway certificate and the gateway with every "
    "sensor certificate, and carry a 32-byte certificate digest in the join instead of the 4,636-byte and 5,276-byte blobs. "
    "The join falls from 17,351 bytes to about 7,400, and from 272 radio fragments to about 116.",
    "<b>Derive masks from a PRF instead of storing seeds.</b> The complete pairwise graph stores 15,872 bytes of seeds at 32 "
    "nodes and 64,512 at 64. The scalability note's second candidate, a PRF over the topology digest, epoch and node pair, "
    "keeps the round structure and reduces storage to one key per node.",
    "<b>Implement the platform traits in a Zephyr application crate.</b> Radio over the Zephyr IEEE 802.15.4 API; "
    "RawEntropy from the SoC TRNG; AtomicSlots as two flash pages; MonotonicStorage in NVS or OTP; ProtectedKeyStore behind "
    "the MPU, or behind TF-M on a Cortex-M33; SecureDebugLifecycle via the chip's debug-lock fuse; TraceTrigger as a GPIO. "
    "The unsafe C shim stays outside the protocol crate, as the embedded README requires.",
    "<b>Bind the lattice primitives.</b> On Cortex-M4 use the pqm4 builds of ML-KEM-512 and ML-DSA-44 through the "
    "repository's pinned harness; on RISC-V use PQClean. ML-DSA-44 signing needs tens of kilobytes of stack, so measure it "
    "before fixing the RAM budget. Use the existing group ratchet for epoch keys so that a full join happens only at "
    "provisioning and after recovery.",
])

story += section("03", "Candidate boards")
story += [Paragraph(
    "Table 2 compares the boards that satisfy the sensor role at the lowest price. The decisive properties are an on-chip "
    "IEEE 802.15.4 radio, enough RAM for the post-quantum stack and the seed store, a hardware TRNG, a debug lock that can be "
    "made permanent, and first-class Zephyr support so that the adapter crate is thin.", BODY)]
story += table(["Board", "Core, RAM / flash", "Radio", "Root-of-trust features", "Tooling", "Price", "Verdict"], [
    ["Seeed XIAO nRF52840", "Cortex-M4F, 256 KB / 1 MB", "802.15.4 + BLE on chip", "CryptoCell-310 TRNG; APPROTECT debug lock; MPU; no TrustZone", "Zephyr first-class; UF2 flashing; pqm4 applies to the core", "$11", "Recommended sensor"],
    ["nRF52840 USB dongle", "Cortex-M4F, 256 KB / 1 MB", "802.15.4 + BLE on chip", "As above", "Zephyr 802.15.4 serial bridge image available", "$10", "Gateway radio; spare sensor"],
    ["ESP32-C6-DevKitC-1", "RISC-V, 512 KB / 4–8 MB", "802.15.4 + Wi-Fi 6 + BLE", "Secure boot, flash encryption, eFuse counters, HMAC and signature peripherals; no TrustZone", "Zephyr supported; esp-hal Rust; no pqm4, use PQClean", "$8–12", "Minimum tier"],
    ["Raspberry Pi Pico 2", "Cortex-M33 + RISC-V, 520 KB / 4 MB", "None; add an 802.15.4 module", "TrustZone, secure boot, OTP, glitch detector", "Zephyr and embassy-rs; needs external radio ($10–15)", "$5", "TrustZone tier at lowest cost"],
    ["nRF5340 DK", "Cortex-M33 x2, 512 KB / 1 MB", "802.15.4 + BLE on chip", "TrustZone with TF-M; CryptoCell-312; APPROTECT", "Zephyr first-class; on-board J-Link; matches the RoT evidence pack", "$47", "TrustZone tier, full evidence"],
    ["NUCLEO-L4R5ZI", "Cortex-M4F, 640 KB / 2 MB", "None", "RDP level 2 lock; no TrustZone", "The pqm4 platform pinned in scripts/run-pqm4.sh", "$25", "Cycle, stack, flash evidence only"],
], [72, 70, 60, 94, 86, 38, CONTENT_W - 420], caption="Table 2. Candidate boards. Prices are indicative single-unit street prices, October 2026.")

story += section("04", "Three budget tiers")
story += [Paragraph(
    "Each tier buys a three-sensor cluster, a gateway and the radio bridge. The recommended tier also buys the pqm4 board, "
    "because the article's claim gates G18 (cycles, stack, flash) and G19 (energy) stay failed until that evidence exists, "
    "and a pilot that cannot close them is a demonstration rather than a measurement.", BODY)]
story += table(["Line item", "Minimum", "Recommended", "TrustZone"], [
    ["Sensor boards (3)", "3 x ESP32-C6-DevKitC: $30", "3 x XIAO nRF52840: $33", "1 x nRF5340 DK + 2 x XIAO nRF52840: $69"],
    ["Gateway computer", "Raspberry Pi Zero 2 W: $20", "Raspberry Pi Zero 2 W: $20", "Raspberry Pi Zero 2 W: $20"],
    ["Gateway radio bridge", "1 x ESP32-C6 as 802.15.4 coprocessor: $10", "nRF52840 USB dongle: $10", "nRF52840 USB dongle: $10"],
    ["Storage and power", "microSD, PSU, cables: $12", "microSD, PSU, cables: $12", "microSD, PSU, cables: $12"],
    ["Debug probe", "On-board USB-JTAG: $0", "CMSIS-DAP or J-Link EDU Mini: $20", "On the DK: $0"],
    ["pqm4 measurement board", "Not applicable (RISC-V)", "NUCLEO-L4R5ZI: $25", "NUCLEO-L4R5ZI: $25"],
    ["Rough energy sensor", "INA219 breakout: $3", "INA219 breakout: $3", "INA219 breakout: $3"],
    ["<b>Subtotal</b>", "<b>$75</b>", "<b>$123</b>", "<b>$139</b>"],
], [100, 123, 123, CONTENT_W - 346], caption="Table 3. Budget tiers for a three-sensor pilot, indicative US dollars, October 2026.", total_row=True)
story += [Paragraph(
    "Optional instruments are priced separately in Table 4 because they close claim gates rather than enable the pilot. The "
    "Power Profiler Kit II is the one worth buying first: it is the cheapest instrument that produces calibrated, "
    "idle-subtracted microjoules with a GPIO trigger, which is exactly what the hardware evidence pack asks for.", BODY)]
story += table(["Instrument", "Closes", "Price", "Note"], [
    ["Nordic Power Profiler Kit II (PPK2)", "G19, energy half", "$95", "Source-meter mode, 100 kHz sampling, digital trigger inputs"],
    ["INA219 breakout + GPIO trigger", "G19 approximately", "$3", "Coarse; useful for ranking, not for reported microjoules"],
    ["ChipWhisperer-Lite starter kit", "G19, TVLA half", "$370–480", "Defer; the article leaves this gate open and says so"],
    ["Logic analyser (8-channel, 24 MHz)", "Timing of fragments and retransmission", "$12", "Any cheap FX2-based unit works with sigrok"],
], [150, 100, 55, CONTENT_W - 305], caption="Table 4. Instruments, priced separately from the pilot.")

story += section("05", "Bill of materials for the recommended tier")
story += table(["Qty", "Part", "Purpose", "Unit", "Line"], [
    ["3", "Seeed XIAO nRF52840", "Sensor nodes", "$11", "$33"],
    ["1", "nRF52840 USB dongle", "Gateway 802.15.4 bridge (Zephyr serial-bridge image)", "$10", "$10"],
    ["1", "Raspberry Pi Zero 2 W", "Gateway running the Axum backend and console", "$20", "$20"],
    ["1", "microSD 32 GB, 5 V PSU, USB cables", "Storage and power for the gateway", "$12", "$12"],
    ["1", "CMSIS-DAP or J-Link EDU Mini probe", "SWD debugging of the XIAO boards", "$20", "$20"],
    ["1", "NUCLEO-L4R5ZI", "pqm4 cycle, stack and flash evidence", "$25", "$25"],
    ["1", "INA219 current-sensor breakout", "Coarse energy ranking with the TraceTrigger GPIO", "$3", "$3"],
    ["", "<b>Pilot subtotal</b>", "", "", "<b>$123</b>"],
    ["1", "Nordic Power Profiler Kit II", "Calibrated energy per join and per epoch", "$95", "$95"],
    ["", "<b>Pilot with calibrated energy</b>", "", "", "<b>$218</b>"],
], [28, 150, CONTENT_W - 300, 50, 72], caption="Table 5. Recommended-tier bill of materials. Indicative US dollars; confirm with a distributor before ordering.", align_right=(3, 4))
story += [Paragraph(
    "Two substitutions keep the design intact if stock or budget is tight. A second nRF52840 dongle can replace a XIAO as a "
    "sensor; it has the same chip and an on-board button for provisioning. A Raspberry Pi 4 or any Linux laptop can replace the "
    "Zero 2 W as the gateway, since the backend only needs a serial port to the radio bridge.", BODY)]

story += section("06", "Sensor memory and radio budget")
story += [Paragraph(
    "The numbers below are exact wire sizes from the reference implementation and the article; they are the reason the four "
    "code changes in Section 02 come before the purchase order.", BODY)]
story += table(["Object", "Today", "After certificate-by-reference", "Radio fragments (64 B)"], [
    ["M1 JoinRequest", "5,475 B", "about 870 B", "86 → 14"],
    ["M2 JoinResponse", "9,374 B", "about 4,130 B", "147 → 65"],
    ["M3 JoinConfirmation", "2,459 B", "2,459 B", "39 → 39"],
    ["M4 RosterAck", "43 B", "43 B", "1 → 1"],
    ["Join total", "17,351 B", "about 7,500 B", "272 → 118"],
    ["Protected reading, d = 4", "77 B", "77 B", "1"],
    ["Pairwise seeds at n = 32", "15,872 B stored", "0 B with PRF masks", "—"],
], [120, 90, 150, CONTENT_W - 360], caption="Table 6. Wire and storage costs that drive the sensor RAM budget. Sizes are measured; the certificate-by-reference figures are computed from them.")
story += [Paragraph(
    "On a 256 KB nRF52840 the budget is comfortable once the join fits: about 10 KB for reassembly, under 1 KB for the "
    "frame and replay state, tens of kilobytes of stack during ML-DSA-44 signing, and the Zephyr kernel and radio driver. On a "
    "64 KB part it is not, which is why the ESP32-C6 (512 KB) and the Pico 2 (520 KB) are the only cheaper boards listed. "
    "The radio budget follows from the fragment count: at 250 kbit/s a 272-fragment join occupies roughly a second of airtime, "
    "and the design amortises it over the 1,024-epoch rekey interval, so a join costs about 17 bytes per epoch against 77 bytes "
    "of data. Duty cycle at the normative profile, with ten dropouts and every recovery share sent, stays under two percent of "
    "a 300-second epoch.", BODY)]

story += section("07", "Work plan")
story += table(["Step", "Deliverable", "Evidence it produces"], [
    ["1. Host-side protocol changes", "Certificate-by-reference joins and PRF-derived masks in the backend crate, with tests; raised fragment budget in the core", "Updated host-verified gates in the article's ledger"],
    ["2. Zephyr adapter crate", "Implementations of the nine platform traits for nRF52840, with the C shim outside the protocol crate", "First over-the-air two-node transaction"],
    ["3. Lattice bindings", "pqm4 ML-KEM-512 and ML-DSA-44 behind the existing trait boundary; known-answer tests against the host", "Host–board KAT comparison required by the provenance record"],
    ["4. pqm4 evidence run", "scripts/run-pqm4.sh on NUCLEO-L4R5ZI with pinned commit and compiler recorded", "Closes gate G18: cycles, stack, flash"],
    ["5. Energy capture", "PPK2 or INA219 traces triggered by TraceTrigger, 100 trials, median and p95", "Closes the energy half of G19"],
    ["6. Cluster pilot", "Three sensors, dropouts injected, journal and slot recovery exercised by power cuts", "Radio delivery and recovery evidence; the benchmark's null fields filled from named hardware"],
], [120, 230, CONTENT_W - 350], caption="Table 7. Sequence of work. Steps 1 and 3 are pure software and can start before any board arrives.")

story += section("08", "Risks and what stays open")
story += bullets([
    "<b>Side-channel evidence remains open.</b> A TVLA baseline needs capture hardware costing several times the pilot. The "
    "article records this gate as failing; the pilot should too, rather than describing the nodes as tamper-resistant.",
    "<b>No TrustZone on the recommended tier.</b> The nRF52840 isolates keys with the MPU and APPROTECT only. A deployment "
    "that needs the Trusted Firmware-M key store should take the TrustZone tier from the start.",
    "<b>Unaudited lattice code.</b> The host uses RustCrypto crates their authors do not claim as audited; the board uses pqm4. "
    "Neither is FIPS-validated. The provenance record lists ACVP known-answer tests and an independent audit as prerequisites.",
    "<b>Prices and stock move.</b> Raspberry Pi boards in particular sell well above list price in some markets; budget a 30 "
    "percent contingency and order the measurement board first, since it gates the evidence.",
    "<b>Regulatory duty cycle.</b> The 2.4 GHz band allows one to five percent duty cycle in most jurisdictions; the recovery "
    "worst case fits, but a pilot that shortens epochs below 300 seconds must recompute it.",
])

story += section("09", "References")
story += bullets([
    "EPIC Research Support Services (2026). GarudaNet: post-quantum authenticated secure aggregation for wireless sensor networks with crash-consistent recovery and evidence-bounded verification. Research article, repository paper/.",
    "GarudaNet repository (commit 1ca507f): embedded/README.md, security/hardware-rot-evidence.md, security/operational-limits.md, security/scalability-analysis.md, security/crypto-provenance.toml, scripts/run-pqm4.sh.",
    "Kannwischer, M. J., Rijneveld, J., Schwabe, P., Stoffelen, K. (2019). pqm4: testing and benchmarking NIST PQC on ARM Cortex-M4. IACR ePrint 2019/844.",
    "NIST (2024). FIPS 203, Module-lattice-based key-encapsulation mechanism standard; FIPS 204, Module-lattice-based digital signature standard.",
    "NIST (2025). SP 800-232, Ascon-based lightweight cryptography standards for constrained devices.",
    "Moran, B., Tschofenig, H., Brown, D., Meriac, M. (2021). RFC 9019, A firmware update architecture for Internet of Things.",
    "Zephyr Project documentation: IEEE 802.15.4 subsystem, nRF52840 and nRF5340 board ports, Trusted Firmware-M integration.",
])
story += [Spacer(1, 14), Paragraph(
    "The pilot is cheap because the data plane is cheap. The join is not, and the four code changes exist so that the "
    "cheapest board can afford it. Buy the measurement board before the second sensor.", NOTE),
    Paragraph("EPIC Knowledge Society · EPIC Research Support Services · epicknowledgesociety.wordpress.com · epicknowledgesociety@gmail.com", SMALL),
    Paragraph("Engineering recommendation. Not a quotation and not a certification statement. No payment terms are stated.", SMALL)]

# ---------- build ----------
doc = BaseDocTemplate(OUT, pagesize=A4, leftMargin=LM, rightMargin=RM, topMargin=TOP_INNER, bottomMargin=BOTTOM,
                      title="GarudaNet hardware concept and budget recommendation — EPIC RSS",
                      author="EPIC Knowledge Society",
                      subject="Low-cost deployment concept and minimum-budget bill of materials for the GarudaNet post-quantum WSN.")
cover_frame = Frame(LM, BOTTOM, CONTENT_W, PAGE_H - 108 - BOTTOM, id="cover", leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
inner_frame = Frame(LM, BOTTOM, CONTENT_W, PAGE_H - 60 - BOTTOM, id="inner", leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
doc.addPageTemplates([PageTemplate(id="cover", frames=[cover_frame], onPage=cover_page),
                      PageTemplate(id="inner", frames=[inner_frame], onPage=inner_page)])
doc.build(story)
print("wrote", OUT)
