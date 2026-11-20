"""v13 sheet: 24x36 (Kayle 11.19.26: "go to 24x36"), drawn here at half size (18x12, the shop's 11x17 print is
very nearly that) on a virtual sheet F_ times larger, then set out at full size by kbuild, so everything doubles
on the 24x36 and reads on the half size print. The title block is a strip down the right edge; the drawing
field is everything left of it. Half size inches from the bottom left: field x 0.35..14.85, y 0.35..11.65."""
F_ = 1.25
HALF_W, HALF_H = 18.0, 12.0
TB_X = 15.05                                    # the title strip starts here (half size inches)
def apply(ep_sheet):
    ep_sheet.W, ep_sheet.H = HALF_W * F_, HALF_H * F_
    ep_sheet.FIELD = (0.35 * F_, 0.45 * F_, 14.85 * F_, 11.65 * F_)
    ep_sheet.STAMP = (-9, -9, -8, -8.5)        # the stamp and key plan are in the title strip, set in SVG by kbuild
    ep_sheet.STRIP = (-9, -9, -8, -8.5)
