@echo off
cd /d "c:\Users\jutti\OneDrive\Documents\resumes\FLM Bank"
del /f /q .git\MERGE_HEAD 2>nul
del /f /q .git\MERGE_MODE 2>nul
del /f /q .git\MERGE_MSG 2>nul
del /f /q ".git\.MERGE_MSG.swp" 2>nul
git push -u origin main --force
pause
