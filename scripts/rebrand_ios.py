#!/usr/bin/env python3
"""Turn a checkout of element-hq/element-x-ios into WeHexa.

Usage: python3 scripts/rebrand_ios.py /path/to/element-x-ios
Then on a Mac: `xcodegen` in that folder, open ElementX.xcodeproj, build.
Safe to re-run; anchors that disappear upstream are reported.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from patchlib import BRAND, GEN, copy, finish, log, replace, write  # noqa: E402
from make_assets import recolor_glow  # noqa: E402

if len(sys.argv) != 2:
    sys.exit(__doc__)
R = Path(sys.argv[1]).resolve()
import os  # noqa: E402

I = dict(BRAND["ios"])
if os.environ.get("WEHEXA_IOS_TEAM_ID"):
    I["developmentTeam"] = os.environ["WEHEXA_IOS_TEAM_ID"]
C = BRAND["colors"]
NAME = BRAND["appName"]
WEB_HOST = BRAND["website"].split("//", 1)[1].rstrip("/")
print(f"Rebranding Element X iOS at {R} -> {NAME}")

# ---------------------------------------------------------------- 1. project identity (app.yml)
app = R / "app.yml"
for key, val in {
    "APP_DISPLAY_NAME": NAME,
    "PRODUCTION_APP_NAME": NAME,
    "APP_GROUP_IDENTIFIER": I["appGroup"],
    "BASE_BUNDLE_IDENTIFIER": I["bundleIdBase"],
    "DEVELOPMENT_TEAM": I["developmentTeam"],
}.items():
    replace(app, rf"^(\s*{key}: ).*$", rf"\g<1>{val}", regex=True)
replace(R / "project.yml", "ORGANIZATIONNAME: Element", f"ORGANIZATIONNAME: {BRAND['company']}")

# ---------------------------------------------------------------- 2. entitlements: our domains instead of element.io
tgt = R / "ElementX/SupportingFiles/target.yml"
old_domains = """        - applinks:element.io
        - applinks:app.element.io
        - applinks:staging.element.io
        - applinks:develop.element.io
        - applinks:mobile.element.io
        - applinks:matrix.to
        # - applinks:localhost?mode=developer # developer mode only works with https (but self-signed is fine).
        - webcredentials:*.element.io
"""
new_domains = f"""        - applinks:{BRAND['serverName']}
        - applinks:matrix.to
        - webcredentials:{WEB_HOST}
"""
replace(tgt, old_domains, new_domains, count=0)

# ---------------------------------------------------------------- 3. runtime settings (AppSettings.swift)
st = R / "ElementX/Sources/Application/Settings/AppSettings.swift"
hs = BRAND["homeserverUrl"]
replace(st, 'private(set) var accountProviders: [AccountProvider] = [.managed(serverName: "matrix.org", baseURL: "https://matrix-client.matrix.org")]',
        f'private(set) var accountProviders: [AccountProvider] = [.managed(serverName: "{BRAND["serverName"]}", baseURL: "{hs}")]')
urls = {
    "websiteURL": BRAND["website"],
    "logoURL": BRAND["logoUrl"],
    "copyrightURL": BRAND["copyrightUrl"],
    "acceptableUseURL": BRAND["termsUrl"],
    "privacyURL": BRAND["privacyUrl"],
}
for var, url in urls.items():
    replace(st, rf'^(\s*private\(set\) var {var}: URL = ).*$', rf'\g<1>"{url}"', regex=True)
replace(st, r'^(\s*private\(set\) var elementWebHosts = ).*$', rf'\g<1>["{BRAND["webClientHost"]}"]', regex=True)
replace(st, r'^(\s*private\(set\) var accountProvisioningHost = ).*$', rf'\g<1>"{BRAND["serverName"]}"', regex=True)
replace(st, 'URL(string: "https://element.io/oauth/ios/\\(InfoPlistReader.main.bundleIdentifier)")',
        f'URL(string: "https://{WEB_HOST}/oauth/ios/\\(InfoPlistReader.main.bundleIdentifier)")')
replace(st, r'^(\s*private\(set\) var oAuthClientURIPath: String\? = ).*$', rf'\g<1>"{I["oauthClientPath"]}"', regex=True)
replace(st, r'^(\s*private\(set\) var pushGatewayBaseURL: URL = ).*$', rf'\g<1>"{BRAND.get("pushGatewayUrl", "https://push." + BRAND["serverName"])}"', regex=True)
replace(st, r'^(\s*private\(set\) var bugReportApplicationID = ).*$', r'\g<1>"wehexa-ios"', regex=True)
replace(st, r'^(\s*private\(set\) var analyticsTermsURL: URL\?)(?: = .*)?$', r'\g<1>', regex=True)
if not BRAND.get("allowSelfRegistration", True):
    replace(st, "let showCreateAccountButton = true", "let showCreateAccountButton = false")

# ---------------------------------------------------------------- 4. colours: runtime overrides of Compound tokens


def rgba(hex6, a=1.0):
    h = hex6.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    return f"UIColor(red: {r:.3f}, green: {g:.3f}, blue: {b:.3f}, alpha: {a:.2f})"


def tokens(p, hc=None):
    hc = hc or {}
    rest = hc.get("accentRest", p["accentRest"])
    text = hc.get("accentText", p.get("accentText", rest))
    sub = C["brandCyan"] if p is C["light"] else p["accentRest"]
    g = p["gradient"]
    return {
        "bgAccentHovered": rgba(hc.get("accentHovered", p["accentHovered"])),
        "bgAccentPressed": rgba(hc.get("accentPressed", p["accentPressed"])),
        "bgAccentRest": rgba(rest),
        "bgAccentSelected": rgba(p["accentSelected"]),
        "bgAccentSubtle": rgba(p["accentSubtle"]),
        "bgBadgeAccent": rgba(p["badgeAccentBg"]),
        "borderAccentPrimary": rgba(rest),
        "borderAccentSubtle": rgba(p["accentBorderSubtle"]),
        "gradientActionStop1": rgba(g[0]),
        "gradientActionStop2": rgba(g[1]),
        "gradientActionStop3": rgba(g[2]),
        "gradientActionStop4": rgba(g[3]),
        "gradientSubtleStop1": rgba(sub, 0.40),
        "gradientSubtleStop2": rgba(sub, 0.30),
        "gradientSubtleStop3": rgba(sub, 0.20),
        "gradientSubtleStop4": rgba(sub, 0.12),
        "gradientSubtleStop5": rgba(sub, 0.06),
        "iconAccentPrimary": rgba(text),
        "iconAccentTertiary": rgba(p["iconAccentTertiary"]),
        "textActionAccent": rgba(text),
        "textBadgeAccent": rgba(p["badgeAccentText"]),
    }


L, D = tokens(C["light"]), tokens(C["dark"])
LH, DH = tokens(C["light"], C.get("lightHc")), tokens(C["dark"], C.get("darkHc"))
lines = []
for k in L:
    lines.append(f"        set(\\.{k}, \\.{k}, light: {L[k]}, dark: {D[k]}, lightHC: {LH[k]}, darkHC: {DH[k]})")
swift = f"""//
// WeHexa brand colours ({BRAND['company']}).
// Generated by wehexa-brand/scripts/rebrand_ios.py, do not edit by hand: change brand.json and re-run.
// SPDX-License-Identifier: AGPL-3.0-only
//

import Compound
import CompoundDesignTokens
import SwiftUI
import UIKit

enum WeHexaTheme {{
    /// Replaces Element's green accent with the Hexagon blue palette. Call once at launch, before any UI is built.
    static func apply() {{
{chr(10).join(lines)}
    }}

    private static func set(_ keyPath: KeyPath<CompoundColorTokens, Color>,
                            _ uiKeyPath: KeyPath<CompoundUIColorTokens, UIColor> & Sendable,
                            light: UIColor, dark: UIColor, lightHC: UIColor, darkHC: UIColor) {{
        let dynamic = UIColor {{ traits in
            let isDark = traits.userInterfaceStyle == .dark
            let isHC = traits.accessibilityContrast == .high
            switch (isDark, isHC) {{
            case (false, false): return light
            case (true, false): return dark
            case (false, true): return lightHC
            case (true, true): return darkHC
            }}
        }}
        Color.compound.override(keyPath, with: Color(uiColor: dynamic))
        UIColor.compound.override(uiKeyPath, with: dynamic)
    }}
}}
"""
write(R / "ElementX/Sources/Application/WeHexaTheme.swift", swift)
replace(R / "ElementX/Sources/Application/Application.swift",
        "    init() {\n        if ProcessInfo.isRunningUITests {",
        "    init() {\n        WeHexaTheme.apply()\n        if ProcessInfo.isRunningUITests {")

# ---------------------------------------------------------------- 5. icons and images
icon = R / "ElementX/Resources/AppIcon.icon/Assets/AppIcon.png"
copy(GEN / "ios/AppIcon-1024.png", icon)
copy(GEN / "ios/app-logo.pdf", R / "ElementX/Resources/Assets.xcassets/images/app-logo.imageset/app-logo.pdf")
imgs = R / "ElementX/Resources/Assets.xcassets/images"
marker = imgs / ".wehexa_glow"
if not marker.exists():
    light_stops = ["#13A8F0", "#0A8FE8", "#0071E3"]
    dark_stops = ["#13A8F0", "#1A7FD9", "#0B4FB0"]
    for f in ("launch-background.imageset/ipad-light.png", "launch-background.imageset/iphone-light.png",
              "background-bottom.imageset/background-bottom-light.png"):
        recolor_glow(imgs / f, imgs / f, light_stops, dark=False)
    for f in ("launch-background.imageset/ipad-dark.png", "launch-background.imageset/iphone-dark.png",
              "background-bottom.imageset/background-bottom-dark.png"):
        recolor_glow(imgs / f, imgs / f, dark_stops, dark=True)
    marker.write_text("recoloured\n")
    log("recoloured launch/background images")

# ---------------------------------------------------------------- 6. apple-app-site-association to host on the website
# (the OAuth HTTPS callback of ASWebAuthenticationSession only needs webcredentials)
aasa = {"webcredentials": {"apps": [f"{I['developmentTeam']}.{I['bundleIdBase']}"]}}
write(GEN / "ios/apple-app-site-association", json.dumps(aasa, indent=2) + "\n")

finish("rebrand_ios")
