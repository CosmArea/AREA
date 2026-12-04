<!--
Title: same format as a commit, e.g. feat(server): add the Telegram service
Link every issue this pull request touches below, so it shows up on the issue and in the Project:
- "Closes #n" when this pull request finishes the task: merging it closes the issue.
- "Part of #n" when it only does part of the task: the issue stays open.
-->

## 📝 Description
<!-- What changes, in a few bullet points. -->
- 

## 🎯 Why is this change needed?
<!-- The problem it solves or the task it delivers. -->

## 🔗 Issues
- Closes #
- Part of #

## 🧩 Impacted component
- [ ] `server` (FastAPI application server, database)
- [ ] `web` (React web client)
- [ ] `mobile` (React Native mobile client, Android APK)
- [ ] `compose` (Dockerfiles, Docker Compose)
- [ ] `ci` (GitHub Actions, rulesets)
- [ ] `docs` (Documentation site, README)

## 🧪 How to test manually?
1. 
2. 
3. 

## ✅ Author checklist
- [ ] The title and the commits follow the convention (`<type>(<scope>): <description>`).
- [ ] Every issue this pull request touches is linked above, and the acceptance criteria it covers are ticked.
- [ ] `docker compose up --build` still starts the stack, and the parts I changed work in it.
- [ ] I added or updated tests for the behaviour I changed.
- [ ] No secret, token or `.env` file is committed.
- [ ] I updated the documentation when the behaviour changed.
