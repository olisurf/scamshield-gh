"""Build data/gh_messages.csv: Ghana-specific scam and normal messages.

These are SYNTHETIC examples written from publicly described scam patterns in
Ghana (MoMo reversal scams, fake receipts, PIN/OTP theft, fake promos, SIM and
Ghana Card threats, loan/job fees, "new number" impersonation) plus everyday
messages. Every row records its template id so evaluation can hold out whole
templates and not just reworded copies.

Run:  python scripts/build_gh_dataset.py
"""
import csv
import random
from pathlib import Path

rng = random.Random(42)
OUT = Path(__file__).resolve().parent.parent / "data" / "gh_messages.csv"

NAMES = ["Kwame Mensah", "Ama Owusu", "Kofi Boateng", "Akosua Asante", "Yaw Darko", "Abena Addo", "Kojo Appiah",
         "Efua Quaye", "Kwabena Ofori", "Adwoa Sarpong", "Nana Agyeman", "Esi Badu", "Kwesi Amoah", "Afia Nyarko",
         "Selorm Agbeko", "Delali Tetteh", "Ibrahim Mahama", "Fatima Issah", "Eric Ansah", "Grace Osei"]
FIRST = [n.split()[0] for n in NAMES]
NETS = ["MTN", "Telecel", "AT"]
WALLET = {"MTN": "MoMo", "Telecel": "Telecel Cash", "AT": "AT Money"}
PREFIX = ["024", "054", "055", "059", "020", "050", "026", "027", "057"]
SHORT = ["bit.ly/", "tinyurl.com/", "cutt.ly/", "rb.gy/"]
DOMAINS = ["mtn-momo-verify", "momo-gh-promo", "telecel-reward", "ghanacard-update", "gh-loan-fast", "nla-winners-gh",
           "gcb-secure-login", "ecg-refund-gh", "jobs-ghana-now"]
TLD = [".xyz", ".top", ".online", ".site", ".click", ".info"]


def phone():
    return f"{rng.choice(PREFIX)}{rng.randint(1000000, 9999999)}"


def spaced_phone():
    p = phone()
    return f"{p[:3]} {p[3:6]} {p[6:]}"

# made-up local businesses for normal adverts (the reported Swyftstay text is kept out, so the test stays honest)
BIZ = [("Campus Rooms", "campusrooms"), ("Kente Corner", "kentecorner"), ("Auntie Esi's Kitchen", "auntieesis"),
       ("Bloom Hair Studio", "bloomhair"), ("Legon Books", "legonbooks"), ("Afia's Closet", "afiascloset"),
       ("Jollof Hub", "jollofhub"), ("Nkwa Pharmacy", "nkwapharmacy"), ("Accra Fit Gym", "accrafit"),
       ("PrintPoint", "printpoint"), ("Sankofa Tours", "sankofatours"), ("Greenleaf Farms", "greenleaffarms"),
       ("TechFix Ghana", "techfixgh"), ("Hostel Hunt", "hostelhunt")]


def money(lo, hi, step=10):
    v = rng.randrange(lo, hi, step)
    return rng.choice([f"GHS {v}", f"GHS {v}.00", f"GH₵{v}", f"GHC {v:,}", f"{v} cedis", f"GHS{v:,}.00"])


def link():
    if rng.random() < 0.5:
        return "https://" + rng.choice(SHORT) + "".join(rng.choice("abcdefghjkmnpqrstuvwxyz23456789") for _ in range(6))
    return "http://" + rng.choice(DOMAINS) + rng.choice(TLD) + rng.choice(["", "/claim", "/verify", "/login", "/update"])


def tx():
    return f"{rng.randint(10000000000, 99999999999)}"


def bal():
    return f"GHS {rng.randint(1, 4000)}.{rng.randint(10, 99)}"


def net():
    return rng.choice(NETS)


# ----- scam templates ---------------------------------------------------------
SCAM = {
    "reversal_plea": lambda: rng.choice([
        f"Hello please I mistakenly sent {money(100, 900)} to your {WALLET[net()]} number. Kindly send it back to {phone()}. God bless you",
        f"Good evening, I sent {money(200, 1500)} to your number by mistake, it was meant for my mother's hospital bill. Please reverse it to {phone()} I beg you",
        f"Bro abeg I wrongly transferred {money(50, 600)} into your momo. Please return it to {phone()} before 6pm, the money is for my school fees",
        f"Please madam the {money(300, 2000)} I sent was a mistake. Kindly send it back through {phone()}. I will be grateful",
    ]),
    "fake_receipt": lambda: (lambda n, a: rng.choice([
        f"Payment received for {a} from {rng.choice(NAMES).upper()}. Current Balance: {bal()}. Reference: {rng.choice(['school fees', 'payment', 'rent'])}. Transaction ID: {tx()}. Please I sent it by mistake, kindly send it back to {phone()}",
        f"Cash In received for {a} from {rng.choice(NAMES).upper()}. Current Balance: {bal()}. Transaction ID: {tx()}. Please call {phone()} if this was sent in error",
        f"{WALLET[n]}: You have received {a} from {rng.choice(NAMES).upper()} {phone()}. Your new balance is {bal()}. Fee charged: GHS 0.00. Trans ID {tx()}",
    ]))(net(), money(200, 3000)),
    "pin_otp_request": lambda: rng.choice([
        f"{net()} MoMo: Dear customer, your wallet has been selected for an upgrade. Reply with your MoMo PIN to complete the process or your account will be blocked",
        f"Your {WALLET[net()]} account will be suspended today due to incomplete registration. Call {phone()} and give the agent your PIN and the code you receive",
        f"Hello, this is {net()} customer care. We sent you a verification code by mistake. Please send me the 6 digit code to avoid your line being deactivated",
        f"Dear valued customer, to receive your bonus please dial *170# and enter {phone()} then your PIN to confirm. Offer ends today",
        f"Please share the OTP sent to your phone with our agent on {phone()} to unlock your frozen {WALLET[net()]} wallet",
    ]),
    "promo_winner": lambda: rng.choice([
        f"Congratulations!!! Your number has won {money(2000, 50000, 500)} in the {net()} {rng.choice(['Anniversary', 'Customer Appreciation', 'Christmas', 'Independence Day'])} Promo. Call {phone()} to claim your prize",
        f"{net()} PROMO: You are among our lucky winners of {money(5000, 30000, 1000)} and a brand new iPhone. Pay a processing fee of {money(50, 300)} to {phone()} to receive your prize",
        f"NLA: Your number won {money(10000, 100000, 1000)} in this week's draw. To claim, send your Ghana Card number and pay {money(100, 500)} tax to {phone()}",
        f"Dear lucky winner, you have won a Toyota Corolla in the {net()} Mega Draw. Visit {link()} to claim before midnight",
    ]),
    "sim_ghanacard": lambda: rng.choice([
        f"NCA ALERT: Your SIM card will be blocked in 24 hours because it is not linked to your Ghana Card. Update now at {link()}",
        f"Final notice: your {net()} line will be deactivated today. Verify your Ghana Card details here {link()} to avoid disconnection",
        f"Your SIM re-registration is incomplete. Send your Ghana Card number, date of birth and MoMo PIN to {phone()} to keep your line active",
    ]),
    "loan_fee": lambda: rng.choice([
        f"Get an instant loan of {money(2000, 20000, 500)} with no collateral! Approved in 10 minutes. Pay a processing fee of {money(50, 300)} to {phone()} to receive your money",
        f"Congratulations, your loan of {money(5000, 15000, 500)} has been approved. To release the funds, send insurance fee of {money(100, 400)} to {WALLET[net()]} {phone()}",
        f"QUICK LOAN GH: borrow up to {money(1000, 10000, 500)} today. No documents needed. Apply at {link()} and pay registration {money(20, 150)}",
    ]),
    "job_fee": lambda: rng.choice([
        f"We are recruiting for {rng.choice(['Shoprite', 'a mining company', 'an NGO', 'Ghana Airport Company'])}. Salary {money(3000, 9000, 100)} monthly. Pay {money(100, 400)} for your interview form to {phone()}",
        f"Job alert: work from home and earn {money(500, 3000, 50)} daily just liking videos. Register with {money(50, 200)} at {link()}",
        f"Congratulations you have been shortlisted for the {rng.choice(['army', 'police', 'immigration', 'nursing'])} recruitment. Pay {money(300, 1500, 50)} to {phone()} to secure your slot",
    ]),
    "new_number_family": lambda: rng.choice([
        f"Mum it's me, I lost my phone so this is my new number. Please send me {money(200, 1000)} urgently, I will explain later",
        f"Hello Daddy this is {rng.choice(FIRST)}, my phone fell in water. Save this new number. Please send {money(300, 1500)} to it now, it is an emergency",
        f"Charley it's {rng.choice(FIRST)}, I'm using a friend's phone. I'm stranded at {rng.choice(['Kaneshie', 'Circle', 'Madina', 'Tema station'])}. Send me {money(100, 500)} quick, don't call I'll explain",
    ]),
    "fake_bank_utility": lambda: rng.choice([
        f"{rng.choice(['GCB', 'Ecobank', 'Absa', 'Fidelity', 'CalBank'])}: Your account has been suspended due to unusual activity. Log in at {link()} to restore access",
        f"ECG: You are due a refund of {money(100, 900)} for overbilling. Claim it at {link()} with your meter number and MoMo PIN",
        f"GRA: You have an unpaid tax penalty. Pay {money(200, 2000)} to {phone()} today to avoid arrest",
    ]),
    "investment_double": lambda: rng.choice([
        f"Invest {money(500, 2000)} today and receive {money(5000, 20000, 500)} in 7 days guaranteed. Join our WhatsApp group {link()}",
        f"Double your money in 48 hours with our forex/crypto trading. Send {money(200, 3000)} to {phone()} and start earning",
        f"Hello dear, I am an account manager. Our members made 300% profit this month. Minimum deposit {money(500, 1500)}. Message me on {phone()}",
    ]),
}

# ----- normal (ham) templates -------------------------------------------------
HAM = {
    "real_receipt": lambda: rng.choice([
        f"Payment received for {money(20, 900)} from {rng.choice(NAMES).upper()}. Current Balance: {bal()}. Available Balance: {bal()}. Reference: {rng.choice(['school fees', 'payment', 'rent', 'food', 'transport'])}. Transaction ID: {tx()}. TRANSACTION FEE: 0.00",
        f"Cash In received for {money(20, 900)} from {rng.choice(NAMES).upper()}. Current Balance: {bal()}. Transaction ID: {tx()}.",
        f"Payment for {money(10, 300)} to {rng.choice(NAMES).upper()} was successful. Current Balance: {bal()}. Transaction ID: {tx()}. Fee charged: GHS 0.50",
        f"Your payment of {money(20, 200)} to ECG PREPAID has been completed. Token: {rng.randint(1000, 9999)}-{rng.randint(1000, 9999)}-{rng.randint(1000, 9999)}. Thank you",
        f"You have bought {rng.choice(['2GB', '5GB', '10GB'])} data for {money(10, 60, 5)}. Your new balance is {bal()}.",
    ]),
    "legit_otp": lambda: rng.choice([
        f"Your verification code is {rng.randint(100000, 999999)}. Do not share this code with anyone, including staff.",
        f"{rng.randint(100000, 999999)} is your login code. It expires in 5 minutes. Never share it.",
        f"Use {rng.randint(1000, 9999)} to confirm your Jumia order. We will never ask for this code by phone.",
    ]),
    "legit_promo": lambda: rng.choice([
        f"{net()}: Enjoy more data this weekend. Dial *138# to buy bundles. Terms apply.",
        f"Shoprite: Fresh deals this week on rice and cooking oil in all stores. Visit us today.",
        f"Your {net()} bill for this month is {money(20, 200, 5)}. Pay by dialling the official short code. Thank you for choosing us.",
    ]),
    # Real businesses advertise with links too. Without these, "has a link" alone looked like a scam.
    "legit_business_ad": lambda: (lambda biz, site: rng.choice([
        f"Need a {rng.choice(['room', 'apartment', 'place to stay'])} near campus? Browse listings at https://{site}.com. Follow us on https://www.instagram.com/{site}/",
        f"{biz}: New arrivals in store this week. Shop online at https://www.{site}.com or visit our {rng.choice(['Osu', 'East Legon', 'Madina', 'Spintex', 'Kumasi'])} branch.",
        f"Hungry? Order from {biz} at https://{site}.com.gh and get it delivered on campus. Find us on Instagram @{site}",
        f"{biz} is now open in {rng.choice(['Osu', 'East Legon', 'Madina', 'Legon', 'Adenta'])}. See our menu at https://www.{site}.com and book a table. Thank you for your support!",
        f"Thank you for visiting {biz}. Tell us how we did: https://{site}.com/feedback. Have a lovely week.",
        f"{biz}: Our weekend sale is on. Browse the catalogue at https://www.{site}.com.gh/shop or follow https://www.instagram.com/{site}",
        f"Get to know {biz}! Check out https://{site}.com and https://www.facebook.com/{site} for updates. Reply STOP to opt out.",
        f"Join us for {biz}'s open day this Saturday at 10am. Details and directions: https://{site}.com/events",
    ]))(*rng.choice(BIZ)),
    "everyday_chat": lambda: rng.choice([
        f"Charley I'll be at JQB by 2, wait for me",
        f"Mum I've arrived safely, will call you in the evening",
        f"Are we still meeting for the group work at the library tomorrow?",
        f"{rng.choice(FIRST)} please bring my charger when you're coming",
        f"The DCIT lecture has been moved to NNB2 at 10am",
        f"Happy birthday {rng.choice(FIRST)}! God bless you, enjoy your day",
        f"Did you see the news about the match? Black Stars did well",
        f"I'm at the market now, do you need anything?",
        f"Church starts at 9 tomorrow, don't be late",
        f"Thank you for the food yesterday, it was very nice",
    ]),
    "family_money_real": lambda: rng.choice([
        f"Daddy please I need {money(50, 300)} for my hostel fees this week, I'll show you the receipt",
        f"I've sent you {money(50, 500)} for transport, let me know when you receive it",
        f"Sister please lend me {money(50, 200)}, I'll pay you back on Friday after I get paid",
        f"Received your {money(50, 500)}, thank you very much",
    ]),
    "work_school": lambda: rng.choice([
        f"Reminder: assignment is due on Friday. Submit on Sakai before 11:59pm.",
        f"Your appointment at the clinic is confirmed for Tuesday at 9am.",
        f"Meeting moved to 3pm, same venue. Please confirm you can make it.",
        f"Your parcel has arrived at our Accra Mall branch. Bring your ID to collect.",
        f"Lecture for {rng.choice(['DCIT 211', 'MATH 223', 'CBAS 210', 'DCIT 203'])} is cancelled today. Check Sakai for the next date.",
        f"Your exam slip is ready. Collect it from the department office between 9am and 3pm.",
        f"Dear parent, PTA meeting is on Saturday at 10am in the school hall.",
        f"Hi {rng.choice(FIRST)}, the client approved the design. Let's start on Monday.",
        f"Your {rng.choice(['Bolt', 'Uber', 'Yango'])} driver {rng.choice(FIRST)} is arriving in {rng.randint(2, 9)} minutes.",
        f"Thank you for shopping at {rng.choice(['Melcom', 'Shoprite', 'Game', 'MaxMart'])}. Your receipt total is {money(20, 600)}.",
        f"Hospital reminder: your review appointment is on {rng.choice(['Monday', 'Tuesday', 'Thursday'])} at {rng.randint(8, 11)}am.",
    ]),
}


def main():
    rows = []
    for label, tmpl in (("scam", SCAM), ("ham", HAM)):
        for tid, fn in tmpl.items():
            n = 42 if label == "scam" else 120 if tid == "legit_business_ad" else 36
            seen = set()
            for _ in range(n * 4):
                t = fn()
                if t in seen:
                    continue
                seen.add(t)
                rows.append({"text": t, "label": label, "template": tid, "source": "synthetic-gh"})
                if len([r for r in rows if r["template"] == tid]) >= n:
                    break
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["text", "label", "template", "source"])
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {len(rows)} rows to {OUT}")
    for lab in ("scam", "ham"):
        print(lab, sum(r["label"] == lab for r in rows))


if __name__ == "__main__":
    main()
