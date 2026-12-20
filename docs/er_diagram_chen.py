#!/usr/bin/env python3
"""Generates the Conceptual ER Diagram (Chen/EER Notation) for the
Mentor-Mentee Matching Platform (BBF 302E Milestone 4).

Outputs:
  - docs/er_diagram_chen.svg
  - docs/er_diagram_chen.png (via rsvg-convert if available)

Notation follows ITU BLG 317E / BBF 302E (Ramakrishnan & Gehrke / Elmasri):
  - Rectangles: Strong Entity Sets (and EER Subtype Entities)
  - Inverted Triangle: ISA Specialization {disjoint, total}
  - Diamonds: Relationship Sets
  - Ellipses: Attributes (underlined = PK, dashed underline = Alternate Key / UK,
              nested ellipses = Composite Attribute)
  - Thin line: Many (0..N), partial participation
  - Bold line: Many (1..N), total participation (>= 1)
  - Thin arrow (-> diamond): At most 1 (0..1), partial participation
  - Bold arrow (-> diamond): Exactly 1 (1..1), total & unique participation
"""

import math
import subprocess
from pathlib import Path
from xml.sax.saxutils import escape

W, H = 3600, 2320

# Colors (clean academic palette matching docs/er_diagram.py)
BG = "#FFFFFF"
ENTITY_FILL = "#FDF2E9"
ENTITY_STROKE = "#1E293B"
SUBTYPE_FILL = "#EFF6FF"
SUBTYPE_STROKE = "#1E3A8A"
ISA_FILL = "#DBEAFE"
ISA_STROKE = "#1E3A8A"
DIAMOND_FILL = "#EDE9FE"
DIAMOND_STROKE = "#4C1D95"
ATTR_FILL = "#FEFCE8"
ATTR_PK_FILL = "#DCFCE7"
ATTR_UK_FILL = "#E0F2FE"
ATTR_COMP_FILL = "#FEF3C7"
ATTR_STROKE = "#334155"
LINE_ATTR = "#64748B"
LINE_REL = "#1E293B"


def rect_edge_point(cx, cy, rw, rh, tx, ty):
    """Intersection point of segment (cx,cy)->(tx,ty) with rectangle boundary."""
    dx, dy = tx - cx, ty - cy
    if dx == 0 and dy == 0:
        return cx, cy
    sx = (rw / 2.0) / abs(dx) if dx != 0 else float("inf")
    sy = (rh / 2.0) / abs(dy) if dy != 0 else float("inf")
    t = min(sx, sy)
    return cx + dx * t, cy + dy * t


def diamond_edge_point(cx, cy, dw, dh, tx, ty):
    """Intersection point of segment (cx,cy)->(tx,ty) with diamond boundary."""
    dx, dy = tx - cx, ty - cy
    if dx == 0 and dy == 0:
        return cx, cy
    rx, ry = dw / 2.0, dh / 2.0
    denom = abs(dx) / rx + abs(dy) / ry
    t = 1.0 / denom if denom > 0 else 0.0
    return cx + dx * t, cy + dy * t


def ellipse_edge_point(cx, cy, rx, ry, tx, ty):
    """Intersection point of segment (cx,cy)->(tx,ty) with ellipse boundary."""
    dx, dy = tx - cx, ty - cy
    if dx == 0 and dy == 0:
        return cx, cy
    denom = math.hypot(dx / rx, dy / ry)
    t = 1.0 / denom if denom > 0 else 0.0
    return cx + dx * t, cy + dy * t


def triangle_edge_point(cx, cy, tw, th, tx, ty):
    """Approximate boundary point on an inverted ISA triangle."""
    # Vertices: top-left (cx-tw/2, cy-th/2), top-right (cx+tw/2, cy-th/2), bottom (cx, cy+th/2)
    dx, dy = tx - cx, ty - cy
    if dy <= 0:
        # Intersects top edge or upper sides
        return rect_edge_point(cx, cy, tw * 0.82, th, tx, ty)
    return rect_edge_point(cx, cy, tw * 0.55, th, tx, ty)


def build_svg():
    # Entities: name -> (cx, cy, w, h, kind)
    entities = {
        "User":                  (980,  1120, 165, 74, "strong"),
        "Admin":                 (1050,  470, 145, 62, "subtype"),
        "Mentee":                (1480,  640, 155, 64, "subtype"),
        "Mentor":                (1480, 1000, 155, 64, "subtype"),
        "Notification":          (400,   360, 200, 70, "strong"),
        "Skill":                 (420,  1880, 150, 70, "strong"),
        "MentorshipGoal":        (2200,  310, 255, 70, "strong"),
        "MentorshipApplication": (2200,  820, 325, 72, "strong"),
        "MentorAvailability":    (2160, 1240, 270, 70, "strong"),
        "MentorshipRelation":    (3040,  820, 290, 72, "strong"),
        "ReviewAndRating":       (2200, 1640, 265, 70, "strong"),
        "Meeting":               (3040, 1640, 175, 70, "strong"),
        "MeetingNote":           (2200, 2040, 215, 70, "strong"),
    }

    # ISA triangle center
    isa_pos = (1140, 780, 124, 86)  # cx, cy, w, h

    # Relationships: name -> (cx, cy, w, h, label)
    rels = {
        "Receives":          (685,   710, 160,  86, "Receives"),
        "Possesses":         (710,  1540, 165,  88, "Possesses"),
        "Defines":           (1830,  465, 155,  84, "Defines"),
        "Targets":           (2200,  565, 155,  84, "Targets"),
        "Submits":           (1830,  725, 155,  84, "Submits"),
        "Receives_App":      (1830,  930, 195,  88, "Receives_App"),
        "Publishes":         (1810, 1140, 165,  84, "Publishes"),
        "Formalizes":        (2630,  820, 180,  88, "Formalizes"),
        "Conducts":          (3040, 1230, 170,  86, "Conducts"),
        "Evaluated_Through": (2660, 1240, 235,  96, "Evaluated_Through"),
        "Writes":            (1570, 1480, 150,  82, "Writes"),
        "Evaluated_As":      (1570, 1675, 195,  86, "Evaluated_As"),
        "Authors":           (1570, 1960, 155,  84, "Authors"),
        "Documents":         (2660, 1880, 175,  86, "Documents"),
    }

    # Attributes: list of (owner_type, owner_name, label, cx, cy, rx, ry, kind)
    # kind in {"pk", "uk", "comp", "normal"}
    attrs = [
        # User attributes (clean two-ring arc fan on the left, zero grazing!)
        ("entity", "User", "id",            745,  880, 52, 24, "pk"),
        ("entity", "User", "email",         630,  945, 68, 25, "uk"),
        ("entity", "User", "full_name",     610, 1030, 84, 26, "comp"),
        ("entity", "User", "password_hash", 515, 1118, 96, 25, "normal"),
        ("entity", "User", "role",          690, 1168, 58, 24, "normal"),
        ("entity", "User", "bio",           495, 1200, 56, 24, "normal"),
        ("entity", "User", "current_title", 640, 1255, 88, 25, "normal"),
        ("entity", "User", "organization",  520, 1320, 88, 25, "normal"),
        ("entity", "User", "created_at",    715, 1345, 78, 24, "normal"),

        # Notification attributes
        ("entity", "Notification", "id",         185, 225, 52, 24, "pk"),
        ("entity", "Notification", "title",      345, 195, 60, 24, "normal"),
        ("entity", "Notification", "message",    535, 210, 74, 24, "normal"),
        ("entity", "Notification", "is_read",    160, 360, 66, 24, "normal"),
        ("entity", "Notification", "created_at", 210, 490, 78, 24, "normal"),

        # Skill attributes
        ("entity", "Skill", "id",          195, 1780, 52, 24, "pk"),
        ("entity", "Skill", "name",        175, 1885, 64, 25, "uk"),
        ("entity", "Skill", "category",    230, 2005, 74, 24, "normal"),
        ("entity", "Skill", "description", 460, 2035, 84, 24, "normal"),

        # Possesses (M:N relationship attributes)
        ("rel", "Possesses", "proficiency",         480, 1495, 84, 25, "normal"),
        ("rel", "Possesses", "years_of_experience", 905, 1680, 122, 25, "normal"),

        # MentorshipGoal attributes (top-right fan)
        ("entity", "MentorshipGoal", "id",                     1940, 200, 52, 24, "pk"),
        ("entity", "MentorshipGoal", "title",                  2100, 175, 60, 24, "normal"),
        ("entity", "MentorshipGoal", "description",            2290, 175, 84, 24, "normal"),
        ("entity", "MentorshipGoal", "target_completion_date", 2525, 235, 138, 25, "normal"),
        ("entity", "MentorshipGoal", "status",                 2530, 320, 66, 24, "normal"),
        ("entity", "MentorshipGoal", "created_at",             2480, 405, 78, 24, "normal"),

        # MentorshipApplication attributes
        ("entity", "MentorshipApplication", "id",         1970, 680, 52, 24, "pk"),
        ("entity", "MentorshipApplication", "message",    2420, 665, 74, 24, "normal"),
        ("entity", "MentorshipApplication", "status",     2490, 735, 66, 24, "normal"),
        ("entity", "MentorshipApplication", "created_at", 2000, 965, 78, 24, "normal"),
        ("entity", "MentorshipApplication", "decided_at", 2420, 960, 78, 24, "normal"),

        # MentorAvailability attributes (clean right & bottom fan)
        ("entity", "MentorAvailability", "id",          1990, 1110, 52, 24, "pk"),
        ("entity", "MentorAvailability", "day_of_week", 2200, 1105, 88, 24, "normal"),
        ("entity", "MentorAvailability", "start_time",  2415, 1160, 76, 24, "normal"),
        ("entity", "MentorAvailability", "end_time",    2415, 1265, 72, 24, "normal"),
        ("entity", "MentorAvailability", "is_active",   2250, 1365, 70, 24, "normal"),

        # MentorshipRelation attributes (top & right fan)
        ("entity", "MentorshipRelation", "id",         2870, 660, 52, 24, "pk"),
        ("entity", "MentorshipRelation", "start_date", 3040, 640, 78, 24, "normal"),
        ("entity", "MentorshipRelation", "end_date",   3230, 660, 74, 24, "normal"),
        ("entity", "MentorshipRelation", "status",     3340, 775, 66, 24, "normal"),
        ("entity", "MentorshipRelation", "notes",      3335, 880, 64, 24, "normal"),

        # ReviewAndRating attributes (bottom fan, clear of MeetingNote)
        ("entity", "ReviewAndRating", "id",          1980, 1760, 52, 24, "pk"),
        ("entity", "ReviewAndRating", "rating",      2125, 1790, 64, 24, "normal"),
        ("entity", "ReviewAndRating", "review_text", 2300, 1790, 82, 24, "normal"),
        ("entity", "ReviewAndRating", "created_at",  2440, 1735, 78, 24, "normal"),

        # Meeting attributes (right & bottom fan — well clear of Documents!)
        ("entity", "Meeting", "id",                  3245, 1475, 52, 24, "pk"),
        ("entity", "Meeting", "scheduled_start",     3365, 1550, 102, 24, "normal"),
        ("entity", "Meeting", "scheduled_end",       3390, 1638, 98, 24, "normal"),
        ("entity", "Meeting", "meeting_link",        3375, 1728, 88, 24, "normal"),
        ("entity", "Meeting", "agenda",              3300, 1812, 68, 24, "normal"),
        ("entity", "Meeting", "status",              3155, 1858, 66, 24, "normal"),
        ("entity", "Meeting", "cancellation_reason", 2955, 1862, 122, 24, "normal"),

        # MeetingNote attributes (bottom fan)
        ("entity", "MeetingNote", "id",           1980, 2175, 52, 24, "pk"),
        ("entity", "MeetingNote", "summary",      2135, 2195, 74, 24, "normal"),
        ("entity", "MeetingNote", "action_items", 2315, 2195, 88, 24, "normal"),
        ("entity", "MeetingNote", "created_at",   2475, 2150, 78, 24, "normal"),
    ]

    # Composite sub-attributes attached to full_name (610, 1030)
    comp_parent = (610, 1030, 84, 26)
    comp_children = [
        ("first_name", 345,  985, 74, 24),
        ("last_name",  345, 1055, 72, 24),
    ]

    # Relationship edges:
    # (entity_name, rel_name, style, card_label, card_offset, role_label, role_offset)
    # style: "thin" | "bold" | "thin_arrow" | "bold_arrow"
    edges = [
        # User <-> Notification
        ("User",         "Receives", "thin",       "1", (-28, -16), "", None),
        ("Notification", "Receives", "bold_arrow", "N", (24, -18),  "", None),

        # User <-> Skill (M:N)
        ("User",  "Possesses", "thin", "M", (-28, -10), "", None),
        ("Skill", "Possesses", "thin", "N", (-28, -12), "", None),

        # Mentee <-> MentorshipGoal
        ("Mentee",         "Defines", "thin",       "1", (-18, -22), "", None),
        ("MentorshipGoal", "Defines", "bold_arrow", "N", (-18, -24), "", None),

        # MentorshipGoal <-> MentorshipApplication (optional 0..1)
        ("MentorshipGoal",        "Targets", "thin",       "1", (-24, 0), "", None),
        ("MentorshipApplication", "Targets", "thin_arrow", "N", (24, 4),  "(0..1 optional)", (-80, 6)),

        # Mentee <-> MentorshipApplication
        ("Mentee",                "Submits", "thin",       "1", (0, -24), "", None),
        ("MentorshipApplication", "Submits", "bold_arrow", "N", (0, -24), "", None),

        # Mentor <-> MentorshipApplication
        ("Mentor",                "Receives_App", "thin",       "1", (0, 24), "", None),
        ("MentorshipApplication", "Receives_App", "bold_arrow", "N", (0, 24), "", None),

        # Mentor <-> MentorAvailability
        ("Mentor",             "Publishes", "thin",       "1", (20, -18), "", None),
        ("MentorAvailability", "Publishes", "bold_arrow", "N", (-22, 18), "", None),

        # MentorshipApplication <-> MentorshipRelation (FIXED 1:1 — thin_arrow on App, bold_arrow on Relation!)
        ("MentorshipApplication", "Formalizes", "thin_arrow", "1", (0, -26), "(0..1)", (0, 26)),
        ("MentorshipRelation",    "Formalizes", "bold_arrow", "1", (0, -26), "(1..1)", (0, 26)),

        # MentorshipRelation <-> Meeting
        ("MentorshipRelation", "Conducts", "thin",       "1", (24, 0), "", None),
        ("Meeting",            "Conducts", "bold_arrow", "N", (24, 0), "", None),

        # MentorshipRelation <-> ReviewAndRating
        ("MentorshipRelation", "Evaluated_Through", "thin",       "1", (-22, -16), "", None),
        ("ReviewAndRating",    "Evaluated_Through", "bold_arrow", "N", (-22, -16), "", None),

        # User <-> ReviewAndRating (reviewer & reviewee)
        ("User",            "Writes",       "thin",       "1", (26, -16), "(reviewer)", (0, -22)),
        ("ReviewAndRating", "Writes",       "bold_arrow", "N", (0, -24),  "", None),
        ("User",            "Evaluated_As", "thin",       "1", (26, -12), "(reviewee)", (-8, 24)),
        ("ReviewAndRating", "Evaluated_As", "bold_arrow", "N", (0, 24),   "", None),

        # User <-> MeetingNote (author)
        ("User",        "Authors", "thin",       "1", (24, -10), "(author)", (-46, 16)),
        ("MeetingNote", "Authors", "bold_arrow", "N", (0, -24),  "", None),

        # Meeting <-> MeetingNote
        ("Meeting",     "Documents", "thin",       "1", (-22, -18), "", None),
        ("MeetingNote", "Documents", "bold_arrow", "N", (-22, -18), "", None),
    ]

    out = []
    out.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">')
    out.append("""  <defs>
    <style>
      .title { font-family: "DejaVu Sans", Arial, sans-serif; font-size: 36px; font-weight: 700; fill: #0F172A; }
      .subtitle { font-family: "DejaVu Sans", Arial, sans-serif; font-size: 18px; font-weight: 400; fill: #475569; }
      .entity-text { font-family: "DejaVu Sans", Arial, sans-serif; font-size: 20px; font-weight: 700; fill: #0F172A; text-anchor: middle; dominant-baseline: central; }
      .subtype-text { font-family: "DejaVu Sans", Arial, sans-serif; font-size: 19px; font-weight: 700; fill: #1E3A8A; text-anchor: middle; dominant-baseline: central; }
      .isa-text { font-family: "DejaVu Sans", Arial, sans-serif; font-size: 18px; font-weight: 700; fill: #1E3A8A; text-anchor: middle; dominant-baseline: central; }
      .isa-note { font-family: "DejaVu Sans", Arial, sans-serif; font-size: 14px; font-style: italic; font-weight: 600; fill: #1E40AF; text-anchor: middle; dominant-baseline: central; }
      .diamond-text { font-family: "DejaVu Sans", Arial, sans-serif; font-size: 16px; font-weight: 700; fill: #1E1B4B; text-anchor: middle; dominant-baseline: central; }
      .attr-text { font-family: "DejaVu Sans", Arial, sans-serif; font-size: 15px; font-weight: 500; fill: #1E293B; text-anchor: middle; dominant-baseline: central; }
      .attr-pk { font-family: "DejaVu Sans", Arial, sans-serif; font-size: 15px; font-weight: 700; fill: #14532D; text-anchor: middle; dominant-baseline: central; text-decoration: underline; }
      .attr-uk { font-family: "DejaVu Sans", Arial, sans-serif; font-size: 15px; font-weight: 700; fill: #0C4A6E; text-anchor: middle; dominant-baseline: central; }
      .attr-comp { font-family: "DejaVu Sans", Arial, sans-serif; font-size: 15px; font-weight: 700; fill: #78350F; text-anchor: middle; dominant-baseline: central; }
      .card-label { font-family: "DejaVu Sans", Arial, sans-serif; font-size: 18px; font-weight: 700; fill: #1D4ED8; text-anchor: middle; dominant-baseline: central; }
      .role-label { font-family: "DejaVu Sans", Arial, sans-serif; font-size: 14px; font-style: italic; font-weight: 600; fill: #475569; text-anchor: middle; dominant-baseline: central; }
      .legend-title { font-family: "DejaVu Sans", Arial, sans-serif; font-size: 17px; font-weight: 700; fill: #0F172A; }
      .legend-text { font-family: "DejaVu Sans", Arial, sans-serif; font-size: 14px; font-weight: 500; fill: #334155; }
    </style>
    <marker id="arrow-thin" viewBox="0 0 12 12" refX="11" refY="6" markerWidth="11" markerHeight="11" orient="auto">
      <path d="M 1 1.5 L 11 6 L 1 10.5 z" fill="#1E293B"/>
    </marker>
    <marker id="arrow-bold" viewBox="0 0 12 12" refX="11" refY="6" markerWidth="7.5" markerHeight="7.5" orient="auto">
      <path d="M 0 1 L 11 6 L 0 11 z" fill="#1E293B"/>
    </marker>
  </defs>""")

    out.append(f'  <rect x="0" y="0" width="{W}" height="{H}" fill="{BG}"/>')
    out.append('  <text x="64" y="64" class="title">Mentor–Mentee Matching Platform — Conceptual ER Diagram (Chen / EER Notation)</text>')
    out.append('  <text x="64" y="98" class="subtitle">BBF 302E Database Systems · Team Black Swan · Final Implemented Schema (EER ISA Specialization, Composite Attributes, Key Attributes, Participation &amp; Cardinalities)</text>')
    out.append(f'  <line x1="64" y1="118" x2="{W - 64}" y2="118" stroke="#CBD5E1" stroke-width="1.8"/>')

    # 1. Attribute connector lines
    out.append("  <!-- Attribute connectors -->")
    for owner_type, owner_name, _label, ax, ay, arx, ary, _kind in attrs:
        if owner_type == "entity":
            ox, oy, ow, oh, _ = entities[owner_name]
            x1, y1 = rect_edge_point(ox, oy, ow, oh, ax, ay)
        else:
            ox, oy, ow, oh, _ = rels[owner_name]
            x1, y1 = diamond_edge_point(ox, oy, ow, oh, ax, ay)
        x2, y2 = ellipse_edge_point(ax, ay, arx, ary, ox, oy)
        out.append(f'  <line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{LINE_ATTR}" stroke-width="1.6"/>')

    # Composite attribute connectors (full_name -> first_name, last_name)
    px, py, prx, pry = comp_parent
    for _lbl, cx, cy, crx, cry in comp_children:
        x1, y1 = ellipse_edge_point(px, py, prx, pry, cx, cy)
        x2, y2 = ellipse_edge_point(cx, cy, crx, cry, px, py)
        out.append(f'  <line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{LINE_ATTR}" stroke-width="1.6"/>')

    # 2. ISA specialization connectors
    out.append("  <!-- EER ISA specialization connectors -->")
    ix, iy, iw, ih = isa_pos
    ux, uy, uw, uh, _ = entities["User"]
    # Total specialization: bold double-style line from User to ISA bottom vertex
    sx, sy = rect_edge_point(ux, uy, uw, uh, ix, iy + ih / 2.0)
    # Draw double parallel line (classic Elmasri total specialization)
    vx, vy = (ix - sx), (iy + ih / 2.0 - sy)
    vlen = math.hypot(vx, vy) or 1.0
    nx, ny = -vy / vlen * 3.5, vx / vlen * 3.5
    out.append(f'  <line x1="{sx + nx:.1f}" y1="{sy + ny:.1f}" x2="{ix + nx:.1f}" y2="{iy + ih / 2.0 + ny:.1f}" stroke="{ISA_STROKE}" stroke-width="2.4"/>')
    out.append(f'  <line x1="{sx - nx:.1f}" y1="{sy - ny:.1f}" x2="{ix - nx:.1f}" y2="{iy + ih / 2.0 - ny:.1f}" stroke="{ISA_STROKE}" stroke-width="2.4"/>')

    # ISA -> subtypes (Admin, Mentee, Mentor) anchored cleanly on triangle sides
    isa_anchors = {
        "Admin":  (ix - iw * 0.12, iy - ih / 2.0),
        "Mentee": (ix + iw * 0.34, iy - ih * 0.16),
        "Mentor": (ix + iw * 0.18, iy + ih * 0.14),
    }
    for sub in ("Admin", "Mentee", "Mentor"):
        tx, ty, tw, th, _ = entities[sub]
        x1, y1 = isa_anchors[sub]
        x2, y2 = rect_edge_point(tx, ty, tw, th, x1, y1)
        out.append(f'  <line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{ISA_STROKE}" stroke-width="2.4"/>')

    # 3. Relationship lines + cardinality & role labels
    out.append("  <!-- Relationship lines -->")
    for ename, rname, style, card, card_off, role_lbl, role_off in edges:
        ex, ey, ew, eh, _ = entities[ename]
        rx, ry, rw, rh, _ = rels[rname]
        x1, y1 = rect_edge_point(ex, ey, ew, eh, rx, ry)
        x2, y2 = diamond_edge_point(rx, ry, rw, rh, ex, ey)
        if style == "thin":
            out.append(f'  <line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{LINE_REL}" stroke-width="2.3"/>')
        elif style == "bold":
            out.append(f'  <line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{LINE_REL}" stroke-width="5.5"/>')
        elif style == "thin_arrow":
            out.append(f'  <line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{LINE_REL}" stroke-width="2.5" marker-end="url(#arrow-thin)"/>')
        elif style == "bold_arrow":
            out.append(f'  <line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{LINE_REL}" stroke-width="5.5" marker-end="url(#arrow-bold)"/>')

        # Cardinality label positioned near the entity end (24% along segment)
        cx_lbl = x1 + (x2 - x1) * 0.24 + card_off[0]
        cy_lbl = y1 + (y2 - y1) * 0.24 + card_off[1]
        out.append(f'  <rect x="{cx_lbl - 13:.1f}" y="{cy_lbl - 12:.1f}" width="26" height="24" rx="5" fill="#FFFFFF" fill-opacity="0.92"/>')
        out.append(f'  <text x="{cx_lbl:.1f}" y="{cy_lbl:.1f}" class="card-label">{escape(card)}</text>')

        if role_lbl:
            mx = (x1 + x2) * 0.5 + role_off[0]
            my = (y1 + y2) * 0.5 + role_off[1]
            bw = max(len(role_lbl) * 8.4 + 14, 56)
            out.append(f'  <rect x="{mx - bw / 2:.1f}" y="{my - 11:.1f}" width="{bw:.1f}" height="22" rx="4" fill="#FFFFFF" fill-opacity="0.93"/>')
            out.append(f'  <text x="{mx:.1f}" y="{my:.1f}" class="role-label">{escape(role_lbl)}</text>')

    # 4. Draw Entities
    out.append("  <!-- Entity rectangles -->")
    for ename, (cx, cy, w, h, kind) in entities.items():
        fill = SUBTYPE_FILL if kind == "subtype" else ENTITY_FILL
        stroke = SUBTYPE_STROKE if kind == "subtype" else ENTITY_STROKE
        cls = "subtype-text" if kind == "subtype" else "entity-text"
        out.append(f'  <rect x="{cx - w / 2:.1f}" y="{cy - h / 2:.1f}" width="{w}" height="{h}" rx="4" fill="{fill}" stroke="{stroke}" stroke-width="2.6"/>')
        out.append(f'  <text x="{cx:.1f}" y="{cy:.1f}" class="{cls}">{escape(ename)}</text>')

    # 5. Draw ISA Triangle
    out.append("  <!-- EER ISA Triangle -->")
    p_tl = f"{ix - iw / 2:.1f},{iy - ih / 2:.1f}"
    p_tr = f"{ix + iw / 2:.1f},{iy - ih / 2:.1f}"
    p_bt = f"{ix:.1f},{iy + ih / 2:.1f}"
    out.append(f'  <polygon points="{p_tl} {p_tr} {p_bt}" fill="{ISA_FILL}" stroke="{ISA_STROKE}" stroke-width="2.6"/>')
    out.append(f'  <text x="{ix:.1f}" y="{iy - 10:.1f}" class="isa-text">ISA</text>')
    out.append(f'  <rect x="{ix - 238:.1f}" y="{iy - 16:.1f}" width="170" height="40" rx="5" fill="#FFFFFF" fill-opacity="0.94"/>')
    out.append(f'  <text x="{ix - 153:.1f}" y="{iy - 3:.1f}" class="isa-note">{{disjoint, total}}</text>')
    out.append(f'  <text x="{ix - 153:.1f}" y="{iy + 15:.1f}" class="isa-note">discriminator: role</text>')

    # 6. Draw Relationship Diamonds
    out.append("  <!-- Relationship diamonds -->")
    for rname, (cx, cy, w, h, label) in rels.items():
        pts = f"{cx:.1f},{cy - h / 2:.1f} {cx + w / 2:.1f},{cy:.1f} {cx:.1f},{cy + h / 2:.1f} {cx - w / 2:.1f},{cy:.1f}"
        out.append(f'  <polygon points="{pts}" fill="{DIAMOND_FILL}" stroke="{DIAMOND_STROKE}" stroke-width="2.2"/>')
        out.append(f'  <text x="{cx:.1f}" y="{cy:.1f}" class="diamond-text">{escape(label)}</text>')

    # 7. Draw Attribute Ellipses
    out.append("  <!-- Attribute ellipses -->")
    for _ot, _on, label, ax, ay, arx, ary, kind in attrs:
        if kind == "pk":
            fill, cls = ATTR_PK_FILL, "attr-pk"
        elif kind == "uk":
            fill, cls = ATTR_UK_FILL, "attr-uk"
        elif kind == "comp":
            fill, cls = ATTR_COMP_FILL, "attr-comp"
        else:
            fill, cls = ATTR_FILL, "attr-text"
        out.append(f'  <ellipse cx="{ax:.1f}" cy="{ay:.1f}" rx="{arx}" ry="{ary}" fill="{fill}" stroke="{ATTR_STROKE}" stroke-width="1.6"/>')
        out.append(f'  <text x="{ax:.1f}" y="{ay:.1f}" class="{cls}">{escape(label)}</text>')
        if kind == "uk":
            # Dashed underline to mark alternate unique key
            tw = len(label) * 7.8
            out.append(f'  <line x1="{ax - tw / 2:.1f}" y1="{ay + 10:.1f}" x2="{ax + tw / 2:.1f}" y2="{ay + 10:.1f}" stroke="#0C4A6E" stroke-width="1.6" stroke-dasharray="4,3"/>')

    # Composite sub-attributes (first_name, last_name)
    for label, cx, cy, crx, cry in comp_children:
        out.append(f'  <ellipse cx="{cx:.1f}" cy="{cy:.1f}" rx="{crx}" ry="{cry}" fill="{ATTR_FILL}" stroke="{ATTR_STROKE}" stroke-width="1.6"/>')
        out.append(f'  <text x="{cx:.1f}" y="{cy:.1f}" class="attr-text">{escape(label)}</text>')

    # 8. Legend Box (bottom-right, generous spacing, zero overlap with MeetingNote / Meeting)
    lx, ly, lw, lh = 2640, 1940, 895, 330
    out.append("  <!-- Notation Legend -->")
    out.append(f'  <rect x="{lx}" y="{ly}" width="{lw}" height="{lh}" rx="10" fill="#F8FAFC" stroke="#94A3B8" stroke-width="2.0"/>')
    out.append(f'  <text x="{lx + 24}" y="{ly + 34}" class="legend-title">Chen / EER Notation Legend (ITU BBF 302E Standard)</text>')
    out.append(f'  <line x1="{lx + 20}" y1="{ly + 48}" x2="{lx + lw - 20}" y2="{ly + 48}" stroke="#CBD5E1" stroke-width="1.5"/>')

    # Left column of legend
    c1 = lx + 30
    # Strong Entity
    out.append(f'  <rect x="{c1}" y="{ly + 68}" width="92" height="32" rx="3" fill="{ENTITY_FILL}" stroke="{ENTITY_STROKE}" stroke-width="2"/>')
    out.append(f'  <text x="{c1 + 46}" y="{ly + 84}" class="legend-text" text-anchor="middle" dominant-baseline="central" font-weight="700">Entity</text>')
    out.append(f'  <text x="{c1 + 110}" y="{ly + 88}" class="legend-text">Strong Entity Set</text>')
    # Subtype + ISA
    out.append(f'  <polygon points="{c1 + 16},{ly + 116} {c1 + 76},{ly + 116} {c1 + 46},{ly + 150}" fill="{ISA_FILL}" stroke="{ISA_STROKE}" stroke-width="2"/>')
    out.append(f'  <text x="{c1 + 46}" y="{ly + 129}" class="legend-text" text-anchor="middle" dominant-baseline="central" font-weight="700" font-size="12">ISA</text>')
    out.append(f'  <text x="{c1 + 110}" y="{ly + 138}" class="legend-text">EER Specialization (disjoint, total)</text>')
    # Diamond
    out.append(f'  <polygon points="{c1 + 46},{ly + 162} {c1 + 92},{ly + 184} {c1 + 46},{ly + 206} {c1},{ly + 184}" fill="{DIAMOND_FILL}" stroke="{DIAMOND_STROKE}" stroke-width="2"/>')
    out.append(f'  <text x="{c1 + 46}" y="{ly + 184}" class="legend-text" text-anchor="middle" dominant-baseline="central" font-weight="700" font-size="12">Rel.</text>')
    out.append(f'  <text x="{c1 + 110}" y="{ly + 189}" class="legend-text">Relationship Set (1:1, 1:N, M:N)</text>')
    # PK & UK
    out.append(f'  <ellipse cx="{c1 + 46}" cy="{ly + 234}" rx="44" ry="17" fill="{ATTR_PK_FILL}" stroke="{ATTR_STROKE}" stroke-width="1.5"/>')
    out.append(f'  <text x="{c1 + 46}" y="{ly + 234}" class="attr-pk" font-size="13">id</text>')
    out.append(f'  <text x="{c1 + 110}" y="{ly + 239}" class="legend-text">Primary Key (solid underline)</text>')
    out.append(f'  <ellipse cx="{c1 + 46}" cy="{ly + 282}" rx="44" ry="17" fill="{ATTR_UK_FILL}" stroke="{ATTR_STROKE}" stroke-width="1.5"/>')
    out.append(f'  <text x="{c1 + 46}" y="{ly + 282}" class="attr-uk" font-size="13">email</text>')
    out.append(f'  <line x1="{c1 + 26}" y1="{ly + 291}" x2="{c1 + 66}" y2="{ly + 291}" stroke="#0C4A6E" stroke-width="1.5" stroke-dasharray="4,3"/>')
    out.append(f'  <text x="{c1 + 110}" y="{ly + 287}" class="legend-text">Alternate Unique Key (dashed)</text>')

    # Right column of legend
    c2 = lx + 470
    # Composite attribute
    out.append(f'  <ellipse cx="{c2 + 44}" cy="{ly + 84}" rx="44" ry="17" fill="{ATTR_COMP_FILL}" stroke="{ATTR_STROKE}" stroke-width="1.5"/>')
    out.append(f'  <text x="{c2 + 44}" y="{ly + 84}" class="attr-comp" font-size="12">full_name</text>')
    out.append(f'  <text x="{c2 + 104}" y="{ly + 88}" class="legend-text">Composite Attribute</text>')
    # Thin line
    out.append(f'  <line x1="{c2}" y1="{ly + 134}" x2="{c2 + 86}" y2="{ly + 134}" stroke="{LINE_REL}" stroke-width="2.3"/>')
    out.append(f'  <text x="{c2 + 104}" y="{ly + 139}" class="legend-text">Thin line: Many (0..N), partial</text>')
    # Double line (total ISA)
    out.append(f'  <line x1="{c2}" y1="{ly + 180}" x2="{c2 + 86}" y2="{ly + 180}" stroke="{ISA_STROKE}" stroke-width="2.2"/>')
    out.append(f'  <line x1="{c2}" y1="{ly + 187}" x2="{c2 + 86}" y2="{ly + 187}" stroke="{ISA_STROKE}" stroke-width="2.2"/>')
    out.append(f'  <text x="{c2 + 104}" y="{ly + 189}" class="legend-text">Double line: Total ISA covering</text>')
    # Thin arrow
    out.append(f'  <line x1="{c2}" y1="{ly + 234}" x2="{c2 + 82}" y2="{ly + 234}" stroke="{LINE_REL}" stroke-width="2.5" marker-end="url(#arrow-thin)"/>')
    out.append(f'  <text x="{c2 + 104}" y="{ly + 239}" class="legend-text">Thin arrow → rel: At most 1 (0..1)</text>')
    # Bold arrow
    out.append(f'  <line x1="{c2}" y1="{ly + 282}" x2="{c2 + 82}" y2="{ly + 282}" stroke="{LINE_REL}" stroke-width="5.5" marker-end="url(#arrow-bold)"/>')
    out.append(f'  <text x="{c2 + 104}" y="{ly + 287}" class="legend-text">Bold arrow → rel: Exactly 1 (1..1)</text>')

    out.append("</svg>")
    return "\n".join(out)


def main():
    docs = Path(__file__).resolve().parent
    svg_path = docs / "er_diagram_chen.svg"
    png_path = docs / "er_diagram_chen.png"
    svg_path.write_text(build_svg(), encoding="utf-8")
    print(f"Wrote {svg_path}")
    subprocess.run(
        ["rsvg-convert", "-w", "3600", "-o", str(png_path), str(svg_path)],
        check=True,
    )
    print(f"Rendered {png_path}")


if __name__ == "__main__":
    main()
