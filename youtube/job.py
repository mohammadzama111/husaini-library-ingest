#!/usr/bin/env python3
"""YouTube job (HELD). Does nothing until the file youtube/ENABLED exists.
ENABLED is only added after the owner allows Google OAuth. No login/upload code lives here yet."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
if not os.path.exists(os.path.join(HERE, 'ENABLED')):
    print('youtube: held (waiting for owner approval of Google OAuth), nothing run')
    sys.exit(0)
print('youtube: ENABLED flag present but upload/analytics code not installed yet')
sys.exit(0)
