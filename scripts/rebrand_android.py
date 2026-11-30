#!/usr/bin/env python3
"""Turn a checkout of element-hq/element-x-android into WeHexa.

Usage: python3 scripts/rebrand_android.py /path/to/element-x-android
Safe to run again after pulling upstream changes: patches already applied are skipped,
and any anchor that no longer exists is reported so the script can be updated.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from patchlib import BRAND, GEN, argb, copy, finish, log, remove, replace, write  # noqa: E402
from make_assets import recolor_glow  # noqa: E402

if len(sys.argv) != 2:
    sys.exit(__doc__)
R = Path(sys.argv[1]).resolve()
A = BRAND["android"]
C = BRAND["colors"]
NAME = BRAND["appName"]
print(f"Rebranding Element X Android at {R} -> {NAME}")

# ---------------------------------------------------------------- 1. build-time identity
btc = R / "plugins/src/main/kotlin/config/BuildTimeConfig.kt"


def field(name, value_kotlin):
    replace(btc, rf"^(\s*(?:const )?val {name}(?::\s*[\w?]+)?\s*=\s*).*$", rf"\g<1>{value_kotlin}", regex=True)


def q(s):
    return f'"{s}"'


field("APPLICATION_ID", q(A["applicationId"]))
field("APPLICATION_NAME", q(NAME))
field("METADATA_HOST_REVERSED", q(A["oauthSchemeReversed"]))
field("OAUTH_CLIENT_URL_PATH", q(A["oauthClientPath"]))
field("URL_WEBSITE", q(BRAND["website"]))
field("URL_LOGO", q(BRAND["logoUrl"]))
field("URL_COPYRIGHT", q(BRAND["copyrightUrl"]))
field("URL_ACCEPTABLE_USE", q(BRAND["termsUrl"]))
field("URL_PRIVACY", q(BRAND["privacyUrl"]))
field("URL_POLICY", q(BRAND["privacyUrl"]))
# No Firebase project of our own yet: ship UnifiedPush only (works with ntfy, no Google account needed).
field("PUSH_CONFIG_INCLUDE_FIREBASE", "false")
field("PUSHER_APP_ID_RELEASE", q(A["pusherAppId"]))
field("PUSHER_APP_ID_DEBUG", q(A["pusherAppId"] + ".debug"))
field("PUSHER_APP_ID_NIGHTLY", q(A["pusherAppId"] + ".nightly"))
# mobile.element.io deep links belong to Element, switch them off
field("ELEMENT_LINKS_ENABLED", "false")

# ---------------------------------------------------------------- 2. names shown inside the app
ac = R / "appconfig/src/main/kotlin/io/element/android/appconfig/ApplicationConfig.kt"
replace(ac, 'const val PRODUCTION_APPLICATION_NAME: String = "Element"', f'const val PRODUCTION_APPLICATION_NAME: String = "{NAME}"')
replace(ac, 'const val DESKTOP_APPLICATION_NAME: String = "Element"', f'const val DESKTOP_APPLICATION_NAME: String = "{NAME}"')

# no bug reports / cookie policy sent to element.io
acb = R / "appconfig/build.gradle.kts"
replace(acb, '"https://element.io/cookie-policy"', f'"{BRAND["privacyUrl"]}"')
replace(acb, '"https://rageshakes.element.io/api/submit"', '""')
replace(acb, '"element-x-android"', '"wehexa-android"')

# notification accent colour
nc = R / "appconfig/src/main/kotlin/io/element/android/appconfig/NotificationConfig.kt"
replace(nc, '"#FF0DBD8B".toColorInt()', f'"#FF{C["brandBlue"].lstrip("#")}".toColorInt()')

# self registration
if not BRAND.get("allowSelfRegistration", True):
    replace(R / "appconfig/src/main/kotlin/io/element/android/appconfig/OnBoardingConfig.kt",
            "const val CAN_CREATE_ACCOUNT = true", "const val CAN_CREATE_ACCOUNT = false")

# ---------------------------------------------------------------- 3. default homeserver
apds = R / "features/login/impl/src/main/kotlin/io/element/android/features/login/impl/accountprovider/AccountProviderDataSource.kt"
replace(apds, "        ?: matrixOrgAccountProvider\n",
        f'        ?: AccountProvider.Generic(serverName = "{BRAND["serverName"]}")\n')
remove(apds, "import io.element.android.libraries.matrix.api.accountprovider.matrixOrgAccountProvider\n")

# ---------------------------------------------------------------- 4. colours (Compound accent tokens)
tok = R / "libraries/compound/src/main/kotlin/io/element/android/compound/tokens/generated"


def alpha(hex6, a):
    return "0x" + f"{a:02X}" + hex6.lstrip("#").upper()


def accent_map(p, hc=None):
    hc = hc or {}
    rest = hc.get("accentRest", p["accentRest"])
    text = hc.get("accentText", p.get("accentText", rest))
    g = p["gradient"]
    sub = C["brandCyan"] if p is C["light"] else p["accentRest"]
    return {
        "bgAccentHovered": argb(hc.get("accentHovered", p["accentHovered"])),
        "bgAccentPressed": argb(hc.get("accentPressed", p["accentPressed"])),
        "bgAccentRest": argb(rest),
        "bgAccentSelected": argb(p["accentSelected"]),
        "bgAccentSubtle": argb(p["accentSubtle"]),
        "bgBadgeAccent": argb(p["badgeAccentBg"]),
        "borderAccentPrimary": argb(rest),
        "borderAccentSubtle": argb(p["accentBorderSubtle"]),
        "gradientActionStop1": argb(g[0]),
        "gradientActionStop2": argb(g[1]),
        "gradientActionStop3": argb(g[2]),
        "gradientActionStop4": argb(g[3]),
        "gradientSubtleStop1": alpha(sub, 0x66),
        "gradientSubtleStop2": alpha(sub, 0x4D),
        "gradientSubtleStop3": alpha(sub, 0x33),
        "gradientSubtleStop4": alpha(sub, 0x1F),
        "gradientSubtleStop5": alpha(sub, 0x0F),
        "iconAccentPrimary": argb(text),
        "iconAccentTertiary": argb(p["iconAccentTertiary"]),
        "textActionAccent": argb(text),
        "textBadgeAccent": argb(p["badgeAccentText"]),
    }


for fname, palette, hc in (
    ("SemanticColorsLight.kt", C["light"], None),
    ("SemanticColorsDark.kt", C["dark"], None),
    ("SemanticColorsLightHc.kt", C["light"], C.get("lightHc")),
    ("SemanticColorsDarkHc.kt", C["dark"], C.get("darkHc")),
):
    f = tok / fname
    replace(f, "import io.element.android.compound.annotations.CoreColorToken\n",
            "import androidx.compose.ui.graphics.Color\nimport io.element.android.compound.annotations.CoreColorToken\n")
    for key, val in accent_map(palette, hc).items():
        replace(f, rf"^(\s*{key} = ).*,$", rf"\g<1>Color({val}),", regex=True)

lgb = R / "libraries/designsystem/src/main/kotlin/io/element/android/libraries/designsystem/background/LightGradientBackground.kt"
replace(lgb, "Color(0x1E0DBD8B)", f"Color({alpha(C['brandCyan'], 0x1E)})")

# FOSS enterprise service: brand colour for notification icons
des = R / "features/enterprise/impl-foss/src/main/kotlin/io/element/android/features/enterprise/impl/DefaultEnterpriseService.kt"
replace(des, "    override fun brandColorsFlow(sessionId: SessionId?): Flow<Color?> {\n        return flowOf(null)\n",
        f"    override fun brandColorsFlow(sessionId: SessionId?): Flow<Color?> {{\n        return flowOf(Color({argb(C['brandBlue'])}))\n")

# ---------------------------------------------------------------- 5. icons and images
ic = R / "appicon/element/src"
for d in ("mdpi", "hdpi", "xhdpi", "xxhdpi", "xxxhdpi"):
    for n in ("ic_launcher", "ic_launcher_round", "ic_launcher_foreground", "ic_launcher_monochrome"):
        copy(GEN / f"android/mipmap-{d}/{n}.webp", ic / f"main/res/mipmap-{d}/{n}.webp")
copy(GEN / "android/ic_launcher-playstore.png", ic / "main/ic_launcher-playstore.png")
g = C["light"]["gradient"]
bg_xml = f'''<?xml version="1.0" encoding="utf-8"?>
<!-- WeHexa launcher background ({{variant}}) -->
<vector xmlns:android="http://schemas.android.com/apk/res/android"
    xmlns:aapt="http://schemas.android.com/aapt"
    android:width="108dp"
    android:height="108dp"
    android:viewportWidth="108"
    android:viewportHeight="108">
    <path android:pathData="M0,0h108v108h-108z">
        <aapt:attr name="android:fillColor">
            <gradient android:type="linear" android:startX="0" android:startY="0" android:endX="108" android:endY="108">
                <item android:offset="0" android:color="#FF{{c0}}" />
                <item android:offset="0.55" android:color="#FF{{c1}}" />
                <item android:offset="1" android:color="#FF{{c2}}" />
            </gradient>
        </aapt:attr>
    </path>
</vector>
'''
variants = {
    "release": (g[0], g[2], g[3]),
    "nightly": ("F2B705", g[2], g[3]),   # yellow corner: easy to tell nightly builds apart
    "debug": ("E5484D", g[2], g[3]),     # red corner for debug builds
}
for v, (c0, c1, c2) in variants.items():
    write(ic / f"{v}/res/drawable/ic_launcher_background.xml",
          bg_xml.format(variant=v, c0=c0.lstrip("#"), c1=c1.lstrip("#"), c2=c2.lstrip("#")))

ds = R / "libraries/designsystem/src/main/res"
copy(GEN / "android/drawable-xxhdpi/element_logo.png", ds / "drawable-xxhdpi/element_logo.png")
copy(GEN / "android/drawable-night-xxhdpi/element_logo.png", ds / "drawable-night-xxhdpi/element_logo.png")
copy(GEN / "android/drawable-xxhdpi/element_foss_logo.png", R / "features/login/impl/src/main/res/drawable-xxhdpi/element_foss_logo.png")
marker = ds / "drawable/.wehexa_glow"
if not marker.exists():
    recolor_glow(ds / "drawable/onboarding_bg.png", ds / "drawable/onboarding_bg.png", ["#13A8F0", "#0A8FE8", "#0071E3"], dark=False)
    recolor_glow(ds / "drawable-night/onboarding_bg.png", ds / "drawable-night/onboarding_bg.png", ["#13A8F0", "#1A7FD9", "#0B4FB0"], dark=True)
    marker.write_text("onboarding glow recoloured\n")
    log("recoloured onboarding background")

# ---------------------------------------------------------------- 6. release signing from environment
appb = R / "app/build.gradle.kts"
if "WEHEXA_KEYSTORE_FILE" not in appb.read_text():
    with appb.open("a") as fh:
        fh.write('''
// ---- WeHexa: sign release builds with our own key when the CI secrets are present ----
android {
    val wehexaKeystore = System.getenv("WEHEXA_KEYSTORE_FILE")
    if (!wehexaKeystore.isNullOrBlank()) {
        signingConfigs.register("wehexa") {
            storeFile = file(wehexaKeystore)
            storePassword = System.getenv("WEHEXA_KEYSTORE_PASSWORD")
            keyAlias = System.getenv("WEHEXA_KEY_ALIAS")
            keyPassword = System.getenv("WEHEXA_KEY_PASSWORD")
        }
        buildTypes.getByName("release").signingConfig = signingConfigs.getByName("wehexa")
    }
}
''')
    log("added release signing block to app/build.gradle.kts")

# ---------------------------------------------------------------- 7. store listing name
fl = R / "fastlane/metadata/android/en-US/title.txt"
if fl.exists():
    write(fl, NAME + "\n")

finish("rebrand_android")
