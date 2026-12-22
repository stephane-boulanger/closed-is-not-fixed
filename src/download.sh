#!/bin/sh
# Download the survey (11.6 MB, public domain), without addresses, map positions or postcodes, then check the file.
set -e
mkdir -p data/raw
curl -fsS -G "https://data.cincinnati-oh.gov/resource/umfh-cri7.csv" -o data/raw/survey.csv \
  --data-urlencode '$select=sr_number,user_id,sr_type,sr_type_desc,group_desc,dept_name,neighborhood,date_created,time_received,date_closed,date_status_change,time_status_change,planned_hours_tostart_response,planned_response_time,planned_end_date,planned_completion_days,csr_svy_rslvd,csr_svy_ovall_satisfied,csr_svy_if_rsvld_satisfied,csr_svy_if_not_rsvld,csr_svy_if_used_call_center' \
  --data-urlencode '$order=sr_number' --data-urlencode '$limit=50000'
echo "9da9767c0cfcb27ab53efc84b1aad8f3a8a79493835fbda6a44d877feeb79bbe  data/raw/survey.csv" | shasum -a 256 -c - ||
  echo "The checksum was not confirmed. If the city changed the file since 22 December 2026, the figures can differ."
