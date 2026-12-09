"""Draws docs/er_diagram.svg, the crow's foot ER diagram for sql/01_schema.sql.

Tables are placed by hand and every relationship runs in its own orthogonal
channel, so no two lines or end symbols share a point.

    uv run --with pillow python docs/er_diagram.py
    rsvg-convert -z 3 -b white docs/er_diagram.svg -o docs/er_diagram.png
"""
from pathlib import Path

FONT = "Inter, 'Liberation Sans', Arial, Helvetica, sans-serif"
NAVY, LINE, TEXT, MUTED, BORDER = '#1A365D', '#4A5568', '#1A202C', '#718096', '#A0AEC0'
HEAD, ROW, NOTE_H, PADX = 28, 22, 20, 8
FS, FS_HEAD, FS_LABEL, FS_NOTE = 12, 13, 11, 10.5

try:  # exact text widths when Pillow and Inter are installed, estimate otherwise
    from PIL import ImageFont
    _F = {b: ImageFont.truetype('/usr/share/fonts/inter/Inter.ttc', 100, index=14 if b else 0) for b in (0, 1)}
    def tw(s, size, bold=False): return _F[bool(bold)].getlength(s) * size / 100
except Exception:
    def tw(s, size, bold=False): return len(s) * size * (0.62 if bold else 0.58)

def esc(s): return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')

# table: [(column, type, key)]
T = {
 'users': [('id','INT','PK'),('email','VARCHAR(150)','UK'),('password_hash','VARCHAR(255)',''),
           ('first_name','VARCHAR(60)',''),('last_name','VARCHAR(60)',''),('role','ENUM',''),('bio','TEXT',''),
           ('current_title','VARCHAR(100)',''),('organization','VARCHAR(100)',''),('created_at','DATETIME','')],
 'notifications': [('id','INT','PK'),('user_id','INT','FK'),('title','VARCHAR(150)',''),
           ('message','TEXT',''),('is_read','BOOLEAN',''),('created_at','DATETIME','')],
 'skills': [('id','INT','PK'),('name','VARCHAR(80)','UK'),('category','VARCHAR(60)',''),('description','TEXT','')],
 'user_skills': [('id','INT','PK'),('user_id','INT','FK'),('skill_id','INT','FK'),
           ('proficiency','ENUM',''),('years_of_experience','INT (>= 0)','')],
 'mentorship_goals': [('id','INT','PK'),('mentee_id','INT','FK'),('title','VARCHAR(150)',''),
           ('description','TEXT',''),('target_completion_date','DATE',''),('status','ENUM',''),('created_at','DATETIME','')],
 'mentorship_applications': [('id','INT','PK'),('mentee_id','INT','FK'),('mentor_id','INT','FK'),
           ('goal_id','INT NULL','FK'),('message','TEXT',''),('status','ENUM',''),('created_at','DATETIME',''),
           ('decided_at','DATETIME NULL','')],
 'mentorship_relations': [('id','INT','PK'),('application_id','INT','FK, UK'),('mentee_id','INT','FK'),
           ('mentor_id','INT','FK'),('start_date','DATE',''),('end_date','DATE NULL',''),('status','ENUM',''),('notes','TEXT','')],
 'mentor_availability': [('id','INT','PK'),('mentor_id','INT','FK'),('day_of_week','TINYINT (0=Mon .. 6=Sun)',''),
           ('start_time','TIME',''),('end_time','TIME (> start_time)',''),('is_active','BOOLEAN','')],
 'meetings': [('id','INT','PK'),('relation_id','INT','FK'),('scheduled_start','DATETIME',''),
           ('scheduled_end','DATETIME (> start)',''),('meeting_link','VARCHAR(255)',''),('agenda','TEXT',''),
           ('status','ENUM',''),('cancellation_reason','VARCHAR(255)','')],
 'reviews_and_ratings': [('id','INT','PK'),('relation_id','INT','FK'),('reviewer_id','INT','FK'),
           ('reviewee_id','INT','FK'),('rating','TINYINT (1..5)',''),('review_text','TEXT',''),('created_at','DATETIME','')],
 'meeting_notes': [('id','INT','PK'),('meeting_id','INT','FK'),('author_id','INT','FK'),
           ('summary','TEXT',''),('action_items','TEXT',''),('created_at','DATETIME','')],
}
NOTE = {'user_skills': 'UNIQUE (user_id, skill_id)',
        'reviews_and_ratings': 'UNIQUE (relation_id, reviewer_id, reviewee_id)',
        'mentorship_relations': 'only ACCEPTED applications; max 5 ACTIVE per mentor'}

# ---- table sizes -----------------------------------------------------------
G = {}
for n, cols in T.items():
    c1 = max(tw(c, FS, k != '') for c, _, k in cols)
    c2 = max(tw(t, FS) for _, t, _ in cols)
    c3 = max([tw(k, FS) for *_, k in cols] + [0])
    w = max(PADX + c1 + 16 + c2 + 16 + c3 + PADX, tw(n, FS_HEAD, True) + 2 * PADX,
            tw(NOTE.get(n, ''), FS_NOTE) + 2 * PADX)
    G[n] = dict(w=round(w), c2=PADX + c1 + 16, c3=PADX + c1 + 16 + c2 + 16,
                h=HEAD + ROW * len(cols) + (NOTE_H if n in NOTE else 0))

def row_y(n, i): return G[n]['y'] + HEAD + ROW * i + ROW / 2
def col(n, name): return [c for c, *_ in T[n]].index(name)
def L(n): return G[n]['x']
def R(n): return G[n]['x'] + G[n]['w']
def B(n): return G[n]['y'] + G[n]['h']

# ---- layout (A = top of users) ---------------------------------------------
A, LANE, STUB = 200, 18, 36
GAP_0, GAP_1, GAP_2, GAP_3 = 120, 130, 2 * STUB + 2 * LANE, 2 * STUB + LANE
LEFT = ('notifications', 'user_skills', 'mentor_availability', 'skills')
MID3 = ('meetings', 'meeting_notes', 'reviews_and_ratings')

xl = 40 + 2 * STUB                                                 # left column, right-aligned
wl = max(G[n]['w'] for n in LEFT)
for n in LEFT: G[n]['x'] = xl + wl - G[n]['w']
G['users']['x'] = xl + wl + GAP_0
x1 = R('users') + GAP_1                                            # applications over goals
w1 = max(G['mentorship_applications']['w'], G['mentorship_goals']['w'])
G['mentorship_applications']['x'] = G['mentorship_goals']['x'] = x1
G['mentorship_relations']['x'] = x1 + w1 + GAP_2
x3 = R('mentorship_relations') + GAP_3                             # meetings, notes, reviews
w3 = max(G[n]['w'] for n in MID3)
for n in MID3: G[n]['x'] = x3

def align(child, crow, parent, prow):                              # put child's row crow level with parent's row prow
    G[child]['y'] = row_y(parent, prow) - (HEAD + ROW * crow + ROW / 2)

G['users']['y'] = A
G['mentorship_applications']['y'] = A                              # mentee_id/mentor_id level with users rows 1, 2
G['mentorship_goals']['y'] = B('mentorship_applications') + 50
align('mentorship_relations', 1, 'mentorship_applications', 0)     # application_id level with applications.id
align('meetings', 1, 'mentorship_relations', 0)                    # relation_id level with relations.id
G['meeting_notes']['y'] = B('meetings') + 40
G['reviews_and_ratings']['y'] = max(B('meeting_notes') + 40,
                                    B('mentorship_relations') + 40 - (HEAD + ROW + ROW / 2))
align('user_skills', 1, 'users', 4)                                # user_id level with users row 4
G['notifications']['y'] = G['user_skills']['y'] - 40 - G['notifications']['h']
G['mentor_availability']['y'] = B('user_skills') + 40
G['skills']['y'] = B('mentor_availability') + 40

# ---- relationships -----------------------------------------------------------
# ends: one = exactly one, zero_one = zero or one, zero_many = zero or many
# start: (table, side, row index, or x offset for a bottom start); end: (table, side, column)
# waypoints ('X', x) / ('Y', y) run between the start and the final turn into the child row
low = max(B(n) for n in T if n not in LEFT) + 40                    # bottom corridor
CORR = [low + LANE * k for k in range(5)]
uw = G['users']['w']
TRUNK = uw - 60                                                     # x offset of the shared trunk under users
lane_s = xl - STUB                                                  # left of every left-column table
lane_l = xl + wl + STUB + 4
lane_g1 = R('users') + 44
lane_g2 = x1 + w1 + STUB
lane_g3 = R('mentorship_relations') + STUB
lane_r = x3 + w3 + STUB

E = [
 # label, parent start, child end, parent end, child end, waypoints, label placement
 ('has', ('users', 'L', 4), ('user_skills', 'R', 'user_id'), 'one', 'zero_many', [], None),
 ('held by', ('skills', 'L', 0), ('user_skills', 'L', 'skill_id'), 'one', 'zero_many', [('X', lane_s)], 'end'),
 ('receives', ('users', 'L', 1), ('notifications', 'R', 'user_id'), 'one', 'zero_many', [('X', lane_l)], None),
 ('publishes (mentor)', ('users', 'L', 8), ('mentor_availability', 'R', 'mentor_id'), 'one', 'zero_many', [('X', lane_l)], None),
 ('submits (mentee)', ('users', 'R', 1), ('mentorship_applications', 'L', 'mentee_id'), 'one', 'zero_many', [], None),
 ('receives (mentor)', ('users', 'R', 2), ('mentorship_applications', 'L', 'mentor_id'), 'one', 'zero_many', [], 'below'),
 ('defines (mentee)', ('users', 'R', 9), ('mentorship_goals', 'L', 'mentee_id'), 'one', 'zero_many', [('X', lane_g1)], None),
 ('targets', ('mentorship_goals', 'R', 0), ('mentorship_applications', 'R', 'goal_id'), 'zero_one', 'zero_many', [('X', lane_g2)], 'end'),
 ('becomes (if ACCEPTED)', ('mentorship_applications', 'R', 0), ('mentorship_relations', 'L', 'application_id'), 'one', 'zero_one', [], None),
 ('mentee in', ('users', 'B', TRUNK), ('mentorship_relations', 'L', 'mentee_id'), 'one', 'zero_many',
     [('Y', CORR[0]), ('X', lane_g2 + LANE)], 'corr'),
 ('mentor in', ('users', 'B', TRUNK), ('mentorship_relations', 'L', 'mentor_id'), 'one', 'zero_many',
     [('Y', CORR[1]), ('X', lane_g2 + 2 * LANE)], 'corr'),
 ('schedules', ('mentorship_relations', 'R', 0), ('meetings', 'L', 'relation_id'), 'one', 'zero_many', [], None),
 ('evaluated by', ('mentorship_relations', 'B', G['mentorship_relations']['w'] - 40), ('reviews_and_ratings', 'L', 'relation_id'),
     'one', 'zero_many', [], 'end'),
 ('writes (reviewer)', ('users', 'B', TRUNK), ('reviews_and_ratings', 'L', 'reviewer_id'), 'one', 'zero_many',
     [('Y', CORR[2]), ('X', lane_g3)], 'corr'),
 ('receives (reviewee)', ('users', 'B', TRUNK), ('reviews_and_ratings', 'L', 'reviewee_id'), 'one', 'zero_many',
     [('Y', CORR[3]), ('X', lane_g3 + LANE)], 'corr'),
 ('documented by', ('meetings', 'R', 0), ('meeting_notes', 'R', 'meeting_id'), 'one', 'zero_many', [('X', lane_r)], 'vert'),
 ('writes (author)', ('users', 'B', TRUNK), ('meeting_notes', 'R', 'author_id'), 'one', 'zero_many',
     [('Y', CORR[4]), ('X', lane_r + LANE)], 'corr'),
]

def start_point(t, side, v):
    if side == 'L': return (L(t), row_y(t, v)), (-1, 0)
    if side == 'R': return (R(t), row_y(t, v)), (1, 0)
    if side == 'B': return (L(t) + v, B(t)), (0, 1)
    return (L(t) + v, G[t]['y']), (0, -1)

def route(e):
    _, (pt, ps, pv), (ct, cs, cc), _, _, way, _ = e
    p0, d0 = start_point(pt, ps, pv)
    pts = [p0]
    for k, v in way:
        x, y = pts[-1]
        pts.append((v, y) if k == 'X' else (x, v))
    ty, tx = row_y(ct, col(ct, cc)), (L(ct) if cs == 'L' else R(ct))
    x, y = pts[-1]
    if abs(y - ty) > 0.1:
        pts.append((x, ty))
    pts.append((tx, ty))
    return pts, d0, ((-1, 0) if cs == 'L' else (1, 0))

def marker(p, d, kind):
    """Crow's foot symbol at point p on a table border, d = unit vector pointing away from the table."""
    (px, py), (dx, dy) = p, d
    nx, ny = -dy, dx
    at = lambda a, b=0: (px + dx * a + nx * b, py + dy * a + ny * b)
    s = []
    seg = lambda a, b: s.append(f'<line x1="{a[0]:.1f}" y1="{a[1]:.1f}" x2="{b[0]:.1f}" y2="{b[1]:.1f}"/>')
    circ = lambda c: s.append(f'<circle cx="{c[0]:.1f}" cy="{c[1]:.1f}" r="4.5" fill="#fff"/>')
    if kind == 'one':
        seg(at(9, -7), at(9, 7)); seg(at(16, -7), at(16, 7))
    elif kind == 'zero_one':
        seg(at(9, -7), at(9, 7)); circ(at(22))
    elif kind == 'zero_many':
        seg(at(0, -8), at(15)); seg(at(0, 8), at(15)); circ(at(22))
    return ''.join(s)

svg_body, labels, drawn = [], [], set()
for k in range(4):                                                  # branch points on the users trunk
    svg_body.append(f'<circle cx="{L("users") + TRUNK:.1f}" cy="{CORR[k]:.1f}" r="3" fill="{LINE}" stroke="none"/>')
for e in E:
    label, start, end, pk, ck, way, lab = e
    pts, d0, d1 = route(e)
    path = 'M' + ' L'.join(f'{x:.1f},{y:.1f}' for x, y in pts)
    svg_body.append(f'<path d="{path}" fill="none"/>')
    if (pts[0], pk) not in drawn:
        svg_body.append(marker(pts[0], d0, pk))
        drawn.add((pts[0], pk))
    svg_body.append(marker(pts[-1], d1, ck))
    # label on the longest horizontal segment (corridor routes: their corridor run)
    hs = [(abs(b[0] - a[0]), a, b) for a, b in zip(pts, pts[1:]) if abs(a[1] - b[1]) < 0.1]
    if lab == 'corr':
        a, b = pts[1], pts[2]
        lx, ly, anchor = b[0] - 8, a[1] - 4, 'end'
    elif lab == 'vert':
        a, b = pts[1], pts[2]
        right = a[0] > pts[0][0]
        lx, ly, anchor = a[0] + (6 if right else -6), (a[1] + b[1]) / 2 + 4, 'start' if right else 'end'
    elif lab == 'end':
        a, b = pts[-2], pts[-1]
        left = b[0] < a[0]
        lx, ly, anchor = a[0] + (-6 if left else 6), a[1] - 5, 'end' if left else 'start'
    else:                                                           # middle of the free run between the end symbols
        _, a, b = max(hs)
        sgn = 1 if b[0] > a[0] else -1
        x0 = a[0] + sgn * (20 if a == pts[0] else 0)
        x1_ = b[0] - sgn * (30 if b == pts[-1] else 0)
        lx, ly, anchor = (x0 + x1_) / 2, a[1] + (14 if lab == 'below' else -5), 'middle'
    labels.append((lx, ly, anchor, label))

# ---- tables ------------------------------------------------------------------
tables = []
for n, cols in T.items():
    g = G[n]; x, y, w, h = g['x'], g['y'], g['w'], g['h']
    s = [f'<g transform="translate({x:.1f},{y:.1f})">',
         f'<rect width="{w}" height="{h}" fill="#fff" stroke="{BORDER}"/>',
         f'<rect width="{w}" height="{HEAD}" fill="{NAVY}"/>',
         f'<text x="{PADX}" y="{HEAD / 2 + 4.5}" font-size="{FS_HEAD}" font-weight="700" fill="#fff">{n}</text>']
    for i, (c, t, k) in enumerate(cols):
        cy = HEAD + ROW * i + ROW / 2 + 4
        if i: s.append(f'<line x1="0" y1="{HEAD + ROW * i}" x2="{w}" y2="{HEAD + ROW * i}" stroke="#EDF2F7"/>')
        name = esc(c)
        style = ' font-weight="700" text-decoration="underline"' if k == 'PK' else (' font-weight="700"' if 'FK' in k else '')
        s.append(f'<text x="{PADX}" y="{cy}" font-size="{FS}" fill="{TEXT}"{style}>{name}</text>')
        s.append(f'<text x="{g["c2"]:.1f}" y="{cy}" font-size="{FS}" fill="{MUTED}">{esc(t)}</text>')
        if k: s.append(f'<text x="{g["c3"]:.1f}" y="{cy}" font-size="{FS}" fill="{LINE}">{k}</text>')
    if n in NOTE:
        ny_ = HEAD + ROW * len(cols)
        s.append(f'<line x1="0" y1="{ny_}" x2="{w}" y2="{ny_}" stroke="#EDF2F7"/>')
        s.append(f'<text x="{PADX}" y="{ny_ + NOTE_H / 2 + 3.5}" font-size="{FS_NOTE}" font-style="italic" fill="{MUTED}">{esc(NOTE[n])}</text>')
    s.append('</g>')
    tables.append(''.join(s))

# ---- legend --------------------------------------------------------------------
lx0, ly0 = xl + wl - 340, B('skills') + 40
items = [('one', 'exactly one (mandatory)'), ('zero_one', 'zero or one (optional)'),
         ('zero_many', 'zero or many (optional)')]
lw, lh = 340, HEAD + 26 * (len(items) + 3) + 8
leg = [f'<g transform="translate({lx0},{ly0})">',
       f'<rect width="{lw}" height="{lh}" fill="#fff" stroke="{BORDER}"/>',
       f'<rect width="{lw}" height="{HEAD}" fill="{LINE}"/>',
       f'<text x="{PADX}" y="{HEAD / 2 + 4.5}" font-size="{FS_HEAD}" font-weight="700" fill="#fff">Notation (crow\'s foot)</text>']
for i, (k, txt) in enumerate(items):
    yy = HEAD + 16 + 26 * i
    leg.append(f'<g stroke="{LINE}" stroke-width="1.3"><line x1="14" y1="{yy}" x2="70" y2="{yy}"/>{marker((14, yy), (1, 0), k)}</g>')
    leg.append(f'<text x="86" y="{yy + 4}" font-size="{FS}" fill="{TEXT}">{txt}</text>')
yy = HEAD + 16 + 26 * len(items)
leg.append(f'<text x="14" y="{yy + 4}" font-size="{FS}" fill="{TEXT}"><tspan font-weight="700" text-decoration="underline">id</tspan>'
           f' / <tspan font-weight="700">bold</tspan><tspan x="86">primary key / foreign key</tspan></text>')
leg.append(f'<text x="14" y="{yy + 30}" font-size="{FS}" fill="{TEXT}">Lines<tspan x="86">end at the FK column on the many side</tspan></text>')
leg.append(f'<g stroke="{LINE}" stroke-width="1.3"><line x1="28" y1="{yy + 46}" x2="28" y2="{yy + 66}"/><line x1="28" y1="{yy + 56}" x2="70" y2="{yy + 56}"/></g>'
           f'<circle cx="28" cy="{yy + 56}" r="3" fill="{LINE}"/>')
leg.append(f'<text x="86" y="{yy + 60}" font-size="{FS}" fill="{TEXT}">branch point (lines share one end)</text>')
leg.append('</g>')

# ---- assemble ------------------------------------------------------------------
W = lane_r + 6 + tw('documented by', FS_LABEL) + 30
top = min(G[n]['y'] for n in T) - 40
H = max(CORR[-1], ly0 + lh) + 40
out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 {top:.0f} {W:.0f} {H - top:.0f}" width="{W:.0f}" height="{H - top:.0f}" font-family="{FONT}">',
       f'<rect x="0" y="{top:.0f}" width="{W:.0f}" height="{H - top:.0f}" fill="#fff"/>',
       f'<g stroke="{LINE}" stroke-width="1.3" fill="none" stroke-linejoin="round">', *svg_body, '</g>',
       *tables, *leg]
for lx, ly, anchor, text in labels:
    out.append(f'<text x="{lx:.1f}" y="{ly:.1f}" text-anchor="{anchor}" font-size="{FS_LABEL}" fill="{LINE}" '
               f'stroke="#fff" stroke-width="3" paint-order="stroke">{esc(text)}</text>')
out.append('</svg>')
Path(__file__).with_name('er_diagram.svg').write_text('\n'.join(out) + '\n')
print(f'wrote er_diagram.svg ({W:.0f} x {H - top:.0f})')
