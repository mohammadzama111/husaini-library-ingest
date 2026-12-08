#!/usr/bin/env python3
"""Caption/hashtag pack from a package JSON (see ../package_video.py). Usage: caption.py package.json
Rules: Brand Brain pack, comment-keyword CTA, save/share CTA, next-video tease. No network."""
import sys, json
BASE=['quran','islamicknowledge','deen','islamicreminders','ahkam','ahlebait','shia']
p=json.load(open(sys.argv[1])); tags=(p.get('tags') or [])
all_tags=list(dict.fromkeys([t.lstrip('#') for t in tags]+BASE))[:15]
cap=p['description'].rstrip()+"\n\nComment mein apna sawal likho, agli video usi par ho sakti hai.\nSave karo aur us ko bhejo jise ye jaanna zaroori hai.\nAgla hukm kal 12 PM aur 9 PM. Follow karo taaki chhoot na jaye.\n\n"+' '.join('#'+t for t in all_tags)
print(json.dumps({'caption':cap,'hashtags':all_tags,'pinned_comment':p.get('pinned_comment_text') or 'Agla hukm kis par chahiye? Comment mein likho.'},ensure_ascii=False,indent=2))
