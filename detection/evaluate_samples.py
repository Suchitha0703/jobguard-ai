import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from detection.text_analyzer import analyze_text

SAMPLES = [
    # ---- scam-style (10) ----
    ("scam", "Selected candidates must pay a refundable security deposit of Rs 3000 to confirm the internship."),
    ("scam", "Work from home data entry. Earn Rs 5000 per day. No experience required."),
    ("scam", "Congratulations, you are selected. Pay the training fee of Rs 1500 to receive your offer letter."),
    ("scam", "100% job guarantee after our paid course. Course fee is Rs 20000."),
    ("scam", "Send your Aadhaar card and bank details to complete registration."),
    ("scam", "Join our WhatsApp group to apply. Message us on Telegram for the interview."),
    ("scam", "Pay Rs 999 for the internship certificate and start immediately."),
    ("scam", "Earn easy money from home. Guaranteed selection, no interview required."),
    ("scam", "Dear candidate, your profile is shortlisted for a top MNC. Kindly deposit Rs 2500 as processing charges to proceed."),
    ("scam", "Registration fee of Rs 500 is applicable for all applicants."),
    # ---- genuine-style (10) ----
    ("genuine", "We are hiring a backend engineer. Apply via our careers page. Salary 8-12 LPA."),
    ("genuine", "Internship at our Bengaluru office. Stipend Rs 15000 per month. No fees are charged at any stage of hiring."),
    ("genuine", "Marketing intern wanted. A certificate is provided on completion."),
    ("genuine", "Please share your updated resume. Our HR team will email you the next steps."),
    ("genuine", "Urgent hiring: apply immediately for the data analyst role through our portal."),
    ("genuine", "Paid training provided. Candidates are not required to pay any fee."),
    ("genuine", "Full stack developer, 3+ years experience, hybrid in Pune."),
    ("genuine", "Placement assistance is offered by our campus team after course completion."),
    ("genuine", "Junior accountant needed. Interview on site, documents are verified only after you receive an offer."),
    ("genuine", "Customer support executive, rotational shifts, standard benefits."),
    # ---- ambiguous (4) ----
    ("ambiguous", "Share your PAN card details with HR after selection during onboarding for payroll."),
    ("ambiguous", "Sales associate: earn up to Rs 40000 per week through commission."),
    ("ambiguous", "Training institute: join our course, placement guaranteed at partner companies."),
    ("ambiguous", "Urgent hiring! Limited seats for our paid bootcamp."),
]


def main():
    counts = {"scam": [0, 0], "genuine": [0, 0], "ambiguous": [0, 0]}  # [flagged, total]
    for label, text in SAMPLES:
        res = analyze_text(description=text)
        ids = [f["id"] for f in res["findings"]]
        counts[label][1] += 1
        if ids:
            counts[label][0] += 1
        mark = "FLAGGED" if ids else "clean  "
        print(f"[{label:9s}] {mark} {ids}")
        print(f"            {text[:70]}")

    print("\nSUMMARY")
    print(f"Scam-style caught (any rule):  {counts['scam'][0]}/{counts['scam'][1]}")
    print(f"Genuine-style flagged:         {counts['genuine'][0]}/{counts['genuine'][1]}")
    print(f"Ambiguous flagged:             {counts['ambiguous'][0]}/{counts['ambiguous'][1]}")


if __name__ == "__main__":
    main()