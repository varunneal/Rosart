# Rosart outline review

See the [updated f kerning proof](f-kerning.png) for the current fonts with kerning enabled in Chromium. The original sheets below were rendered without pair kerning and illustrate unadjusted spacing.

## Original review before kerning changes

Each sample repeats in Regular, Semibold and Bold order. The [pair sheet](pairs.png) uses 97 px type. The [text sheet](text.png) uses 16 px type.

## Checklist and findings

| Risk | Visual finding | Recommendation |
| --- | --- | --- |
| New letter collisions | In Bold the hook of f touches the dot of j. The dot of i in fi still clears the hook by a very small margin. | Prioritize fj. Review fi alongside it. |
| Accents merging with neighbors | In fî, fï and fì the hook merges with the accent even in Regular. The accent becomes harder to distinguish in the heavier weights. | Adjust these pairs in all weights or draw a shorter f for use before accented letters. |
| Kerning inherited from Regular | fl joins at the top. VW and vw share a strip of ink along their top serifs. The ball of r touches y in ry. All four contacts grow with weight. AV, Ty and To remain separate. | Review the intended joins, especially fl, before changing spacing. |
| Closing counters and apertures | Both loops of g and the enclosed spaces of a, e, B, 8 and ® remain open at display size. The eye of e and upper loop of g get tight in Bold text. | Check e and g at the smallest intended reading size. |
| Dark joins and uneven contrast | Bold w and W have a dense center. The diagonals of K and R remain distinct. The thin strokes of o still read as thinner than the sides. | Consider lightening the central joins for text use. |
| Spikes, flat spots and damaged serifs | The notch at the tip of A is present in Regular. No obvious new spikes or broken curves stood out in the enlarged samples. | Preserve the original detail. |
| Marks and vertical clearance | The stacked marks on Ǻ, ǘ, ḗ and Ṩ remain separate. The opening of the ring on Ǻ shrinks markedly in Bold. | Test tight line spacing where tall marks are common. |
| Punctuation and symbols | Fractions, quotes, ellipsis and percent remain distinguishable. The R inside ® stays clear, though the circle looks light next to © in Bold. | Retain the lighter expansion on ® unless the ring can be weighted separately. |
| Small text | At 16 px the three weights are distinguishable. Bold looks dense in “Office” and “difficult”. | Use the 16 px sheet to judge word spacing after pair changes. |

## Scope

I visually compared the encoded character set in TTF grids, enlarged selected strings, and spot-checked OTF text. I also measured intersections of selected TTF pairs at their unkerned positions and compared the TTF and decoded WOFF2 contour coordinates and endpoints for all 538 glyphs per weight. They matched within each weight. The review samples pairs and sizes. It does not cover every possible sequence, rasterizer or print condition.
