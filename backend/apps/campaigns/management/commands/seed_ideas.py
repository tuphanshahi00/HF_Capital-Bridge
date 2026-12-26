"""Add starter project ideas based on everyday needs in Nepal. Safe to run again; --remove deletes them."""
import hashlib
import struct
import uuid
import zlib
from datetime import timedelta
from decimal import Decimal
from pathlib import Path

from django.conf import settings
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from apps.accounts.models import User
from apps.campaigns.models import Campaign, CampaignBudgetItem, CampaignFAQ, CampaignMedia, CampaignMilestone

OWNER_EMAIL = "sample-ideas@capitalbridge.invalid"
NOTE = ("This is a starter idea published by Capital Bridge to show what a project can look like. "
        "No team is raising money for it yet and it does not accept contributions.")

# (slug, category, location, title, summary, story, goal NPR, [(budget item, share %)], [milestones])
IDEAS = [
    ("village-school-library", "education", "Dolakha", "A reading room for a hill school",
     "Nepali and English books, shelves and a trained volunteer for a school without a library.",
     "Many rural schools have textbooks but little else to read. This idea sets up one bright room with age-wise books and a weekly reading hour that teachers and parents run together.",
     350000, [("Books in Nepali and English", 50), ("Shelves, mats and lighting", 30), ("Librarian training", 20)],
     ["Choose the school and room", "Buy and catalogue books", "Start the weekly reading hour"]),
    ("girls-stem-lab", "education", "Surkhet", "Weekend science lab for girls",
     "Hands-on electronics and science sessions for girls in grades 8 to 10.",
     "Practical science equipment is scarce in many community schools. A shared weekend lab lets students build circuits, test water and learn from women working in science.",
     480000, [("Lab kits and tools", 45), ("Mentor travel and stipends", 35), ("Snacks and materials", 20)],
     ["Recruit mentors", "Set up the lab", "Run a twelve-week course"]),
    ("mobile-health-camp", "health", "Jumla", "Mobile health camps for remote wards",
     "Quarterly screening for blood pressure, diabetes and women's health close to home.",
     "Reaching a health facility can take hours on foot in mountain districts. Camps run with local health posts catch common conditions early and refer people who need follow-up care.",
     900000, [("Medical supplies", 40), ("Health worker travel", 35), ("Screening equipment", 25)],
     ["Agree the plan with the health post", "Hold the first camp", "Review referrals"]),
    ("menstrual-health-kits", "health", "Achham", "Reusable pad kits and period education",
     "Locally stitched reusable pads plus honest sessions for students and parents.",
     "Cost and stigma still keep some girls away from class during their periods. Local tailors make the kits while health educators run sessions for students, parents and teachers.",
     320000, [("Fabric and stitching", 55), ("Health educator sessions", 30), ("Distribution", 15)],
     ["Train local tailors", "Run school sessions", "Collect feedback after three months"]),
    ("spring-water-revival", "environment", "Kavrepalanchok", "Bring drying village springs back",
     "Recharge ponds, planting and source protection for springs that households depend on.",
     "Across the mid-hills many springs run low in the dry season. Residents map their sources, dig recharge ponds uphill and measure flow each month to see what works.",
     750000, [("Recharge ponds and labour", 55), ("Native saplings", 25), ("Flow monitoring", 20)],
     ["Map springs", "Build ponds before the monsoon", "Measure dry-season flow"]),
    ("plastic-road-collection", "environment", "Pokhara", "Lakeside plastic collection and sorting",
     "Sorting bins, a collection cart and fair pay for waste workers around the lake.",
     "Visitors and businesses create more mixed waste than is easily handled. Separating it at source keeps plastic out of the water and gives recyclers cleaner material to buy.",
     420000, [("Sorting bins", 30), ("Electric collection cart", 45), ("Worker safety gear", 25)],
     ["Sign up lakeside businesses", "Place bins", "Publish monthly collected weight"]),
    ("women-dhaka-weaving", "livelihood", "Terhathum", "Dhaka weaving cooperative for women",
     "Looms, design training and direct sales for home-based weavers.",
     "Dhaka cloth is widely loved, yet home weavers often sell through several middlemen. Shared looms and an online catalogue help them keep more of the price.",
     600000, [("Looms and yarn", 60), ("Design and costing training", 25), ("Catalogue and packaging", 15)],
     ["Form the group", "Install looms", "Take the first direct orders"]),
    ("orange-solar-dryer", "livelihood", "Syangja", "Solar dryers for unsold fruit",
     "Turn surplus oranges and other fruit into dried products that keep for months.",
     "At harvest, fruit prices drop and some of the crop is wasted. Shared solar dryers and food-safety training let farming families sell later at a better price.",
     520000, [("Solar dryers", 60), ("Food safety training and testing", 25), ("Packaging", 15)],
     ["Build two dryers", "Train the producers", "Test and sell the first batch"]),
    ("community-hall-repair", "community", "Sindhupalchok", "Repair a shared community hall",
     "A safe roof, toilets and solar lights for meetings, classes and emergencies.",
     "A community hall is often the only large sheltered space in a village. Repairs would be designed with a qualified engineer and carried out by local masons.",
     850000, [("Roof and structure", 55), ("Toilets and water", 30), ("Solar lighting", 15)],
     ["Engineer's safety check", "Repair works", "Hand over to the user committee"]),
    ("senior-day-centre", "community", "Bhaktapur", "A day centre for older neighbours",
     "A warm place for meals, light exercise and company while families are at work.",
     "Many older people spend long days alone when family members work away. A small centre run with neighbours offers company, a meal and regular health checks.",
     540000, [("Room fit-out", 40), ("Meals for six months", 40), ("Activity materials", 20)],
     ["Find a ground-floor space", "Open three days a week", "Ask members what to change"]),
    ("folk-music-archive", "arts", "Lamjung", "Record the songs elders still remember",
     "A free audio archive of local folk music, with lessons for young musicians.",
     "Some songs live only in the memory of older performers. With their permission, young people record them, write down the context and learn to play them.",
     300000, [("Recording equipment", 40), ("Performer honorariums", 40), ("Youth workshops", 20)],
     ["Meet performers and agree consent", "Record sessions", "Publish the archive"]),
    ("offline-learning-box", "technology", "Humla", "Offline learning server for schools",
     "A low-power box that serves lessons and videos over local Wi-Fi without internet.",
     "Where internet is slow or missing, a small computer can share openly licensed lessons with tablets and phones nearby. A local teacher is trained to maintain it.",
     460000, [("Server and tablets", 60), ("Solar power backup", 25), ("Teacher training", 15)],
     ["Assemble and test the box", "Install at one school", "Add requested lessons"]),
    ("farm-weather-sms", "technology", "Chitwan", "Weather and pest alerts by SMS",
     "Simple Nepali-language alerts that work on basic phones.",
     "Sudden rain or a pest outbreak can damage a season's work. Local sensors and public forecasts feed short messages that farmers can read on any phone.",
     400000, [("Weather sensors", 35), ("Software and SMS costs", 45), ("Farmer onboarding", 20)],
     ["Build the alert service", "Pilot with fifty farmers", "Check which alerts helped"]),
    ("monsoon-flood-kits", "emergency", "Saptari", "Flood readiness kits before the monsoon",
     "Dry-storage kits, first aid and an evacuation plan for low-lying households.",
     "Monsoon flooding returns to many Terai settlements. Preparing before the rains with stored essentials and practised routes is better than waiting for relief.",
     680000, [("Household kits", 65), ("First aid and drills", 20), ("Raised storage", 15)],
     ["List vulnerable households", "Distribute kits", "Run an evacuation drill"]),
    ("fire-response-volunteers", "emergency", "Mustang", "Equip volunteer fire responders",
     "Extinguishers, protective gear and training where a fire engine is far away.",
     "In tightly built settlements a small fire can spread before outside help arrives. Trained volunteers with basic equipment can act in the first minutes.",
     560000, [("Extinguishers and hoses", 45), ("Protective gear", 35), ("Training", 20)],
     ["Form the volunteer team", "Buy equipment", "Complete fire training"]),
]

COLOURS = {"education": (52, 84, 140), "health": (150, 62, 72), "environment": (34, 105, 82), "livelihood": (150, 104, 36),
           "community": (86, 78, 130), "arts": (132, 62, 112), "technology": (32, 98, 120), "emergency": (156, 82, 40)}


def cover_png(slug, category, width=1200, height=750):
    """Draw a simple layered-hills cover in the category colour (standard library only)."""
    base = COLOURS[category]
    seed = hashlib.sha256(slug.encode()).digest()

    def shade(amount):
        target = 255 if amount > 0 else 0
        return bytes(int(c + (target - c) * abs(amount)) for c in base)

    ridges = []
    for layer in range(3):
        left, peak, right = (seed[layer * 3 + i] for i in range(3))
        top = height * (0.38 + layer * 0.17)
        points = [(0, top + left / 3), (width * (0.25 + peak / 510), top - 60 - peak / 4), (width, top + right / 3)]
        line = []
        for x in range(width):
            (x0, y0), (x1, y1) = points[:2] if x <= points[1][0] else points[1:]
            line.append(int(y0 + (y1 - y0) * (x - x0) / (x1 - x0)))
        ridges.append((line, shade(0.18 - layer * 0.28)))
    sky, sun = shade(0.62), shade(0.88)
    sun_x, sun_y, radius = 160 + seed[10] * 3, 150, 62
    rows = bytearray()
    for y in range(height):
        row = bytearray(sky * width)
        if abs(y - sun_y) <= radius:
            half = int((radius ** 2 - (y - sun_y) ** 2) ** 0.5)
            row[(sun_x - half) * 3:(sun_x + half) * 3] = sun * (half * 2)
        for line, colour in ridges:
            for x in range(width):
                if y >= line[x]:
                    row[x * 3:x * 3 + 3] = colour
        rows += b"\x00" + row

    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))

    header = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", zlib.compress(bytes(rows), 6)) + chunk(b"IEND", b"")


class Command(BaseCommand):
    help = "Publish starter project ideas with budgets, milestones and cover images."

    def add_arguments(self, parser):
        parser.add_argument("--covers", help="Folder of your own photos named <slug>.jpg/.png/.webp")
        parser.add_argument("--remove", action="store_true", help="Delete the starter ideas again")
        parser.add_argument("--yes", action="store_true", help="Required when DEBUG is off (live database)")

    def handle(self, *args, **options):
        if not settings.DEBUG and not options["yes"]:
            raise CommandError("DEBUG is off, so this may be your live database. Add --yes to continue.")
        folder = Path(options["covers"]) if options["covers"] else None
        if folder and not folder.is_dir():
            raise CommandError(f"Covers folder not found: {folder}")
        if options["remove"]:
            return self.remove()
        created = 0
        with transaction.atomic():
            owner, new_owner = User.objects.get_or_create(email=OWNER_EMAIL, defaults={"display_name": "Capital Bridge starter ideas"})
            if new_owner:
                owner.set_unusable_password()
                owner.save(update_fields=("password",))
            for index, idea in enumerate(IDEAS):
                if Campaign.objects.filter(slug=idea[0]).exists():
                    continue
                self.create(owner, index, folder, *idea)
                created += 1
        self.stdout.write(self.style.SUCCESS(f"Added {created} ideas, skipped {len(IDEAS) - created} that already exist."))

    def create(self, owner, index, folder, slug, category, location, title, summary, story, goal, budget, milestones):
        now, today = timezone.now(), timezone.localdate()
        campaign = Campaign.objects.create(
            creator=owner, slug=slug, category=category, location=location, title=title,
            short_description=summary, story=f"{story}\n\n{NOTE}", goal_amount=Decimal(goal),
            beneficiary_name=f"Residents of {location}", deadline=today + timedelta(days=120 + index * 5),
            status=Campaign.Status.PUBLISHED, published_at=now - timedelta(minutes=index),
            featured=index in (0, 4, 6),
        )
        for order, (label, share) in enumerate(budget):
            CampaignBudgetItem.objects.create(campaign=campaign, label=label, amount=Decimal(goal * share) / 100, sort_order=order)
        for order, step in enumerate(milestones):
            CampaignMilestone.objects.create(campaign=campaign, title=step, sort_order=order,
                                             due_date=today + timedelta(days=60 * (order + 1)), description=f"Planned step {order + 1}: {step.lower()}.")
        CampaignFAQ.objects.create(campaign=campaign, question="Can I contribute to this project?", answer=NOTE, is_public=True)
        own = next((p for p in (folder / f"{slug}{ext}" for ext in (".jpg", ".jpeg", ".png", ".webp")) if p.is_file()), None) if folder else None
        data = own.read_bytes() if own else cover_png(slug, category)
        suffix = own.suffix.lower() if own else ".png"
        name = f"{slug}{suffix}"
        media = CampaignMedia(
            campaign=campaign, kind=CampaignMedia.Kind.COVER, original_filename=name,
            mime_type={".png": "image/png", ".webp": "image/webp"}.get(suffix, "image/jpeg"),
            file_size=len(data), sha256=hashlib.sha256(data).hexdigest(), is_public=True,
            alt_text=title if own else f"Illustration of hills for {title}", uploaded_by=owner,
            client_upload_id=uuid.uuid5(uuid.NAMESPACE_URL, slug),
        )
        media.file.save(name, ContentFile(data), save=True)

    def remove(self):
        mine = Campaign.objects.filter(creator__email=OWNER_EMAIL, slug__in=[idea[0] for idea in IDEAS])
        files = [m.file for m in CampaignMedia.objects.filter(campaign__in=mine)]
        count = mine.count()
        with transaction.atomic():
            mine.delete()
        for file in files:
            file.delete(save=False)
        self.stdout.write(self.style.SUCCESS(f"Removed {count} starter ideas."))
