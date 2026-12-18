import csv
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path

random.seed(17)
out = Path("data/sample_transactions.csv")
out.parent.mkdir(exist_ok=True)
fields = [
    "external_id",
    "amount",
    "currency",
    "merchant_id",
    "customer_id",
    "country",
    "channel",
    "occurred_at",
]
now = datetime.now(timezone.utc)
with out.open("w", newline="", encoding="utf-8") as handle:
    writer = csv.DictWriter(handle, fieldnames=fields)
    writer.writeheader()
    for i in range(250):
        amount = round(random.uniform(100, 12000), 2)
        if i in {23, 89, 177}:
            amount = round(random.uniform(70000, 150000), 2)
        writer.writerow(
            {
                "external_id": f"SAMPLE-{i:05d}",
                "amount": amount,
                "currency": "INR",
                "merchant_id": f"MERCHANT-{random.randint(1, 25):03d}",
                "customer_id": f"CUSTOMER-{random.randint(1, 100):03d}",
                "country": "IN",
                "channel": random.choice(["CARD", "UPI", "NETBANKING"]),
                "occurred_at": (now - timedelta(minutes=random.randint(0, 100000))).isoformat(),
            }
        )
print(f"Wrote {out}")
