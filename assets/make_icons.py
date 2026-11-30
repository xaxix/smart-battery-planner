def svg(dark=False):
    body = "#E8EEF3" if dark else "#1F2D3A"
    badge_bg = "#1F2D3A" if dark else "#FFFFFF"
    ring = "#E8EEF3" if dark else "#1F2D3A"
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256" width="256" height="256">
  <defs>
    <linearGradient id="fill" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0" stop-color="#2E9D5B"/><stop offset="1" stop-color="#5CCB7E"/>
    </linearGradient>
    <linearGradient id="bolt" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#FFD54F"/><stop offset="1" stop-color="#FFA000"/>
    </linearGradient>
  </defs>
  <g transform="translate(4 -14)">
  <!-- battery body -->
  <rect x="22" y="62" width="180" height="112" rx="22" fill="none" stroke="{body}" stroke-width="14"/>
  <rect x="202" y="96" width="20" height="44" rx="7" fill="{body}"/>
  <!-- charge level: three cells -->
  <rect x="42" y="82" width="40" height="72" rx="8" fill="url(#fill)"/>
  <rect x="90" y="82" width="40" height="72" rx="8" fill="url(#fill)"/>
  <rect x="138" y="82" width="40" height="72" rx="8" fill="url(#fill)" opacity="0.35"/>
  <!-- bolt -->
  <path d="M118 70 L88 124 H110 L100 166 L144 106 H120 L134 70 Z" fill="url(#bolt)" stroke="{badge_bg}" stroke-width="5" stroke-linejoin="round"/>
  <!-- clock badge -->
  <circle cx="190" cy="186" r="50" fill="{badge_bg}"/>
  <circle cx="190" cy="186" r="40" fill="none" stroke="{ring}" stroke-width="10"/>
  <path d="M190 162 V188 L207 199" fill="none" stroke="#2E9D5B" stroke-width="10" stroke-linecap="round" stroke-linejoin="round"/>
  </g>
</svg>'''

def logo(dark=False):
    text = "#E8EEF3" if dark else "#1F2D3A"
    inner = svg(dark).split(">",1)[1].rsplit("</svg>",1)[0]
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 820 256" width="820" height="256">
  <g>{inner}</g>
  <text x="270" y="118" font-family="DejaVu Sans, Arial, sans-serif" font-weight="700" font-size="64" fill="{text}">Smart Battery</text>
  <text x="270" y="190" font-family="DejaVu Sans, Arial, sans-serif" font-weight="400" font-size="64" fill="#2E9D5B">Planner</text>
</svg>'''

FILES = {
    "icon.svg": svg(),
    "dark_icon.svg": svg(True),
    "logo.svg": logo(),
    "dark_logo.svg": logo(True),
}
for name, content in FILES.items():
    with open(name, "w", encoding="utf-8") as handle:
        handle.write(content)
