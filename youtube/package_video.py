#!/usr/bin/env python3
"""Turn an approved script markdown (scripts agent format) into a YouTube upload package JSON.
Usage: package_video.py script.md video.mp4 "2026-12-08T19:00" > package.json
No network, no login. Needs fields: '## Title', '## Description', '## Hashtags', '## Pinned comment' (case-insensitive)."""
import sys, re, json
def section(txt, name):
    m = re.search(r'^##\s*%s[^\n]*\n(.*?)(?=^##\s|\Z)' % name, txt, re.S | re.M | re.I)
    return m.group(1).strip() if m else ''
def main():
    if len(sys.argv) < 4: sys.exit(__doc__)
    md = open(sys.argv[1], encoding='utf-8').read()
    title = section(md, 'title').splitlines()[0][:100] if section(md, 'title') else ''
    desc = section(md, 'description')
    tags = re.findall(r'#(\w+)', section(md, 'hashtags'))
    pkg = {
      'file': sys.argv[2], 'title': title, 'description': desc[:4900],
      'tags': tags[:15], 'categoryId': '27', 'defaultLanguage': 'hi',
      'madeForKids': False, 'publishAt_local': sys.argv[3],
      'pinned_comment_text': section(md, 'pinned comment'),
      'checks': {'title_ok': 0 < len(title) <= 100, 'has_desc': bool(desc), 'has_tags': bool(tags),
                 'shorts_tag_in_title_or_desc': '#shorts' in (title + desc).lower()}
    }
    json.dump(pkg, sys.stdout, ensure_ascii=False, indent=2)
if __name__ == '__main__': main()
