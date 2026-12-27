"""Build an OpenBionicFade font from Geist Regular + Geist Bold masters.

Effects (no JavaScript, copy/search returns the typed string because the
effects are pure OpenType substitutions to unencoded glyphs):

* Silent letters -> ``<letter>.dim`` glyphs via contextual GSUB in ``calt``.
  ``.dim`` glyphs are COLR v0 base glyphs whose single layer is the regular
  outline painted with CPAL palette entry 0 (bake alpha 115/255).
* Fixation anchors -> ``<letter>.fix`` glyphs (Bold outline, Regular advance),
  in two selectable modes: ``fast`` bolds only the first letter of each
  word (first *spoken* letter when a word starts silently), while
  ``prop`` bolds the first ``bold_count(word_length)`` letters
  (the text-vide fixation-point curve OpenBionic uses by default, at
  ``fixationPoint = 3``; see :func:`bold_count`). Desktop profiles append
  ``prop`` to ``calt``
  so proportional bolding is the default there. Word length is the run
  of letters as typed, silent letters included: a ``.dim`` glyph stays
  pale and consumes one fixation slot, so in "knight" proportional
  mode bolds n and i, not k.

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

# Fixation has two modes, selectable per font: the "fast" feature bolds
# only the first letter (original behaviour), the "prop" feature bolds
# proportionally (see bold_count). Desktop-style profiles also append
# the proportional lookup to "calt" so it applies by default; do not
# enable "fast" and "prop" together (proportional wins).
PROFILES = {
    "web": dict(silence=True, fix_in_calt=None, fix_features=("fast", "prop"), colr=True,
                    base="OpenBionicFade", outfile="OpenBionicFade-web.ttf", woff2="OpenBionicFade-Web.woff2"),
    "desktop": dict(silence=True, fix_in_calt="prop", fix_features=("fast", "prop"), colr=True,
                        base="OpenBionicFade", outfile="OpenBionicFade.ttf", woff2=None),
    "fade_only": dict(silence=True, fix_in_calt=None, fix_features=(), colr=True,
                      base="OpenBionicFadeFadeOnly", outfile="OpenBionicFadeFadeOnly.ttf", woff2=None),
    "fast_only": dict(silence=False, fix_in_calt="prop", fix_features=("fast", "prop"), colr=False,
                      base="OpenBionicFadeFastOnly", outfile="OpenBionicFadeFastOnly.ttf", woff2=None),
}

# Proportional bolding follows text-vide's fixation-point curve at
# fixationPoint=3 -- the value OpenBionic (built on text-vide) defaults to
# in its config -- rather than a flat fraction. For a word length L the
# number of non-bold trailing letters is the index of the first entry in
# FIXATION_BOUNDARIES that is >= L, so bold_count(L) = L - that index
# (and L - len(boundaries) beyond the last boundary). E.g. lengths 1-3
# bold 1 letter, 4 bold 2, 5-6 bold 3, 20 ("internationalization") bold
# 10. Source: https://github.com/Gumball12/text-vide/blob/main/HOW.md
# (fixationPoint=3 row of FIXATION_BOUNDARY_LIST in getFixationLength.ts).
# Exact-length calt rules are generated up to MAX_WORD_LENGTH; longer
# words fall back to bold_count(MAX_WORD_LENGTH) (see _proportional_lines).
FIXATION_BOUNDARIES = (
    1, 2, 5, 7, 9, 11, 13, 15, 17, 19, 21, 23, 25, 27, 29, 31, 33, 35, 37,
    39, 41, 43, 45, 47, 49,
)
MAX_WORD_LENGTH = 49


def bold_count(length: int) -> int:
    """Number of leading letters to bold in a word of ``length`` letters.

    Single source of truth for the proportional rule (see the table at
    ``FIXATION_BOUNDARIES`` above): at least one letter is bolded and,
    for length > 1, at least one letter stays regular. Length 1 returns
    1 (single-letter words such as "a" and "I" are bolded whole), and
    length <= 0 returns 0.
    """
    if length <= 0:
        return 0
    for non_bold, boundary in enumerate(FIXATION_BOUNDARIES):
        if length <= boundary:
            return max(1, length - non_bold)
    return max(1, length - len(FIXATION_BOUNDARIES))


def _bold_groups(max_length=MAX_WORD_LENGTH):
    """Map bold count -> word lengths producing it, longest lengths first.

    Lengths sharing a bold count form one group (e.g. lengths 1, 2, 3 all
    bold 1); groups are emitted longest-first so a longer
    word is claimed by its own rule before any shorter rule can match
    its prefix.
    """
    groups = {}
    for length in range(1, max_length + 1):
        groups.setdefault(bold_count(length), []).append(length)
    return {n: sorted(lengths, reverse=True)
            for n, lengths in sorted(groups.items(), reverse=True)}


def _proportional_lines():
    """Feature lines for proportional bolding (the ``FixationProp`` lookup).

    @All/@AllBold are parallel classes: for each letter ch, in order,
    [ch, ch.fix, ch.dim] maps to [ch.fix, ch.fix, ch.dim], so .dim glyphs
    stay dim and already-bold glyphs are unchanged. A word is a maximal
    run of @All glyphs (spaces/punctuation/digits break the run). Each
    exact length L gets a rule that matches only at the run start (not
    preceded by @All) and only when the run is exactly L long (an
    @All-after-L ignore blocks shorter rules inside longer words, and
    absent at buffer end so a final word still matches). Rules run
    longest-length first. The first rule instead covers runs longer
    than MAX_WORD_LENGTH: it needs MAX_WORD_LENGTH + 1 letters and
    bolds bold_count(MAX_WORD_LENGTH); it must come first, because an
    earlier exact-length ignore would skip the position entirely in a
    longer word. feaLib rejects multi-glyph ``by`` lists, so the
    substitution goes through the single-glyph BoldOne lookup.
    """
    all_glyphs, bolded = [], []
    for ch in LETTERS:
        all_glyphs += [ch, f"{ch}.fix", f"{ch}.dim"]
        bolded += [f"{ch}.fix", f"{ch}.fix", f"{ch}.dim"]

    def cls(names):
        return "[" + " ".join(names) + "]"

    lines = [
        f"@All = {cls(all_glyphs)};",
        f"@AllBold = {cls(bolded)};",
        "",
        "lookup BoldOne {",
        "    sub @All by @AllBold;",
        "} BoldOne;",
        "",
    ]

    def marked(count, total):
        return " ".join(["@All' lookup BoldOne"] * count + ["@All"] * (total - count))

    def ignore_preceded(total):
        # Skip when a letter precedes the run (not a word start).
        return "    ignore sub @All @All' " + "@All " * (total - 1) + ";"

    lines.append("lookup FixationProp {")
    # Fallback for words longer than MAX_WORD_LENGTH (see docstring).
    fb_total = MAX_WORD_LENGTH + 1
    fb_count = bold_count(MAX_WORD_LENGTH)
    lines.append(f"    # words longer than {MAX_WORD_LENGTH}: bold {fb_count}")
    lines.append(ignore_preceded(fb_total))
    lines.append(f"    sub {marked(fb_count, fb_total)};")
    for count, lengths in _bold_groups().items():
        for length in lengths:
            lines.append(f"    # length {length}: bold {count}")
            lines.append(ignore_preceded(length))
            # Skip when another letter follows: the run is longer than L.
            lines.append(
                "    ignore sub @All' " + "@All " * (length - 1) + "@All;"
            )
            lines.append(f"    sub {marked(count, length)};")
    lines.append("} FixationProp;")
    lines.append("")
    return lines


def _first_letter_lines():
    """Feature lines for simple first-letter bolding (the ``fast`` feature).

    Restores the original behaviour: only the first letter of a word is
    bolded. If a word starts with a silent letter (kn-, wr-, ps-, mn-),
    the first *spoken* letter becomes the anchor (AnchorInitial); runs
    after Silence, and @Letter includes .dim glyphs so mid-word letters
    after a .dim glyph are not mistaken for word starts.
    """
    lines = ["lookup AnchorInitial {"]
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
    lines.append("lookup FixationFirst {")
    for ch in LETTERS:
        lines.append(f"    ignore sub @Letter {ch}';")
        lines.append(f"    sub {ch}' by {ch}.fix;")
    lines.append("} FixationFirst;")
    lines.append("")
    return lines


def _fea(silence, fix_in_calt=None, fix_features=()):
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

    want_first = fix_in_calt == "first" or "fast" in fix_features
    want_prop = fix_in_calt == "prop" or "prop" in fix_features
    if want_first:
        lines.extend(_first_letter_lines())
    if want_prop:
        lines.extend(_proportional_lines())

    lines.append("feature calt {")
    if silence:
        lines.append("    lookup Silence;")
        lines.append("    lookup SilenceH;")
    if fix_in_calt == "first":
        lines.append("    lookup AnchorInitial;")
        lines.append("    lookup FixationFirst;")
    elif fix_in_calt == "prop":
        lines.append("    lookup FixationProp;")
    lines.append("} calt;")
    lines.append("")

    if "fast" in fix_features:
        lines.append("feature fast {")
        lines.append("    lookup AnchorInitial;")
        lines.append("    lookup FixationFirst;")
        lines.append("} fast;")
        lines.append("")
    if "prop" in fix_features:
        lines.append("feature prop {")
        lines.append("    lookup FixationProp;")
        lines.append("} prop;")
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
    addOpenTypeFeaturesFromString(
        font, _fea(cfg["silence"], cfg["fix_in_calt"], cfg["fix_features"]))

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
    # "generate" has its own argparse parser (pipeline.generate); hand the
    # remaining argv straight to it instead of routing through this parser.
    if len(sys.argv) > 1 and sys.argv[1] == "generate":
        from .generate import main as generate_main

        sys.exit(generate_main(sys.argv[2:]))
    parser = argparse.ArgumentParser(
        description="OpenBionicFade pipeline: build, verify, phonics-eval, proof, generate"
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
