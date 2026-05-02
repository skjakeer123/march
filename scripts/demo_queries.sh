#!/usr/bin/env bash
set -euo pipefail

curl -s -X POST http://127.0.0.1:8000/ask -H 'Content-Type: application/json' -d '{"query":"Room rent and ICU limits?","k":5,"category":"Health"}' | jq .
curl -s -X POST http://127.0.0.1:8000/answer -H 'Content-Type: application/json' -d '{"query":"What are pre and post hospitalization days?","k":5,"sentences":5,"category":"Health"}' | jq .
curl -s -X POST http://127.0.0.1:8000/compare -H 'Content-Type: application/json' -d '{"relative_paths":["Health_Policy/Universal Sompo/a-plus-health-insurance-prospectus.pdf","Health_Policy/Zurich Kotak/PW_LiveWise.pdf"],"attributes":["Room rent","ICU limit","Pre-hospitalization","Post-hospitalization"]}' | jq .



















