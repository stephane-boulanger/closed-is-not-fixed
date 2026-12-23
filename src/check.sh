#!/bin/sh
# Rebuild every result saved in page/ and residents/ from the city's file, then compare. About a minute.
# It stops at the first difference and names it. The saved files are put back at the end.
set -e
saved=$(mktemp -d)
cp -R page residents "$saved"
trap 'cp -R "$saved"/* . && rm -r "$saved"' EXIT
python src/prepare.py
python src/exam.py check > /dev/null
python src/forecast.py freeze > /dev/null
python src/residents.py sheets residents/sheets > /dev/null
python src/residents.py score > /dev/null
python src/personas.py > /dev/null
python src/after.py > /dev/null
python src/page.py
diff -rq "$saved/page" page
diff -rq "$saved/residents" residents
echo "Sealed year, forecasts, sheets, AI scores and page: all rebuilt, all identical"
