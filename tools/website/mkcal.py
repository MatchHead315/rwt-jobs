import json, datetime, hashlib
T = json.load(open("out/tasks.json"))
QUOTE = "https://runningwithtoolshandyman.com/request-a-quote/"
SITE = "https://runningwithtoolshandyman.com"
PAGEURL = {"home": SITE + "/the-ultimate-home-maintenance-checklist-a-comprehensive-guide-to-keeping-your-home-in-top-shape/",
  "kitchen": SITE + "/keeping-up-with-the-kitchen-maintenance-checklist/", "bathroom": SITE + "/keeping-up-with-the-bathroom-maintenance-checklist/",
  "laundry": SITE + "/keeping-up-with-the-laundry-room/", "outside": SITE + "/outside-and-yard-maintenance-checklist/", "safety": SITE + "/home-safety-checklist/"}
# label, first date, RRULE
FREQ = {
 "monthly":   ("Every month",                         "20261205", "FREQ=MONTHLY;BYDAY=1SA"),
 "quarterly": ("Every 3 months",                      "20270102", "FREQ=MONTHLY;INTERVAL=3"),
 "spring":    ("Every spring",                        "20270320", "FREQ=YEARLY"),
 "summer":    ("Every summer",                        "20270619", "FREQ=YEARLY"),
 "fall":      ("Every fall",                          "20271002", "FREQ=YEARLY"),
 "winter":    ("Every year, before freezing nights",  "20271113", "FREQ=YEARLY"),
 "yearly":    ("Once a year",                         "20270109", "FREQ=YEARLY"),
}
CONTACT = ("Need a hand? Running With Tools Handyman\n"
           "Call or text: (314) 941-4573\nEmail: RWThandy@gmail.com\n"
           f"Free quote: {QUOTE}\nServing Lake Wylie, Clover, York, Belmont and Cramerton, SC")
import re
def clean(t): return re.sub(r"<[^>]+>", "", t)
def esc(t): return t.replace("\\", "\\\\").replace(";", "\;").replace(",", "\\,").replace("\n", "\\n")
def fold(line):
    out, b = [], line.encode()
    while len(b) > 74:
        cut = 74
        while (b[cut] & 0xC0) == 0x80: cut -= 1
        out.append(b[:cut].decode()); b = b[cut:]
    out.append(b.decode())
    return "\r\n ".join(out)

out = {}
now = datetime.datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")
for slug, t in T.items():
    label, start, rrule = FREQ[t["freq"]]
    title = clean(t["title"])
    why = clean(t["why"])
    desc = f"{why}\n\nHow often: {label}\nChecklist: {PAGEURL[t['page']]}\n\n{CONTACT}"
    end = (datetime.date(int(start[:4]), int(start[4:6]), int(start[6:])) + datetime.timedelta(days=1)).strftime("%Y%m%d")
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Running With Tools Handyman//Home Maintenance//EN", "CALSCALE:GREGORIAN", "METHOD:PUBLISH",
             "BEGIN:VEVENT", f"UID:{slug}@runningwithtools", f"DTSTAMP:{now}", f"DTSTART;VALUE=DATE:{start}", f"DTEND;VALUE=DATE:{end}",
             f"RRULE:{rrule}", f"SUMMARY:{esc('Home maintenance: ' + title)}", f"DESCRIPTION:{esc(desc)}", f"URL:{PAGEURL[t['page']]}",
             "BEGIN:VALARM", "ACTION:DISPLAY", f"DESCRIPTION:{esc(title)}", "TRIGGER:PT9H", "END:VALARM",
             "END:VEVENT", "END:VCALENDAR"]
    open(f"/home/claude/repo/public/cal/{slug}.ics", "w", newline="").write("\r\n".join(fold(l) for l in lines) + "\r\n")
    out[slug] = {"title": title, "why": why, "freq": label, "start": start, "end": end, "rrule": rrule, "page": PAGEURL[t["page"]]}
json.dump(out, open("/home/claude/repo/public/cal/tasks.json", "w"), separators=(",", ":"))
print(len(out), "ics files")
