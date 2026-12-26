# Release checklist
## Prepare (keeps Git history and your database)
- [ ] Back up `studylens.db` outside the project folder
- [ ] Copy the release files, including `docs/`, into your existing clone
## Verify
- [ ] Run `python test_offline.py`, `python test_pyq.py`, `python test_prep.py`
- [ ] Start the app and check that your old notes and history appear
- [ ] `git status` shows no `.env`, database, PDF or backup
- [ ] `git diff --cached` contains no key or personal data
## Publish (only when you decide)
- [ ] `git add .` then `git commit -m "StudyLens V5.2"` then `git push`
- [ ] On GitHub: banner, screenshots and both diagrams render
## Optional
- [ ] One approved live test with `python smoke.py`; only then update "Live verified" for that product
- [ ] Choose a licence
- [ ] Record a demo video
