#!/usr/bin/env bash
set -euo pipefail

show_help() {
    cat >&2 <<'EOF'
Usage: update-docs.sh [--skill-dir PATH]

Download the four documented The Farmer Was Replaced sources and convert them
to Markdown in PATH/references. The default PATH is the directory containing
this script's parent skill directory.
EOF
}

skill_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)

while (($#)); do
    case "$1" in
        --skill-dir)
            if (($# < 2)); then
                printf '%s\n' '--skill-dir requires a path' >&2
                exit 2
            fi
            skill_dir=$2
            shift 2
            ;;
        --help|-h)
            show_help
            exit 0
            ;;
        *)
            printf 'Unknown argument: %s\n' "$1" >&2
            show_help
            exit 2
            ;;
    esac
done

references_dir=$skill_dir/references
mkdir -p "$references_dir"
retrieved=$(date +%Y-%m-%d)

write_header() {
    local title=$1
    local source=$2
    {
        printf '# %s\n\n' "$title"
        printf '> Source: [%s](%s)\n> Retrieved: %s\n\n' "$source" "$source" "$retrieved"
    }
}

fetch_wiki_page() {
    local title=$1
    local output=$2
    local source=$3
    local temp
    temp=$(mktemp)
    trap 'rm -f "$temp"' RETURN

    curl --fail --location --silent --show-error --max-time 60 \
        --get 'https://thefarmerwasreplaced.wiki.gg/api.php' \
        --data-urlencode "action=parse" \
        --data-urlencode "page=$title" \
        --data-urlencode 'prop=wikitext' \
        --data-urlencode 'format=json' \
        | jq --raw-output '.parse.wikitext["*"]' \
        | pandoc --from=mediawiki --to=gfm --wrap=none \
        | sed -E \
            -e '/^[[:space:]]*<\/?[A-Za-z][^>]*>[[:space:]]*$/d' \
            -e '/^\\_\\_NOTOC\\_\\_[[:space:]]*$/d' \
            -e '/^TFWR_Header\.jpg[[:space:]]*$/d' \
            -e 's#\]\(([^)]*) "wikilink"\)#](https://thefarmerwasreplaced.wiki.gg/wiki/\1)#g' \
        > "$temp"

    {
        write_header "$title" "$source"
        cat "$temp"
    } > "$output"
    rm -f "$temp"
    trap - RETURN
}

fetch_markdown_page() {
    local title=$1
    local source=$2
    local output=$3
    local temp
    temp=$(mktemp)
    trap 'rm -f "$temp"' RETURN

    curl --fail --location --silent --show-error --max-time 60 "$source" > "$temp"
    {
        write_header "$title" "$source"
        cat "$temp"
    } > "$output"
    rm -f "$temp"
    trap - RETURN
}

fetch_wiki_page \
    'The Farmer Was Replaced Wiki' \
    "$references_dir/wiki.md" \
    'https://thefarmerwasreplaced.wiki.gg/'

fetch_wiki_page \
    'Available Functions' \
    "$references_dir/available-functions.md" \
    'https://thefarmerwasreplaced.wiki.gg/wiki/Available_Functions'

fetch_markdown_page \
    'Community Reference Documentation' \
    'https://raw.githubusercontent.com/korobeinifka/the-farmer-was-replaced-docs/main/README.md' \
    "$references_dir/community-reference.md"

fetch_markdown_page \
    'Game Constants Reference' \
    'https://raw.githubusercontent.com/lukasvermeer/the-farmer-was-replaced/main/reference.md' \
    "$references_dir/game-constants-reference.md"

# Keep fenced Python examples consistent with the repository's Ruff check.
uvx ruff@0.16.0 format --quiet "$references_dir"/*.md

printf 'Updated documentation in %s\n' "$references_dir"
