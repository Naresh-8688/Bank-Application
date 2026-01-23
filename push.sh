#!/bin/bash
cd "c:\Users\jutti\OneDrive\Documents\resumes\FLM Bank"
rm -f .git/MERGE_HEAD .git/MERGE_MODE .git/MERGE_MSG .git/.MERGE_MSG.swp
git push -u origin main --force
