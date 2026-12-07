# Husaini Library + Ahkam Seekho daily program
One repo, one daily runner (run_daily.py), two independent jobs, one combined report (report/daily_report.md).
- library/ and youtube/ are plug-in jobs: any folder with a job.json is run automatically and appears in the report. To add a job, add a folder.
- library/  daily book ingest (Internet Archive, classical allow-list, max 5/day, review queue). Active.
- youtube/  content loop files. Job is HELD: nothing runs until youtube/ENABLED exists (after owner allows Google OAuth).
Secrets: only GitHub Actions secrets (HF_TOKEN, INGEST_KEY). None in files.
Registry: platforms.json lists every job; only enabled ones run. Shared rules for all jobs: max 1-2 posts/day per account, no bulk follow/like/comment, one account per session, stop on any challenge, approve-before-post, no logins without owner approval.
