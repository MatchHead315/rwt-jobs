import json, html, os

SITE = "https://runningwithtoolshandyman.com"
QUOTE = f"{SITE}/request-a-quote/"
HUB = f"{SITE}/the-ultimate-home-maintenance-checklist-a-comprehensive-guide-to-keeping-your-home-in-top-shape/"
PAGES = {
    "kitchen": ("Kitchen", f"{SITE}/keeping-up-with-the-kitchen-maintenance-checklist/"),
    "bathroom": ("Bathroom", f"{SITE}/keeping-up-with-the-bathroom-maintenance-checklist/"),
    "laundry": ("Laundry Room", f"{SITE}/keeping-up-with-the-laundry-room/"),
    "outside": ("Outside & Yard", f"{SITE}/outside-and-yard-maintenance-checklist/"),
    "safety": ("Home Safety", f"{SITE}/home-safety-checklist/"),
}
PRO = " <em>· We can do this</em>"
CAL_BASE = "https://matchhead315.github.io/rwt-jobs/cal.html?t="
IMG = {"kitchen": (245, "checklist-kitchen.jpg", "Black and white photo of a clean home kitchen with white cabinets and a dishwasher"),
       "bathroom": (246, "checklist-bathroom.jpg", "Black and white photo of a clean bathroom with a tiled shower and vanity"),
       "laundry": (247, "checklist-laundry-room.jpg", "Black and white photo of a laundry room with a front-loading washer and dryer"),
       "outside": (248, "checklist-outside-and-yard.jpg", "Black and white photo of a suburban home with a back deck, gutters and pine trees"),
       "safety": (249, "checklist-home-safety.jpg", "Black and white photo of a smoke alarm on a hallway ceiling and a wall-mounted fire extinguisher")}
IMG_URL = "https://runningwithtoolshandyman.com/wp-content/uploads/2026/12/"
TASKS = {}
CUR = {"page": None, "freq": None}
import re as _re
def slugify(t):
    return _re.sub(r"[^a-z0-9]+", "-", _re.sub(r"<[^>]+>", "", t).lower()).strip("-")[:60]

def esc(t):  # keep simple inline markup we write ourselves
    return t

def group(inner, bg, fg, pad="70px", width="760px"):
    attrs = {"align": "full", "style": {"color": {"background": bg, "text": fg}, "spacing": {"padding": {"top": pad, "bottom": pad, "left": "24px", "right": "24px"}}}, "layout": {"type": "constrained", "contentSize": width}}
    if fg == "#ffffff":
        attrs["style"]["elements"] = {"link": {"color": {"text": "#ffffff"}}}
    cls = "wp-block-group alignfull has-text-color has-background" + (" has-link-color" if fg == "#ffffff" else "")
    return (f'<!-- wp:group {json.dumps(attrs)} -->\n<div class="{cls}" style="color:{fg};background-color:{bg};padding-top:{pad};padding-right:24px;padding-bottom:{pad};padding-left:24px">'
            + inner + '</div>\n<!-- /wp:group -->')

def heading(text, level=2, color="#000000", center=False, size=None):
    if color == "#000000" and not center and not size and level == 2:
        return f'\n<!-- wp:heading -->\n<h2 class="wp-block-heading">{text}</h2>\n<!-- /wp:heading -->\n'
    a = {"style": {"typography": {"fontWeight": "800"}, "color": {"text": color}}}
    if level != 2: a["level"] = level
    if center: a["textAlign"] = "center"
    if size: a["style"]["typography"]["fontSize"] = size
    st = f"color:{color};" + (f"font-size:{size};" if size else "") + "font-weight:800"
    cl = "wp-block-heading" + (" has-text-align-center" if center else "") + " has-text-color"
    return f'\n<!-- wp:heading {json.dumps(a)} -->\n<h{level} class="{cl}" style="{st}">{text}</h{level}>\n<!-- /wp:heading -->\n'

def para(text, color="#333333", center=False, size=None):
    if color == "#333333" and not center and not size:
        return f'\n<!-- wp:paragraph -->\n<p>{text}</p>\n<!-- /wp:paragraph -->\n'
    a = {"style": {"color": {"text": color}}}
    if center: a["align"] = "center"
    if size: a["style"]["typography"] = {"fontSize": size}
    st = f"color:{color}" + (f";font-size:{size}" if size else "")
    cl = ("has-text-align-center " if center else "") + "has-text-color"
    return f'\n<!-- wp:paragraph {json.dumps(a)} -->\n<p class="{cl}" style="{st}">{text}</p>\n<!-- /wp:paragraph -->\n'

def ul(items):
    lis = "\n\n".join(f'<!-- wp:list-item -->\n<li>{i}</li>\n<!-- /wp:list-item -->' for i in items)
    return f'\n<!-- wp:list -->\n<ul class="wp-block-list">{lis}</ul>\n<!-- /wp:list -->\n'

def task(name, why, pro=False):
    base = f"<strong>{name}</strong> {why}" + (PRO if pro else "")
    return base + "@@CAL@@" + json.dumps({"n": name, "w": why}) + "@@END@@"

FREQ_OF = {"Every month": "monthly", "Every few months": "quarterly", "Every 1 to 3 months": "quarterly",
           "Spring": "spring", "Summer": "summer", "Fall": "fall", "Winter (before freezing nights)": "winter",
           "Once a year": "yearly", "Every load": None}
def S(page, title, items_fn):
    CUR["page"], CUR["freq"] = page, FREQ_OF.get(title)
    items = items_fn()
    CUR["freq"] = None
    return (title, items)

def room_image(key):
    mid, fn, alt = IMG[key]
    return f'\n<!-- wp:image {{"id":{mid},"sizeSlug":"large","linkDestination":"none","align":"wide"}} -->\n<figure class="wp-block-image alignwide size-large"><img src="{IMG_URL}{fn}?w=1024" alt="{alt}" class="wp-image-{mid}"/></figure>\n<!-- /wp:image -->\n'

def room_cards():
    def card(key):
        name, url = PAGES[key]
        mid, fn, alt = IMG[key]
        img = f'<!-- wp:image {{"id":{mid},"sizeSlug":"medium","linkDestination":"custom"}} -->\n<figure class="wp-block-image size-medium"><a href="{url}"><img src="{IMG_URL}{fn}?w=600" alt="{alt}" class="wp-image-{mid}"/></a></figure>\n<!-- /wp:image -->'
        h = f'\n<!-- wp:heading {{"level":3,"style":{{"typography":{{"fontSize":"20px"}}}}}} -->\n<h3 class="wp-block-heading" style="font-size:20px"><a href="{url}">{name} →</a></h3>\n<!-- /wp:heading -->'
        return f'<!-- wp:column -->\n<div class="wp-block-column">{img}{h}</div>\n<!-- /wp:column -->'
    def row(keys):
        return '\n<!-- wp:columns -->\n<div class="wp-block-columns">' + "\n\n".join(card(k) for k in keys) + '</div>\n<!-- /wp:columns -->\n'
    inner = heading("Pick a room", 2, "#000000", True) + row(["kitchen", "bathroom", "laundry"]) + row(["outside", "safety"])
    return group(inner, "#ffffff", "#000000", "40px", "1100px")

def buttons(btns, center=True):
    out = []
    for label, href, dark in btns:
        if dark:
            a = {"style": {"color": {"background": "#000000", "text": "#ffffff"}, "border": {"radius": "0px"}, "typography": {"fontWeight": "700"}}}
            out.append(f'<!-- wp:button {json.dumps(a)} -->\n<div class="wp-block-button"><a class="wp-block-button__link has-text-color has-background wp-element-button" href="{href}" style="border-radius:0px;color:#ffffff;background-color:#000000;font-weight:700">{label}</a></div>\n<!-- /wp:button -->')
        else:
            a = {"style": {"color": {"background": "#ffffff", "text": "#000000"}, "border": {"radius": "0px"}, "typography": {"fontWeight": "700"}}}
            out.append(f'<!-- wp:button {json.dumps(a)} -->\n<div class="wp-block-button"><a class="wp-block-button__link has-text-color has-background wp-element-button" href="{href}" style="border-radius:0px;color:#000000;background-color:#ffffff;font-weight:700">{label}</a></div>\n<!-- /wp:button -->')
    a = {"layout": {"type": "flex", "justifyContent": "center" if center else "left"}, "style": {"spacing": {"margin": {"top": "28px"}}}}
    return f'\n<!-- wp:buttons {json.dumps(a)} -->\n<div class="wp-block-buttons" style="margin-top:28px">' + "\n\n".join(out) + '</div>\n<!-- /wp:buttons -->\n'

def hero(title, intro):
    return group(para(intro, "#ffffff", True, "19px"), "#000000", "#ffffff", "40px", "760px")

def resolve(title, items):
    out = []
    for it in items:
        m = _re.search(r"@@CAL@@(.*?)@@END@@", it)
        if not m:
            out.append(it); continue
        d = json.loads(m.group(1))
        freq = FREQ_OF.get(title)
        base = it[:m.start()] + it[m.end():]
        if not freq:
            out.append(base); continue
        slug = f"{CUR['page']}-{slugify(d['n'])}"
        TASKS[slug] = {"title": d["n"].rstrip("."), "why": d["w"], "freq": freq, "page": CUR["page"]}
        out.append(base + f' <a href="{CAL_BASE}{slug}">📅 Add to calendar</a>')
    return out

ICON_RULES = [
 (("smoke", "extinguisher", "dryer vent", "dryer duct", "lint", "range hood", "fire"), "🔥"),
 (("gfci", "outlet", "cords", "electrical", "panel", "alarm"), "⚡"),
 (("sink", "leak", "toilet", "faucet", "hose", "water heater", "relief valve", "supply line", "disposal", "drain", "shower", "washer", "caulk", "grout", "dye", "pipes", "water filter"), "💧"),
 (("gutter", "deck", "shrub", "plants", "grading", "roof", "termite", "crawlspace", "walk around", "screens", "weatherstripping", "trim"), "🌲"),
 (("fan", "hvac", "ac ", "air filter", "heating", "ac unit", "ac serviced"), "🌀"),
]
def icon_for(name):
    n = name.lower()
    if "garden hose" in n or "freez" in n or "insulate" in n or "outdoor faucet" in n: return "❄️"
    for keys, ic in ICON_RULES:
        if any(k in n for k in keys): return ic
    return "🔧"

TIME_RULES = [
 ("full dryer vent", "45 min"), ("gutters", "1–2 hrs"), ("re-caulk", "1 hr"), ("seal the deck", "Half day"),
 ("flush the water heater", "45 min"), ("re-seal the grout", "1 hr"), ("insulate exposed", "1 hr"),
 ("trim shrubs", "1–2 hrs"), ("trim plants", "1 hr"), ("walk around", "20 min"), ("vacuum the refrigerator", "15 min"),
 ("inspect under the dishwasher", "30 min"), ("replace crushed", "1 hr"), ("weatherstripping", "30 min"),
 ("screens", "30 min"), ("crawlspace", "20 min"), ("serviced", "Book a pro"), ("heating system", "Book a pro"),
 ("dye test", "15 min"), ("grading", "20 min"), ("roof", "15 min"), ("check the deck", "20 min"),
 ("cleaning cycle", "5 min"), ("shower head", "30 min"), ("washer is level", "15 min"), ("relief valve", "10 min"),
 ("range hood", "10 min"), ("dishwasher filter", "5 min"), ("exhaust fan cover", "10 min"), ("drain stoppers", "10 min"),
 ("water filter", "10 min"), ("caulk", "5 min"), ("cabinet hinges", "15 min"), ("supply lines", "10 min"),
 ("floor and grout", "10 min"), ("grab bars", "5 min"), ("hvac air filter", "5 min"), ("cover", "10 min"),
]
def time_for(name):
    n = name.lower()
    for k, v in TIME_RULES:
        if k in n: return v
    return "5 min"

def mark(text, solid):
    if solid:
        return f'<mark style="background-color:#000000;color:#ffffff" class="has-inline-color">&nbsp;{text}&nbsp;</mark>'
    return f'<mark style="background-color:#eeeeee;color:#000000" class="has-inline-color">&nbsp;{text}&nbsp;</mark>'

def card(it):
    m = _re.match(r"<strong>(.*?)</strong> (.*?)( <em>· We can do this</em>)?( <a href=\"(.*?)\">📅 Add to calendar</a>)?$", it, _re.S)
    name, why, pro, _, cal = m.group(1), m.group(2), bool(m.group(3)), m.group(4), m.group(5)
    title = name.rstrip(".")
    meta = [f"⏱ {time_for(name)}", mark("We can do this", True) if pro else mark("DIY", False)]
    if cal:
        meta.append(f'<a href="{cal}">{mark("📅 Add to calendar", True)}</a>')
    return ('<!-- wp:group {"style":{"border":{"width":"1px","color":"#cccccc"},"spacing":{"padding":{"top":"14px","bottom":"14px","left":"16px","right":"16px"},"margin":{"top":"0","bottom":"12px"}}}} -->\n'
            '<div class="wp-block-group has-border-color" style="border-color:#cccccc;border-width:1px;margin-top:0;margin-bottom:12px;padding-top:14px;padding-right:16px;padding-bottom:14px;padding-left:16px">'
            f'<!-- wp:paragraph -->\n<p><strong>{icon_for(name)} {title}</strong></p>\n<!-- /wp:paragraph -->\n'
            f'<!-- wp:paragraph {{"style":{{"color":{{"text":"#555555"}},"typography":{{"fontSize":"15px"}}}}}} -->\n<p class="has-text-color" style="color:#555555;font-size:15px">{why}</p>\n<!-- /wp:paragraph -->\n'
            f'<!-- wp:paragraph {{"style":{{"typography":{{"fontSize":"13px"}}}}}} -->\n<p style="font-size:13px">{" ".join(meta)}</p>\n<!-- /wp:paragraph --></div>\n<!-- /wp:group -->')

def sec_anchor(title):
    return slugify(title.split(" (")[0])

def total_time(items):
    mins = 0
    for it in items:
        nm = _re.match(r"<strong>(.*?)</strong>", it).group(1)
        t = time_for(nm)
        if t.endswith("min"): mins += int(t.split()[0])
        elif "hr" in t: mins += 60 * int(_re.match(r"(\d+)", t).group(1))
        elif t == "Half day": mins += 240
    return f"about {mins} min" if mins < 90 else f"about {round(mins/60)} hrs"

def bar(title, items):
    n = len(items)
    right = f"{n} task{'s' if n != 1 else ''} · {total_time(items)}"
    return ('<!-- wp:group {"anchor":"' + sec_anchor(title) + '","style":{"color":{"background":"#000000","text":"#ffffff"},"spacing":{"padding":{"top":"10px","bottom":"10px","left":"16px","right":"16px"},"margin":{"top":"36px","bottom":"12px"}}},"layout":{"type":"flex","flexWrap":"wrap","justifyContent":"space-between"}} -->\n'
            '<div id="' + sec_anchor(title) + '" class="wp-block-group has-text-color has-background" style="color:#ffffff;background-color:#000000;margin-top:36px;margin-bottom:12px;padding-top:10px;padding-right:16px;padding-bottom:10px;padding-left:16px">'
            f'<!-- wp:paragraph {{"style":{{"typography":{{"fontWeight":"700","fontSize":"18px"}}}}}} -->\n<p style="font-size:18px;font-weight:700">{title}</p>\n<!-- /wp:paragraph -->\n'
            f'<!-- wp:paragraph {{"style":{{"typography":{{"fontSize":"14px"}}}}}} -->\n<p style="font-size:14px">{right}</p>\n<!-- /wp:paragraph --></div>\n<!-- /wp:group -->')

SECTIONS_SEEN = []
def section(title, items, bg="#ffffff", sub=None):
    items = resolve(title, items)
    SECTIONS_SEEN.append(title)
    cards = [card(i) for i in items]
    left = cards[0::2]; right = cards[1::2]
    cols = ('\n<!-- wp:columns {"style":{"spacing":{"blockGap":{"left":"12px"}}}} -->\n<div class="wp-block-columns">'
            '<!-- wp:column -->\n<div class="wp-block-column">' + "\n".join(left) + '</div>\n<!-- /wp:column -->\n'
            '<!-- wp:column -->\n<div class="wp-block-column">' + "\n".join(right) + '</div>\n<!-- /wp:column --></div>\n<!-- /wp:columns -->\n')
    return "\n" + bar(title, items) + cols

def old_section(title, items, bg="#ffffff", sub=None):
    items = resolve(title, items)
    return heading(title) + (para(sub, "#555555") if sub else "") + ul(items)

def signs(items):
    return group(heading("Signs it's time to call a pro") + para("If you notice any of these, don't wait. Small problems get expensive fast.", "#555555") + ul(items), "#f2f2f2", "#000000", "40px")

def cta():
    inner = (heading("Don't have time? We'll handle it.", 2, "#ffffff", True)
             + para("Send us your list, or ask about a <strong>Seasonal Home Tune-Up</strong>, where we knock out the to-do list in one visit. Serving Lake Wylie, Clover, York, Belmont and Cramerton.", "#d9d9d9", True)
             + buttons([("Request a free quote", QUOTE, False), ("Call (314) 941-4573", "tel:+13149414573", False)]))
    return group(inner, "#000000", "#ffffff", "70px", "680px")

def nav(current=None):
    links = [f'<a href="{HUB}">All checklists</a>'] + [f'<a href="{u}">{n}</a>' for k, (n, u) in PAGES.items() if k != current]
    return para("More checklists: " + " · ".join(links), "#333333", True, "15px")

def legend():
    return para("Tap <strong>📅 Add to calendar</strong> on any task for a repeating reminder. Tasks tagged <strong>We can do this</strong> are ones we handle every day.", "#555555", False, "15px")

def jumpnav(titles):
    links = " · ".join(f'<a href="#{sec_anchor(t)}">{t.split(" (")[0]}</a>' for t in titles)
    return para("Jump to: " + links, "#333333", True, "15px")

def page(title, intro, sections, sign_items, key):
    CUR["page"] = key
    body = hero(title, intro)
    body += room_image(key)
    body += legend()
    body += jumpnav([t for t, _ in sections])
    for i, (t, items) in enumerate(sections):
        body += "\n\n" + section(t, items, "#ffffff" if i % 2 == 0 else "#f7f7f7")
    body += "\n\n" + signs(sign_items) + "\n\n" + cta() + "\n\n" + nav(key)
    return body

# ======================== CONTENT ========================
P = {}

P["kitchen"] = page("Kitchen Maintenance Checklist",
  "The kitchen has more water, heat and moving parts than any room in the house. These quick checks keep small leaks and wear from turning into big repairs.",
  [("Every month", [
     task("Clean the dishwasher filter.", "Pull it out and rinse it. A clogged filter means dirty dishes and a smelly machine."),
     task("Clean or soak the range hood filter.", "Grease buildup is a fire risk and makes the fan weak."),
     task("Look under the sink.", "Check for drips, damp cabinet floor or swelling wood. Catching a slow leak early saves the cabinet."),
     task("Freshen the garbage disposal.", "Run cold water and grind ice or citrus peels. Skip chemical drain cleaners, which can damage pipes and the disposal."),
     task("Check the fire extinguisher.", "The gauge needle should be in the green, and it should be easy to grab."),
   ]),
   ("Every few months", [
     task("Check the caulk along the backsplash and sink.", "Gaps let water get behind the counter and into the cabinet.", True),
     task("Tighten cabinet hinges and pulls.", "A loose hinge strips its screw holes if you let it go."),
     task("Check the dishwasher and fridge supply lines.", "Look for drips, kinks or corrosion at the connections.", True),
     task("Replace the refrigerator water filter.", "Most need it about every 6 months. Check your fridge's manual."),
   ]),
   ("Once a year", [
     task("Vacuum the refrigerator coils.", "Dusty coils make the fridge work harder and wear out sooner."),
     task("Inspect under the dishwasher and fridge.", "Pull them out if you can and look for water stains or soft flooring.", True),
     task("Check the floor and grout.", "Cracked tiles or missing grout let water into the subfloor.", True),
     task("Test GFCI outlets near the sink.", "Press TEST, then RESET. If it won't trip or won't reset, it needs replacing.", True),
   ])],
  ["Soft, spongy or stained floor around the dishwasher or sink",
   "A musty smell from the sink cabinet",
   "Water pooling under the dishwasher after a cycle",
   "An outlet or switch that's warm, buzzes or sparks",
   "Cabinet doors that sag or won't stay closed"], "kitchen")

P["bathroom"] = page("Bathroom Maintenance Checklist",
  "Bathrooms see water every day, and water is what does the most damage to a house. A few minutes of checking here prevents rot, mold and leaks into the rooms below.",
  [("Every month", [
     task("Run the exhaust fan during and after showers.", "Leave it on about 20 minutes. It's the best defense against mold in our humid Carolina air."),
     task("Test the GFCI outlet.", "Press TEST, then RESET. If it won't reset, replace it.", True),
     task("Listen for a running toilet.", "A toilet that refills on its own is wasting water and running up your bill."),
     task("Clean the sink and tub drain stoppers.", "Pull the hair out before it becomes a clog. Skip chemical drain cleaners."),
   ]),
   ("Every few months", [
     task("Check the caulk around the tub, shower and sink.", "Cracked or peeling caulk lets water behind the tile and into the wall.", True),
     task("Do the toilet dye test.", "Put a few drops of food coloring in the tank. If color shows up in the bowl within 15 minutes without flushing, the flapper is leaking.", True),
     task("Clean the exhaust fan cover.", "A dusty fan moves less air, so moisture hangs around longer."),
     task("Check the toilet for wobble.", "A rocking toilet can break the wax seal and leak under the floor.", True),
   ]),
   ("Once a year", [
     task("Re-seal the grout.", "Sealed grout resists stains, mold and water.", True),
     task("Check the shower head and faucets.", "Soak mineral buildup off the shower head and fix drips.", True),
     task("Check grab bars and towel bars.", "They should be solid, not wiggling. Grab bars must be anchored into studs, not just drywall.", True),
   ])],
  ["Soft floor around the toilet or tub",
   "Loose, cracked or hollow-sounding tiles",
   "Peeling paint or bubbling drywall near the shower",
   "Mold that comes back right after you clean it",
   "A water stain on the ceiling below the bathroom"], "bathroom")

P["laundry"] = page("Laundry Room Maintenance Checklist",
  "Two of the most common home disasters start in the laundry room: burst washer hoses and dryer vent fires. Both are cheap to prevent.",
  [("Every load", [
     task("Clean the dryer lint screen.", "Every single load. It's the easiest fire prevention there is."),
   ]),
   ("Every month", [
     task("Leave the washer door open after use.", "Front-loaders especially. It lets the gasket dry and stops mildew."),
     task("Wipe the washer door gasket.", "Clear out lint and gunk trapped in the rubber fold."),
     task("Check behind the washer.", "Look for drips at the hose connections and the drain."),
   ]),
   ("Every few months", [
     task("Check the outside dryer vent flap.", "With the dryer running, you should feel strong airflow and the flap should open. Weak air means a clog."),
     task("Run a washer cleaning cycle.", "Use a washer cleaner tablet or the machine's clean cycle."),
   ]),
   ("Once a year", [
     task("Clean the full dryer vent duct.", "Lint builds up inside the duct where you can't see it. This is a leading cause of house fires.", True),
     task("Replace crushed or plastic dryer duct.", "Use rigid or semi-rigid metal duct. Plastic and foil accordion duct is a fire hazard.", True),
     task("Inspect the washer hoses.", "Look for bulges, cracks or rust at the ends. Replace rubber hoses every 5 years with braided stainless steel.", True),
     task("Check the washer is level.", "A washer that walks or bangs during spin wears out faster and can damage the floor.", True),
   ])],
  ["Clothes take more than one cycle to dry",
   "The dryer or laundry room gets unusually hot",
   "A burning smell when the dryer runs",
   "Water on the floor after the washer drains",
   "A bulging or cracked washer hose"], "laundry")

P["outside"] = page("Outside & Yard Maintenance Checklist",
  "Around Lake Wylie, the outside of your home deals with heavy rain, humidity, pine needles, termites and the occasional hard freeze. Here's what to keep an eye on.",
  [("Spring", [
     task("Clean the gutters and downspouts.", "Pine needles and pollen clog them fast. Overflowing gutters soak the foundation and rot the fascia.", True),
     task("Walk around the house.", "Look for peeling paint, cracked caulk, soft trim or wood touching the ground.", True),
     task("Check the deck.", "Look for loose boards, popped nails, soft spots and wobbly railings.", True),
     task("Check the crawlspace.", "Look for standing water, damp insulation or a musty smell.", True),
     task("Look for termite signs.", "Mud tubes on the foundation or swarms of winged insects in spring mean it's time to call a pest company."),
   ]),
   ("Summer", [
     task("Trim shrubs and branches away from the house.", "Keep plants about a foot off the siding and branches off the roof. It cuts down on moisture and pests."),
     task("Keep the AC unit clear.", "Clear about 2 feet around the outside unit so it can breathe."),
     task("Check window and door screens.", "Patch holes before bug season gets going.", True),
   ]),
   ("Fall", [
     task("Clean the gutters again.", "After the leaves drop, before winter rains.", True),
     task("Re-caulk gaps around windows, doors and trim.", "It keeps out water, drafts and bugs.", True),
     task("Check the weatherstripping on exterior doors.", "If you can see daylight around a closed door, it needs replacing.", True),
     task("Seal the deck if water soaks in.", "Sprinkle water on the deck. If it soaks in instead of beading up, it's time to re-seal.", True),
   ]),
   ("Winter (before freezing nights)", [
     task("Disconnect garden hoses.", "A hose left on can trap water and burst the pipe inside the wall when it freezes."),
     task("Cover or insulate outdoor faucets.", "Foam faucet covers are cheap and work.", True),
     task("Insulate exposed pipes.", "Especially in the crawlspace and garage.", True),
   ]),
   ("Once a year", [
     task("Check the grading.", "Soil should slope away from the foundation so rain runs off, not toward the house."),
     task("Check the roof from the ground.", "Use binoculars to look for missing or lifted shingles and damaged flashing."),
   ])],
  ["Water pooling against the foundation after rain",
   "Soft or rotted trim, siding or deck boards",
   "A deck railing that moves when you lean on it",
   "Gutters pulling away from the house",
   "Mud tubes on the foundation (call a pest company)"], "outside")

P["safety"] = page("Home Safety Checklist",
  "These are the checks that protect your family. Most take less than a minute.",
  [("Every month", [
     task("Test smoke alarms.", "Press the test button on each one. There should be one in every bedroom, outside each sleeping area and on every level."),
     task("Test carbon monoxide alarms.", "You need them if you have gas appliances, a fireplace or an attached garage."),
     task("Test GFCI outlets.", "Kitchen, bathrooms, laundry, garage and outside. Press TEST, then RESET.", True),
     task("Test the garage door's auto-reverse.", "Lay a piece of wood flat under the door and close it. The door should reverse when it touches the wood.", True),
   ]),
   ("Every few months", [
     task("Check fire extinguishers.", "The gauge should be in the green. Keep one in the kitchen, the garage and on each level."),
     task("Check stair railings and handrails.", "They should be solid with no wobble.", True),
     task("Look at cords and outlets.", "Watch for frayed cords, overloaded power strips and outlets that are warm or loose.", True),
   ]),
   ("Once a year", [
     task("Replace smoke alarm batteries.", "Skip this if you have sealed 10-year alarms."),
     task("Check alarm expiration dates.", "Replace smoke alarms every 10 years. CO alarms usually last 5 to 7 years; check the back for the date.", True),
     task("Test the water heater relief valve.", "This valve keeps the tank from building up too much pressure. The water that comes out is scalding hot.", True),
     task("Flush the water heater.", "Draining a few gallons clears out sediment so it heats better and lasts longer.", True),
     task("Know your shutoffs.", "Make sure everyone in the house knows where the main water shutoff and the electrical panel are.", True),
   ])],
  ["Lights that flicker or dim when appliances turn on",
   "Breakers that trip often",
   "Outlets or switches that are warm, discolored or buzzing",
   "A rotten-egg smell (leave the house and call the gas company from outside)",
   "Loose or missing stair railings"], "safety")

# ---- HUB ----
def card_row():
    items = [f'<strong><a href="{u}">{n} checklist →</a></strong>' for k, (n, u) in PAGES.items()]
    return group(heading("Checklists by room", 2) + ul(items), "#f2f2f2", "#000000", "40px")

CUR["page"] = "home"
hub = hero("Home Maintenance Checklists",
  "A simple calendar for keeping your Lake Wylie area home in shape, written by a local handyman. A few minutes a month prevents most of the expensive repairs we get called for.")
hub += room_cards()
hub += heading("Whole-house calendar", 2, "#000000", True)
hub += legend()
hub += jumpnav(["Every month", "Every 1 to 3 months", "Spring", "Summer", "Fall", "Winter (before freezing nights)", "Once a year"])
hub += "\n\n" + section("Every month", [
  task("Test smoke and CO alarms.", "Press the test button on each one."),
  task("Test GFCI outlets.", "Press TEST, then RESET, in the kitchen, bathrooms, laundry, garage and outside.", True),
  task("Look under sinks.", "Check for drips or a damp cabinet floor."),
  task("Clean the dishwasher filter and range hood filter.", "It keeps them working and lowers fire risk."),
  task("Run bathroom fans after showers.", "Humidity is what causes mold around here."),
])
hub += "\n\n" + section("Every 1 to 3 months", [
  task("Change the HVAC air filter.", "More often if you have pets or allergies. A clogged filter strains the system."),
  task("Check caulk around tubs, sinks and the backsplash.", "Gaps let water into the walls.", True),
  task("Check the outside dryer vent.", "With the dryer running you should feel strong airflow."),
  task("Do a toilet dye test.", "It catches silent leaks that waste water.", True),
], "#f7f7f7")
hub += "\n\n" + section("Spring", [
  task("Clean gutters and downspouts.", "Pine needles and pollen clog them fast.", True),
  task("Walk around the outside.", "Look for peeling paint, cracked caulk and soft trim.", True),
  task("Check the deck and railings.", "Look for loose boards and wobbly railings.", True),
  task("Have the AC serviced before the heat.", "Clear plants away from the outside unit too."),
])
hub += "\n\n" + section("Summer", [
  task("Check the crawlspace for moisture.", "Watch for standing water, damp insulation or a musty smell.", True),
  task("Trim plants back from the siding.", "Keep about a foot of space to cut down on moisture and pests."),
  task("Patch window screens.", "Get it done early in bug season.", True),
], "#f7f7f7")
hub += "\n\n" + section("Fall", [
  task("Clean gutters again after the leaves drop.", "Do it before winter rains.", True),
  task("Re-caulk windows, doors and trim.", "It keeps out water, drafts and bugs.", True),
  task("Replace worn weatherstripping.", "If you can see daylight around a closed door, it needs replacing.", True),
  task("Have the heating system checked.", "Do it before the first cold snap."),
])
hub += "\n\n" + section("Winter (before freezing nights)", [
  task("Disconnect garden hoses.", "A hose left on can burst the pipe inside the wall."),
  task("Cover outdoor faucets and insulate exposed pipes.", "Pay attention to the crawlspace and garage.", True),
], "#f7f7f7")
hub += "\n\n" + section("Once a year", [
  task("Clean the full dryer vent duct.", "It's a leading cause of house fires.", True),
  task("Inspect washer hoses.", "Replace rubber hoses with braided steel every 5 years.", True),
  task("Flush the water heater.", "It clears out sediment so the tank lasts longer.", True),
  task("Replace smoke alarm batteries.", "Replace the alarms themselves every 10 years."),
  task("Vacuum the refrigerator coils.", "Clean coils help the fridge last longer."),
])

hub += "\n\n" + group(heading("Seasonal Home Tune-Up", 2) + para("Rather not climb ladders and crawl under sinks? Book a tune-up and we'll work through the seasonal list in one visit: gutters, caulk, weatherstripping, GFCI and alarm checks, dryer vent, outdoor faucets and anything else on your list. Plus you get a written note of anything that needs attention.", "#333333") + buttons([("Ask about a tune-up", QUOTE, True)], False), "#ffffff", "#000000", "30px")
hub += "\n\n" + cta()

os.makedirs("/home/claude/checklists/out", exist_ok=True)
open("/home/claude/checklists/out/hub.html", "w").write(hub)
for k, v in P.items():
    open(f"/home/claude/checklists/out/{k}.html", "w").write(v)
for f in sorted(os.listdir("/home/claude/checklists/out")):
    print(f, os.path.getsize("/home/claude/checklists/out/" + f))

json.dump(TASKS, open("/home/claude/checklists/out/tasks.json", "w"), indent=1)
print(len(TASKS), "calendar tasks")
