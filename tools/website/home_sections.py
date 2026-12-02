import json, html

SITE = "https://runningwithtoolshandyman.com"
PORTAL = "https://matchhead315.github.io/rwt-jobs/#/portal"
GOOGLE = "https://share.google/iwk9LkdxS6ljv98oA"
E = html.escape


def group(bg, fg, inner, width="1100px", pad="90px", link_white=False):
    style = {"color": {"background": bg, "text": fg}, "spacing": {"padding": {"top": pad, "bottom": pad, "left": "24px", "right": "24px"}}}
    if link_white:
        style["elements"] = {"link": {"color": {"text": "#ffffff"}}}
    attrs = {"align": "full", "style": style, "layout": {"type": "constrained", "contentSize": width}}
    cls = "wp-block-group alignfull has-text-color has-background" + (" has-link-color" if link_white else "")
    return (f'<!-- wp:group {json.dumps(attrs)} -->\n'
            f'<div class="{cls}" style="color:{fg};background-color:{bg};padding-top:{pad};padding-right:24px;padding-bottom:{pad};padding-left:24px">'
            f'{inner}</div>\n<!-- /wp:group -->')


def h2(text, color="#000000", align="center"):
    a = {"textAlign": align, "style": {"typography": {"fontWeight": "800"}, "color": {"text": color}}}
    return (f'<!-- wp:heading {json.dumps(a)} -->\n'
            f'<h2 class="wp-block-heading has-text-align-{align} has-text-color" style="color:{color};font-weight:800">{E(text)}</h2>\n<!-- /wp:heading -->\n\n')


def h3(text, color="#000000", size="22px", align=None):
    a = {"level": 3, "style": {"typography": {"fontSize": size}, "color": {"text": color}}}
    cls = "wp-block-heading has-text-color"
    if align:
        a = {"textAlign": align, **a}
        cls = f"wp-block-heading has-text-align-{align} has-text-color"
    return (f'<!-- wp:heading {json.dumps(a)} -->\n'
            f'<h3 class="{cls}" style="color:{color};font-size:{size}">{E(text)}</h3>\n<!-- /wp:heading -->\n\n')


def p(text, color="#444444", align=None, size=None, raw=False):
    st = {"color": {"text": color}}
    if size:
        st["typography"] = {"fontSize": size}
    a = {"style": st}
    cls = "has-text-color"
    if align:
        a = {"align": align, **a}
        cls = f"has-text-align-{align} has-text-color"
    css = f"color:{color}" + (f";font-size:{size}" if size else "")
    body = text if raw else E(text)
    return f'<!-- wp:paragraph {json.dumps(a)} -->\n<p class="{cls}" style="{css}">{body}</p>\n<!-- /wp:paragraph -->\n\n'


def big_number(n, color="#000000"):
    a = {"style": {"typography": {"fontSize": "48px", "fontWeight": "800", "lineHeight": "1"}, "color": {"text": color}}}
    return (f'<!-- wp:paragraph {json.dumps(a)} -->\n'
            f'<p class="has-text-color" style="color:{color};font-size:48px;font-weight:800;line-height:1">{n}</p>\n<!-- /wp:paragraph -->\n\n')


def columns(cols, gap="32px", margin="50px"):
    a = {"style": {"spacing": {"margin": {"top": margin}, "blockGap": {"left": gap}}}}
    inner = "".join(f'<!-- wp:column -->\n<div class="wp-block-column">{c}</div>\n<!-- /wp:column -->\n\n' for c in cols)
    return f'<!-- wp:columns {json.dumps(a)} -->\n<div class="wp-block-columns" style="margin-top:{margin}">{inner}</div>\n<!-- /wp:columns -->\n\n'


def button(text, href, dark=True, outline_white=False, margin="40px"):
    if outline_white:
        a = {"className": "is-style-outline", "style": {"color": {"text": "#ffffff"}, "border": {"radius": "0px", "width": "2px", "color": "#ffffff"}, "typography": {"fontWeight": "700"}}}
        b = (f'<!-- wp:button {json.dumps(a)} -->\n<div class="wp-block-button is-style-outline"><a class="wp-block-button__link has-text-color has-border-color wp-element-button" href="{href}" '
             f'style="border-color:#ffffff;border-width:2px;border-radius:0px;color:#ffffff;font-weight:700">{E(text)}</a></div>\n<!-- /wp:button -->')
    else:
        bg, fg = ("#000000", "#ffffff") if dark else ("#ffffff", "#000000")
        a = {"style": {"color": {"background": bg, "text": fg}, "border": {"radius": "0px"}, "typography": {"fontWeight": "700"}}}
        b = (f'<!-- wp:button {json.dumps(a)} -->\n<div class="wp-block-button"><a class="wp-block-button__link has-text-color has-background wp-element-button" href="{href}" '
             f'style="border-radius:0px;color:{fg};background-color:{bg};font-weight:700">{E(text)}</a></div>\n<!-- /wp:button -->')
    return b


def buttons(*bs, margin="40px"):
    a = {"layout": {"type": "flex", "justifyContent": "center"}, "style": {"spacing": {"margin": {"top": margin}}}}
    return f'<!-- wp:buttons {json.dumps(a)} -->\n<div class="wp-block-buttons" style="margin-top:{margin}">' + "\n\n".join(bs) + '</div>\n<!-- /wp:buttons -->\n\n'


def details(q, a_html):
    a = {"style": {"spacing": {"padding": {"top": "18px", "bottom": "18px"}}, "border": {"bottom": {"color": "#d4d4d4", "width": "1px"}}}}
    return (f'<!-- wp:details {json.dumps(a)} -->\n'
            f'<details class="wp-block-details" style="border-bottom-color:#d4d4d4;border-bottom-width:1px;padding-top:18px;padding-bottom:18px"><summary><strong>{E(q)}</strong></summary>'
            f'{p(a_html, raw=True)}</details>\n<!-- /wp:details -->\n\n')


# ---- 1. How it works ----
steps = [
    ("1", "Tell us about the job", "Fill out the 2-minute quote form, call, or text photos of the problem. Bundle your whole to-do list."),
    ("2", "Get a clear written estimate", "Line-by-line pricing you can review, sign and approve right from your phone."),
    ("3", "Pick a time that works", "Suggest a few times that suit you, including evenings, and we confirm."),
    ("4", "Done right, on record", "When the job's finished, your estimate, receipt and the work done are saved to your home's account."),
]
how = h2("How it works") + p("From first call to finished job without the back-and-forth.", align="center") + columns(
    [big_number(n) + h3(t) + p(d) for n, t, d in steps])
how = group("#ffffff", "#000000", how)

# ---- 2. Smarter way ----
perks = [
    ("Approve estimates online", "Read, sign and approve your estimate from your phone. No printing, no waiting for a callback."),
    ("Your home, remembered", "Your account keeps paint colors, filter sizes, appliance model numbers and shutoff locations, so touch-ups match and repairs go faster."),
    ("Maintenance on autopilot", "Pick the seasonal tasks you care about. Get a calendar reminder, or let us put it on the schedule for you."),
    ("Every job on record", "Past work, receipts and documents for each home, in one place. Handy for warranties, insurance and resale."),
    ("Evenings, not just business hours", "Monday to Friday, 8am to 9pm, so you don't have to take a day off work."),
    ("One call for the whole list", "Carpentry, paint, plumbing and electrical repairs handled by one person, instead of four different contractors."),
]
rows = [perks[:3], perks[3:]]
smart = h2("A smarter way to hire a handyman") + p(
    "Most handymen still run on paper estimates and phone tag. We built our own tools so you don't have to chase anyone.", align="center")
for r in rows:
    smart += columns([h3(t, size="20px") + p(d) for t, d in r], margin="40px")
smart += buttons(button("Create your free home account", PORTAL))
smart = group("#f2f2f2", "#000000", smart)

# ---- 3. Realtors ----
realtor_steps = [
    ("Upload the inspection", "Send us the report PDF and photos from your phone."),
    ("Get an itemized estimate", "Every finding is turned into a repair line, marked must-fix, recommended or cosmetic."),
    ("Your client signs, we fix", "Your client approves online. You follow progress against the repair deadline."),
]
realtor = (p("FOR REALTORS", color="#bbbbbb", align="center", size="14px")
           + h2("Inspection repairs, without the runaround", color="#ffffff")
           + p("Closing on a deadline? Upload the home inspection and get an itemized repair estimate your buyer or seller can approve from their phone.", color="#d9d9d9", align="center")
           + columns([h3(t, color="#ffffff", size="20px") + p(d, color="#d9d9d9") for t, d in realtor_steps], margin="40px")
           + buttons(button("Realtor login / sign up", PORTAL, dark=False), button("Call (314) 941-4573", "tel:+13149414573", outline_white=True)))
realtor = group("#000000", "#ffffff", realtor, link_white=True)

# ---- 4. Reviews + FAQ ----
faq_items = [
    ("Are quotes really free?", "Yes. Tell us about the job and we'll send a written estimate at no charge."),
    ("What areas do you serve?", "Lake Wylie, Clover, York, Belmont and Cramerton, plus nearby. If you're close by, just ask."),
    ("What are your hours?", "Monday to Friday, 8am to 9pm. Evening appointments are no problem."),
    ("Is my job too small?", "Small jobs are welcome. Put the whole to-do list in one request and we'll knock it out in one visit."),
    ("Do you handle electrical and plumbing?", "We handle repairs like fixtures, fans, outlets, switches, faucets, toilets and disposals. For bigger work like panels, new circuits or gas lines, we'll point you to a licensed specialist."),
    ("How do I approve an estimate?", "You get a link by text or email. Open it on your phone, review the line items, sign with your finger and suggest times that work for you."),
    ("Can I just send photos?", "Yes. Photos help us price the job faster. Mention them on the quote form and text them to (314) 941-4573."),
    ("What is the home account?", "A free login where you can see your past jobs and receipts, keep your home's details, set up maintenance reminders and request new work."),
]
faq = (h2("Questions, answered")
       + "".join(details(q, E(a)) for q, a in faq_items)
       + buttons(button("Read our Google reviews", GOOGLE)))
faq = group("#ffffff", "#000000", faq, width="760px")

if __name__ == "__main__":
    sections = "\n\n".join([how, smart, realtor, faq])
    open("/home/claude/repo/public/wp/home-sections.html", "w").write(sections)
    print(len(sections))
