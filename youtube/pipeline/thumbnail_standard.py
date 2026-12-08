#!/usr/bin/env python3
"""STANDARD Ahkam Seekho thumbnail (user picked the Dome style, 2026-12-08). Usage:
thumbnail_standard.py "HOOK" "Subtitle" "LABEL" outprefix
Makes outprefix_A.png and outprefix_B.png for the A/B title test: the same Dome scene, A and B carry the two hook variants.
Pass the SAME subtitle/label unless the test is about them. Hook 4-8 words, subtitle under ~35 chars."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from thumb_premium import v1_dome
def main():
    if len(sys.argv) < 5: sys.exit(__doc__)
    a, subt, label, pre = sys.argv[1:5]
    b = sys.argv[5] if len(sys.argv) > 5 else a
    v1_dome(a, subt, '', label).save(pre + '_A.png')
    v1_dome(b, subt, '', label).save(pre + '_B.png')
    print('ok')
if __name__ == '__main__': main()
