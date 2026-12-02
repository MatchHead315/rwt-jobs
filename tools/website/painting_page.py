# Builds the "Painting in Lake Wylie" page (paintinglakewylie.com points here).
import sys
sys.argv = ['x']
from home_sections import group, h2, h3, p, columns, button, buttons, details, E, PORTAL, GOOGLE

SITE = "https://runningwithtoolshandyman.com"
QUOTE = SITE + "/request-a-quote/"

def h1(text):
    import json
    a = {"textAlign": "center", "style": {"typography": {"fontSize": "clamp(2.2rem, 5vw, 3.6rem)", "lineHeight": "1.05", "fontWeight": "800"}, "color": {"text": "#ffffff"}}}
    return (f'<!-- wp:heading {json.dumps(a)} -->\n<h2 class="wp-block-heading has-text-align-center has-text-color" style="color:#ffffff;font-size:clamp(2.2rem, 5vw, 3.6rem);font-weight:800;line-height:1.05">{E(text)}</h2>\n<!-- /wp:heading -->\n\n')

hero = (p("LAKE WYLIE · CLOVER · YORK · BELMONT · CRAMERTON", color="#bbbbbb", align="center", size="14px")
        + h1("Clean lines. Real prep. Colors that match.")
        + p("Interior painting, touch-ups and drywall repair for Lake Wylie area homes. One room or the whole to-do list.", color="#d9d9d9", align="center", size="20px")
        + buttons(button("Get a free painting quote", QUOTE, dark=False), button("Call (314) 941-4573", "tel:+13149414573", outline_white=True)))
hero = group("#000000", "#ffffff", hero, width="820px", pad="90px", link_white=True)

services = [
    ("Rooms and walls", "Bedrooms, living areas, hallways and kitchens, with furniture moved and floors covered."),
    ("Touch-ups", "Scuffs, nail holes and patched spots blended back in, using your exact color when we have it on file."),
    ("Drywall patching and prep", "Holes, dings, cracks and water spots repaired and primed so the paint finishes smooth."),
    ("Trim and doors", "Baseboards, casing and interior doors caulked, sanded and painted for crisp edges."),
]
svc = h2("Painting we do") + columns([h3(t, size="20px") + p(d) for t, d in services[:2]], margin="40px") + columns([h3(t, size="20px") + p(d) for t, d in services[2:]], margin="24px")
svc = group("#ffffff", "#000000", svc)

why = [
    ("Prep first", "Patching, sanding and caulking come before any paint goes on. That's what makes a paint job last."),
    ("Colors on file", "We save the brand, color and sheen for every room in your free home account, so next year's touch-up matches."),
    ("Bundle the list", "Painting plus that loose doorknob, running toilet and sticky door, all in one visit, from one person."),
]
whyb = h2("Why homeowners call us") + columns([h3(t, size="20px") + p(d) for t, d in why], margin="40px") + buttons(button("Create your free home account", PORTAL))
whyb = group("#f2f2f2", "#000000", whyb)

how = [
    ("1", "Tell us the rooms", "Use the quote form or text photos to (314) 941-4573."),
    ("2", "Get a written estimate", "Line-by-line pricing you can review and sign from your phone."),
    ("3", "We paint, you relax", "Evenings available, Monday to Friday 8am to 9pm."),
]
from home_sections import big_number
howb = h2("How it works") + columns([big_number(n) + h3(t, size="20px") + p(d) for n, t, d in how], margin="40px")
howb = group("#ffffff", "#000000", howb)

faq_items = [
    ("Do you supply the paint?", "Either way works. We can pick up your chosen color, or use paint you already have. Your estimate spells out which."),
    ("How long does a room take?", "Most single rooms take a day, depending on size, repairs and how many coats are needed. Your estimate includes the time."),
    ("Can you match a color I don't know the name of?", "Often, yes. A paint store can color-match a small chip, and once it's matched we save it to your home account."),
    ("Do you do small jobs?", "Yes. Touch-ups and single walls are welcome, and they're a great add-on to other repairs on your list."),
]
faq = h2("Painting questions") + "".join(details(q, E(a)) for q, a in faq_items) + buttons(button("Read our Google reviews", GOOGLE))
faq = group("#ffffff", "#000000", faq, width="760px", pad="60px")

cta = (h2("Get a free painting quote", color="#ffffff") + p("Tell us the rooms and what needs work. It takes about a minute.", color="#d9d9d9", align="center")
       + buttons(button("Request a quote", QUOTE, dark=False)))
cta = group("#000000", "#ffffff", cta, width="640px", link_white=True)

page = "\n\n".join([hero, svc, whyb, howb, faq, cta])
open("/home/claude/painting_page.html", "w").write(page)
print(len(page))
