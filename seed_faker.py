"""
Large-scale synthetic data generator (BBF 302E - Tier 2 data population).

Run it after the schema and the curated baseline seed:
    mysql -u root -p < sql/01_schema.sql
    mysql -u root -p < sql/02_seed_data.sql
    python seed_faker.py

It adds ~300 users and consistent activity across all 11 tables, using raw
parameterized SQL through app.db (no ORM). Every generated row respects the
schema constraints and the application's business rules:
  * a mentorship exists only for an ACCEPTED application (1:1, application_id UNIQUE)
  * a mentor has at most 5 ACTIVE mentees (same limit as the routes and CQ-02)
  * a mentee never has two PENDING/ACCEPTED applications to the same mentor
  * meetings fall inside the mentor's weekly availability windows, never overlap
    for one mentor, and lie inside the mentorship's start/end dates
  * past meetings are COMPLETED / CANCELLED / NO_SHOW, future ones SCHEDULED
  * reviews are written only by the two parties of a mentorship, once per direction
  * timestamps are ordered: user created < goal created < application created
    <= decided_at <= relation start <= meetings <= notes / reviews
The baseline demo accounts (ids 1-10) are left untouched so tests and the demo
script keep working. Everything runs in a single transaction: if any insert
fails the whole run is rolled back.
"""

import random
from datetime import date, datetime, time, timedelta

from faker import Faker

from app import create_app
from app.auth_util import hash_password
from app.db import execute_query, fetch_all, fetch_one, get_db

SEED = 42
fake = Faker(['en_US', 'tr_TR'])
Faker.seed(SEED)
rng = random.Random(SEED)

TODAY = date.today()
NOW = datetime.combine(TODAY, time(9, 0))
MENTOR_CAPACITY = 5
MEETING_MINUTES = 60
BOOKING_WEEKS_AHEAD = 6

N_ADMINS = 14       # + 1 baseline admin  ->  ~5%
N_MENTORS = 74      # + 4 baseline mentors -> ~25%
N_MENTEES = 210     # + 5 baseline mentees -> ~70%
N_RELATIONS = 200   # accepted applications -> mentorships
N_REJECTED = 85
N_WITHDRAWN = 50
N_PENDING = 70

# Skills added on top of the 12 baseline skills, grouped into 8 categories
# (the 7 baseline categories + Security).
EXTRA_SKILLS = {
    'Programming': ['Java Spring Boot', 'C++ Systems Programming', 'Rust & WebAssembly',
                    'Node.js & Express', 'TypeScript Development', 'React & Next.js',
                    'Mobile Development with Flutter'],
    'Databases': ['MySQL Performance Tuning', 'PostgreSQL Query Optimization',
                  'Database Indexing & Normalization', 'Redis Caching Strategies',
                  'MongoDB Document Modeling', 'Data Warehousing & Star Schema',
                  'Elasticsearch & Search Engines'],
    'System Architecture': ['Microservice Design Patterns', 'Event-Driven Architecture & Kafka',
                            'API Design & REST Best Practices', 'GraphQL API Design',
                            'Scalability & Load Balancing', 'Domain-Driven Design'],
    'AI & Data': ['Deep Learning & Computer Vision', 'Natural Language Processing & LLMs',
                  'MLOps & Model Deployment', 'Statistical Modeling & R',
                  'Time Series Forecasting', 'Big Data with Apache Spark',
                  'Reinforcement Learning'],
    'DevOps & Cloud': ['Terraform Infrastructure as Code', 'Linux System Administration',
                       'Monitoring with Prometheus & Grafana', 'Service Mesh & Istio',
                       'Serverless Architecture', 'Site Reliability Engineering'],
    'Career & Leadership': ['System Design Interview Practice', 'Career Transitions into Tech',
                            'Open-Source Contribution Guidance', 'Engineering Management & 1-on-1s',
                            'Academic Research & Thesis Writing', 'Public Speaking for Engineers',
                            'Salary Negotiation & Offers'],
    'Product & Agile': ['Agile & Scrum Methodologies', 'Startup MVP & Tech Roadmapping',
                        'Technical Writing & Documentation', 'UX Fundamentals for Developers',
                        'Product Analytics & A/B Testing'],
    'Security': ['Web Application Security (OWASP)', 'Cloud Security & IAM',
                 'Cryptography Fundamentals', 'Penetration Testing Basics',
                 'Secure Code Review'],
}

GOALS_BY_CATEGORY = {
    'Programming': ['Ship a production-ready REST API', 'Contribute a feature to a large codebase',
                    'Write idiomatic, well-tested code in a new language'],
    'Databases': ['Master relational normalization (3NF & BCNF)', 'Optimize slow SQL queries with indexes',
                  'Design the database for a capstone project'],
    'System Architecture': ['Design a scalable microservice architecture', 'Understand distributed consensus and transactions'],
    'AI & Data': ['Build an end-to-end machine learning pipeline', 'Publish a reproducible data analysis portfolio',
                  'Fine-tune and deploy a language model'],
    'DevOps & Cloud': ['Deploy a containerized app to Kubernetes', 'Automate CI/CD for a team project'],
    'Career & Leadership': ['Land a first software engineering internship', 'Pass a system design interview round',
                            'Prepare a strong graduate school application'],
    'Product & Agile': ['Lead a sprint as a student team lead', 'Turn a side project into an MVP'],
    'Security': ['Harden a web app against the OWASP Top 10', 'Prepare for an entry-level security certification'],
}

AGENDAS = ['Review progress on the current goal', 'Code review of the latest pull request',
           'Mock technical interview', 'Discuss project architecture and trade-offs',
           'Plan milestones for the next two weeks', 'Debugging session on a blocking issue',
           'Resume and portfolio feedback', 'Deep dive into a topic from the reading list']
NOTE_SUMMARIES = ['Went through the work done since the last session and agreed on next steps.',
                  'Reviewed the submitted code and discussed readability and test coverage.',
                  'Ran a 45-minute mock interview followed by detailed feedback.',
                  'Compared two design options and chose the simpler one for now.',
                  'Broke the goal into smaller milestones with target dates.',
                  'Worked through the blocking bug together and identified the root cause.']
ACTION_ITEMS = ['1. Finish the open tasks from this week.\n2. Share the repository link before the next session.',
                '1. Add unit tests for the edge cases discussed.\n2. Read the recommended chapter.',
                '1. Solve two practice problems per day.\n2. Update the CV with the new project.',
                '1. Draft the design document.\n2. Prepare questions for the next meeting.']
CANCEL_REASONS = ['Mentor had a scheduling conflict', 'Mentee had an exam the same day',
                  'Rescheduled due to travel', 'Illness']
APP_MESSAGES = ['I would really value your guidance on {skill}. My goal is to {goal}.',
                'Your experience with {skill} matches what I am working on. I hope you can help me {goal}.',
                'I am a student looking for a mentor in {skill}. I want to {goal} this semester.']
POSITIVE_REVIEWS = ['Very helpful sessions with clear, actionable feedback.',
                    'Always prepared and patient. I learned a lot.',
                    'Great mentor, explained hard topics in a simple way.',
                    'Excellent mentee, motivated and consistent.',
                    'Came prepared to every meeting and followed up on action items.']
MIXED_REVIEWS = ['Useful advice, but meetings were sometimes rescheduled.',
                 'Good sessions overall; would have liked more structure.',
                 'Progress was slower than planned, but communication was good.']
NEGATIVE_REVIEWS = ['Several meetings were missed and the goal was not reached.',
                    'Expectations did not match; we ended the mentorship early.']

MENTOR_TITLES = ['Staff Software Engineer', 'Senior Backend Engineer', 'Lead Data Scientist',
                 'Engineering Manager', 'Principal DevOps Engineer', 'Senior Data Engineer',
                 'Security Engineer', 'Product Manager', 'Assistant Professor', 'Machine Learning Engineer']
COMPANIES = ['Trendyol', 'Getir', 'Baykar', 'Aselsan', 'TUBITAK', 'Hepsiburada', 'Insider',
             'Peak Games', 'Turkcell', 'Garanti BBVA', 'Microsoft', 'Google', 'Amazon', 'Siemens']
UNIVERSITIES = ['Istanbul Technical University', 'Bogazici University', 'METU',
                'Yildiz Technical University', 'Bilkent University', 'Koc University']
MENTEE_TITLES = ['Sophomore CE Student', 'Junior CE Student', 'Senior CE Student',
                 'Graduate Researcher', 'Junior Developer', 'Career Changer']

_ASCII = str.maketrans('çğıöşüÇĞİÖŞÜâîû', 'cgiosuCGIOSUaiu')


def _email_part(s):
    return ''.join(ch for ch in s.translate(_ASCII).lower() if ch.isalnum())


def _rand_dt(start, end):
    """Random datetime between two datetimes, during daytime hours."""
    span = max(int((end - start).total_seconds()), 1)
    dt = start + timedelta(seconds=rng.randint(0, span))
    return dt.replace(hour=rng.randint(9, 21), minute=rng.choice([0, 15, 30, 45]), second=0)


def _insert(sql, params):
    """Raw parameterized INSERT inside the open transaction; returns the new id."""
    new_id, _ = execute_query(sql, params, commit=False)
    return new_id


def seed_skills():
    for category, names in EXTRA_SKILLS.items():
        for name in names:
            _insert("INSERT INTO skills (name, category, description) VALUES (%s, %s, %s)",
                    (name, category, f"Mentoring and hands-on guidance in {name}."))
    return fetch_all("SELECT id, name, category FROM skills")


def seed_users(pwd_hash):
    team = [('Gaffar', 'Dulkadir'), ('Denils', 'Mahmuti'), ('Ravan', 'Seyfullayev'),
            ('Abdullokhon', 'Valikhonov'), ('Raimbek', 'Erik')]
    people = [('ADMIN', f, l, 'Platform Administrator', 'Team Black Swan') for f, l in team]
    people += [('ADMIN', fake.first_name(), fake.last_name(), 'Community Moderator', 'MentorMatch')
               for _ in range(N_ADMINS - len(team))]
    people += [('MENTOR', fake.first_name(), fake.last_name(), rng.choice(MENTOR_TITLES), rng.choice(COMPANIES))
               for _ in range(N_MENTORS)]
    people += [('MENTEE', fake.first_name(), fake.last_name(), rng.choice(MENTEE_TITLES), rng.choice(UNIVERSITIES))
               for _ in range(N_MENTEES)]

    users = []
    for i, (role, first, last, title, org) in enumerate(people):
        domain = 'mentormatch.app' if role == 'ADMIN' else ('itu.edu.tr' if role == 'MENTEE' else 'mentors.mentormatch.app')
        email = f"{_email_part(first)}.{_email_part(last)}{i}@{domain}"
        created = _rand_dt(NOW - timedelta(days=330), NOW - timedelta(days=200))
        if role == 'MENTOR':
            bio = f"{title} at {org} with {rng.randint(5, 18)} years of experience. Enjoys helping students grow."
        elif role == 'MENTEE':
            bio = f"{title} at {org}, looking for guidance to grow technically and plan a career in tech."
        else:
            bio = 'Moderates the platform and supports users.'
        uid = _insert(
            """INSERT INTO users (email, password_hash, first_name, last_name, role, bio,
                                  current_title, organization, created_at)
               VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)""",
            (email, pwd_hash, first, last, role, bio, title, org, created))
        users.append({'id': uid, 'role': role, 'name': f"{first} {last}", 'created': created})
    return users


def seed_user_skills(mentors, mentees, skills):
    by_cat = {}
    for s in skills:
        by_cat.setdefault(s['category'], []).append(s)
    user_skills = {}
    for m in mentors:
        # Mentors specialise: most skills from one or two categories.
        cats = rng.sample(sorted(by_cat), 2)
        pool = by_cat[cats[0]] + by_cat[cats[1]]
        chosen = rng.sample(pool, min(len(pool), rng.randint(5, 8)))
        user_skills[m['id']] = chosen
        for s in chosen:
            _insert("INSERT INTO user_skills (user_id, skill_id, proficiency, years_of_experience) VALUES (%s, %s, %s, %s)",
                    (m['id'], s['id'], rng.choice(['ADVANCED', 'EXPERT', 'EXPERT']), rng.randint(4, 15)))
    for m in mentees:
        cat = rng.choice(sorted(by_cat))
        chosen = rng.sample(by_cat[cat], min(len(by_cat[cat]), rng.randint(2, 4)))
        other = rng.choice([s for s in skills if s not in chosen])
        chosen.append(other)
        user_skills[m['id']] = chosen
        for s in chosen:
            _insert("INSERT INTO user_skills (user_id, skill_id, proficiency, years_of_experience) VALUES (%s, %s, %s, %s)",
                    (m['id'], s['id'], rng.choice(['BEGINNER', 'BEGINNER', 'INTERMEDIATE']), rng.randint(0, 2)))
    return user_skills


def seed_availability(mentors):
    windows = {}
    for m in mentors:
        days = sorted(rng.sample(range(7), rng.randint(2, 3)))
        windows[m['id']] = []
        for d in days:
            start_h = rng.choice([9, 10, 13, 14, 17, 18, 19]) if d < 5 else rng.choice([10, 11, 14])
            length = rng.choice([2, 2, 3])
            _insert("INSERT INTO mentor_availability (mentor_id, day_of_week, start_time, end_time, is_active) VALUES (%s, %s, %s, %s, TRUE)",
                    (m['id'], d, time(start_h), time(start_h + length)))
            windows[m['id']].append((d, start_h, start_h + length))
        if rng.random() < 0.15:  # a retired window, kept for history
            d = next(x for x in range(7) if x not in days)
            _insert("INSERT INTO mentor_availability (mentor_id, day_of_week, start_time, end_time, is_active) VALUES (%s, %s, %s, %s, FALSE)",
                    (m['id'], d, time(8), time(9)))
    return windows


def seed_goals(mentees, user_skills):
    goals = {}
    for m in mentees:
        goals[m['id']] = []
        cats = sorted({s['category'] for s in user_skills[m['id']]})
        for title in rng.sample([g for c in cats for g in GOALS_BY_CATEGORY[c]], k=min(2, rng.randint(1, 2))):
            created = _rand_dt(m['created'] + timedelta(days=1), m['created'] + timedelta(days=20))
            target = created.date() + timedelta(days=rng.randint(90, 240))
            gid = _insert(
                """INSERT INTO mentorship_goals (mentee_id, title, description, target_completion_date, status, created_at)
                   VALUES (%s, %s, %s, %s, 'ACTIVE', %s)""",
                (m['id'], title, f"Personal milestone: {title.lower()}.", target, created))
            goals[m['id']].append({'id': gid, 'title': title, 'created': created})
    return goals


def notify(user_id, title, message, created):
    _insert("INSERT INTO notifications (user_id, title, message, is_read, created_at) VALUES (%s, %s, %s, %s, %s)",
            (user_id, title, message, created < NOW - timedelta(days=3) or rng.random() < 0.4, created))


def seed_applications_and_relations(mentors, mentees, user_skills, goals, users_by_id):
    mentor_skill_ids = {m['id']: {s['id'] for s in user_skills[m['id']]} for m in mentors}
    active_count = {m['id']: 0 for m in mentors}
    used_pairs = set()

    def pick_mentor(mentee):
        wanted = {s['id'] for s in user_skills[mentee['id']]}
        matching = [m for m in mentors if wanted & mentor_skill_ids[m['id']]
                    and (mentee['id'], m['id']) not in used_pairs]
        pool = matching or [m for m in mentors if (mentee['id'], m['id']) not in used_pairs]
        return rng.choice(pool)

    def create_app(mentee, mentor, status, created, decided):
        used_pairs.add((mentee['id'], mentor['id']))
        goal = rng.choice(goals[mentee['id']]) if goals[mentee['id']] and rng.random() < 0.85 else None
        common = [s for s in user_skills[mentee['id']] if s['id'] in mentor_skill_ids[mentor['id']]]
        skill = (common or user_skills[mentee['id']])[0]['name']
        msg = rng.choice(APP_MESSAGES).format(skill=skill, goal=(goal['title'] if goal else 'grow as an engineer').lower())
        aid = _insert(
            """INSERT INTO mentorship_applications (mentee_id, mentor_id, goal_id, message, status, created_at, decided_at)
               VALUES (%s, %s, %s, %s, %s, %s, %s)""",
            (mentee['id'], mentor['id'], goal['id'] if goal else None, msg, status, created, decided))
        notify(mentor['id'], 'New Mentorship Application',
               f"{users_by_id[mentee['id']]['name']} sent you a mentorship application.", created)
        if status in ('ACCEPTED', 'REJECTED'):
            notify(mentee['id'], 'Application Update',
                   f"{users_by_id[mentor['id']]['name']} {status.lower()} your mentorship application.", decided)
        elif status == 'WITHDRAWN':
            notify(mentor['id'], 'Application Withdrawn',
                   f"{users_by_id[mentee['id']]['name']} withdrew their application.", decided)
        return aid, goal

    relations = []
    # Relation status mix; ACTIVE is capped by mentor capacity.
    statuses = (['COMPLETED'] * 85 + ['ACTIVE'] * 80 + ['PAUSED'] * 15 + ['TERMINATED'] * 20)[:N_RELATIONS]
    rng.shuffle(statuses)
    for status in statuses:
        mentee = rng.choice(mentees)
        mentor = pick_mentor(mentee)
        if status == 'ACTIVE' and active_count[mentor['id']] >= MENTOR_CAPACITY:
            candidates = [m for m in mentors if active_count[m['id']] < MENTOR_CAPACITY
                          and (mentee['id'], m['id']) not in used_pairs]
            mentor = rng.choice(candidates)
        if status == 'COMPLETED':
            start = TODAY - timedelta(days=rng.randint(100, 190))
            end = start + timedelta(days=rng.randint(45, 90))
        elif status == 'TERMINATED':
            start = TODAY - timedelta(days=rng.randint(60, 180))
            end = start + timedelta(days=rng.randint(14, 40))
        else:
            start = TODAY - timedelta(days=rng.randint(10, 90))
            end = start + timedelta(days=rng.randint(100, 150))  # planned end date
        decided = datetime.combine(start, time(rng.randint(9, 18), rng.choice([0, 30])))
        created = decided - timedelta(days=rng.randint(1, 6), hours=rng.randint(0, 8))
        created = max(created, mentee['created'] + timedelta(days=2))
        if goals[mentee['id']]:
            created = max(created, max(g['created'] for g in goals[mentee['id']]) + timedelta(hours=1))
        if created >= decided:
            decided = created + timedelta(hours=rng.randint(2, 48))
            start = decided.date()
        aid, goal = create_app(mentee, mentor, 'ACCEPTED', created, decided)
        rid = _insert(
            """INSERT INTO mentorship_relations (application_id, mentee_id, mentor_id, start_date, end_date, status, notes)
               VALUES (%s, %s, %s, %s, %s, %s, %s)""",
            (aid, mentee['id'], mentor['id'], start, end, status,
             f"Focus: {goal['title']}." if goal else 'General career and technical mentoring.'))
        if status == 'ACTIVE':
            active_count[mentor['id']] += 1
        relations.append({'id': rid, 'mentee': mentee['id'], 'mentor': mentor['id'],
                          'start': start, 'end': end, 'status': status, 'goal': goal})

    def free_pair():
        while True:
            mentee = rng.choice(mentees)
            if len([1 for (me, _) in used_pairs if me == mentee['id']]) < len(mentors):
                return mentee, pick_mentor(mentee)

    for status, n in (('REJECTED', N_REJECTED), ('WITHDRAWN', N_WITHDRAWN), ('PENDING', N_PENDING)):
        for _ in range(n):
            mentee, mentor = free_pair()
            low = max(mentee['created'] + timedelta(days=3), NOW - timedelta(days=200))
            if status == 'PENDING':
                created = _rand_dt(NOW - timedelta(days=12), NOW - timedelta(days=1))
                decided = None
            else:
                created = _rand_dt(low, NOW - timedelta(days=5))
                decided = created + timedelta(hours=rng.randint(3, 96))
            create_app(mentee, mentor, status, created, decided)
    return relations


def seed_meetings_notes_reviews(relations, windows, users_by_id):
    booked = set()   # (mentor_id, start datetime) - one meeting per mentor per slot
    counts = {'meetings': 0, 'notes': 0, 'reviews': 0}
    mentor_quality = {}

    for rel in relations:
        mentor, mentee = rel['mentor'], rel['mentee']
        last_day = min(rel['end'], TODAY + timedelta(weeks=BOOKING_WEEKS_AHEAD))
        if rel['status'] in ('COMPLETED', 'TERMINATED'):
            last_day = min(rel['end'], TODAY - timedelta(days=1))
        # Candidate one-hour slots inside the mentor's availability windows.
        slots = []
        day = rel['start'] + timedelta(days=1)
        while day <= last_day:
            for (dow, h0, h1) in windows[mentor]:
                if day.weekday() == dow:
                    for h in range(h0, h1):
                        slots.append(datetime.combine(day, time(h)))
            day += timedelta(days=1)
        slots = [s for s in slots if (mentor, s) not in booked]
        past = [s for s in slots if s < NOW]
        future = [s for s in slots if s >= NOW]

        n_past = {'COMPLETED': rng.randint(3, 6), 'TERMINATED': rng.randint(1, 3),
                  'ACTIVE': rng.randint(1, 4), 'PAUSED': rng.randint(1, 3)}[rel['status']]
        n_future = rng.randint(1, 2) if rel['status'] == 'ACTIVE' else 0
        chosen = sorted(rng.sample(past, min(n_past, len(past)))) + \
            sorted(rng.sample(future, min(n_future, len(future))))

        completed_meetings = []
        for start in chosen:
            booked.add((mentor, start))
            if start >= NOW:
                status, reason = 'SCHEDULED', None
            else:
                r = rng.random()
                if rel['status'] == 'TERMINATED' and r < 0.3:
                    status, reason = 'NO_SHOW', None
                elif r < 0.80:
                    status, reason = 'COMPLETED', None
                elif r < 0.93:
                    status, reason = 'CANCELLED', rng.choice(CANCEL_REASONS)
                else:
                    status, reason = 'NO_SHOW', None
            mid = _insert(
                """INSERT INTO meetings (relation_id, scheduled_start, scheduled_end, meeting_link, agenda, status, cancellation_reason)
                   VALUES (%s, %s, %s, %s, %s, %s, %s)""",
                (rel['id'], start, start + timedelta(minutes=MEETING_MINUTES),
                 f"https://meet.jit.si/mentormatch-{rel['id']}", rng.choice(AGENDAS), status, reason))
            counts['meetings'] += 1
            if status == 'SCHEDULED':
                booked_at = max(start - timedelta(days=rng.randint(2, 10)), datetime.combine(rel['start'], time(12)))
                notify(mentor, 'Meeting Scheduled',
                       f"{users_by_id[mentee]['name']} booked a meeting on {start:%b %d at %H:%M}.", booked_at)
            if status == 'COMPLETED':
                completed_meetings.append(start)
                if rng.random() < 0.85:
                    _insert(
                        "INSERT INTO meeting_notes (meeting_id, author_id, summary, action_items, created_at) VALUES (%s, %s, %s, %s, %s)",
                        (mid, mentor if rng.random() < 0.75 else mentee, rng.choice(NOTE_SUMMARIES),
                         rng.choice(ACTION_ITEMS), start + timedelta(minutes=MEETING_MINUTES + rng.randint(5, 180))))
                    counts['notes'] += 1

        # Reviews: only the two parties of the mentorship, at most once per direction.
        q = mentor_quality.setdefault(mentor, rng.uniform(3.3, 4.9))
        if rel['status'] == 'COMPLETED':
            directions = [(mentee, mentor, 0.97), (mentor, mentee, 0.92)]
        elif rel['status'] == 'TERMINATED':
            directions = [(mentee, mentor, 0.8), (mentor, mentee, 0.6)]
            q -= 1.5
        elif completed_meetings:  # mid-mentorship feedback
            directions = [(mentee, mentor, 0.85), (mentor, mentee, 0.7)]
        else:
            directions = []
        anchor = max(completed_meetings) if completed_meetings else datetime.combine(rel['start'], time(12))
        if rel['status'] in ('COMPLETED', 'TERMINATED'):
            anchor = max(anchor, datetime.combine(rel['end'], time(10)))
        for reviewer, reviewee, p in directions:
            if rng.random() >= p:
                continue
            rating = max(1, min(5, round(rng.gauss(q, 0.7))))
            text = rng.choice(POSITIVE_REVIEWS if rating >= 4 else MIXED_REVIEWS if rating == 3 else NEGATIVE_REVIEWS)
            created = min(anchor + timedelta(days=rng.randint(0, 5), hours=rng.randint(1, 8)), NOW - timedelta(hours=1))
            _insert(
                """INSERT INTO reviews_and_ratings (relation_id, reviewer_id, reviewee_id, rating, review_text, created_at)
                   VALUES (%s, %s, %s, %s, %s, %s)""",
                (rel['id'], reviewer, reviewee, rating, text, created))
            notify(reviewee, 'New Review Received',
                   f"{users_by_id[reviewer]['name']} left you a {rating}-star review.", created)
            counts['reviews'] += 1
    return counts


def mark_goal_outcomes(relations):
    """Goals behind completed mentorships are mostly ACHIEVED; some others were abandoned."""
    for rel in relations:
        if rel['goal'] and rel['status'] == 'COMPLETED' and rng.random() < 0.75:
            execute_query("UPDATE mentorship_goals SET status = 'ACHIEVED' WHERE id = %s", (rel['goal']['id'],), commit=False)
        elif rel['goal'] and rel['status'] == 'TERMINATED' and rng.random() < 0.5:
            execute_query("UPDATE mentorship_goals SET status = 'ABANDONED' WHERE id = %s", (rel['goal']['id'],), commit=False)


def main():
    app = create_app()
    with app.app_context():
        if fetch_one("SELECT COUNT(*) AS n FROM users")['n'] > 10:
            raise SystemExit("Database already contains generated data. Reload sql/01_schema.sql "
                             "and sql/02_seed_data.sql first, then run this script once.")
        conn = get_db()
        try:
            pwd_hash = hash_password('password123')
            skills = seed_skills()
            users = seed_users(pwd_hash)
            users_by_id = {u['id']: u for u in users}
            for r in fetch_all("SELECT id, CONCAT(first_name, ' ', last_name) AS name FROM users WHERE id <= 10"):
                users_by_id.setdefault(r['id'], {'id': r['id'], 'name': r['name']})
            mentors = [u for u in users if u['role'] == 'MENTOR']
            mentees = [u for u in users if u['role'] == 'MENTEE']
            user_skills = seed_user_skills(mentors, mentees, skills)
            windows = seed_availability(mentors)
            goals = seed_goals(mentees, user_skills)
            relations = seed_applications_and_relations(mentors, mentees, user_skills, goals, users_by_id)
            seed_meetings_notes_reviews(relations, windows, users_by_id)
            mark_goal_outcomes(relations)
            conn.commit()
        except Exception:
            conn.rollback()
            raise

        print("Row counts after seeding:")
        for t in ('users', 'skills', 'user_skills', 'mentorship_goals', 'mentorship_applications',
                  'mentorship_relations', 'mentor_availability', 'meetings', 'meeting_notes',
                  'reviews_and_ratings', 'notifications'):
            print(f"  {t:<26}{fetch_one(f'SELECT COUNT(*) AS n FROM {t}')['n']:>6}")


if __name__ == '__main__':
    main()
