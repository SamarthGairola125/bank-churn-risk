#!/usr/bin/env bash
# Rebuild the paper and executive summary (PDF + Word) from Markdown.
# Requires pandoc and a LaTeX engine (xelatex). Usage: bash reports/build_reports.sh "Your Name"
set -e
cd "$(dirname "$0")"
NAME="${1:-Samarth Gairola}"
OPTS=(--resource-path=. --pdf-engine=xelatex -V mainfont="DejaVu Serif" -V sansfont="DejaVu Sans" -M author="$NAME")
pandoc research_paper.md --citeproc --bibliography=references.bib "${OPTS[@]}" -o research_paper.pdf
pandoc research_paper.md --citeproc --bibliography=references.bib --resource-path=. -M author="$NAME" -o research_paper.docx
pandoc executive_summary.md "${OPTS[@]}" -o executive_summary.pdf
pandoc executive_summary.md --resource-path=. -M author="$NAME" -o executive_summary.docx
echo "Built research_paper.pdf/.docx and executive_summary.pdf/.docx for: $NAME"
