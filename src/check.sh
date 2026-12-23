#!/bin/sh
# Rebuild the results saved in page/ and the sheets saved in residents/ from the city's file, then compare. A few minutes.
# All the work is done in data/rebuilt, which stays there: the saved files are never touched.
set -e
rm -rf data/rebuilt
mkdir -p data/rebuilt
cp -R src page residents data/rebuilt
ln -s .. data/rebuilt/data
cd data/rebuilt
python src/prepare.py
python src/forecast.py freeze > /dev/null
(cd ../.. && diff -q page/forecast.json data/rebuilt/page/forecast.json)
python src/exam.py check > /dev/null
python src/residents.py sheets residents/sheets > /dev/null
python src/residents.py score > /dev/null
python src/odds.py score > /dev/null
python src/odds.py curve > /dev/null
python src/personas.py > /dev/null
python src/after.py > /dev/null
python src/page.py
cd ../..
diff -rq page data/rebuilt/page
diff -rq residents data/rebuilt/residents
echo "Sealed year, forecasts, sheets, AI scores and page: all rebuilt, all identical"
