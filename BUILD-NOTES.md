# obidosguide.com: build notes (22 Dec 2026)

Rebuild: `pip install markdown pillow && python3 build.py && python3 tools/qa.py public`

| Item | Value |
|---|---|
| Guide | obidost1, Bókun experience 1050678, 25 stops, about 1 h of audio, €9.99 |
| Bókun booking channel | obidosguide.com, id 466121, UUID 600a6214-de5c-4d67-97dd-06cfbd2dc56a |
| Languages | EN (root), ES, DE, IT: the only languages of the guide |
| Cross-sell | Lisbon, Coimbra, Porto on every page; Belém and sangimignanoguide.com on the home page |
| Other guides | open the same Bókun window: Lisbon 907069, Coimbra 979539, Porto 989418, Belém 889533 (never a touringbee.com product link) |
| Partners | GetYourGuide l675 (partner 0M4BUCG), Booking (aid 1437498) |
| Cloudflare | build output directory `public`, no build command needed |

## Live since 22 Dec 2026
- Cloudflare Worker `obidosguide-com` (static assets from ./public) auto-deploys on push to main.
- Zone obidosguide.com, NS nile/opal.ns.cloudflare.com set at Namecheap. AI crawlers allowed.
- The site is attached by the Worker route `obidosguide.com/*`, not by a custom domain: the two imported Namecheap
  parking records (A 192.64.119.94, CNAME www) are still in DNS, proxied. They are only placeholders for the route
  and the www redirect. Do not delete them without adding obidosguide.com as a Worker custom domain.
- Redirect rule www -> root (301, query string kept); Always Use HTTPS on.
- Checked live: 36 sitemap URLs return 200, 404 page works, Bokun modal opens on the first click (desktop, ES).

## Not done
- Zaraz / GA4 with consent banner, Search Console.
- First-tap test of the Bokun modal on a real phone and a real test order.

## Check again
| When | What |
|---|---|
| January 2027 | Remove or update Vila Natal 2026/27; look for the official 2027 Chocolate Festival dates |
| Spring 2027 | Bus timetable and fares (source: Rodoviária do Oeste, valid from 6 Oct 2026); train works on the Oeste line |
| June 2027 | Medieval Market prices and hours (15-25 July 2027; prices on the site are from 2026) |
| Yearly | Museum and church hours, tour price ranges |

## Unconfirmed, worded with care
- Parking prices (drivers' reports, no official tariff); museum entry (no tariff published);
  a closed wall section near the south gate (one 2026 guide only); free walking tours (no fixed times).
- Visitor observations come from the TouringBee knowledge base and are always attributed to visitors.
  Replace with the team's own observations where available.
