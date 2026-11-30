#!/usr/bin/env bash
# Exit immediately if a command exits with a non-zero status
set -o errexit

echo "--- Installing Python Dependencies ---"
pip install --upgrade pip
pip install -r requirements.txt

echo "--- Collecting Static Files ---"
python manage.py collectstatic --no-input

echo "--- Running Database Migrations ---"
python manage.py migrate

echo "--- Seeding Initial Healthcare Sample Data (if needed) ---"
python manage.py load_sample_data || true

echo "--- Build Completed Successfully ---"
