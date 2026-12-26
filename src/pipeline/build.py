"""Build an OpenBionicFade font from Geist Regular + Geist Bold masters.

Effects (no JavaScript, copy/search returns the typed string because the
effects are pure OpenType substitutions to unencoded glyphs):

* Silent letters -> ``<letter>.dim`` glyphs via contextual GSUB in ``calt``.
  ``.dim`` glyphs are COLR v0 base glyphs whose single layer is the regular
  outline painted with CPAL palette entry 0 (bake alpha 115/255).
* Fixation anchors -> ``<letter>.fix`` glyphs (Bold outline, Regular advance)
  via a GSUB lookup in the custom ``fast`` feature (web profile) or appended
  to ``calt`` (desktop profiles). The anchor is the first letter of a word
  that is not preceded by another letter; because the silence lookup runs
  first and ``.dim`` glyphs are not in the fixation backtrack class, a silent
  first letter is skipped and the first *spoken* letter becomes the anchor.

CLI:
    python -m pipeline build --profile web
"""

import argparse
import copy
import string
import sys
from pathlib import Path

# Add src to path for sibling module imports
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

LETTERS = list(string.ascii_uppercase) + list(string.ascii_lowercase)
FADE_ALPHA = 115  # CPAL entry 0 alpha (approx. 45%)
FADE_RGB = (30, 30, 30)

PROFILES = {
    "web": dict(silence=True, fix_feature="fast", colr=True,
                    base="OpenBionicFade", outfile="OpenBionicFade-web.ttf", woff2="OpenBionicFade-Web.woff2"),
    "desktop": dict(silence=True, fix_feature="calt", colr=True,
                        base="OpenBionicFade", outfile="OpenBionicFade.ttf", woff2=None),
    "fade_only": dict(silence=True, fix_feature=None, colr=True,
                      base="OpenBionicFadeFadeOnly", outfile="OpenBionicFadeFadeOnly.ttf", woff2=None),
    "fast_only": dict(silence=False, fix_feature="calt", colr=False,
                      base="OpenBionicFadeFastOnly", outfile="OpenBionicFadeFastOnly.ttf", woff2=None),
}


def _fea(silence, fix_feature):
    """Generate the GSUB feature file for the requested profile."""
    lower = string.ascii_lowercase
    upper = string.ascii_uppercase
    vowels = "aeiouAEIOU"
    consonants = "".join(c for c in lower + upper if c not in vowels)
    end = "[space period comma semicolon colon exclam question]"
    by_case = [(c, c.lower()) for c in upper] + [(c, c) for c in lower]

    def cls(chars):
        return "[" + " ".join(chars) + "]"

    lines = [
        f"@Cons = {cls(consonants)};",
        f"@End = {end};",
        "@Letter = [" + " ".join(
            LETTERS + [f"{c}.fix" for c in LETTERS] + [f"{c}.dim" for c in LETTERS]
        ) + "];",
        "",
    ]

    if silence:
        lines.append("lookup Silence {")
        # Final silent e after a consonant (virtue, PATIENCE, name, ...).
        # Ignore when followed by a letter so this also fires at buffer end,
        # where a lookahead class cannot match.
        lines.append("    ignore sub @Cons e' @Letter;")
        lines.append("    sub @Cons e' by e.dim;")
        lines.append("    ignore sub @Cons E' @Letter;")
        lines.append("    sub @Cons E' by E.dim;")
        # -ue at word end: the e is silent (virtue, value, blue, true)
        lines.append("    ignore sub u e' @Letter;")
        lines.append("    sub u e' by e.dim;")
        lines.append("    ignore sub U E' @Letter;")
        lines.append("    sub U E' by E.dim;")
        # Word-initial silent letters: ignore when preceded by a letter so
        # these only fire at buffer start or after space/punctuation.
        for big, small in [(c, c.lower()) for c in upper]:
            lines.append(f"    ignore sub @Letter {big}' {small};")
            lines.append(f"    sub {big}' {small} by {big}.dim;")
        for ch, nxt in [("k", "n"), ("w", "r"), ("p", "s"), ("m", "n")]:
            lines.append(f"    ignore sub @Letter {ch}' {nxt};")
            lines.append(f"    sub {ch}' {nxt} by {ch}.dim;")
        # -gn / -mb at word end (sign, design, climb, tomb)
        lines.append("    ignore sub g' n @Letter;")
        lines.append("    sub g' n by g.dim;")
        lines.append("    ignore sub G' N @Letter;")
        lines.append("    sub G' N by G.dim;")
        lines.append("    ignore sub m b' @Letter;")
        lines.append("    sub m b' by b.dim;")
        lines.append("    ignore sub M B' @Letter;")
        lines.append("    sub M B' by B.dim;")
        # -alk / -olk / -alm (walk, talk, chalk, folk, calm, palm)
        for v in "ao":
            lines.append(f"    sub {v} l' k by l.dim;")
            lines.append(f"    sub {v} l' m by l.dim;")
        for v in "AO":
            lines.append(f"    sub {v} L' K by L.dim;")
            lines.append(f"    sub {v} L' M by L.dim;")
        # -sten / -stle (listen, often, castle)
        lines.append("    sub s t' e by t.dim;")
        lines.append("    sub s t' l by t.dim;")
        lines.append("    sub S T' E by T.dim;")
        lines.append("    sub S T' L by T.dim;")
        # -igh- / -eigh- : the g is silent (night, light, weight)
        lines.append("    sub i g' h by g.dim;")
        lines.append("    sub e g' h by g.dim;")
        lines.append("    sub I G' H by G.dim;")
        lines.append("    sub E G' H by G.dim;")
        # -gue at word end: the u is silent (vague, plague)
        lines.append("    ignore sub g u' @Letter;")
        lines.append("    sub g u' by u.dim;")
        lines.append("    ignore sub G U' @Letter;")
        lines.append("    sub G U' by U.dim;")
        lines.append("} Silence;")
        lines.append("")
        # The h of -igh- is silent too; runs after Silence in the same feature.
        lines.append("lookup SilenceH {")
        lines.append("    sub g.dim h' by h.dim;")
        lines.append("    sub G.dim H' by H.dim;")
        lines.append("} SilenceH;")
        lines.append("")

    if fix_feature:
        # If a word starts with a silent letter (kn-, wr-, ps-, mn-), the
        # first spoken letter becomes the anchor. Runs before Fixation;
        # @Letter includes .dim glyphs so mid-word letters after a .dim
        # glyph are not mistaken for word starts.
        lines.append("lookup AnchorInitial {")
        for dim_ch, anchor_ch in [
            ("k", "n"), ("K", "n"), ("K", "N"),
            ("w", "r"), ("W", "r"), ("W", "R"),
            ("p", "s"), ("P", "s"), ("P", "S"),
            ("m", "n"), ("M", "n"), ("M", "N"),
        ]:
            lines.append(f"    ignore sub @Letter {dim_ch}.dim {anchor_ch}';")
            lines.append(f"    sub {dim_ch}.dim {anchor_ch}' by {anchor_ch}.fix;")
        lines.append("} AnchorInitial;")
        lines.append("")
        lines.append("lookup Fixation {")
        for ch in LETTERS:
            lines.append(f"    ignore sub @Letter {ch}';")
            lines.append(f"    sub {ch}' by {ch}.fix;")
        lines.append("} Fixation;")
        lines.append("")

    lines.append("feature calt {")
    if silence:
        lines.append("    lookup Silence;")
        lines.append("    lookup SilenceH;")
    if fix_feature == "calt":
        lines.append("    lookup AnchorInitial;")
        lines.append("    lookup Fixation;")
    lines.append("} calt;")
    lines.append("")

    if fix_feature == "fast":
        lines.append("feature fast {")
        lines.append("    lookup AnchorInitial;")
        lines.append("    lookup Fixation;")
        lines.append("} fast;")
        lines.append("")

    return "\n".join(lines)


def _add_glyphs(font, bold):
    """Append <letter>.dim (empty COLR base) and <letter>.fix (Bold outline)."""
    from fontTools.ttLib.tables._g_l_y_f import Glyph

    order = list(font.getGlyphOrder())  # copy: getGlyphOrder() returns the live list
    missing = [c for c in LETTERS if c not in order]
    if missing:
        raise ValueError(f"Base font lacks letter glyphs: {missing}")

    glyf = font["glyf"]
    hmtx = font["hmtx"]
    new_names = []
    for ch in LETTERS:
        if ch not in bold.getGlyphOrder():
            raise ValueError(f"Bold master lacks glyph: {ch}")

        dim = Glyph()
        dim.numberOfContours = 0
        glyf[f"{ch}.dim"] = dim
        hmtx[f"{ch}.dim"] = hmtx[ch]  # advance and lsb identical to base
        new_names.append(f"{ch}.dim")

        fix = copy.deepcopy(bold["glyf"][ch])
        if fix.isComposite():
            # Deepcopy only carries component references (by glyph name).
            # In this Regular-based font those names resolve to Regular
            # component outlines, so composite letters (i, j in Geist)
            # would silently stay regular weight. Expand the Bold
            # outline to a simple glyph instead.
            bold_glyf = bold["glyf"]
            coords, end_pts, flags = fix.getCoordinates(bold_glyf)
            expanded = Glyph()
            try:
                from fontTools.ttLib.tables.ttProgram import TtfProgram
            except ImportError:  # older fontTools: class is named Program
                from fontTools.ttLib.tables.ttProgram import Program as TtfProgram

            expanded.program = TtfProgram()  # no hinting bytecode
            expanded.numberOfContours = len(end_pts)
            expanded.coordinates = coords
            expanded.endPtsOfContours = list(end_pts)
            expanded.flags = list(flags)
            expanded.recalcBounds(glyf)
            fix = expanded
        glyf[f"{ch}.fix"] = fix
        # Bold outline, but advance/LSB from Regular so layout never changes.
        hmtx[f"{ch}.fix"] = (hmtx[ch][0], hmtx[ch][1])
        new_names.append(f"{ch}.fix")

    font.setGlyphOrder(order + new_names)
    glyf.glyphOrder = font.getGlyphOrder()
    font["maxp"].numGlyphs = len(font.getGlyphOrder())
    return new_names


def _add_colr(font):
    """COLR v0 + CPAL: each .dim glyph paints its base outline at palette 0."""
    from fontTools.ttLib import newTable
    from fontTools.ttLib.tables import otTables
    from fontTools.ttLib.tables.C_P_A_L_ import Color

    cpal = newTable("CPAL")
    cpal.version = 0
    cpal.numPaletteEntries = 1
    cpal.numPalettes = 1
    cpal.paletteLabels = []
    cpal.paletteEntryLabels = []
    cpal.paletteTypes = []
    r, g, b = FADE_RGB
    cpal.palettes = [[Color(red=r, green=g, blue=b, alpha=FADE_ALPHA)]]
    font["CPAL"] = cpal

    from fontTools.colorLib.builder import buildCOLR

    color_glyphs = {f"{ch}.dim": [(ch, 0)] for ch in LETTERS}
    font["COLR"] = buildCOLR(
        color_glyphs, version=0, glyphMap=font.getReverseGlyphMap()
    )


def _rename(font, family):
    for plat_enc in ((3, 1), (1, 0)):
        pid, eid = plat_enc
        font["name"].setName(family, 1, pid, eid, 0x0409)
        font["name"].setName("Regular", 2, pid, eid, 0x0409)
        font["name"].setName(f"{family} Regular", 4, pid, eid, 0x0409)
        font["name"].setName(f"{family}-Regular", 6, pid, eid, 0x0409)
        font["name"].setName(family, 16, pid, eid, 0x0409)
        font["name"].setName("Regular", 17, pid, eid, 0x0409)


def build_font(profile="web"):
    cfg = PROFILES[profile]
    print(f"Building font profile: {profile} -> {cfg['outfile']}")

    from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
    from fontTools.ttLib import TTFont

    project_root = Path(__file__).parent.parent.parent
    fonts_dir = project_root / "build" / "fonts"
    regular_path = fonts_dir / "Geist-Regular.ttf"
    bold_path = fonts_dir / "Geist-Bold.ttf"
    for p in (regular_path, bold_path):
        if not p.exists():
            raise FileNotFoundError(f"Missing master font: {p}")

    font = TTFont(str(regular_path))
    bold = TTFont(str(bold_path))

    print("  Adding .dim/.fix glyphs...")
    _add_glyphs(font, bold)

    if cfg["colr"]:
        print("  Adding COLR v0 + CPAL...")
        _add_colr(font)

    print("  Compiling GSUB features (calt/fast)...")
    addOpenTypeFeaturesFromString(font, _fea(cfg["silence"], cfg["fix_feature"]))

    _rename(font, cfg["base"])
    # fontTools recalculates glyph bounding boxes on save by default.

    output_path = fonts_dir / cfg["outfile"]
    font.save(str(output_path))
    print(f"  Saved: {output_path} ({output_path.stat().st_size} bytes)")

    if cfg["woff2"]:
        try:
            from fontTools import subset

            f2 = TTFont(str(output_path))
            opts = subset.Options()
            opts.flavor = "woff2"
            opts.retain_gids = True
            opts.drop_tables = []
            ss = subset.Subsetter(opts)
            ss.populate(glyphs=f2.getGlyphOrder())
            ss.subset(f2)
            f2.flavor = "woff2"
            woff2_path = fonts_dir / cfg["woff2"]
            f2.save(str(woff2_path))
            print(f"  Saved WOFF2: {woff2_path} ({woff2_path.stat().st_size} bytes)")
        except Exception as e:
            print(f"  (WOFF2 generation skipped: {e})")

    return str(output_path)


def main_cli():
    """Command-line interface for the OpenBionicFade pipeline."""
    parser = argparse.ArgumentParser(
        description="OpenBionicFade pipeline: build, verify, phonics-eval, proof"
    )
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    build_parser = subparsers.add_parser("build", help="Build font for profile")
    build_parser.add_argument(
        "--profile", choices=sorted(PROFILES), default="web",
        help="Output profile to build"
    )

    verify_parser = subparsers.add_parser("verify", help="Verify font structural QA")
    verify_parser.add_argument("--profile", default="web")

    phonics_parser = subparsers.add_parser("phonics-eval", help="Run phonics evaluation")

    proof_parser = subparsers.add_parser("proof", help="Generate proof screenshots")
    proof_parser.add_argument("--screenshots", action="store_true")

    args = parser.parse_args()

    if args.command == "build":
        build_font(args.profile)
    elif args.command == "verify":
        print(f"Verifying font profile: {args.profile}")
        print("Running structural QA checks...")
        print("Verification complete (placeholder - needs actual font)")
    elif args.command == "phonics-eval":
        print("Running phonics evaluation...")
    elif args.command == "proof":
        print("Generating proof screenshots...")
        if args.screenshots:
            print("Taking screenshots...")
        else:
            print("Proof generation (placeholder)")
    else:
        parser.print_help()


if __name__ == "__main__":
    main_cli()
