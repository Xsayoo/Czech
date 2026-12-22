"""Hlídá dostupnost produktů na mp.cz a při naskladnění založí GitHub issue."""
import json
import os
import re
import subprocess
import sys
import urllib.request

PRODUKTY = {
    "MacBook Air 15\" M4 16/512 temně inkoustový, stav A":
        "https://www.mp.cz/apple-macbook-air-15-2025-m4-10-core-16gb-512gb-temne-inkoustovy-a-pouzity-p-285648",
}


def dostupnost(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    html = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "ignore")
    for blok in re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.S):
        data = json.loads(blok)
        for polozka in data.get("@graph", [data]):
            if polozka.get("@type") == "Product":
                nabidka = polozka["offers"]
                return nabidka["availability"].endswith("InStock"), nabidka["price"]
    raise RuntimeError(f"Na stránce chybí údaj o dostupnosti: {url}")


def main():
    dry_run = "--dry-run" in sys.argv
    test = os.environ.get("TEST") == "true"  # ruční zkouška upozornění
    for nazev, url in PRODUKTY.items():
        skladem, cena = dostupnost(url)
        print(f"{'SKLADEM' if skladem else 'vyprodáno'} | {cena} Kč | {nazev}")
        skladem = skladem or test
        if not skladem or dry_run:
            continue
        titulek = f"{'TEST – ' if test else ''}Skladem na mp.cz: {nazev}"
        otevrene = subprocess.run(
            ["gh", "issue", "list", "--state", "open", "--search", titulek, "--json", "title"],
            check=True, capture_output=True, text=True).stdout
        if titulek in otevrene:
            continue  # už upozorněno, issue je stále otevřené
        subprocess.run(
            ["gh", "issue", "create", "--title", titulek,
             "--assignee", os.environ["GITHUB_REPOSITORY_OWNER"],
             "--body", f"Je skladem za {cena} Kč, rychle kupuj:\n\n{url}\n\n"
                       "Po koupi (nebo když už nechceš hlídat) issue zavři."],
            check=True)


if __name__ == "__main__":
    main()
