"""Update the supplied 29-page case study with app evidence; emit exactly 30 pages.

Install reportlab, pymupdf, pillow, and pypdf, then run:
python scripts/build_case_study.py --source /path/to/EstateHub_Case_Study_DSU.pdf
"""

from pathlib import Path
from io import BytesIO
import argparse
import re
import textwrap
from xml.sax.saxutils import escape

import pymupdf as fitz
from PIL import Image as PILImage
from reportlab.pdfgen import canvas
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, Table, TableStyle, Flowable
from reportlab.lib.utils import ImageReader

ROOT = Path(__file__).resolve().parents[1]
TMP = ROOT / 'tmp/pdfs'
SHOTS = ROOT / 'output/playwright'
OUT = ROOT / 'output/pdf/EstateHub_Case_Study_30_Pages.pdf'
FONT_DIR = Path('/System/Library/Fonts/Supplemental')
for name, filename in [('Body', 'Times New Roman.ttf'), ('Bold', 'Times New Roman Bold.ttf'), ('Mono', 'Courier New.ttf')]:
    pdfmetrics.registerFont(TTFont(name, str(FONT_DIR / filename)))
pdfmetrics.registerFontFamily('Body', normal='Body', bold='Bold', italic='Body', boldItalic='Bold')

W, H = 595.304, 841.890
X, CW = 72, W - 144
BODY = ParagraphStyle('body', fontName='Body', fontSize=11.3, leading=16.3, alignment=TA_JUSTIFY, spaceAfter=0)
SMALL = ParagraphStyle('small', parent=BODY, fontSize=9.7, leading=13.7)
CAPTION = ParagraphStyle('caption', parent=BODY, fontSize=9.2, leading=12, alignment=TA_CENTER)
H2 = ParagraphStyle('h2', fontName='Bold', fontSize=14, leading=18)
H3 = ParagraphStyle('h3', fontName='Bold', fontSize=12, leading=16)
CHAPTER = ParagraphStyle('chapter', fontName='Bold', fontSize=16, leading=21, alignment=TA_CENTER)
CELL = ParagraphStyle('cell', parent=BODY, fontSize=9.4, leading=12.5, alignment=0)
CODE = ParagraphStyle('code', fontName='Mono', fontSize=7.8, leading=10.2)


class CodePanel(Flowable):
    """Preserve literal source lines, shrinking only an unusually long line."""
    def __init__(self, content):
        super().__init__()
        self.lines = textwrap.dedent(content).strip().splitlines()
        self.width = CW
        self.height = len(self.lines) * 10.2 + 20

    def wrap(self, *_):
        return self.width, self.height

    def draw(self):
        c = self.canv
        c.setFillColor(colors.HexColor('#f2f4f5'))
        c.setStrokeColor(colors.HexColor('#cbd0d4'))
        c.setLineWidth(.5)
        c.rect(0, 0, self.width, self.height, stroke=1, fill=1)
        c.setFillColor(colors.HexColor('#20272b'))
        for i, line in enumerate(self.lines):
            measured = pdfmetrics.stringWidth(line, 'Mono', 7.8)
            size = min(7.8, 7.8 * (CW - 22) / max(1, measured))
            assert size >= 6.8, 'Code line needs a wider print layout'
            c.setFont('Mono', size)
            c.drawString(11, self.height - 17 - i * 10.2, line)


class Sheet:
    def __init__(self, path):
        self.c = canvas.Canvas(str(path), pagesize=(W, H))
        self.count = 0

    def begin(self, number, title=None, chapter=False):
        if self.count:
            self.c.showPage()
        self.count += 1
        self.c.setStrokeColor(colors.HexColor('#242424'))
        self.c.setLineWidth(1.3)
        self.c.rect(10, 10, W - 20, H - 20)
        self.c.setFont('Body', 10.5)
        self.c.drawRightString(W - 72, 39, str(number))
        self.y = H - 65
        if title:
            self.flow(Paragraph(escape(title), CHAPTER if chapter else H2), 16)

    def flow(self, item, gap=10):
        _, height = item.wrap(CW, self.y - 65)
        if self.y - height < 65:
            raise ValueError(f'Page {self.count}: content exceeds lower margin ({self.y-height:.1f})')
        item.drawOn(self.c, X, self.y - height)
        self.y -= height + gap

    def p(self, text, small=False, gap=10):
        self.flow(Paragraph(text, SMALL if small else BODY), gap)

    def h(self, text, sub=False, gap=10):
        self.flow(Paragraph(escape(text), H3 if sub else H2), gap)

    def table(self, rows, widths, gap=15):
        content = [[Paragraph(escape(str(v)), CELL) for v in row] for row in rows]
        table = Table(content, colWidths=widths, hAlign='LEFT')
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#e8ebee')),
            ('GRID', (0, 0), (-1, -1), .45, colors.HexColor('#7f858a')),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('LEFTPADDING', (0, 0), (-1, -1), 7),
            ('RIGHTPADDING', (0, 0), (-1, -1), 7),
            ('TOPPADDING', (0, 0), (-1, -1), 6),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ]))
        self.flow(table, gap)

    def figure(self, filename, caption, crop=None, max_height=250):
        im = PILImage.open(SHOTS / filename).convert('RGB')
        if crop:
            im = im.crop(crop)
        width, height = im.size
        scale = min(CW / width, max_height / height)
        dw, dh = width * scale, height * scale
        if self.y - dh < 85:
            raise ValueError('Figure does not fit')
        self.c.drawImage(ImageReader(im), X + (CW - dw) / 2, self.y - dh, dw, dh)
        self.c.setStrokeColor(colors.HexColor('#cbd0ca'))
        self.c.setLineWidth(.4)
        self.c.rect(X + (CW - dw) / 2, self.y - dh, dw, dh)
        self.y -= dh + 7
        self.flow(Paragraph(caption, CAPTION), 14)

    def overview_pair(self):
        specs = [('home-desktop.png', 319, 0), ('home-mobile.png', 113, 338)]
        dhs = []
        for filename, dw, dx in specs:
            im = PILImage.open(SHOTS / filename).convert('RGB')
            dh = dw * im.height / im.width
            dhs.append(dh)
            self.c.drawImage(ImageReader(im), X + dx, self.y - dh, dw, dh)
            self.c.setLineWidth(.4)
            self.c.setStrokeColor(colors.HexColor('#cbd0ca'))
            self.c.rect(X + dx, self.y - dh, dw, dh)
        self.y -= max(dhs) + 9
        self.flow(Paragraph('Fig. 8: Desktop discovery interface. &nbsp;&nbsp; Fig. 9: Mobile interface at 390 px.', CAPTION), 17)

    def code(self, label, content, gap=13):
        self.flow(Paragraph(escape(label), SMALL), 6)
        self.flow(CodePanel(content), gap)

    def finish(self):
        self.c.save()


def excerpt(file, begin, end):
    source = (ROOT / file).read_text()
    i = source.index(begin)
    j = source.index(end, i)
    line = source[:i].count('\n') + 1
    return f'{file} (from line {line}; selected excerpt)', source[i:j].rstrip()


def build_pages():
    s = Sheet(TMP / 'updated-chapters.pdf')
    s.begin(15, '4.4 User Interface Design - Implemented Screens')
    s.p('The following figures are actual captures from the locally running EstateHub application. They complement the conceptual design diagrams in the preceding pages. Photographs, prices and property records remain illustrative demo data.')
    s.overview_pair()
    s.h('4.5 Module Description')
    s.table([
        ['Module', 'Implemented responsibility'],
        ['Accounts and sessions', 'Seeker/provider registration, sign-in, hashed cookie sessions and sign-out.'],
        ['Discovery and comparison', 'Search, filters, sorting, detail galleries and a three-property shortlist.'],
        ['Saved homes and inquiries', 'Seeker-owned favourites, messages, provider replies and conversation status.'],
        ['Provider workspace', 'Create, edit and delete owned listings; maintain availability.'],
        ['Administration', 'Assign providers, hide/restore records and confirm permanent deletion.'],
    ], [132, CW-132])
    s.p('The React client renders account state and API responses. Express enforces permissions independently of the interface; SQLite stores users, listings, relationships and session hashes.', small=True)

    s.begin(16, 'CHAPTER 5: IMPLEMENTATION & RESULTS', chapter=True)
    s.h('5.1 Implementation Environment')
    s.p('A working implementation was created from the case-study requirements. It uses TypeScript across the React client and Express API, with a local file-backed SQLite database. The application runs at http://localhost:5180 and requires no separate database server or paid service.')
    s.table([
        ['Layer', 'Implementation'],
        ['Interface', 'React 19, React Router, CSS, Lucide icons; desktop/mobile layouts.'],
        ['API and validation', 'Node.js 22+, Express 5, Zod, Helmet and authentication rate limiting.'],
        ['Persistence', 'better-sqlite3; users, sessions, properties, favourites, inquiries and seed version.'],
        ['Engineering tools', 'Vite, TypeScript, ESLint, Prettier, Vitest and Supertest.'],
    ], [112, CW-112])
    s.h('5.2 Implementation of Modules')
    s.h('5.2.1 Source Organisation and Data Flow', sub=True)
    s.table([
        ['Source area', 'Responsibility'],
        ['client/Discover.tsx', 'Search form, URL filters, catalogue, sorting and pagination.'],
        ['client/PropertyPages.tsx', 'Details, favourites, comparison and inquiry conversations.'],
        ['client/Dashboard.tsx', 'Provider/admin listing forms and moderation actions.'],
        ['client/store.tsx; client/api.ts', 'Shared account/store state and same-origin JSON requests.'],
        ['server/app.ts; server/security.ts', 'Routes, validation, authorization, password and session helpers.'],
        ['server/db.ts; server/seed.ts', 'Relational schema and non-destructive fictional seed catalogue.'],
        ['tests/; .github/workflows/ci.yml', 'Isolated automated checks and the configured CI workflow.'],
    ], [173, CW-173])
    s.p('A user action becomes a same-origin request. The API validates the input, resolves the session, applies role/ownership checks, executes parameterized SQL and returns JSON. The client then updates its state. Comparison IDs stay in browser storage; account favourites and inquiries are stored in SQLite.', small=True)

    s.begin(17, '5.2.2 Selected Backend Code - Identity and Access')
    s.p('These excerpts are taken from the implemented repository. Salted scrypt hashes protect stored passwords. A session uses a random token; the database stores its SHA-256 hash, and the cookie is HttpOnly and SameSite Strict.', small=True)
    label, code = excerpt('server/security.ts', 'export function hashPassword', '\nexport const tokenHash')
    s.code(label, code)
    label, code = excerpt('server/app.ts', '  const startSession', '  const getProperty')
    s.code(label, code)
    label, code = excerpt('server/app.ts', '  const canManage', '  if (options.rateLimit')
    s.code(label, code)
    s.p('The ownership check permits an administrator or the listing\'s current provider. It is applied on the server, so hiding controls in the browser is not the security boundary. Original source lines are preserved in these selected excerpts.', small=True)

    s.begin(18, '5.2.3 Selected Frontend Code - Requests and Favourites')
    s.p('The shared request helper sends JSON to the same-origin API and turns unsuccessful responses into errors. This keeps forms and pages consistent, while the server remains responsible for the final permission decision.')
    s.code('client/api.ts (complete helper)', (ROOT/'client/api.ts').read_text())
    s.h('Saving a Property from Shared State', sub=True)
    label, code = excerpt('client/store.tsx', '  async function toggleSave', '  function toggleCompare')
    s.code(label, code)
    s.p('Unauthenticated visitors are prompted to sign in. Seeker accounts can save or remove a property; after a successful API response, the shared favourites state changes and the UI displays a notification. The corresponding SQLite relation is keyed by both user and property.', small=True)
    s.p('Search follows the same pattern: validated URL query parameters are sent to /api/properties. Filters are preserved in the URL, making search results navigable and shareable. Comparison accepts up to three listing IDs and renders their attributes side by side.', small=True)

    s.begin(19, '5.3 Output and Results - Discovery and Details')
    s.p('The catalogue supports neighbourhood/name search, buy/rent, category, budget and bedroom filters, sorting and pagination. A detail page presents photographs, price, area, amenities, availability and an in-app contact action.', small=True)
    s.figure('catalog-desktop.png', 'Fig. 10: Actual catalogue controls and standardised property cards.', crop=(50, 15, 1390, 860), max_height=257)
    s.figure('property-detail-desktop.png', 'Fig. 11: Actual property detail gallery, specifications and provider contact.', crop=(50, 85, 1390, 965), max_height=257)
    s.p('The cards and gallery use bundled photographs. They illustrate the demo interface and are not evidence of the real Bengaluru addresses shown in the fictional records.', small=True)

    s.begin(20, '5.3.1 Saved Homes, Comparison and Inquiries')
    s.p('Saved homes belong to a signed-in seeker and persist in the database. A separate browser shortlist allows comparison of up to three properties. Inquiries stay within the application, where the relevant provider can reply or close the conversation.')
    s.figure('compare-desktop.png', 'Fig. 12: Two actual listings compared by price, type, rooms, area and amenities.', crop=(60, 85, 1380, 960), max_height=285)
    s.figure('seeker-inquiries-desktop.png', 'Fig. 13: Seeker inquiry history with a stored provider reply.', crop=(60, 95, 1380, 620), max_height=185)
    s.p('The inquiry workflow was exercised through the interface: seeker sign-in, contact form submission, navigation/reload, provider sign-in and a saved reply. The API additionally checks that a seeker sees only their own inquiries and a provider sees inquiries for currently owned properties.', small=True)

    s.begin(21, '5.3.2 Provider and Administrator Workspaces')
    s.p('Providers maintain their owned listings and received inquiries. Administrators can work across the catalogue, assign providers, deactivate/restore listings and permanently delete a record after entering its exact title.', small=True)
    s.figure('provider-dashboard-desktop.png', 'Fig. 14: Actual provider workspace with owned listings and availability.', crop=(60, 85, 1380, 880), max_height=245)
    s.figure('admin-dashboard-desktop.png', 'Fig. 15: Actual administrator workspace with assignment and moderation controls.', crop=(60, 85, 1380, 880), max_height=245)
    s.h('5.4 Performance Evaluation', sub=True)
    s.p('The demo contains 30 fictional properties in 29 neighbourhoods. Functional checks confirm behaviour; no controlled latency, concurrency or load benchmark has been conducted. Screenshots and passing tests do not establish production-scale performance.', small=True)

    s.begin(22, 'CHAPTER 6: TESTING', chapter=True)
    s.h('6.1 Testing Strategies')
    s.p('Vitest and Supertest exercise the real Express routes against isolated SQLite databases. A persistence test closes and reopens a disposable file-backed database. Tests do not share the live demo database. Browser checks trace selected journeys from interface actions through the API to stored records.')
    s.h('6.2 Test Cases and Current Results')
    s.p('A fresh local run on 18 November 2026 passed <b>15 tests in two files</b>: 13 API tests and two seed/persistence tests. These are results from the newly implemented repository, replacing the earlier presentation\'s reported historical count.')
    s.table([
        ['Area', 'Behaviour checked', 'Result'],
        ['Discovery', 'Health, 30 records, 29 locations, combined filters and sorting.', 'Pass'],
        ['Validation', 'Invalid filters, literal wildcards, unsafe photo paths and bad prices.', 'Pass'],
        ['Accounts', 'Registration, password hashing, duplicate email and admin-role rejection.', 'Pass'],
        ['Sessions', 'Hashed tokens, HttpOnly/SameSite cookie, expiry, tampering and logout.', 'Pass'],
        ['Request controls', 'Cross-origin and non-JSON mutation rejection.', 'Pass'],
        ['Favourites', 'Per-seeker isolation, idempotent saving and removal.', 'Pass'],
        ['Inquiries', 'Own-record visibility, provider replies and wrong-owner rejection.', 'Pass'],
        ['Listing management', 'Provider CRUD, ownership, admin hide/restore and reassignment.', 'Pass'],
        ['Deletion', 'Exact-title confirmation and related-record cascade.', 'Pass'],
        ['Persistence', 'Repeatable seed, preserved edits/deletions and disk reopening.', 'Pass'],
    ], [88, CW-130, 42])
    s.p('Rows summarise coverage areas and are not a separate count of test functions. No coverage-percentage target, full penetration test or formal accessibility certification is claimed.', small=True)

    s.begin(23, '6.3 Improvements and Reproducible Verification')
    s.h('6.3.1 Checks Performed on the Working Application', sub=True)
    s.table([
        ['Check', 'Observed result'],
        ['Source quality', 'ESLint, TypeScript, production build and Prettier checks passed.'],
        ['Customer workflow', 'Sign-in, saved home, comparison, inquiry and persisted history exercised.'],
        ['Provider workflow', 'Listing created with the form and retained after reload; inquiry reply saved.'],
        ['Administrative workflow', 'Temporary listing searched, hidden, restored and title-confirmed deleted. Public hidden detail returned HTTP 404.'],
        ['Mobile layout', '390 px viewport: document width 390 px; no broken property images. Hero typography adjusted after visual inspection.'],
        ['Runtime dependency audit', 'npm audit --omit=dev --audit-level=high: zero vulnerabilities.'],
    ], [119, CW-119])
    s.p('Development tooling still reports a picomatch advisory and dependent high-severity findings in the full audit. The details and build warnings are recorded in docs/VERIFICATION.md; a clean runtime-only audit must not be represented as a clean full dependency audit.', small=True)
    s.h('6.3.2 Local Setup and Demonstration', sub=True)
    s.code('From the repository root (Node.js 22.12+ and npm)', 'npm ci\nnpm run dev\n# Open http://localhost:5180\n\nnpm test\nnpm run build\nnpm run format:check\n\n# Serve the compiled application after building\nnpm start')
    s.p('The database and 30 fictional seed listings are created on first launch. Choose a demo role in the sign-in dialog. Demo emails are seeker@estatehub.local, provider@estatehub.local and admin@estatehub.local; the shared demo password is <b>EstateHub123!</b>. These credentials are for a local educational demonstration.', small=True)
    s.p('A GitHub Actions workflow is configured for installation, lint/tests/build, formatting and the runtime audit. This report does not claim that a new remote CI run or deployment has been executed.', small=True)

    s.begin(24, 'CHAPTER 7: CONCLUSION AND FUTURE ENHANCEMENTS', chapter=True)
    s.h('7.1 Conclusion')
    s.p('EstateHub demonstrates an integrated path from property discovery to saved collections, comparison and in-app inquiries. The implemented React interface, Express API and SQLite persistence support three distinct roles. Providers maintain their listings; administrators organise ownership and visibility across the catalogue.')
    s.p('The project includes 30 fictional properties in 29 Bengaluru neighbourhoods, actual desktop/mobile interface captures, selected source excerpts and 15 passing local automated tests. The supplied conceptual diagrams remain useful design documentation; the new screenshots show the local implementation rather than reconstructed wireframes.')
    s.h('7.2 Limitations')
    s.p('Prices, addresses, availability and photographs are sample data. Ownership, title, legality and physical property condition are not independently verified. The application is a single-instance educational demo with shared demo credentials; it is not evidence of real transactions or a production verification service.')
    s.p('There is no controlled load benchmark, formal security audit, verified adoption study or accessibility certification. Maps, uploads, external chat, real notifications, live valuation, electronic contracts, payments and actual visit scheduling remain outside the implemented scope.')
    s.h('7.3 Future Enhancements')
    s.table([
        ['Enhancement', 'Expected contribution'],
        ['Listing verification', 'Review ownership and listing legitimacy before publication.'],
        ['Maps and location context', 'Explore neighbourhoods and nearby amenities geographically.'],
        ['Notifications', 'Inform seekers and providers about inquiry/status changes.'],
        ['Media and visits', 'Owner uploads, virtual walkthroughs and visit coordination.'],
        ['Reliability and operations', 'Managed persistence, backups, deployment controls and monitoring.'],
        ['Quality evaluation', 'Broader accessibility/security tests and reproducible performance measures.'],
    ], [145, CW-145])
    s.p('These are proposed extensions. Verification and operational reliability should precede features that could influence real property decisions.', small=True)

    s.begin(25, 'REFERENCES', chapter=True)
    refs = [
        'EstateHub - A Smart Property Search and Listing Platform. Supplied EstateHub_Case_Study_DSU.pdf, 29-page source case study. Front matter and opening design chapters retained; implementation evidence updated for this edition.',
        'EstateHub project presentation, EstateHub_College_Updated_Complete.pptx (16 slides, 16 November 2026). Historical source cited by the supplied case study; not independently re-executed for this edition.',
        'Dayananda Sagar University, School of Computer Applications. Institutional case-study format reproduced from the supplied report.',
        'EstateHub local source repository: client/, server/, tests/ and .github/workflows/ci.yml. Implementation, source excerpts and screenshots captured on 18 November 2026.',
        'React Documentation. Components, state and Context API. https://react.dev/',
        'React Router Documentation. Browser routing and navigation. https://reactrouter.com/',
        'Express Documentation. Routing and security guidance. https://expressjs.com/',
        'SQLite Documentation. Relational persistence and constraints. https://www.sqlite.org/docs.html',
        'Zod Documentation. Input schemas and validation. https://zod.dev/',
        'Node.js Documentation. Crypto/scrypt and cryptographic random values. https://nodejs.org/api/crypto.html',
        'W3C Web Accessibility Initiative. Web Content Accessibility Guidelines 2.2. https://www.w3.org/TR/WCAG22/ (design reference; no compliance certification claimed).',
        'Zillow. Property-discovery interaction patterns discussed in the original study. https://www.zillow.com/',
        'Unsplash image CDN and Lucide React icons. Exact local photograph filenames and source URLs are documented in docs/ASSET_CREDITS.md.',
        'EstateHub repository documentation: README.md (setup), docs/API.md (routes), docs/PROJECT_BRIEF.md (requirement mapping), and docs/VERIFICATION.md (observed checks and dependency findings).',
    ]
    for i, text in enumerate(refs, 1):
        s.p(f'{i}. {escape(text)}', small=True, gap=9)
    s.h('Edition Note', sub=True)
    s.p('Figures 8-15 are actual screenshots of the local application. Earlier architecture and data-model illustrations are conceptual diagrams retained from the supplied report. Code excerpts are selected from the repository with original source lines preserved. The student name, USN and guide fields in the original front matter remain to be completed before submission.', small=True)
    s.finish()
    assert s.count == 11


def update_original(source):
    doc = fitz.open(source)
    assert len(doc) == 29, 'Expected the supplied 29-page original.'
    page = doc[18]
    for box in [(107, 447, 524, 527), (107, 603, 524, 704)]:
        page.add_redact_annot(fitz.Rect(box), fill=(1, 1, 1))
    page.apply_redactions(images=0, graphics=0)
    overlay = BytesIO()
    c = canvas.Canvas(overlay, pagesize=(W, H))
    style = ParagraphStyle('original-body', parent=BODY, fontSize=12, leading=20.9, firstLineIndent=18)
    texts = [
        (449, 'Primary and foreign key associations are shown conceptually. The local implementation uses SQLite constraints and indexed search fields. Chapter 5 includes selected source excerpts showing how protected workflows apply this model.'),
        (605, 'The implemented property-search interface combines a site header, search controls and uniform property cards. Provider and administrator views group listings and inquiries by permission. Figures 8-15 show actual captures from the local application; the photographs and property records remain illustrative.'),
    ]
    for top, text in texts:
        p = Paragraph(text, style)
        _, height = p.wrap(415, 105)
        assert height <= (80 if top == 449 else 101)
        p.drawOn(c, 108, H - top - height)
    c.save()
    patch = fitz.open(stream=overlay.getvalue(), filetype='pdf')
    page.show_pdf_page(page.rect, patch, 0)
    # The earlier front matter and design remain; replace only the implementation onward.
    doc.delete_pages(19, len(doc) - 1)
    added = fitz.open(TMP / 'updated-chapters.pdf')
    assert len(added) == 11
    doc.insert_pdf(added)
    assert len(doc) == 30
    doc.set_toc([[1, title, page] for title, page in [
        ('Cover and front matter', 1), ('Chapter 1: Introduction', 6),
        ('Chapter 2: Literature Survey', 10), ('Chapter 3: Analysis and Methodology', 12),
        ('Chapter 4: System Design', 15), ('Chapter 5: Implementation and Results', 21),
        ('Chapter 6: Testing', 27), ('Chapter 7: Conclusion and Future Enhancements', 29),
        ('References', 30),
    ]])
    doc.set_metadata({
        'title': 'EstateHub - Case Study with UI Screenshots and Code (30 Pages)',
        'subject': 'DSU case study: implemented interface, selected code and local verification',
        'author': 'EstateHub project',
    })
    doc.save(OUT, garbage=4, deflate=True)
    doc.close()


def verify_and_render():
    doc = fitz.open(OUT)
    assert len(doc) == 30
    for i in range(19, 30):
        text = doc[i].get_text()
        assert len(text.strip()) > 180, f'Unexpectedly empty page {i+1}'
        for match in re.finditer('\ufffd', text):
            raise AssertionError(f'Invalid replacement character on page {i+1}')
    assert '15 tests' in '\n'.join(p.get_text() for p in doc)
    for i in range(30):
        doc[i].get_pixmap(matrix=fitz.Matrix(1.25, 1.25)).save(TMP / f'page-{i+1:02d}.png')
    tiles = []
    for i in range(30):
        im = PILImage.open(TMP / f'page-{i+1:02d}.png').convert('RGB')
        im.thumbnail((238, 337))
        tile = PILImage.new('RGB', (258, 365), '#dddddd')
        tile.paste(im, ((258-im.width)//2, 8))
        from PIL import ImageDraw
        ImageDraw.Draw(tile).text((12, 347), f'PAGE {i+1}', fill='black')
        tiles.append(tile)
    for group in range(3):
        contact = PILImage.new('RGB', (258*5, 365*2), 'white')
        for j, tile in enumerate(tiles[group*10:group*10+10]):
            contact.paste(tile, ((j%5)*258, (j//5)*365))
        contact.save(TMP / f'contact-{group+1}.png')
    print(f'Created {OUT}\nPages: {len(doc)}; bytes: {OUT.stat().st_size:,}')
    print('All 30 pages rendered for visual inspection.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', required=True, type=Path)
    args = parser.parse_args()
    TMP.mkdir(parents=True, exist_ok=True)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    build_pages()
    update_original(args.source)
    verify_and_render()
